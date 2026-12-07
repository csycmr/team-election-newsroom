"""Firestore implementation of the SQLite Storage interface; credentials use ADC."""

import json

from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

from app.models import Article
from app.services.time_service import now_seoul


def article_record(article: Article) -> dict:
    return {
        "article_id": article.article_id,
        "payload": article.model_dump_json(),
        "status": article.status,
        "created_at": article.created_at.isoformat(),
        "updated_at": article.updated_at.isoformat(),
    }


class FirestoreStorage:
    def __init__(self, project: str, database: str = "(default)", *, client=None):
        self.client = client if client is not None else firestore.Client(project=project, database=database)
        self.articles = self.client.collection("articles")
        self.audit_logs = self.client.collection("audit_logs")
        self.counter = self.client.collection("newsroom_metadata").document("audit_counter")

    def save_article(self, article: Article):
        ref = self.articles.document(article.article_id)
        record = article_record(article)

        @firestore.transactional
        def save(transaction):
            previous = ref.get(transaction=transaction)
            if previous.exists:
                record["created_at"] = previous.to_dict()["created_at"]
            transaction.set(ref, record)

        save(self.client.transaction())

    def delete_article(self, article_id: str) -> bool:
        ref = self.articles.document(article_id)

        @firestore.transactional
        def delete(transaction):
            exists = ref.get(transaction=transaction).exists
            if exists:
                transaction.delete(ref)
            return exists

        return delete(self.client.transaction())

    def get_article(self, article_id: str) -> Article | None:
        snapshot = self.articles.document(article_id).get()
        return Article.model_validate_json(snapshot.to_dict()["payload"]) if snapshot.exists else None

    def list_articles(self, status: str | None = None, limit: int = 100) -> list[Article]:
        query = self.articles
        if status is not None:
            query = query.where(filter=FieldFilter("status", "==", status))
        query = query.order_by("updated_at", direction="DESCENDING").order_by(
            "article_id", direction="DESCENDING"
        ).limit(limit)
        return [Article.model_validate_json(row.to_dict()["payload"]) for row in query.stream()]

    def published_article_ids(self, article_ids: list[str]) -> set[str]:
        published = set()
        for article_id in article_ids:
            for row in self.logs(article_id):
                if row["action"] != "publish_requested":
                    continue
                try:
                    detail = json.loads(row["detail"])
                except (ValueError, TypeError):
                    continue
                if isinstance(detail, dict) and detail.get("published") is True:
                    published.add(article_id)
                    break
        return published

    def posted_article_ids(self, article_ids: list[str]) -> set[str]:
        return set(self.posted_details(article_ids))

    def posted_details(self, article_ids: list[str]) -> dict[str, dict]:
        result = {}
        for article_id in article_ids:
            rows = self.logs(article_id)
            latest = next((r for r in rows if r["action"] in {"posted", "unposted"}), None)
            if latest and latest["action"] == "posted":
                reviewer = next((r["actor"] for r in rows if r["action"] == "human_reviewed"), None)
                result[article_id] = {"posted_at": latest["created_at"], "author": reviewer or "AI 뉴스룸"}
        return result

    def log(self, article_id: str, action: str, actor: str, detail: dict | str):
        record = {
            "article_id": article_id, "action": action, "actor": actor,
            "detail": detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False),
            "created_at": now_seoul().isoformat(),
        }

        @firestore.transactional
        def append(transaction):
            snapshot = self.counter.get(transaction=transaction)
            next_id = (snapshot.to_dict() or {}).get("last_id", 0) + 1
            transaction.create(self.audit_logs.document(str(next_id)), {**record, "id": next_id})
            transaction.set(self.counter, {"last_id": next_id})

        append(self.client.transaction())

    def logs(self, article_id: str) -> list[dict]:
        query = self.audit_logs.where(filter=FieldFilter("article_id", "==", article_id))
        return sorted((row.to_dict() for row in query.stream()), key=lambda r: r["id"], reverse=True)
