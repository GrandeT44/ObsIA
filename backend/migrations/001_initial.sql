-- Agente de Estudos — esquema inicial SQLite
-- Versão de referência: 0.1.0 | 2026-12-01
-- Este arquivo define o esquema do MVP, não dados de exemplo.
-- Aplicar via camada de migrações em produção; não reaplicar cegamente.
-- Usar timestamps UTC em ISO 8601; a data diária (for_date) usa o calendário local.

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

BEGIN TRANSACTION;

CREATE TABLE sources (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    root_path TEXT NOT NULL UNIQUE,
    enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE notes (
    id INTEGER PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES sources(id) ON DELETE RESTRICT,
    relative_path TEXT NOT NULL,
    title TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    mtime_ns INTEGER,
    indexed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    missing_at TEXT,
    UNIQUE (source_id, relative_path)
);
CREATE INDEX ix_notes_hash ON notes(content_hash);
CREATE INDEX ix_notes_source_missing ON notes(source_id, missing_at);

CREATE TABLE goals (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'paused', 'completed')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX ux_goals_one_active ON goals(status) WHERE status = 'active';

CREATE TABLE concepts (
    id INTEGER PRIMARY KEY,
    goal_id INTEGER NOT NULL REFERENCES goals(id) ON DELETE RESTRICT,
    name TEXT NOT NULL COLLATE NOCASE,
    description TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (goal_id, name)
);

CREATE TABLE note_concepts (
    note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    concept_id INTEGER NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    PRIMARY KEY (note_id, concept_id)
);
CREATE INDEX ix_note_concepts_concept ON note_concepts(concept_id);

CREATE TABLE assessments (
    id INTEGER PRIMARY KEY,
    goal_id INTEGER NOT NULL REFERENCES goals(id) ON DELETE RESTRICT,
    kind TEXT NOT NULL CHECK (kind IN ('daily', 'manual', 'diagnostic', 'mini_quiz')),
    for_date TEXT NOT NULL, -- YYYY-MM-DD, data local do usuário
    status TEXT NOT NULL DEFAULT 'ready' CHECK (status IN ('ready', 'in_progress', 'finished')),
    generation_key TEXT UNIQUE, -- exemplo: daily:goal=1:2026-12-01
    generator_version TEXT,
    provider_model TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    started_at TEXT,
    finished_at TEXT,
    CHECK (finished_at IS NULL OR status = 'finished')
);
CREATE INDEX ix_assessments_goal_date ON assessments(goal_id, for_date DESC);

CREATE TABLE questions (
    id INTEGER PRIMARY KEY,
    type TEXT NOT NULL CHECK (type IN ('single_select', 'multi_select', 'true_false', 'open_ended')),
    stem TEXT NOT NULL CHECK (length(trim(stem)) > 0),
    difficulty TEXT NOT NULL CHECK (difficulty IN ('introductory', 'intermediate', 'advanced')),
    explanation TEXT NOT NULL DEFAULT '',
    validation_status TEXT NOT NULL DEFAULT 'validated'
        CHECK (validation_status IN ('validated', 'flagged', 'rejected')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE question_options (
    id INTEGER PRIMARY KEY,
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    option_key TEXT NOT NULL CHECK (option_key IN ('A', 'B', 'C', 'D')),
    body TEXT NOT NULL CHECK (length(trim(body)) > 0),
    is_correct INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
    position INTEGER NOT NULL CHECK (position BETWEEN 1 AND 4),
    UNIQUE (question_id, option_key),
    UNIQUE (question_id, position)
);

CREATE TABLE question_concepts (
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    concept_id INTEGER NOT NULL REFERENCES concepts(id) ON DELETE RESTRICT,
    PRIMARY KEY (question_id, concept_id)
);
CREATE INDEX ix_question_concepts_concept ON question_concepts(concept_id);

CREATE TABLE question_sources (
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE RESTRICT,
    source_locator TEXT, -- ex.: título/heading ou posição textual; não guarda trecho completo
    excerpt_hash TEXT, -- hash opcional do trecho utilizado
    PRIMARY KEY (question_id, note_id)
);
CREATE INDEX ix_question_sources_note ON question_sources(note_id);

CREATE TABLE assessment_items (
    id INTEGER PRIMARY KEY,
    assessment_id INTEGER NOT NULL REFERENCES assessments(id) ON DELETE RESTRICT,
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE RESTRICT,
    position INTEGER NOT NULL CHECK (position > 0),
    UNIQUE (assessment_id, position),
    UNIQUE (assessment_id, question_id)
);
CREATE INDEX ix_assessment_items_question ON assessment_items(question_id);

CREATE TABLE answers (
    id INTEGER PRIMARY KEY,
    assessment_item_id INTEGER NOT NULL UNIQUE REFERENCES assessment_items(id) ON DELETE RESTRICT,
    answer_json TEXT NOT NULL CHECK (json_valid(answer_json)),
    is_correct INTEGER CHECK (is_correct IN (0, 1)),
    graded_at TEXT,
    saved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK ((graded_at IS NULL AND is_correct IS NULL)
        OR (graded_at IS NOT NULL AND is_correct IS NOT NULL))
);

CREATE TABLE concept_mastery (
    concept_id INTEGER PRIMARY KEY REFERENCES concepts(id) ON DELETE CASCADE,
    score REAL CHECK (score IS NULL OR score BETWEEN 0.0 AND 1.0),
    confidence REAL NOT NULL DEFAULT 0 CHECK (confidence BETWEEN 0.0 AND 1.0),
    evidence_count INTEGER NOT NULL DEFAULT 0 CHECK (evidence_count >= 0),
    last_assessed_at TEXT,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (evidence_count <> 0 OR score IS NULL)
);

CREATE TABLE activity_events (
    id INTEGER PRIMARY KEY,
    event_type TEXT NOT NULL CHECK (event_type IN (
        'assessment_generated', 'assessment_started',
        'assessment_finished', 'note_indexed', 'quiz_finished'
    )),
    assessment_id INTEGER REFERENCES assessments(id) ON DELETE SET NULL,
    event_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX ix_activity_events_time ON activity_events(event_at DESC);

CREATE TABLE app_settings (
    key TEXT PRIMARY KEY,
    value_json TEXT NOT NULL CHECK (json_valid(value_json)),
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

PRAGMA user_version = 1;
COMMIT;

-- Validações obrigatórias na camada de serviço (antes de marcar uma prova como pronta):
-- 1. Cada questão 'single_select' tem exatamente 4 alternativas A-D e uma correta.
-- 2. Cada prova diária pronta contém exatamente 10 assessment_items, exceto
--    casos explicitamente tratados como 'conteúdo insuficiente' (sem salvar prova incompleta).
-- 3. Cada questão tem >= 1 vínculo em question_concepts e question_sources.
-- 4. Os conceitos vinculados pertencem ao mesmo goal da prova.
-- 5. Ao finalizar, todas as respostas são corrigidas e gravadas atomicamente.
-- 6. 'answer_json' guarda a seleção do usuário em formato canônico (ex.: ["B"]).
-- 7. Nunca inserir uma prova com status 'ready' antes da validação completa.
