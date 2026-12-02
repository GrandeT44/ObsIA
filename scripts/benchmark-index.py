"""Synthetic read-only indexing benchmark, isolated from real user data."""

import hashlib
import json
import sys
import tempfile
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.connectors.markdown import index_source
from app.storage.database import Database

with tempfile.TemporaryDirectory(prefix="obsia-benchmark-") as temporary:
    root = Path(temporary)
    vault = root / "vault"
    vault.mkdir()
    for i in range(1000):
        (vault / f"nota-{i}.md").write_text(
            f"# Conceito {i}\n\n" + ("Material de estudo para medir a leitura local.\n" * 20),
            encoding="utf-8",
        )
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in vault.iterdir()}
    db = Database(root / "study.sqlite3")
    with db.connect() as c:
        sid = c.execute(
            "INSERT INTO sources(name,root_path) VALUES (?,?)", ("Benchmark", str(vault))
        ).lastrowid
    durations = []
    for _ in range(2):
        start = perf_counter()
        with db.connect() as c:
            result = index_source(c, sid)
        durations.append(round(perf_counter() - start, 4))
    assert before == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in vault.iterdir()}
    assert result["changed"] == 0
    print(
        json.dumps(
            {
                "notes": 1000,
                "initial_seconds": durations[0],
                "repeat_seconds": durations[1],
                "hashes_preserved": True,
            }
        )
    )
