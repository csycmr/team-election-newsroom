"""Storage contract tests without cloud access. Real Firestore deployment is separate."""

from copy import deepcopy
from datetime import datetime, timezone

import pytest
from google.cloud import firestore

from app.models import Article
from app.services.firestore_storage import FirestoreStorage
from app.services.storage_service import Storage
from scripts.migrate_sqlite_to_firestore import import_snapshot, read_snapshot, summary


class MemorySnapshot:
    def __init__(self, data):
        self.exists = data is not None
        self.data = deepcopy(data)

    def to_dict(self):
        return deepcopy(self.data)


class MemoryDocument:
    def __init__(self, client, path):
        self.client, self.path = client, path

    def get(self, transaction=None):
        if transaction:
            assert not transaction.writes, "Firestore requires reads before writes"
        return MemorySnapshot(self.client.data.get(self.path))


class MemoryQuery:
    def __init__(self, client, name, filters=(), orders=(), count=None):
        self.client, self.name = client, name
        self.filters, self.orders, self.count = filters, orders, count

    def document(self, key):
        return MemoryDocument(self.client, f"{self.name}/{key}")

    def where(self, *, filter):
        assert filter.op_string == "=="
        return MemoryQuery(self.client, self.name, (*self.filters, filter), self.orders, self.count)

    def order_by(self, key, direction):
        return MemoryQuery(self.client, self.name, self.filters, (*self.orders, (key, direction)), self.count)

    def limit(self, count):
        return MemoryQuery(self.client, self.name, self.filters, self.orders, count)

    def stream(self):
        rows = [deepcopy(v) for k, v in self.client.data.items() if k.startswith(self.name + "/")]
        for f in self.filters:
            rows = [r for r in rows if r[f.field_path] == f.value]
        for key, direction in reversed(self.orders):
            rows.sort(key=lambda r: r[key], reverse=direction == "DESCENDING")
        return iter(MemorySnapshot(row) for row in rows[:self.count])


class MemoryTransaction:
    def __init__(self):
        self.writes = []

    def set(self, ref, data):
        self.writes.append((ref, deepcopy(data)))

    def create(self, ref, data):
        assert ref.path not in ref.client.data
        self.set(ref, data)

    def delete(self, ref):
        self.writes.append((ref, None))


class MemoryClient:
    def __init__(self):
        self.data = {}

    def collection(self, name):
        return MemoryQuery(self, name)

    def transaction(self):
        return MemoryTransaction()


@pytest.fixture
def memory_client(monkeypatch):
    def transactional(fn):
        def execute(transaction):
            result = fn(transaction)
            for ref, data in transaction.writes:
                if data is None:
                    ref.client.data.pop(ref.path, None)
                else:
                    ref.client.data[ref.path] = data
            return result
        return execute
    monkeypatch.setattr(firestore, "transactional", transactional)
    return MemoryClient()


@pytest.fixture(params=["sqlite", "firestore"])
def storage(request, tmp_path, memory_client):
    return (Storage(tmp_path / "contract.db") if request.param == "sqlite" else
            FirestoreStorage("test", client=memory_client))


def test_storage_contract(storage):
    timestamp = datetime(2026, 6, 3, tzinfo=timezone.utc)
    def article(key, status):
        return Article(article_id=key, title="제목", body="본문", status=status,
                       evidence=[], created_at=timestamp, updated_at=timestamp)
    storage.save_article(article("a", "draft"))
    storage.save_article(article("b", "approved"))
    assert [r.article_id for r in storage.list_articles(limit=1)] == ["b"]
    assert [r.article_id for r in storage.list_articles(status="draft")] == ["a"]
    assert storage.get_article("missing") is None
    revised = article("a", "fact_checked")
    storage.save_article(revised)
    assert storage.get_article("a") == revised
    storage.log("b", "human_reviewed", "기자", "검토 원문")
    storage.log("b", "approved", "편집장", "승인 원문")
    storage.log("b", "posted", "편집장", "게시")
    assert storage.posted_details(["b"])["b"]["author"] == "기자"
    storage.log("b", "unposted", "편집장", "게시 취소")
    assert storage.posted_article_ids(["b"]) == set()
    for detail in ("invalid JSON", "null", {"published": False}, {"published": "true"}):
        storage.log("b", "publish_requested", "system", detail)
    assert storage.published_article_ids(["b"]) == set()
    storage.log("b", "publish_requested", "system", {"published": True})
    assert storage.published_article_ids(["b"]) == {"b"}
    logs = storage.logs("b")
    assert [r["id"] for r in logs] == sorted((r["id"] for r in logs), reverse=True)
    assert storage.delete_article("b") is True
    assert storage.delete_article("b") is False
    assert storage.logs("b") == logs  # Deleted articles retain their audit history.
    assert storage.posted_details([]) == {}


