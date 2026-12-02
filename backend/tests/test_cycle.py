import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from app.api.main import create_app
from app.connectors.markdown import index_source, read_note
from app.domain.errors import StudyError
from app.services.generation import generate
from app.services.grading import assessment, finish, save_answer
from app.storage.database import Database, put_setting
from conftest import FakeProvider
from fastapi.testclient import TestClient


def test_read_only_incremental_moves_exclusions(study):
    db, vault, sid = study
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in vault.glob("*.md")}
    with db.connect() as c:
        assert index_source(c, sid)["changed"] == 0
        nid = c.execute("SELECT id FROM notes WHERE relative_path='note-0.md'").fetchone()[0]
    (vault / "note-0.md").rename(vault / "renamed.md")
    (vault / ".hidden").mkdir()
    (vault / ".hidden/private.md").write_text("secret")
    (vault / "external.md").symlink_to(vault.parent / "data.sqlite3")
    with db.connect() as c:
        assert index_source(c, sid)["indexed"] == 20
        assert (
            c.execute("SELECT id FROM notes WHERE relative_path='renamed.md'").fetchone()[0] == nid
        )
        assert c.execute("SELECT COUNT(*) FROM notes").fetchone()[0] == 20
    after = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in vault.glob("*.md")
        if not p.is_symlink()
    }
    assert after.pop("renamed.md") == before.pop("note-0.md")
    assert before == after


def test_full_cycle_resume_idempotency_backup(study):
    db, vault, sid = study
    FakeProvider.calls = 0
    aid = generate(db, FakeProvider)
    assert FakeProvider.calls == 2
    assert generate(db, FakeProvider) == aid
    assert FakeProvider.calls == 2
    with db.connect() as c:
        exam = assessment(c, aid)
        assert len(exam["items"]) == 10
        assert "explanation" not in exam["items"][0]
        assert "is_correct" not in exam["items"][0]["options"][0]
        assert not c.execute("SELECT * FROM concept_mastery").fetchall()
        first = exam["items"][0]["id"]
        save_answer(c, aid, first, "B")
    restarted = Database(db.path)
    with restarted.connect() as c:
        assert assessment(c, aid)["items"][0]["selected"] == ["B"]
    with restarted.connect() as c, pytest.raises(StudyError):
        finish(c, aid)
    with restarted.connect() as c:
        result = finish(c, aid, True)
        assert result["score"] == 10
        assert (
            c.execute("SELECT COUNT(*) FROM answers WHERE graded_at IS NOT NULL").fetchone()[0]
            == 10
        )
        assert c.execute("SELECT SUM(evidence_count) FROM concept_mastery").fetchone()[0] == 10
    with restarted.connect() as c:
        assert finish(c, aid, True)["score"] == 10
        assert (
            c.execute(
                "SELECT COUNT(*) FROM activity_events WHERE event_type='assessment_finished'"
            ).fetchone()[0]
            == 1
        )
    with restarted.connect() as c:
        with pytest.raises(StudyError):
            save_answer(c, aid, first, "A")
    (vault / "note-0.md").unlink()
    with restarted.connect() as c:
        index_source(c, sid)
        assert assessment(c, aid)["score"] == 10
    with sqlite3.connect(restarted.backup()) as c:
        assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert c.execute("SELECT COUNT(*) FROM assessments").fetchone()[0] == 1


def test_parallel_daily(study):
    db, _, _ = study
    FakeProvider.calls = 0
    with ThreadPoolExecutor(max_workers=2) as pool:
        ids = list(pool.map(lambda _: generate(db, FakeProvider), range(2)))
    assert ids[0] == ids[1]
    assert FakeProvider.calls == 2


def test_invalid_generation_rolls_back(study):
    db, _, _ = study

    class Bad(FakeProvider):
        def request(self, system, payload):
            result = super().request(system, payload)
            if "questions" in result:
                result["questions"][0]["options"][1]["text"] = result["questions"][0]["options"][0][
                    "text"
                ]
            return result

    with pytest.raises(StudyError):
        generate(db, Bad)
    with db.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM assessments").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM questions").fetchone()[0] == 0


def test_review_rejection_and_unknown_sources(study):
    db, _, _ = study

    class Ambiguous(FakeProvider):
        def request(self, system, payload):
            if "exam" in payload:
                return {"approved": [False] * 10}
            return super().request(system, payload)

    with pytest.raises(StudyError):
        generate(db, Ambiguous)

    class Unknown(FakeProvider):
        def request(self, system, payload):
            result = super().request(system, payload)
            result["questions"][0]["source_note_ids"] = [99999]
            return result

    with pytest.raises(StudyError):
        generate(db, Unknown)
    with db.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM assessments").fetchone()[0] == 0


