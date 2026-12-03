from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app import main
from app.services.storage_service import Storage


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(main.settings, "app_mode", "production")
    monkeypatch.setattr(main.settings, "newsroom_write_token", "test-team-token")
    monkeypatch.setattr(main.settings, "editor_password", "test-editor-password")
    monkeypatch.setattr(main.settings, "openai_api_key", "")
    monkeypatch.setattr(main, "storage", Storage(tmp_path / "auth.db"))
    return TestClient(main.app)


MUTATIONS = [
    ("POST", "/api/articles"),
    ("POST", "/api/articles/from-pledges"),
    ("PUT", "/api/articles/missing"),
    ("PATCH", "/api/articles/missing"),
    ("DELETE", "/api/articles/missing"),
    *[("POST", f"/api/articles/missing/{action}") for action in
      ("fact-check", "human-review", "approve", "reject", "post", "revise", "publish")],
    ("POST", "/api/articles/"),
]


@pytest.mark.parametrize("method,path", MUTATIONS)
def test_production_mutations_require_token(client, monkeypatch, method, path):
    for headers in ({}, {"X-Newsroom-Token": "wrong"}):
        assert client.request(method, path, headers=headers).status_code == 401
    monkeypatch.setattr(main.settings, "newsroom_write_token", "")
    assert client.request(method, path).status_code == 503


def test_authorized_article_workflow(client):
    client.headers["X-Newsroom-Token"] = "test-team-token"
    frame = client.get("/api/replay").json()[-1]
    created = client.post("/api/articles", json={"snapshot": frame})
    assert created.status_code == 200
    path = f"/api/articles/{created.json()['article_id']}"
    assert client.put(path, json={"title": created.json()["title"], "body": created.json()["body"]}).status_code == 200
    assert client.post(path + "/fact-check").json()["result"]["status"] == "pass"
    for action in ("human-review", "approve"):
        assert client.post(path + "/" + action, json={"reviewer": "team"}).status_code == 200
    assert client.post(path + "/post").status_code == 200
    client.headers.clear()
    assert client.get(path).status_code == 200
    assert client.get(path + "/audit").status_code == 200
    assert client.delete(path).status_code == 401
    assert client.delete(path, headers={"X-Newsroom-Token": "test-team-token"}).status_code == 200


@pytest.mark.parametrize("path", ["/", "/health", "/api/articles", "/api/replay", "/api/count-timeline", "/api/election/snapshot", "/api/rag/search?q=서울시장", "/static/final-results.json"])
def test_public_reads_remain_available(client, monkeypatch, path):
    monkeypatch.setattr(main.settings, "newsroom_write_token", "")
    assert client.get(path).status_code == 200


@pytest.mark.parametrize("path", ["/api/rag/answer?q=서울시장", "/api/rag/answer/?q=서울시장&replay=true"])
def test_paid_rag_is_guarded_before_call(client, monkeypatch, path):
    monkeypatch.setattr(main.settings, "openai_api_key", "test-key")
    answer = AsyncMock(return_value={"mode": "mock"})
    monkeypatch.setattr(main, "answer_question", answer)
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"X-Newsroom-Token": "wrong"}).status_code == 401
    answer.assert_not_called()
    assert client.get(path, headers={"X-Newsroom-Token": "test-team-token"}).status_code == 200
    answer.assert_awaited_once()
    answer.reset_mock()
    monkeypatch.setattr(main.settings, "newsroom_write_token", "")
    assert client.get(path).status_code == 503
    answer.assert_not_called()


def test_unpaid_rag_remains_public(client):
    assert client.get("/api/rag/answer?q=서울시장&replay=true").json()["mode"] == "extractive"


def test_unauthorized_ai_generation_and_factcheck_never_run(client, monkeypatch):
    monkeypatch.setattr(main.settings, "openai_api_key", "test-key")
    generate = AsyncMock()
    check = AsyncMock()
    monkeypatch.setattr(main, "generate_ai_article", generate)
    monkeypatch.setattr(main, "check_article", check)
    frame = client.get("/api/replay").json()[-1]
    assert client.post("/api/articles", json={"snapshot": frame, "generation_mode": "ai"}).status_code == 401
    assert client.post("/api/articles/missing/fact-check").status_code == 401
    generate.assert_not_called()
    check.assert_not_called()


def test_editor_password_configuration(client, monkeypatch):
    assert client.post("/api/editor/unlock", json={"password": "wrong"}).status_code == 401
    assert client.post("/api/editor/unlock", json={"password": "test-editor-password"}).status_code == 200
    monkeypatch.setattr(main.settings, "editor_password", "")
    assert client.post("/api/editor/unlock", json={"password": "anything"}).status_code == 503


def test_local_demo_without_token_preserves_writes(client, monkeypatch):
    monkeypatch.setattr(main.settings, "app_mode", "demo")
    monkeypatch.setattr(main.settings, "newsroom_write_token", "")
    frame = client.get("/api/replay").json()[-1]
    assert client.post("/api/articles", json={"snapshot": frame}).status_code == 200
