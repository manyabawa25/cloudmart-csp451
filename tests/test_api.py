import os, pytest
os.environ["COSMOS_ENDPOINT"] = ""
os.environ["COSMOS_KEY"] = ""
from fastapi.testclient import TestClient
from app.main import app
client = TestClient(app)

def test_health_endpoint():
    r = client.get("/health")
    assert r.status_code == 200
    d = r.json()
    assert "status" in d
    assert "database" in d
    assert d["database"] == "disconnected"

def test_homepage_returns_html():
    r = client.get("/")
    assert r.status_code == 200
    assert "CloudMart" in r.text

def test_health_has_timestamp():
    r = client.get("/health")
    assert r.json()["timestamp"] is not None
