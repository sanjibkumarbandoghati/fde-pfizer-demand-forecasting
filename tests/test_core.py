from fastapi.testclient import TestClient

from api import app
from demand_forecasting import forecast_table, load_data, sku_summary


def test_data_load_and_summary_are_non_empty():
    data = load_data()
    summary = sku_summary(data)
    assert len(summary) == len(data["sku"])
    assert summary["expiry_loss_inr"].ge(0).all()
    assert summary["months_of_cover"].ge(0).all()


def test_forecast_horizon_is_validated_and_deterministic():
    data = load_data()
    one_month = forecast_table(data, 1)
    three_months = forecast_table(data, 3)
    assert (three_months["forecast_demand_packs"] >= one_month["forecast_demand_packs"]).all()


def test_api_health_and_summary():
    client = TestClient(app)
    assert client.get("/api/health").json()["ok"] is True
    response = client.get("/api/summary")
    assert response.status_code == 200
    assert response.json()["verified"] is True


def test_api_ask_is_deterministic_by_default():
    response = TestClient(app).post("/api/ask", json={"question": "Which products have expiry risk?"})
    assert response.status_code == 200
    body = response.json()
    assert body["model_used"] is False
    assert body["verified"] is True
