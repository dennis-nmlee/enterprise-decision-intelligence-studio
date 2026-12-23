"""The optional local API and the browser reference share one Python path."""
from fastapi.testclient import TestClient
from app.main import app
from app.engine.studio import analyze


def test_stateless_v2():
    client = TestClient(app)
    assert "engine.js" in client.get("/studio/").text
    case = dict(scenario="invoice", documents=[
        dict(id="D1", date="2026-11-01", title="fictional",
             text="PO: 104 | Receipt: 104 | Invoice: 141.12")
    ])
    result = client.post("/api/v2/analyze", json=case).json()
    assert result == analyze(case)
    assert result["variance"] == 3712
    assert "D1" not in [c["id"] for c in client.get("/api/cases").json()]


def test_invalid_v2():
    response = TestClient(app).post("/api/v2/analyze", json={"scenario": "private sample"})
    assert response.status_code == 422
    assert "private sample" not in response.text
    assert "zh" in response.json()["error"]