def test_security_and_api_cycle(study):
    db, _, _ = study
    client = TestClient(create_app(db, "local-token", FakeProvider))
    assert client.get("/state").status_code == 401
    headers = {"Authorization": "Bearer local-token"}
    assert (
        client.get("/state", headers={**headers, "Origin": "https://evil.example"}).status_code
        == 403
    )
    preflight = client.options(
        "/state",
        headers={
            "Origin": "http://127.0.0.1:1420",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization",
        },
    )
    assert preflight.status_code == 200
    client.headers.update(headers)
    state = client.get("/state").json()
    assert all(c["score"] is None for c in state["concepts"])
    result = client.post("/assessments/daily").json()
    assert len(result["items"]) == 10
    aid = result["id"]
    for i in result["items"]:
        assert (
            client.put(f"/assessments/{aid}/answers/{i['id']}", json={"selected": "B"}).status_code
            == 200
        )
    assert client.post(f"/assessments/{aid}/finish", json={}).json()["score"] == 100
    qid = result["items"][0]["question_id"]
    assert (
        client.post(
            f"/questions/{qid}/report",
            json={"reason": "Duas alternativas parecem corretas."},
        ).status_code
        == 200
    )
    with db.connect() as c:
        assert c.execute("SELECT SUM(evidence_count) FROM concept_mastery").fetchone()[0] == 9
    assert client.get("/state").json()["activity"][0]["questions"] == 10
    assert client.post("/backup").status_code == 200
    invalid = client.put("/provider", json={"api_key": "DO-NOT-REFLECT"})
    assert "DO-NOT-REFLECT" not in invalid.text


def test_offline_existing_and_consent(study):
    db, _, _ = study
    aid = generate(db, FakeProvider)

    class Offline:
        def __init__(self, config):
            raise StudyError("Offline", 502)

    assert generate(db, Offline) == aid
    with pytest.raises(StudyError):
        generate(db, Offline, today="2099-01-01")
    with db.connect() as c:
        put_setting(c, "provider", {"consent": False})
    with pytest.raises(StudyError):
        generate(db, FakeProvider, today="2099-01-01")
    with db.connect() as c:
        assert assessment(c, aid)["id"] == aid


def test_source_filters_and_no_escape(study):
    db, vault, sid = study
    with db.connect() as c:
        nid = c.execute("SELECT id FROM notes WHERE relative_path='note-0.md'").fetchone()[0]
        c.execute(
            "UPDATE sources SET exclude_paths=? WHERE id=?",
            (json.dumps(["note-0.md"]), sid),
        )
        index_source(c, sid)
        with pytest.raises(StudyError):
            read_note(c, nid)
    (vault / "note-1.md").unlink()
    (vault / "note-1.md").symlink_to("/etc/passwd")
    with db.connect() as c:
        nid = c.execute("SELECT id FROM notes WHERE relative_path='note-1.md'").fetchone()[0]
        with pytest.raises(StudyError):
            read_note(c, nid)


def test_source_change_preserves_proof_and_marks_obsolete(study):
    db, vault, sid = study
    aid = generate(db, FakeProvider)
    with db.connect() as c:
        original = assessment(c, aid)
        source = original["items"][0]["sources"][0]
    path = vault / source["relative_path"]
    path.write_text(path.read_text() + "\nNova revisão da anotação.\n")
    with db.connect() as c:
        assert index_source(c, sid)["changed"] == 1
        updated = assessment(c, aid)
        assert updated["items"][0]["stem"] == original["items"][0]["stem"]
        assert updated["items"][0]["sources"][0]["changed"] == 1


def test_api_secret_only_reaches_vault(study, monkeypatch):
    db, _, _ = study
    saved = []
    monkeypatch.setattr("app.api.main.save_secret", lambda config, secret: saved.append(secret))
    client = TestClient(create_app(db, "token"))
    client.headers.update({"Authorization": "Bearer token"})
    secret = "test-secret-never-persist"
    response = client.put(
        "/provider",
        json={
            "base_url": "https://provider.example/v1",
            "model": "test-model",
            "consent": False,
            "api_key": secret,
        },
    )
    assert response.status_code == 200 and saved == [secret]
    assert secret not in client.get("/state").text
    with db.connect() as c:
        assert secret not in "\n".join(c.iterdump())


def test_finish_with_zero_answers_records_exam_activity(study):
    db, _, _ = study
    aid = generate(db, FakeProvider)
    client = TestClient(create_app(db, "token"))
    client.headers.update({"Authorization": "Bearer token"})
    assert client.post(f"/assessments/{aid}/finish", json={}).status_code == 409
    assert (
        client.post(f"/assessments/{aid}/finish", json={"confirm_unanswered": True}).json()["score"]
        == 0
    )
    activity = client.get("/state").json()["activity"]
    assert len(activity) == 1 and activity[0]["exams"] == 1 and activity[0]["questions"] == 0
