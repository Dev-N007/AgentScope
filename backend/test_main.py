import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Setup test database
from app.db import Base, get_db
from app.main import app
from app.config import settings

# In-memory SQLite for isolated tests
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

@pytest.fixture(autouse=True)
def clean_database():
    """Ensure database is clean before each test."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    # Reset simulated errors
    settings.SIMULATE_GEMINI_FAIL = False
    settings.SIMULATE_TOOL_FAIL = False
    settings.SIMULATE_DATABASE_FAIL = False
    yield

def test_status_endpoint():
    response = client.get("/api/status")
    assert response.status_code == 200
    data = response.json()
    assert data["database_connected"] is True
    assert "simulated_failures" in data

def test_simulate_error_endpoint():
    payload = {
        "simulate_gemini_fail": True,
        "simulate_tool_fail": True,
        "simulate_database_fail": False
    }
    response = client.post("/api/simulate-error", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert settings.SIMULATE_GEMINI_FAIL is True
    assert settings.SIMULATE_TOOL_FAIL is True

def test_session_lifecycle():
    # 1. Create session
    response = client.post("/api/sessions")
    assert response.status_code == 200
    session_data = response.json()
    assert "id" in session_data
    assert session_data["title"] == "New Conversation"
    session_id = session_data["id"]

    # 2. List sessions
    response = client.get("/api/sessions")
    assert response.status_code == 200
    sessions = response.json()
    assert len(sessions) == 1
    assert sessions[0]["id"] == session_id

    # 3. Retrieve detailed session
    response = client.get(f"/api/sessions/{session_id}")
    assert response.status_code == 200
    detail = response.json()
    assert detail["id"] == session_id
    assert len(detail["messages"]) == 0

@patch("google.generativeai.GenerativeModel")
def test_chat_endpoint_success(mock_generative_model):
    # Mock Gemini generative model
    mock_model_instance = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "Hello! I am a simulated weather assistant."
    mock_usage = MagicMock()
    mock_usage.prompt_token_count = 10
    mock_usage.candidates_token_count = 20
    mock_usage.total_tokens = 30
    mock_response.usage_metadata = mock_usage
    mock_model_instance.generate_content.return_value = mock_response
    mock_generative_model.return_value = mock_model_instance

    # Set Gemini API key dummy value for bypass validation
    with patch("app.agent.settings.GEMINI_API_KEY", "dummy-key"):
        payload = {
            "prompt": "What is the weather in Paris?",
            "session_id": None # Let backend create session
        }
        response = client.post("/api/chat", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "reply" in data
        assert " Paris" in data["reply"] or "weather" in data["reply"].lower() or "simulated" in data["reply"].lower()
        assert data["metrics"]["tokens_used"] == 30
        assert data["metrics"]["trace_id"] is not None
        assert len(data["timeline"]) > 0

def test_chat_endpoint_simulated_db_error():
    settings.SIMULATE_DATABASE_FAIL = True
    payload = {
        "prompt": "Hello",
        "session_id": None
    }
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 500
    assert "OperationalError" in response.json()["detail"]
