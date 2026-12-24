from datetime import timedelta
import uuid

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.core.database import configure_database
from app.core.rate_limit import auth_rate_limiter
from app.core.security import generate_opaque_token, hash_token
from app.models.business import BusinessCategory, BusinessMember
from app.models.user import AuthToken, User, UserSession
from app.scripts.seed_categories import seed_business_categories

VALID_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\rIDATx\x9cc`\x00\x00\x00"
    b"\x02\x00\x01H\xaf\xa4q\x00\x00\x00\x00IEND\xaeB`\x82"
)


def _csrf_headers(client: TestClient) -> dict[str, str]:
    token = client.cookies.get("ll_csrf_token")
    return {"X-CSRF-Token": token} if token else {}


def _register_user(
    client: TestClient,
    *,
    email: str = "owner@kalyanmasale.in",
    password: str = "StrongPass123",
    full_name: str = "Asha Deshmukh",
    preferred_language: str = "mr",
):
    return client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": password,
            "phone": "+919820000001",
            "preferred_language": preferred_language,
        },
    )


def test_alembic_upgrade_downgrade_cycle(tmp_path) -> None:
    db_file = tmp_path / "migration_check.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(cfg, "head")
    eng = configure_database(db_url)
    assert eng is not None
    tables_after_up = set(inspect(eng).get_table_names())
    expected = {
        "users",
        "user_sessions",
        "auth_tokens",
        "business_categories",
        "businesses",
        "business_members",
        "audit_logs",
    }
    assert expected.issubset(tables_after_up)
    eng.dispose()

    command.downgrade(cfg, "base")
    eng2 = configure_database(db_url)
    assert eng2 is not None
    tables_after_down = set(inspect(eng2).get_table_names())
    assert expected.isdisjoint(tables_after_down)
    eng2.dispose()

    command.upgrade(cfg, "head")
    configure_database(None)


def test_register_argon2_hash_and_duplicate_email(client: TestClient, db_session: Session) -> None:
    res = _register_user(client)
    assert res.status_code == 201
    data = res.json()["data"]
    assert data["user"]["email"] == "owner@kalyanmasale.in"
    assert data["needs_onboarding"] is True
    assert client.cookies.get("ll_access_token")
    assert client.cookies.get("ll_refresh_token")
    assert client.cookies.get("ll_csrf_token")

    user_row = db_session.scalars(select(User).where(User.email == "owner@kalyanmasale.in")).one()
    assert user_row.password_hash.startswith("$argon2id$")

    # Duplicate email rejected
    dup = _register_user(client)
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "EMAIL_ALREADY_REGISTERED"


def test_invalid_password_rejected(client: TestClient) -> None:
    weak = _register_user(client, email="weak@example.in", password="short")
    assert weak.status_code == 422

    no_digit = _register_user(client, email="nodigit@example.in", password="OnlyLettersHere")
    assert no_digit.status_code == 422


def test_login_invalid_credentials_and_protected_route(client: TestClient) -> None:
    # Unauthenticated protected route fails
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/businesses/current").status_code == 401

    _register_user(client)
    assert client.post("/api/v1/auth/logout", headers=_csrf_headers(client)).status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401

    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@kalyanmasale.in", "password": "WrongPassword9"},
    )
    assert bad.status_code == 401

    good = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@kalyanmasale.in", "password": "StrongPass123"},
    )
    assert good.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 200


def test_refresh_token_rotation_and_replay_detection(client: TestClient, db_session: Session) -> None:
    assert _register_user(client).status_code == 201
    old_refresh = client.cookies.get("ll_refresh_token")
    assert old_refresh

    rotated = client.post("/api/v1/auth/refresh", headers=_csrf_headers(client))
    assert rotated.status_code == 200
    new_refresh = client.cookies.get("ll_refresh_token")
    assert new_refresh and new_refresh != old_refresh

    # Simulate replay attack with old rotated refresh token
    client.cookies.set("ll_refresh_token", old_refresh)
    replay = client.post("/api/v1/auth/refresh", headers=_csrf_headers(client))
    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "REFRESH_REUSED"

    # All sessions for the user must now be revoked
    active_sessions = db_session.scalars(
        select(UserSession).where(UserSession.revoked_at.is_(None))
    ).all()
    assert len(active_sessions) == 0


def test_csrf_required_for_cookie_mutations(client: TestClient) -> None:
    assert _register_user(client).status_code == 201
    # Missing X-CSRF-Token header -> 403
    blocked = client.patch("/api/v1/auth/language", json={"preferred_language": "hi"})
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "CSRF_INVALID"

    allowed = client.patch(
        "/api/v1/auth/language",
        json={"preferred_language": "hi"},
        headers=_csrf_headers(client),
    )
    assert allowed.status_code == 200
    assert allowed.json()["data"]["preferred_language"] == "hi"


def test_categories_seed_idempotent_and_multilingual(client: TestClient, db_session: Session) -> None:
    res = client.get("/api/v1/categories/business")
    assert res.status_code == 200
    cats = res.json()["data"]
    assert len(cats) == 9
    assert all(c["name_en"] and c["name_mr"] and c["name_hi"] for c in cats)

    # Re-running seed creates 0 duplicates
    assert seed_business_categories(db_session) == 0


