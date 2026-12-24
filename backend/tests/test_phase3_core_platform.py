import uuid

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.core.database import configure_database
from app.core.rate_limit import auth_rate_limiter
from app.models.business import BusinessMember
from app.models.user import User

VALID_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\rIDATx\x9cc`\x00\x00\x00"
    b"\x02\x00\x01H\xaf\xa4q\x00\x00\x00\x00IEND\xaeB`\x82"
)


def _csrf(client: TestClient) -> dict[str, str]:
    token = client.cookies.get("ll_csrf_token")
    return {"X-CSRF-Token": token} if token else {}


def _setup_owner_business(client: TestClient, *, email: str, biz_name: str, slug: str) -> str:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": f"Owner {slug}",
            "email": email,
            "password": "StrongPassword9",
            "preferred_language": "en",
        },
    )
    assert reg.status_code == 201
    cats = client.get("/api/v1/categories/business").json()["data"]
    cat_id = cats[0]["id"]
    biz = client.post(
        "/api/v1/businesses",
        json={
            "name": biz_name,
            "slug": slug,
            "category_id": cat_id,
            "phone": "+919820000101",
            "whatsapp_number": "+919820000101",
            "city": "Pune",
        },
        headers=_csrf(client),
    )
    assert biz.status_code == 201
    return biz.json()["data"]["id"]


def test_phase3_migration_upgrade_downgrade(tmp_path) -> None:
    db_file = tmp_path / "phase3_mig.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(cfg, "head")
    eng = configure_database(db_url)
    assert eng is not None
    tables = set(inspect(eng).get_table_names())
    expected = {
        "product_categories",
        "products",
        "product_images",
        "customers",
        "customer_consents",
        "enquiries",
        "orders",
        "order_items",
        "storefront_settings",
        "storefront_analytics_events",
    }
    assert expected.issubset(tables)
    eng.dispose()

    command.downgrade(cfg, "20261224_0001")
    eng2 = configure_database(db_url)
    assert eng2 is not None
    tables_after = set(inspect(eng2).get_table_names())
    assert expected.isdisjoint(tables_after)
    eng2.dispose()

    command.upgrade(cfg, "head")
    configure_database(None)


def test_products_categories_images_and_storefront(client: TestClient) -> None:
    _setup_owner_business(client, email="sf@shop.in", biz_name="Sahyadri Foods", slug="sahyadri-foods")

    # Product category CRUD
    cat_res = client.post(
        "/api/v1/categories/products",
        json={"name": "Homemade Masale"},
        headers=_csrf(client),
    )
    assert cat_res.status_code == 201
    cat_id = cat_res.json()["data"]["id"]

    # Duplicate category rejected
    assert (
        client.post(
            "/api/v1/categories/products",
            json={"name": "Homemade Masale"},
            headers=_csrf(client),
        ).status_code
        == 409
    )

    # Create active + draft products
    p1 = client.post(
        "/api/v1/products",
        json={
            "name": "Kolhapuri Masala 250g",
            "category_id": cat_id,
            "price": "180.00",
            "original_price": "220.00",
            "sku": "KM-250",
            "stock_quantity": 25,
            "status": "active",
            "is_featured": True,
        },
        headers=_csrf(client),
    )
    assert p1.status_code == 201
    p1_id = p1.json()["data"]["id"]

    # Duplicate SKU rejected
    assert (
        client.post(
            "/api/v1/products",
            json={"name": "Dup SKU", "price": "100.00", "sku": "KM-250", "status": "active"},
            headers=_csrf(client),
        ).status_code
        == 409
    )

    # Draft product should NOT appear on public storefront
    draft = client.post(
        "/api/v1/products",
        json={"name": "Secret Draft Spice", "price": "99.00", "status": "draft"},
        headers=_csrf(client),
    )
    assert draft.status_code == 201

    # Valid PNG upload + disguised script rejected
    img_ok = client.post(
        f"/api/v1/products/{p1_id}/images",
        files={"file": ("spice.png", VALID_PNG, "image/png")},
        headers=_csrf(client),
    )
    assert img_ok.status_code == 201
    img_id = img_ok.json()["data"]["id"]

    img_bad = client.post(
        f"/api/v1/products/{p1_id}/images",
        files={"file": ("fake.jpg", b"<html>not an image</html>", "image/jpeg")},
        headers=_csrf(client),
    )
    assert img_bad.status_code == 400

    # List / search / filter
    filtered = client.get("/api/v1/products?search=Kolhapuri&status=active")
    assert filtered.status_code == 200
    assert filtered.json()["meta"]["total"] == 1

    # Public storefront check
    sf = client.get("/api/v1/storefront/public/sahyadri-foods")
    assert sf.status_code == 200
    sf_data = sf.json()["data"]
    assert sf_data["name"] == "Sahyadri Foods"
    assert len(sf_data["products"]) == 1
    assert sf_data["products"][0]["name"] == "Kolhapuri Masala 250g"
    assert "wa.me/919820000101" in sf_data["whatsapp_url"]
    assert len(sf_data["featured_products"]) == 1

    # Invalid slug returns 404
    assert client.get("/api/v1/storefront/public/does-not-exist-xyz").status_code == 404

    # Toggle show_prices=False hides prices on public storefront
    assert (
        client.patch(
            "/api/v1/storefront/settings",
            json={"show_prices": False, "headline": "Authentic Maharashtra Spices"},
            headers=_csrf(client),
        ).status_code
        == 200
    )
    sf2 = client.get("/api/v1/storefront/public/sahyadri-foods").json()["data"]
    assert sf2["products"][0]["price"] is None
    assert sf2["headline"] == "Authentic Maharashtra Spices"

    # Delete image and product cleanly
    assert client.delete(f"/api/v1/products/{p1_id}/images/{img_id}", headers=_csrf(client)).status_code == 204
    assert client.delete(f"/api/v1/products/{p1_id}", headers=_csrf(client)).status_code == 204


