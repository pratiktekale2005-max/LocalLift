import uuid

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.core.database import configure_database
from app.models.ai import FestivalCalendarEntry
from app.models.user import User
from app.scripts.seed_festivals import seed_festivals
from app.services import ai as ai_service


def _csrf(client: TestClient) -> dict[str, str]:
    token = client.cookies.get("ll_csrf_token")
    return {"X-CSRF-Token": token} if token else {}


def _setup_tenant(client: TestClient, *, email: str, name: str, slug: str) -> str:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": f"Owner {slug}",
            "email": email,
            "password": "StrongPassword9",
            "preferred_language": "mr",
        },
    )
    assert reg.status_code == 201
    cats = client.get("/api/v1/categories/business").json()["data"]
    biz = client.post(
        "/api/v1/businesses",
        json={
            "name": name,
            "slug": slug,
            "category_id": cats[0]["id"],
            "city": "Pune",
            "whatsapp_number": "+919820000999",
        },
        headers=_csrf(client),
    )
    assert biz.status_code == 201
    return biz.json()["data"]["id"]


def test_phase4_migration_upgrade_downgrade(tmp_path) -> None:
    db_file = tmp_path / "phase4_mig.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(cfg, "head")
    eng = configure_database(db_url)
    assert eng is not None
    tables = set(inspect(eng).get_table_names())
    expected = {
        "inventory_settings",
        "inventory_movements",
        "notifications",
        "ai_usage_logs",
        "ai_generated_contents",
        "marketing_campaigns",
        "festival_calendar_entries",
        "business_insights",
    }
    assert expected.issubset(tables)
    order_cols = {c["name"] for c in inspect(eng).get_columns("orders")}
    assert {"stock_deducted", "stock_restored"}.issubset(order_cols)
    eng.dispose()

    command.downgrade(cfg, "20261224_0002")
    eng2 = configure_database(db_url)
    assert eng2 is not None
    assert expected.isdisjoint(set(inspect(eng2).get_table_names()))
    eng2.dispose()

    command.upgrade(cfg, "head")
    configure_database(None)


def test_inventory_adjustments_order_deduction_and_restore(client: TestClient) -> None:
    _setup_tenant(client, email="inv@shop.in", name="Spice House", slug="spice-house")
    prod = client.post(
        "/api/v1/products",
        json={
            "name": "Goda Masala",
            "price": "200.00",
            "stock_quantity": 10,
            "low_stock_threshold": 6,
            "status": "active",
        },
        headers=_csrf(client),
    ).json()["data"]

    # Manual purchase +5 -> 15
    adj_up = client.post(
        "/api/v1/inventory/adjust",
        json={"product_id": prod["id"], "quantity_change": 5, "movement_type": "purchase", "reason": "Restock"},
        headers=_csrf(client),
    )
    assert adj_up.status_code == 201
    assert adj_up.json()["data"]["new_quantity"] == 15

    # Negative stock prevented -> 400
    adj_bad = client.post(
        "/api/v1/inventory/adjust",
        json={"product_id": prod["id"], "quantity_change": -50, "movement_type": "damage"},
        headers=_csrf(client),
    )
    assert adj_bad.status_code == 400
    assert adj_bad.json()["error"]["code"] == "INSUFFICIENT_STOCK"

    # Create pending order for 10 units (no deduction yet)
    order = client.post(
        "/api/v1/orders",
        json={
            "customer_name": "Kiran",
            "customer_phone": "+919811110000",
            "items": [{"product_id": prod["id"], "quantity": 10}],
        },
        headers=_csrf(client),
    ).json()["data"]
    assert client.get(f"/api/v1/products/{prod['id']}").json()["data"]["stock_quantity"] == 15

    # Move to confirmed -> deducts 10 -> stock 5 (<= threshold 6 -> low_stock notification!)
    assert (
        client.patch(
            f"/api/v1/orders/{order['id']}/status",
            json={"status": "confirmed"},
            headers=_csrf(client),
        ).status_code
        == 200
    )
    assert client.get(f"/api/v1/products/{prod['id']}").json()["data"]["stock_quantity"] == 5

    # Move to processing -> ready -> NO duplicate deduction!
    client.patch(f"/api/v1/orders/{order['id']}/status", json={"status": "processing"}, headers=_csrf(client))
    client.patch(f"/api/v1/orders/{order['id']}/status", json={"status": "ready"}, headers=_csrf(client))
    assert client.get(f"/api/v1/products/{prod['id']}").json()["data"]["stock_quantity"] == 5

    # Cancel -> restores 10 -> back to 15!
    client.patch(f"/api/v1/orders/{order['id']}/status", json={"status": "cancelled"}, headers=_csrf(client))
    assert client.get(f"/api/v1/products/{prod['id']}").json()["data"]["stock_quantity"] == 15

    # Movements history recorded accurately
    movs = client.get("/api/v1/inventory/movements").json()["data"]
    assert {m["movement_type"] for m in movs} == {"purchase", "sale", "return"}

    # Low-stock alert notification exists
    notifs = client.get("/api/v1/notifications?category=low_stock").json()["data"]
    assert len(notifs) >= 1


