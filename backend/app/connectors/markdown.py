"""Read-only connector. Symlinks and hidden directories are never traversed."""

import hashlib
import json
import os
import re
from pathlib import Path

from app.domain.errors import StudyError
from app.storage.database import rows

MAX_BYTES = 2_000_000


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def body(text):
    return re.sub(r"\A---\s*\n.*?\n---\s*\n", "", text, count=1, flags=re.DOTALL)


def title(text, fallback):
    front = re.match(r"\A---\s*\n(.*?)\n---", text, re.DOTALL)
    if front:
        value = re.search(r"^title:\s*[\"\']?(.*?)[\"\']?\s*$", front[1], re.MULTILINE)
        if value:
            return value[1][:160]
    heading = re.search(r"^#\s+(.+)$", body(text), re.MULTILINE)
    return heading[1][:160] if heading else fallback


def permitted(relative, source):
    parts = Path(relative).parts
    if any(p.startswith(".") for p in parts):
        return False

    def within(prefix):
        return relative == prefix or relative.startswith(prefix.rstrip("/") + "/")

    includes = json.loads(source["include_paths"])
    excludes = json.loads(source["exclude_paths"])
    return (not includes or any(within(p) for p in includes)) and not any(
        within(p) for p in excludes
    )


def read_note(db, note_id):
    note = db.execute(
        "SELECT n.*,s.root_path,s.enabled,s.include_paths,s.exclude_paths FROM notes n JOIN sources s ON s.id=n.source_id WHERE n.id=?",
        (note_id,),
    ).fetchone()
    if (
        not note
        or not note["enabled"]
        or note["missing_at"]
        or not permitted(note["relative_path"], note)
    ):
        raise StudyError("Fonte indisponível ou excluída do processamento.", 404)
    root = Path(note["root_path"])
    path = root / note["relative_path"]
    if (
        path.is_symlink()
        or any(p.is_symlink() for p in path.parents)
        or not path.resolve().is_relative_to(root.resolve())
    ):
        raise StudyError("A nota está fora da pasta autorizada.")
    try:
        if path.stat().st_size > MAX_BYTES:
            raise StudyError("Nota excede o limite de 2 MB.")
        return dict(note), path.read_text(encoding="utf-8"), path
    except (OSError, UnicodeError):
        raise StudyError("Não foi possível ler a nota. Reindexe a fonte.", 404)


def index_source(db, source_id):
    source = db.execute("SELECT * FROM sources WHERE id=?", (source_id,)).fetchone()
    if not source or not source["enabled"]:
        raise StudyError("Fonte desabilitada ou inexistente.")
    root = Path(source["root_path"])
    if not root.is_dir():
        raise StudyError("Pasta não encontrada; o índice anterior foi preservado.")
    found, warnings, changed = {}, [], 0

    def walk_error(error):
        raise StudyError("Sem acesso a uma subpasta; índice anterior preservado.")

    for directory, dirs, files in os.walk(root, followlinks=False, onerror=walk_error):
        dirs[:] = [
            d for d in dirs if not d.startswith(".") and not (Path(directory) / d).is_symlink()
        ]
        for filename in files:
            path = Path(directory) / filename
            relative = path.relative_to(root).as_posix()
            if path.suffix.lower() != ".md" or path.is_symlink() or not permitted(relative, source):
                continue
            try:
                if path.stat().st_size > MAX_BYTES:
                    warnings.append(f"{relative}: maior que 2 MB")
                    continue
                text = path.read_text(encoding="utf-8")
                found[relative] = (
                    digest(text),
                    path.stat().st_mtime_ns,
                    title(text, path.stem),
                    text,
                )
            except (OSError, UnicodeError):
                raise StudyError("Erro de leitura; o índice anterior foi preservado.")
    existing = {
        r["relative_path"]: r
        for r in rows(db, "SELECT * FROM notes WHERE source_id=?", (source_id,))
    }
    for relative, (hash_, mtime, name, text) in found.items():
        old = existing.get(relative)
        if not old:
            candidates = [
                n for p, n in existing.items() if p not in found and n["content_hash"] == hash_
            ]
            if len(candidates) == 1:
                old = candidates[0]
                db.execute("UPDATE notes SET relative_path=? WHERE id=?", (relative, old["id"]))
                existing.pop(old["relative_path"])
        if old:
            note_id = old["id"]
            if old["content_hash"] == hash_ and not old["missing_at"]:
                db.execute("UPDATE notes SET mtime_ns=? WHERE id=?", (mtime, note_id))
                continue
            db.execute(
                "UPDATE notes SET title=?,content_hash=?,mtime_ns=?,missing_at=NULL,indexed_at=CURRENT_TIMESTAMP WHERE id=?",
                (name, hash_, mtime, note_id),
            )
        else:
            note_id = db.execute(
                "INSERT INTO notes(source_id,relative_path,title,content_hash,mtime_ns) VALUES (?,?,?,?,?)",
                (source_id, relative, name, hash_, mtime),
            ).lastrowid
        changed += 1
        db.execute("INSERT INTO activity_events(event_type) VALUES ('note_indexed')")
    for relative, old in existing.items():
        if relative not in found:
            db.execute(
                "UPDATE notes SET missing_at=COALESCE(missing_at,CURRENT_TIMESTAMP) WHERE id=?",
                (old["id"],),
            )
    return {"indexed": len(found), "changed": changed, "warnings": warnings}


def extract_concepts(db):
    goal = db.execute("SELECT * FROM goals WHERE status='active'").fetchone()
    if not goal:
        return
    # Headings provide a transparent, locally derived candidate list for user review.
    for note in rows(
        db,
        "SELECT n.id FROM notes n JOIN sources s ON s.id=n.source_id WHERE s.enabled=1 AND n.missing_at IS NULL",
    ):
        meta, text, _ = read_note(db, note["id"])
        names = [meta["title"]] + re.findall(r"^#{2,3}\s+(.+)$", body(text), re.MULTILINE)[:12]
        db.execute(
            "DELETE FROM note_concepts WHERE note_id=? AND concept_id IN (SELECT id FROM concepts WHERE goal_id=?)",
            (note["id"], goal["id"]),
        )
        for name in dict.fromkeys(n.strip()[:160] for n in names if n.strip()):
            db.execute(
                "INSERT OR IGNORE INTO concepts(goal_id,name,description) VALUES (?,?,?)",
                (
                    goal["id"],
                    name,
                    "Candidato extraído de título Markdown; revise a relevância para o objetivo.",
                ),
            )
            concept = db.execute(
                "SELECT id FROM concepts WHERE goal_id=? AND name=? COLLATE NOCASE",
                (goal["id"], name),
            ).fetchone()[0]
            db.execute(
                "INSERT OR IGNORE INTO note_concepts VALUES (?,?)",
                (note["id"], concept),
            )
