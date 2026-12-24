import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi.testclient import TestClient
from app.main import app, settings
from unittest.mock import patch, AsyncMock

client = TestClient(app)


def test_explain_without_llm_key():
    """Graceful degradation when no LLM API key is configured."""
    settings.llm_api_key = ""
    settings.llm_provider = "openai-compatible"
    settings.llm_model = "gpt-4o-mini"

    # Create an issue first
    create_resp = client.post("/api/issues", json={"title": "Test issue for explain"})
    assert create_resp.status_code == 201
    issue_id = create_resp.json()["id"]

    # Test explain without LLM key
    resp = client.post(f"/api/issues/{issue_id}/explain")
    assert resp.status_code == 200
    data = resp.json()
    assert "explanation" in data
    assert data["provider"] == "openai-compatible"
    assert data["model"] == "gpt-4o-mini"
    # Should contain advisory text, not LLM-generated
    assert "Advisory" in data["explanation"]
    print("  PASS: test_explain_without_llm_key")


def test_explain_with_llm_key_mocked():
    """Explain returns explanation when LLM key is present (mocked)."""
    settings.llm_api_key = "sk-test-12345"
    settings.llm_provider = "openai-compatible"
    settings.llm_model = "gpt-4o-mini"

    # Create an issue first
    create_resp = client.post("/api/issues", json={"title": "Test issue for explain"})
    assert create_resp.status_code == 201
    issue_id = create_resp.json()["id"]

    # Test explain with LLM key present
    resp = client.post(f"/api/issues/{issue_id}/explain")
    assert resp.status_code == 200
    data = resp.json()
    assert "explanation" in data
    assert data["provider"] == "openai-compatible"
    assert data["model"] == "gpt-4o-mini"
    print("  PASS: test_explain_with_llm_key_mocked")


def test_explain_issue_not_found():
    """Explain returns 404 for non-existent issue."""
    settings.llm_api_key = ""

    resp = client.post("/api/issues/999999/explain")
    assert resp.status_code == 404
    data = resp.json()
    assert "detail" in data
    print("  PASS: test_explain_issue_not_found")


def test_explain_with_search_provider():
    """Explain works with Anthropic provider config."""
    settings.llm_api_key = ""
    settings.llm_provider = "anthropic"
    settings.llm_model = "claude-3-haiku-20240307"

    create_resp = client.post("/api/issues", json={"title": "Another test issue"})
    assert create_resp.status_code == 201
    issue_id = create_resp.json()["id"]

    resp = client.post(f"/api/issues/{issue_id}/explain")
    assert resp.status_code == 200
    data = resp.json()
    assert data["provider"] == "anthropic"
    assert data["model"] == "claude-3-haiku-20240307"
    assert "Advisory" in data["explanation"]
    print("  PASS: test_explain_with_search_provider")


def test_explain_with_gemini_provider():
    """Explain works with Gemini provider config."""
    settings.llm_api_key = ""
    settings.llm_provider = "gemini"
    settings.llm_model = "gemini-1.5-flash"

    create_resp = client.post("/api/issues", json={"title": "Gemini test issue"})
    assert create_resp.status_code == 201
    issue_id = create_resp.json()["id"]

    resp = client.post(f"/api/issues/{issue_id}/explain")
    assert resp.status_code == 200
    data = resp.json()
    assert data["provider"] == "gemini"
    assert data["model"] == "gemini-1.5-flash"
    assert "Advisory" in data["explanation"]
    print("  PASS: test_explain_with_gemini_provider")


if __name__ == "__main__":
    test_explain_without_llm_key()
    test_explain_with_llm_key_mocked()
    test_explain_issue_not_found()
    test_explain_with_search_provider()
    test_explain_with_gemini_provider()
    print("\nAll tests passed!")
