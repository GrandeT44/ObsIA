import json
import logging
import secrets
import subprocess
from datetime import date
from pathlib import Path

from app.connectors.markdown import extract_concepts, index_source, read_note
from app.domain.errors import StudyError
from app.providers.compatible import save_secret, validate_config
from app.services.generation import generate
from app.services.grading import assessment, finish, recompute_mastery, save_answer
from app.storage.database import Database, put_setting, rows, setting
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field


class SourceInput(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    root_path: str
    enabled: bool = True
    include_paths: list[str] = []
    exclude_paths: list[str] = []


class GoalInput(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=3000)


class ProviderInput(BaseModel):
    base_url: str
    model: str
    retention_url: str = ""
    consent: bool = False
    max_attempts: int = Field(default=2, ge=1, le=3)
    api_key: str = Field(default="", max_length=4000, repr=False)


class AnswerInput(BaseModel):
    selected: str


class FinishInput(BaseModel):
    confirm_unanswered: bool = False


class ConceptInput(BaseModel):
    enabled: bool


class ReportInput(BaseModel):
    reason: str = Field(min_length=5, max_length=2000)


def create_app(database=None, token=None, provider_factory=None):
    database = database or Database()
    token = token or secrets.token_urlsafe(32)
    app = FastAPI(title="ObsIA local", docs_url=None, redoc_url=None, openapi_url=None)
    allowed = {
        "http://127.0.0.1:1420",
        "http://localhost:1420",
        "tauri://localhost",
        "http://tauri.localhost",
        "https://tauri.localhost",
    }
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(allowed),
        allow_methods=["GET", "POST", "PUT"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def authenticate(request: Request, call_next):
        origin = request.headers.get("origin")
        if origin and origin not in allowed:
            return JSONResponse({"detail": "Origem não autorizada."}, 403)
        if request.method == "OPTIONS" and origin in allowed:
            return await call_next(request)
        if not secrets.compare_digest(
            request.headers.get("authorization", "").encode(),
            f"Bearer {token}".encode(),
        ):
            return JSONResponse({"detail": "Sessão local inválida. Reconecte o aplicativo."}, 401)
        return await call_next(request)

    @app.exception_handler(StudyError)
    async def domain_error(request, error):
        return JSONResponse({"detail": str(error)}, error.status)

    from fastapi.exceptions import RequestValidationError

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, error):
        # Never reflect submitted values, particularly API keys.
        return JSONResponse({"detail": "Dados inválidos. Confira os campos preenchidos."}, 422)

    @app.exception_handler(Exception)
    async def unexpected(request, error):
        logging.getLogger("obsia").error("Falha local: %s", type(error).__name__)
        return JSONResponse(
            {"detail": "Falha local inesperada. Tente novamente; consulte o log de diagnóstico."},
            500,
        )

    @app.get("/health")
    def health():
        return {"status": "ok", "version": "0.1.0"}

    @app.get("/state")
    def state():
        with database.connect() as db:
            goals = rows(db, "SELECT * FROM goals WHERE status='active'")
            goal = goals[0] if goals else None
            concepts = rows(
                db,
                """SELECT c.*,m.score,COALESCE(m.confidence,0) confidence,
              COALESCE(m.evidence_count,0) evidence_count FROM concepts c LEFT JOIN concept_mastery m ON m.concept_id=c.id
              WHERE c.goal_id=? ORDER BY c.name""",
                (goal["id"] if goal else -1,),
            )
            for c in concepts:
                c["notes"] = rows(
                    db,
                    "SELECT n.id,n.title,n.relative_path FROM notes n JOIN note_concepts nc ON nc.note_id=n.id WHERE nc.concept_id=?",
                    (c["id"],),
                )
            history = rows(
                db,
                """SELECT a.*,g.title goal_title,
             (SELECT ROUND(100.0*SUM(ans.is_correct)/COUNT(*)) FROM assessment_items ai LEFT JOIN answers ans ON ans.assessment_item_id=ai.id WHERE ai.assessment_id=a.id) score
             FROM assessments a JOIN goals g ON g.id=a.goal_id ORDER BY a.for_date DESC,a.id DESC""",
            )
            activity = rows(
                db,
                """SELECT date(a.finished_at,'localtime') day,COUNT(DISTINCT a.id) exams,
              SUM(CASE WHEN ans.answer_json!='[]' THEN 1 ELSE 0 END) questions FROM assessments a JOIN assessment_items ai ON ai.assessment_id=a.id
              JOIN answers ans ON ans.assessment_item_id=ai.id WHERE a.status='finished'
              GROUP BY date(a.finished_at,'localtime')""",
            )
            recommendations = sorted(
                [c for c in concepts if c["enabled"] and c["evidence_count"]],
                key=lambda c: (c["score"], c["confidence"]),
            )[:3]
            for c in recommendations:
                c["recent_errors"] = rows(
                    db,
                    """SELECT q.stem,ai.assessment_id FROM answers ans
                  JOIN assessment_items ai ON ai.id=ans.assessment_item_id
                  JOIN questions q ON q.id=ai.question_id
                  JOIN question_concepts qc ON qc.question_id=q.id
                  WHERE qc.concept_id=? AND ans.is_correct=0 AND q.validation_status='validated'
                  ORDER BY ans.graded_at DESC LIMIT 2""",
                    (c["id"],),
                )
                c["reason"] = (
                    f"{round(c['score'] * 100)}% de acertos em {c['evidence_count']} evidências. Revise as notas vinculadas; confiança {round(c['confidence'] * 100)}%."
                )
            provider = setting(db, "provider", {})
            return {
                "goal": goal,
                "sources": rows(db, "SELECT * FROM sources"),
                "notes": rows(
                    db,
                    """SELECT n.*,s.name source_name,s.enabled source_enabled FROM notes n JOIN sources s ON s.id=n.source_id ORDER BY n.title""",
                ),
                "concepts": concepts,
                "history": history,
                "evaluated_notes": rows(
                    db,
                    """SELECT n.id,n.title,MAX(a.finished_at) last_assessed
                  FROM notes n JOIN question_sources qs ON qs.note_id=n.id
                  JOIN assessment_items ai ON ai.question_id=qs.question_id
                  JOIN assessments a ON a.id=ai.assessment_id WHERE a.status='finished' AND a.goal_id=?
                  GROUP BY n.id ORDER BY last_assessed DESC LIMIT 5""",
                    (goal["id"] if goal else -1,),
                ),
                "activity": activity,
                "recommendations": recommendations,
                "provider": provider,
                "today": date.today().isoformat(),
                "today_exam": next(
                    (
                        a["id"]
                        for a in history
                        if goal
                        and a["goal_id"] == goal["id"]
                        and a["for_date"] == date.today().isoformat()
                    ),
                    None,
                ),
            }

    @app.post("/sources")
    def source(data: SourceInput):
        root = Path(data.root_path).expanduser()
        if not root.is_absolute() or not root.is_dir() or root.is_symlink():
            raise StudyError("Selecione uma pasta local válida.")
        root = root.resolve()
        if root in (Path("/"), Path.home()):
            raise StudyError("Escolha uma pasta de notas específica, não a pasta pessoal inteira.")
        if not data.name.strip():
            raise StudyError("Informe um nome para a fonte.")
        for value in data.include_paths + data.exclude_paths:
            if not value or Path(value).is_absolute() or ".." in Path(value).parts:
                raise StudyError("Filtros devem ser caminhos relativos à fonte, sem ..")
        with database.connect() as db:
            db.execute(
                """INSERT INTO sources(name,root_path,enabled,include_paths,exclude_paths) VALUES (?,?,?,?,?)
              ON CONFLICT(root_path) DO UPDATE SET name=excluded.name,enabled=excluded.enabled,
              include_paths=excluded.include_paths,exclude_paths=excluded.exclude_paths""",
                (
                    data.name,
                    str(root),
                    int(data.enabled),
                    json.dumps(data.include_paths),
                    json.dumps(data.exclude_paths),
                ),
            )
            sid = db.execute("SELECT id FROM sources WHERE root_path=?", (str(root),)).fetchone()[0]
            result = index_source(db, sid) if data.enabled else {"indexed": 0}
            extract_concepts(db)
            return result

    @app.post("/sources/{sid}/index")
    def reindex(sid: int):
        with database.connect() as db:
            result = index_source(db, sid)
            extract_concepts(db)
            return result

    @app.post("/goals")
    def goal(data: GoalInput):
        if not data.title.strip():
            raise StudyError("Informe o objetivo.")
        with database.connect() as db:
            db.execute("UPDATE goals SET status='paused' WHERE status='active'")
            gid = db.execute(
                "INSERT INTO goals(title,description) VALUES (?,?)",
                (data.title.strip(), data.description),
            ).lastrowid
            extract_concepts(db)
            return {"id": gid}

    @app.put("/concepts/{cid}")
    def concept(cid: int, data: ConceptInput):
        with database.connect() as db:
            if not db.execute(
                "UPDATE concepts SET enabled=? WHERE id=?", (int(data.enabled), cid)
            ).rowcount:
                raise StudyError("Conceito não encontrado.", 404)
        return {"ok": True}

    @app.put("/provider")
    def provider(data: ProviderInput):
        config = data.model_dump(exclude={"api_key"})
        validate_config(config)
        save_secret(config, data.api_key)
        with database.connect() as db:
            put_setting(db, "provider", config)
        return {"ok": True}

    @app.post("/assessments/daily")
    def daily():
        aid = generate(
            database,
            **({"provider_factory": provider_factory} if provider_factory else {}),
        )
        with database.connect() as db:
            return assessment(db, aid)

    @app.get("/assessments/{aid}")
    def get_exam(aid: int):
        with database.connect() as db:
            return assessment(db, aid)

    @app.put("/assessments/{aid}/answers/{item_id}")
    def answer(aid: int, item_id: int, data: AnswerInput):
        with database.connect() as db:
            save_answer(db, aid, item_id, data.selected)
        return {"saved": True}

    @app.post("/assessments/{aid}/finish")
    def finish_exam(aid: int, data: FinishInput):
        with database.connect() as db:
            return finish(db, aid, data.confirm_unanswered)

    @app.post("/questions/{qid}/report")
    def report(qid: int, data: ReportInput):
        with database.connect() as db:
            if not db.execute("SELECT id FROM questions WHERE id=?", (qid,)).fetchone():
                raise StudyError("Questão não encontrada.", 404)
            db.execute(
                "INSERT INTO question_reports(question_id,reason) VALUES (?,?)",
                (qid, data.reason),
            )
            db.execute("UPDATE questions SET validation_status='flagged' WHERE id=?", (qid,))
            recompute_mastery(db)
        return {"ok": True}

    @app.get("/notes/{nid}")
    def note(nid: int):
        with database.connect() as db:
            meta, text, _ = read_note(db, nid)
            return {"title": meta["title"], "content": text}

    @app.post("/notes/{nid}/open")
    def open_note(nid: int):
        with database.connect() as db:
            _, _, path = read_note(db, nid)
        try:
            subprocess.Popen(
                ["xdg-open", str(path)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            raise StudyError("Não foi possível abrir o editor padrão.")
        return {"ok": True}

    @app.post("/backup")
    def backup():
        path = database.backup()
        return FileResponse(path, media_type="application/vnd.sqlite3", filename=path.name)

    return app