def test_analytics_insights_forecast_and_csv_export(client: TestClient) -> None:
    _setup_tenant(client, email="an@shop.in", name="Fresh Mart", slug="fresh-mart")

    # Empty dataset handled cleanly
    empty = client.get("/api/v1/analytics/overview?preset=last_30d").json()["data"]
    assert empty["metrics"]["net_sales"] == "0.00"
    assert empty["metrics"]["total_orders"] == 0

    prod = client.post(
        "/api/v1/products",
        json={"name": "=SUM(A1:A2) Rice", "price": "500.00", "stock_quantity": 20, "status": "active"},
        headers=_csrf(client),
    ).json()["data"]

    # Completed order (₹950 net after ₹50 discount) + Cancelled order (excluded from revenue!)
    o1 = client.post(
        "/api/v1/orders",
        json={
            "customer_name": "Cust 1",
            "customer_phone": "+919822223333",
            "discount_amount": "50.00",
            "items": [{"product_id": prod["id"], "quantity": 2}],
        },
        headers=_csrf(client),
    ).json()["data"]
    client.patch(f"/api/v1/orders/{o1['id']}/status", json={"status": "completed"}, headers=_csrf(client))

    o2 = client.post(
        "/api/v1/orders",
        json={
            "customer_name": "Cust 2",
            "customer_phone": "+919822224444",
            "items": [{"product_id": prod["id"], "quantity": 1}],
        },
        headers=_csrf(client),
    ).json()["data"]
    client.patch(f"/api/v1/orders/{o2['id']}/status", json={"status": "cancelled"}, headers=_csrf(client))

    an = client.get("/api/v1/analytics/overview?preset=last_30d").json()["data"]
    assert an["metrics"]["gross_sales"] == "1000.00"
    assert an["metrics"]["discounts"] == "50.00"
    assert an["metrics"]["net_sales"] == "950.00"
    assert an["metrics"]["cancelled_orders"] == 1
    assert an["metrics"]["completed_orders"] == 1

    # CSV export neutralizes formula injection
    csv_res = client.get("/api/v1/analytics/export-csv?preset=last_30d")
    assert csv_res.status_code == 200
    assert "'=SUM(A1:A2) Rice" in csv_res.text

    # Forecast calculates moving average
    fc = client.get("/api/v1/inventory/forecast?days=30").json()["data"]
    assert fc[0]["units_sold_period"] == 2
    assert fc[0]["estimated_days_of_stock"] is not None

    # Insights generated & dismissible
    ins = client.post("/api/v1/insights/generate", headers=_csrf(client)).json()["data"]
    assert len(ins) >= 1
    assert (
        client.patch(
            f"/api/v1/insights/{ins[0]['id']}",
            json={"status": "useful"},
            headers=_csrf(client),
        ).status_code
        == 200
    )


def test_ai_unconfigured_mocked_pii_safety_drafts_and_admin(
    client: TestClient, db_session: Session, monkeypatch
) -> None:
    _setup_tenant(client, email="ai@shop.in", name="Pune Masale", slug="pune-masale")

    # Add a private customer record to verify PII is NOT sent to AI context
    client.post(
        "/api/v1/customers",
        json={"name": "Secret Person Name", "phone": "+919999888877", "email": "secret@private.in", "consent_marketing": False},
        headers=_csrf(client),
    )

    # Unconfigured provider returns 503 cleanly
    st = client.get("/api/v1/ai/status").json()["data"]
    assert st["configured"] is False
    unconf = client.post(
        "/api/v1/ai/assistant",
        json={"question": "How are sales?", "language": "en"},
        headers=_csrf(client),
    )
    assert unconf.status_code == 503
    assert unconf.json()["error"]["code"] == "AI_NOT_CONFIGURED"

    # Mock AI provider & verify prompt contains NO customer PII
    captured_prompts: list[str] = []

    class FakeProvider:
        provider_name = "mock"
        model_name = "mock-1"

        def complete(self, *, system_prompt: str, user_prompt: str, timeout_seconds: int):
            captured_prompts.append(user_prompt)
            return ai_service.AIResult(
                text="मनापासून स्वागत! तुमचे पुणे मसाले उपलब्ध आहेत.",
                provider="mock",
                model="mock-1",
                estimated_tokens=42,
                latency_ms=10,
            )

    monkeypatch.setattr(ai_service, "get_ai_provider", lambda _s: FakeProvider())

    ask_res = client.post(
        "/api/v1/ai/assistant",
        json={"question": "Write a WhatsApp message in Marathi", "language": "mr"},
        headers=_csrf(client),
    )
    assert ask_res.status_code == 200
    combined = "\n".join(captured_prompts)
    assert "Secret Person Name" not in combined
    assert "9999888877" not in combined
    assert "secret@private.in" not in combined

    # Generate, edit, list, and delete marketing draft
    draft = client.post(
        "/api/v1/ai/marketing/generate",
        json={"content_type": "whatsapp_message", "platform": "whatsapp", "tone": "friendly", "language": "mr"},
        headers=_csrf(client),
    )
    assert draft.status_code == 201
    draft_id = draft.json()["data"]["id"]

    upd = client.patch(
        f"/api/v1/ai/drafts/{draft_id}",
        json={"content_text": "Edited Marathi promo"},
        headers=_csrf(client),
    )
    assert upd.status_code == 200
    assert upd.json()["data"]["content_text"] == "Edited Marathi promo"
    assert client.delete(f"/api/v1/ai/drafts/{draft_id}", headers=_csrf(client)).status_code == 204

    # Festival calendar seed idempotency & lunar dates unverified
    assert seed_festivals(db_session) == 13
    assert seed_festivals(db_session) == 0
    diwali = db_session.scalars(select(FestivalCalendarEntry).where(FestivalCalendarEntry.slug == "diwali")).one()
    assert diwali.is_lunar_calendar is True
    assert diwali.is_date_verified is False

    # Super Admin overview blocked for regular user, allowed for super_admin
    assert client.get("/api/v1/admin/overview").status_code == 403
    user = db_session.scalars(select(User).where(User.email == "ai@shop.in")).one()
    user.platform_role = "super_admin"
    db_session.commit()
    ov = client.get("/api/v1/admin/overview")
    assert ov.status_code == 200
    assert ov.json()["data"]["ai_requests_total"] >= 3
