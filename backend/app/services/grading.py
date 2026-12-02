import json

from app.domain.errors import StudyError
from app.storage.database import rows


def assessment(db, aid):
    exam = db.execute(
        "SELECT a.*,g.title goal_title FROM assessments a JOIN goals g ON g.id=a.goal_id WHERE a.id=?",
        (aid,),
    ).fetchone()
    if not exam:
        raise StudyError("Prova não encontrada.", 404)
    result = dict(exam)
    items = rows(
        db,
        """SELECT ai.id,ai.question_id,ai.position,q.stem,q.difficulty,q.validation_status,
      a.answer_json,a.is_correct FROM assessment_items ai JOIN questions q ON q.id=ai.question_id
      LEFT JOIN answers a ON a.assessment_item_id=ai.id WHERE ai.assessment_id=? ORDER BY ai.position""",
        (aid,),
    )
    finished = exam["status"] == "finished"
    for item in items:
        item["selected"] = json.loads(item.pop("answer_json") or "[]")
        item["options"] = rows(
            db,
            "SELECT option_key,body"
            + (",is_correct" if finished else "")
            + " FROM question_options WHERE question_id=? ORDER BY position",
            (item["question_id"],),
        )
        item["concepts"] = rows(
            db,
            "SELECT c.id,c.name FROM concepts c JOIN question_concepts qc ON qc.concept_id=c.id WHERE qc.question_id=?",
            (item["question_id"],),
        )
        item["sources"] = rows(
            db,
            """SELECT n.id,n.title,n.relative_path,n.missing_at,
          (qs.content_hash IS NOT n.content_hash) changed FROM question_sources qs JOIN notes n ON n.id=qs.note_id WHERE qs.question_id=?""",
            (item["question_id"],),
        )
        if finished:
            item["explanation"] = db.execute(
                "SELECT explanation FROM questions WHERE id=?", (item["question_id"],)
            ).fetchone()[0]
        else:
            item.pop("is_correct")
    source_count = len({source["id"] for item in items for source in item["sources"]})
    result["coverage_warning"] = (
        f"Cobertura limitada: esta prova se fundamenta em {source_count} nota(s). Adicione materiais para ampliar a diversidade."
        if source_count < 3
        else None
    )
    result["items"] = items
    result["score"] = (
        round(sum(i["is_correct"] or 0 for i in items) / len(items) * 100)
        if finished and items
        else None
    )
    return result


def save_answer(db, aid, item_id, selected):
    db.execute("BEGIN IMMEDIATE")
    exam = assessment(db, aid)
    if exam["status"] == "finished":
        raise StudyError("Esta prova já foi finalizada.", 409)
    item = next((i for i in exam["items"] if i["id"] == item_id), None)
    if not item or selected not in [o["option_key"] for o in item["options"]]:
        raise StudyError("Alternativa inválida.")
    db.execute(
        "INSERT INTO answers(assessment_item_id,answer_json) VALUES (?,?) ON CONFLICT(assessment_item_id) DO UPDATE SET answer_json=excluded.answer_json,saved_at=CURRENT_TIMESTAMP",
        (item_id, json.dumps([selected])),
    )
    if exam["status"] == "ready":
        db.execute(
            "UPDATE assessments SET status='in_progress',started_at=CURRENT_TIMESTAMP WHERE id=?",
            (aid,),
        )
        db.execute(
            "INSERT INTO activity_events(event_type,assessment_id) VALUES ('assessment_started',?)",
            (aid,),
        )


def finish(db, aid, confirm_unanswered=False):
    db.execute("BEGIN IMMEDIATE")
    exam = assessment(db, aid)
    if exam["status"] == "finished":
        return exam
    if any(not i["selected"] for i in exam["items"]) and not confirm_unanswered:
        raise StudyError("Há questões não respondidas. Confirme para finalizar.", 409)
    for item in exam["items"]:
        correct = db.execute(
            "SELECT option_key FROM question_options WHERE question_id=? AND is_correct=1",
            (item["question_id"],),
        ).fetchone()[0]
        hit = int(item["selected"] == [correct])
        db.execute(
            "INSERT INTO answers(assessment_item_id,answer_json,is_correct,graded_at) VALUES (?,?,?,CURRENT_TIMESTAMP) ON CONFLICT(assessment_item_id) DO UPDATE SET is_correct=excluded.is_correct,graded_at=CURRENT_TIMESTAMP",
            (item["id"], json.dumps(item["selected"]), hit),
        )
    db.execute(
        "UPDATE assessments SET status='finished',finished_at=CURRENT_TIMESTAMP WHERE id=?",
        (aid,),
    )
    db.execute(
        "INSERT INTO activity_events(event_type,assessment_id) VALUES ('assessment_finished',?)",
        (aid,),
    )
    recompute_mastery(db)
    return assessment(db, aid)


def recompute_mastery(db):
    # Flagged questions are excluded from estimates; the historical raw grade stays immutable.
    for c in rows(db, "SELECT id FROM concepts"):
        row = db.execute(
            """SELECT COUNT(*) n,AVG(a.is_correct) score FROM answers a
         JOIN assessment_items ai ON ai.id=a.assessment_item_id JOIN questions q ON q.id=ai.question_id
         JOIN question_concepts qc ON qc.question_id=q.id WHERE qc.concept_id=?
         AND a.graded_at IS NOT NULL AND q.validation_status='validated' """,
            (c["id"],),
        ).fetchone()
        n = row["n"]
        db.execute(
            """INSERT INTO concept_mastery(concept_id,score,confidence,evidence_count,last_assessed_at)
          VALUES (?,?,?,?,CURRENT_TIMESTAMP) ON CONFLICT(concept_id) DO UPDATE SET score=excluded.score,
          confidence=excluded.confidence,evidence_count=excluded.evidence_count,updated_at=CURRENT_TIMESTAMP,
          last_assessed_at=excluded.last_assessed_at""",
            (c["id"], row["score"], n / (n + 10), n),
        )