def test_crm_consent_withdrawal_and_anonymisation(client: TestClient) -> None:
    _setup_owner_business(client, email="crm@shop.in", biz_name="Deccan Crafts", slug="deccan-crafts")

    cust_res = client.post(
        "/api/v1/customers",
        json={
            "name": "Meera Joshi",
            "phone": "+919811112222",
            "city": "Nashik",
            "consent_marketing": True,
        },
        headers=_csrf(client),
    )
    assert cust_res.status_code == 201
    cust = cust_res.json()["data"]
    cid = cust["id"]
    assert cust["marketing_consent_active"] is True

    # Withdraw marketing consent
    wd = client.post(
        f"/api/v1/customers/{cid}/consents",
        json={"purpose": "marketing", "granted": False, "note": "Customer opted out"},
        headers=_csrf(client),
    )
    assert wd.status_code == 201
    after_wd = client.get(f"/api/v1/customers/{cid}").json()["data"]
    assert after_wd["marketing_consent_active"] is False

    # Anonymise PII
    anon = client.post(f"/api/v1/customers/{cid}/anonymise", headers=_csrf(client))
    assert anon.status_code == 200
    anon_data = anon.json()["data"]
    assert anon_data["is_anonymised"] is True
    assert anon_data["name"] == "Anonymised Customer"
    assert anon_data["phone"] == "0000000000"


