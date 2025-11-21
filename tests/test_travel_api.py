import json

from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import TravelPlanResponse


client = TestClient(app)


def test_health_ok():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_plan_route_with_mock(monkeypatch):
    async def mock_chat_travel_planner(prompt: str) -> str:  # noqa: ARG001
        return json.dumps(
            {
                "days": [
                    {
                        "day_index": 1,
                        "base_city": "东京",
                        "summary": "测试行程",
                        "train_segments": ["东京 → 镰仓"],
                        "morning": ["浅草寺"],
                        "afternoon": ["秋叶原"],
                        "evening": ["涩谷"],
                    }
                ],
                "estimated_total_cost_yen": 50000,
                "notes": "mock",
            }
        )

    from app.routes import travel

    monkeypatch.setattr(travel, "chat_travel_planner", mock_chat_travel_planner)

    resp = client.post("/travel/plan", json={"user_input": "测试"})
    assert resp.status_code == 200
    data = resp.json()
    parsed = TravelPlanResponse(**data)
    assert parsed.days[0].base_city == "东京"