def test_snapshot_import_preserves_records_and_is_repeatable(memory_client, tmp_path):
    path = tmp_path / "source.db"
    source = Storage(path)
    timestamp = datetime(2026, 6, 3, tzinfo=timezone.utc)
    source.save_article(Article(article_id="original-id", title="원문", body="본문", status="approved",
                                evidence=[], created_at=timestamp, updated_at=timestamp))
    for action in ("draft_created", "fact_checked", "human_reviewed", "approved"):
        source.log("original-id", action, "검토자", "검토·승인 원문")
    before = path.read_bytes()
    snapshot = read_snapshot(path)
    assert (summary(snapshot)["articles"], summary(snapshot)["audit_logs"]) == (1, 4)
    assert import_snapshot(snapshot, memory_client) == {"created": 5, "unchanged": 0}
    assert import_snapshot(snapshot, memory_client) == {"created": 0, "unchanged": 5}
    store = FirestoreStorage("test", client=memory_client)
    for row in snapshot["articles"]:
        assert memory_client.data[f"articles/{row['article_id']}"] == row
        assert store.get_article(row["article_id"]) == Article.model_validate_json(row["payload"])
    for row in snapshot["audit_logs"]:
        assert memory_client.data[f"audit_logs/{row['id']}"] == row
    assert memory_client.data["newsroom_metadata/sqlite_import"]["railway_operating_data_recovered"] is False
    store.log("new", "draft_created", "AI", {})
    assert store.logs("new")[0]["id"] == snapshot["last_id"] + 1
    assert path.read_bytes() == before


def test_import_conflict_is_atomic(memory_client):
    snapshot = {"articles": [], "audit_logs": [
        {"id": 1, "article_id": "deleted", "action": "approved", "actor": "편집장", "detail": "승인", "created_at": "2026"},
        {"id": 2, "article_id": "deleted", "action": "deleted", "actor": "편집장", "detail": "삭제", "created_at": "2026"},
    ], "last_id": 8}
    memory_client.data["audit_logs/2"] = {"different": True}
    before = deepcopy(memory_client.data)
    with pytest.raises(ValueError, match="Destination conflict"):
        import_snapshot(snapshot, memory_client)
    assert memory_client.data == before
    memory_client.data.clear()
    import_snapshot(snapshot, memory_client)
    store = FirestoreStorage("test", client=memory_client)
    assert store.get_article("deleted") is None
    assert len(store.logs("deleted")) == 2
    store.log("new", "draft_created", "AI", {})
    assert store.logs("new")[0]["id"] == 9


def test_firestore_approval_workflow(memory_client, monkeypatch):
    from app import main
    from fastapi.testclient import TestClient

    monkeypatch.setattr(main, "storage", FirestoreStorage("test", client=memory_client))
    client = TestClient(main.app)
    frame = client.get("/api/replay").json()[-1]
    created = client.post("/api/articles", json={"snapshot": frame}).json()
    path = f"/api/articles/{created['article_id']}"
    assert client.post(path + "/approve", json={"reviewer": "편집장"}).status_code == 409
    assert client.post(path + "/fact-check").json()["result"]["status"] == "pass"
    for action in ("human-review", "approve"):
        assert client.post(path + "/" + action, json={"reviewer": "기자"}).status_code == 200
    assert client.post(path + "/post").status_code == 200
    assert client.get("/api/articles?status=approved").json()["articles"][0]["posted"] is True
    assert {r["action"] for r in client.get(path + "/audit").json()} >= {"human_reviewed", "approved"}