def test_enquiries_spam_orders_and_dashboard_stats(client: TestClient) -> None:
    _setup_owner_business(client, email="ord@shop.in", biz_name="Konkan Goods", slug="konkan-goods")

    prod = client.post(
        "/api/v1/products",
        json={"name": "Alphonso Mango Box", "price": "1200.00", "stock_quantity": 10, "status": "active"},
        headers=_csrf(client),
    ).json()["data"]

    # Honeypot spam rejected
    spam = client.post(
        "/api/v1/enquiries/public/konkan-goods",
        json={
            "name": "Bot",
            "phone": "9876543210",
            "message": "Buy cheap links",
            "website": "http://spam.example",
        },
    )
    assert spam.status_code == 400

    # Valid public enquiry auto-creates Customer + records consent
    enq = client.post(
        "/api/v1/enquiries/public/konkan-goods",
        json={
            "name": "Vikram Patil",
            "phone": "+919822334455",
            "product_id": prod["id"],
            "message": "Need 2 mango boxes for Friday delivery.",
            "consent_contact": True,
            "consent_marketing": False,
        },
    )
    assert enq.status_code == 201
    enq_id = enq.json()["data"]["id"]

    # Duplicate enquiry blocked within 5-minute window
    dup = client.post(
        "/api/v1/enquiries/public/konkan-goods",
        json={
            "name": "Vikram Patil",
            "phone": "+919822334455",
            "message": "Need 2 mango boxes for Friday delivery.",
        },
    )
    assert dup.status_code == 409

    # Convert enquiry to order (and verify second conversion rejected)
    conv = client.post(f"/api/v1/enquiries/{enq_id}/convert-order", headers=_csrf(client))
    assert conv.status_code == 201
    assert client.post(f"/api/v1/enquiries/{enq_id}/convert-order", headers=_csrf(client)).status_code == 409

    # Manual order calculates price authoritatively on backend (even after price change!)
    manual = client.post(
        "/api/v1/orders",
        json={
            "customer_name": "Sunita More",
            "customer_phone": "+919833445566",
            "discount_amount": "100.00",
            "items": [{"product_id": prod["id"], "quantity": 2}],
        },
        headers=_csrf(client),
    )
    assert manual.status_code == 201
    ord_data = manual.json()["data"]
    assert ord_data["subtotal"] == "2400.00"
    assert ord_data["total_amount"] == "2300.00"
    assert ord_data["payment_mode"] == "manual_enquiry_only"

    # Change product price -> existing order snapshot remains intact!
    assert (
        client.patch(
            f"/api/v1/products/{prod['id']}",
            json={"price": "1500.00"},
            headers=_csrf(client),
        ).status_code
        == 200
    )
    reloaded = client.get(f"/api/v1/orders/{ord_data['id']}").json()["data"]
    assert reloaded["items"][0]["unit_price_snapshot"] == "1200.00"

    # Status transition to completed
    done = client.patch(
        f"/api/v1/orders/{ord_data['id']}/status",
        json={"status": "completed"},
        headers=_csrf(client),
    )
    assert done.status_code == 200
    assert done.json()["data"]["status"] == "completed"

    # Dashboard stats match real DB records
    summary = client.get("/api/v1/dashboard/summary").json()["data"]
    assert summary["metrics"]["total_products"] == 1
    assert summary["metrics"]["total_customers"] == 1
    assert summary["metrics"]["total_enquiries"] == 1
    assert summary["metrics"]["completed_orders"] == 1
    assert summary["metrics"]["pending_orders"] == 1


def test_tenant_isolation_and_staff_permissions(client: TestClient, db_session: Session) -> None:
    biz_a_id = _setup_owner_business(client, email="t1@shop.in", biz_name="Shop One", slug="shop-one")
    prod_a = client.post(
        "/api/v1/products",
        json={"name": "Private Item A", "price": "50.00", "status": "active"},
        headers=_csrf(client),
    ).json()["data"]
    cust_a = client.post(
        "/api/v1/customers",
        json={"name": "Private Cust A", "phone": "+919800001111", "consent_marketing": False},
        headers=_csrf(client),
    ).json()["data"]

    # Tenant B cannot read/edit Tenant A's records
    client.post("/api/v1/auth/logout", headers=_csrf(client))
    _setup_owner_business(client, email="t2@shop.in", biz_name="Shop Two", slug="shop-two")

    assert client.get(f"/api/v1/products/{prod_a['id']}").status_code == 404
    assert client.delete(f"/api/v1/products/{prod_a['id']}", headers=_csrf(client)).status_code == 404
    assert client.get(f"/api/v1/customers/{cust_a['id']}").status_code == 404

    # Add User B as staff on Shop One -> can read products, CANNOT change storefront settings
    user_b = db_session.scalars(select(User).where(User.email == "t2@shop.in")).one()
    db_session.add(
        BusinessMember(
            business_id=uuid.UUID(biz_a_id),
            user_id=user_b.id,
            role="staff",
            is_active=True,
        )
    )
    db_session.commit()

    staff_prods = client.get("/api/v1/products", headers={"X-Business-Id": biz_a_id})
    assert staff_prods.status_code == 200
    assert staff_prods.json()["meta"]["total"] == 1

    staff_sf_edit = client.patch(
        "/api/v1/storefront/settings",
        json={"headline": "Unauthorized Change"},
        headers={**_csrf(client), "X-Business-Id": biz_a_id},
    )
    assert staff_sf_edit.status_code == 403