def test_business_onboarding_ownership_logo_and_tenant_isolation(
    client: TestClient, db_session: Session
) -> None:
    cats = client.get("/api/v1/categories/business").json()["data"]
    food_cat_id = next(c["id"] for c in cats if c["slug"] == "food-spices")

    # Tenant A registers and creates business
    assert _register_user(client, email="a@shop.in", full_name="Owner A").status_code == 201
    biz_a = client.post(
        "/api/v1/businesses",
        json={
            "name": "Kalyan Mirchi Masale",
            "category_id": food_cat_id,
            "city": "Kalyan",
            "whatsapp_number": "+919800000011",
        },
        headers=_csrf_headers(client),
    )
    assert biz_a.status_code == 201
    biz_a_data = biz_a.json()["data"]
    biz_a_id = biz_a_data["id"]
    assert biz_a_data["slug"] == "kalyan-mirchi-masale"
    assert biz_a_data["member_role"] == "owner"

    # Valid PNG logo upload succeeds
    logo_ok = client.post(
        "/api/v1/businesses/current/logo",
        files={"file": ("logo.png", VALID_PNG, "image/png")},
        headers=_csrf_headers(client),
    )
    assert logo_ok.status_code == 200
    assert logo_ok.json()["data"]["logo_url"].endswith(".png")

    # Disguised non-image upload rejected
    logo_bad = client.post(
        "/api/v1/businesses/current/logo",
        files={"file": ("evil.png", b"<script>alert(1)</script>", "image/png")},
        headers=_csrf_headers(client),
    )
    assert logo_bad.status_code == 400
    assert logo_bad.json()["error"]["code"] == "INVALID_FILE_TYPE"

    # Public storefront projection excludes private email/gstin
    public_res = client.get("/api/v1/businesses/public/kalyan-mirchi-masale")
    assert public_res.status_code == 200
    pub_data = public_res.json()["data"]
    assert "email" not in pub_data
    assert "gstin" not in pub_data

    # Regular user blocked from Super Admin endpoint
    assert client.get("/api/v1/admin/access-check").status_code == 403

    # Tenant B registers and tries to access Tenant A's business -> 404 (tenant isolation)
    client.post("/api/v1/auth/logout", headers=_csrf_headers(client))
    assert _register_user(client, email="b@shop.in", full_name="Owner B").status_code == 201

    cross_read = client.get(f"/api/v1/businesses/{biz_a_id}")
    assert cross_read.status_code == 404

    cross_header = client.get(
        "/api/v1/businesses/current",
        headers={"X-Business-Id": biz_a_id},
    )
    assert cross_header.status_code == 404

    # Duplicate slug rejected
    dup_slug = client.post(
        "/api/v1/businesses",
        json={"name": "Copy Shop", "slug": "kalyan-mirchi-masale", "category_id": food_cat_id},
        headers=_csrf_headers(client),
    )
    assert dup_slug.status_code == 409

    # Staff RBAC check: add User B as staff of Business A -> can read, CANNOT update
    user_b = db_session.scalars(select(User).where(User.email == "b@shop.in")).one()
    db_session.add(
        BusinessMember(
            business_id=uuid.UUID(biz_a_id),
            user_id=user_b.id,
            role="staff",
            is_active=True,
        )
    )
    db_session.commit()

    staff_read = client.get("/api/v1/businesses/current", headers={"X-Business-Id": biz_a_id})
    assert staff_read.status_code == 200
    assert staff_read.json()["data"]["member_role"] == "staff"

    staff_patch = client.patch(
        "/api/v1/businesses/current",
        json={"name": "Hacked Name"},
        headers={**_csrf_headers(client), "X-Business-Id": biz_a_id},
    )
    assert staff_patch.status_code == 403
    assert staff_patch.json()["error"]["code"] == "OWNER_REQUIRED"

    # Promote User B to super_admin -> allowed on /admin/access-check
    user_b.platform_role = "super_admin"
    db_session.commit()
    assert client.get("/api/v1/admin/access-check").status_code == 200


def test_email_verification_and_password_reset_flow(client: TestClient, db_session: Session) -> None:
    assert _register_user(client, email="reset@shop.in").status_code == 201
    user = db_session.scalars(select(User).where(User.email == "reset@shop.in")).one()
    assert user.email_verified is False

    # Insert known verification token (mirroring email delivery)
    raw_verify = generate_opaque_token(32)
    db_session.add(
        AuthToken(
            user_id=user.id,
            purpose="email_verification",
            token_hash=hash_token(raw_verify),
            expires_at=user.created_at + timedelta(hours=24),
        )
    )
    db_session.commit()

    v_res = client.post("/api/v1/auth/verify-email", json={"token": raw_verify})
    assert v_res.status_code == 200
    db_session.refresh(user)
    assert user.email_verified is True

    # Forgot password returns neutral 200 even for non-existent email
    assert client.post("/api/v1/auth/forgot-password", json={"email": "nobody@shop.in"}).status_code == 200

    # Complete reset flow
    raw_reset = generate_opaque_token(32)
    db_session.add(
        AuthToken(
            user_id=user.id,
            purpose="password_reset",
            token_hash=hash_token(raw_reset),
            expires_at=user.created_at + timedelta(hours=1),
        )
    )
    db_session.commit()

    r_res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw_reset, "new_password": "NewStrongPassword9"},
    )
    assert r_res.status_code == 200

    # Old password fails, new password succeeds
    assert client.post(
        "/api/v1/auth/login",
        json={"email": "reset@shop.in", "password": "StrongPass123"},
    ).status_code == 401
    assert client.post(
        "/api/v1/auth/login",
        json={"email": "reset@shop.in", "password": "NewStrongPassword9"},
    ).status_code == 200


def test_auth_rate_limiting(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("AUTH_RATE_LIMIT_PER_MINUTE", "3")
    from app.core.config import get_settings

    get_settings.cache_clear()
    auth_rate_limiter.reset()

    for _ in range(3):
        r = client.post(
            "/api/v1/auth/login",
            json={"email": "none@example.in", "password": "bad"},
        )
        assert r.status_code == 401

    limited = client.post(
        "/api/v1/auth/login",
        json={"email": "none@example.in", "password": "bad"},
    )
    assert limited.status_code == 429
