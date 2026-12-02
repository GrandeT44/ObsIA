BEGIN;
ALTER TABLE sources ADD COLUMN include_paths TEXT NOT NULL DEFAULT '[]';
ALTER TABLE sources ADD COLUMN exclude_paths TEXT NOT NULL DEFAULT '[]';
ALTER TABLE concepts ADD COLUMN enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1));
ALTER TABLE question_sources ADD COLUMN content_hash TEXT;
CREATE TABLE question_reports (
 id INTEGER PRIMARY KEY,
 question_id INTEGER NOT NULL REFERENCES questions(id),
 reason TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
PRAGMA user_version=2;
COMMIT;
