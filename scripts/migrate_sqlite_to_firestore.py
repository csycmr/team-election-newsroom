"""Read-only SQLite snapshot import. Dry-run unless --apply is explicitly supplied."""

import argparse
import hashlib
import json
import sqlite3
import sys
from collections import Counter
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.models import Article

PROJECT = "seoul-election-live-517000"


def read_snapshot(path: Path) -> dict:
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("SQLite integrity check failed")
        articles = [dict(row) for row in db.execute("SELECT * FROM articles ORDER BY article_id")]
        logs = [dict(row) for row in db.execute("SELECT * FROM audit_logs ORDER BY id")]
        sequence = db.execute("SELECT seq FROM sqlite_sequence WHERE name='audit_logs'").fetchone()
    for row in articles:
        article = Article.model_validate_json(row["payload"])
        if (article.article_id, article.status) != (row["article_id"], row["status"]):
            raise ValueError("Article payload does not match its ID/status")
        if not row["article_id"] or "/" in row["article_id"]:
            raise ValueError("Article ID is not a Firestore document ID")
    return {
        "articles": articles, "audit_logs": logs,
        "last_id": max([sequence[0] if sequence else 0] + [r["id"] for r in logs]),
    }


def summary(snapshot: dict) -> dict:
    encoded = json.dumps(snapshot, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return {
        "source": "local_sqlite", "railway_operating_data_recovered": False,
        "articles": len(snapshot["articles"]), "audit_logs": len(snapshot["audit_logs"]),
        "statuses": dict(Counter(r["status"] for r in snapshot["articles"])),
        "actions": dict(Counter(r["action"] for r in snapshot["audit_logs"])),
        "snapshot_sha256": hashlib.sha256(encoded).hexdigest(),
    }


def import_snapshot(snapshot: dict, client) -> dict:
    from google.cloud import firestore

    records = [(client.collection(name).document(str(row[key])), row)
               for name, key in (("articles", "article_id"), ("audit_logs", "id"))
               for row in snapshot[name]]
    # Keep this small newsroom import atomic: a conflict must never leave a partial import.
    if len(records) > 450:
        raise ValueError("Atomic import supports at most 450 records; no data was written")
    sizes = [len(json.dumps(row, ensure_ascii=False).encode("utf-8")) for _, row in records]
    if any(size > 900_000 for size in sizes) or sum(sizes) > 9_000_000:
        raise ValueError("Snapshot exceeds conservative Firestore size limits; no data was written")
    counter = client.collection("newsroom_metadata").document("audit_counter")
    provenance = client.collection("newsroom_metadata").document("sqlite_import")

    @firestore.transactional
    def migrate(transaction):
        pending = []
        for ref, row in records:
            existing = ref.get(transaction=transaction)
            if existing.exists:
                if existing.to_dict() != row:
                    raise ValueError(f"Destination conflict: {ref.path}; no data was written")
            else:
                pending.append((ref, row))
        previous = counter.get(transaction=transaction)
        last_id = max(snapshot["last_id"], (previous.to_dict() or {}).get("last_id", 0))
        for ref, row in pending:
            transaction.create(ref, row)
        transaction.set(counter, {"last_id": last_id})
        transaction.set(provenance, summary(snapshot))
        return {"created": len(pending), "unchanged": len(records) - len(pending)}

    return migrate(client.transaction())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sqlite_path", type=Path)
    parser.add_argument("--project", choices=[PROJECT], default=PROJECT)
    parser.add_argument("--database", default="(default)")
    parser.add_argument("--apply", action="store_true", help="Write to an existing Firestore database using ADC")
    args = parser.parse_args()
    snapshot = read_snapshot(args.sqlite_path)
    result = {**summary(snapshot), "mode": "apply" if args.apply else "dry-run"}
    if args.apply:
        from google.cloud import firestore

        client = firestore.Client(project=args.project, database=args.database)
        try:
            result.update(import_snapshot(snapshot, client))
        finally:
            client.close()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
