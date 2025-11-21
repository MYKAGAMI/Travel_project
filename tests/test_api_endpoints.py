import json
import os

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine

from app import config
from app.db.session import get_session
from app.main import app
import app.routes.travel as travel


@pytest.fixture(scope="session", autouse=True)
def setup_env():
    # minimal env for tests
    os.environ.setdefault("DEEPSEEK_API_KEY", "test-key")
    os.environ.setdefault("JWT_SECRET_KEY", "test-secret")
    os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
    config.get_settings.cache_clear()


@pytest.fixture(scope="session")
def engine(setup_env):
    engine = create_engine(os.environ["DATABASE_URL"], connect_args={"check_same_thread": False})
    # import models to register metadata
    from app.models.user import User  # noqa: F401
    from app.models.trip import Trip  # noqa: F401

    SQLModel.metadata.create_all(engine)
    return engine


@pytest.fixture(autouse=True)
def override_session(engine):
    def _get_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = _get_session
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def mock_plan(monkeypatch):
    async def fake_chat(prompt: str) -> str:  # noqa: ARG001
        return json.dumps(
            {
                "days": [
                    {
                        "day_index": 1,
                        "base_city": "东京",
                        "summary": "测试行程",
                        "train_segments": ["东京 → 大阪（新干线 約2.5h）"],
                        "morning": ["测试晨间"],
                        "afternoon": ["测试下午"],
                        "evening": ["测试晚上"],
                    }
                ],
                "estimated_total_cost_yen": 50000,
                "notes": "mock",
            }
        )

    monkeypatch.setattr(travel, "chat_travel_planner", fake_chat)


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_auth_and_me(client):
    email = "user@example.com"
    password = "secret123"
    r = client.post("/auth/register", json={"email": email, "password": password})
    assert r.status_code == 200
    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200
    token = r.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == email


def test_plan_and_save_trip(client, mock_plan):
    # generate plan
    plan_resp = client.post("/travel/plan", json={"user_input": "东京から大阪", "lang": "ja"})
    assert plan_resp.status_code == 200
    plan = plan_resp.json()
    assert plan["days"][0]["base_city"] == "东京"
    assert "rail_pass_advice" in plan

    # register + login
    email = "trip@example.com"
    pwd = "secret123"
    client.post("/auth/register", json={"email": email, "password": pwd})
    login = client.post("/auth/login", json={"email": email, "password": pwd})
    token = login.json()["access_token"]

    # save trip
    save = client.post(
        "/trips",
        json={"title": "テスト旅程", "trip_json": plan},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert save.status_code == 200
    share_id = save.json()["share_id"]

    # fetch public
    got = client.get(f"/trips/{share_id}")
    assert got.status_code == 200
    assert got.json()["share_id"] == share_id

    # list mine
    mine = client.get("/me/trips", headers={"Authorization": f"Bearer {token}"})
    assert mine.status_code == 200
    assert len(mine.json()) >= 1


def test_regenerate_day(client, mock_plan):
    plan_resp = client.post("/travel/plan", json={"user_input": "东京から大阪", "lang": "ja"})
    plan = plan_resp.json()
    regen = client.post(
        "/travel/regenerate_day",
        json={
            "trip_json": plan,
            "day_index": 1,
            "user_instruction": "もっとのんびり",
        },
    )
    assert regen.status_code == 200
    new_plan = regen.json()
    assert new_plan["days"][0]["day_index"] == 1
