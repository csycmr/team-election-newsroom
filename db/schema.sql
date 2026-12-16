-- 서울선거라이브 SQLite 스키마
-- 앱의 app/services/storage_service.py에 있는 테이블 정의와 동일합니다.
-- 반복 실행해도 기존 기사와 감사 기록은 삭제되지 않습니다.
-- SQLite에서 실행하세요. PostgreSQL/MySQL용 스크립트가 아닙니다.

CREATE TABLE IF NOT EXISTS articles (
    article_id TEXT PRIMARY KEY,
    payload TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id TEXT NOT NULL,
    action TEXT NOT NULL,
    actor TEXT NOT NULL,
    detail TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- audit_logs.article_id는 기사 ID를 기록하지만, 현재 앱처럼
-- 외래 키 제약을 걸지 않습니다. 기사 삭제 후에도 감사 기록을 보존합니다.
-- 개표 타임라인과 후보자·공약 자료는 DB가 아닌 CSV/JSON/XML 파일에서 읽습니다.
