import pytest
from app.connectors.markdown import extract_concepts, index_source
from app.storage.database import Database, put_setting


@pytest.fixture
def study(tmp_path):
    vault = tmp_path / "vault"
    vault.mkdir()
    for i in range(20):
        (vault / f"note-{i}.md").write_text(
            f"---\ntitle: Conceito {i}\n---\n# Conceito {i}\n\nO mecanismo número {i} estabelece uma regra específica de comunicação entre os componentes.\n## Aplicação {i}\nUma aplicação depende das condições descritas neste material.\n",
            encoding="utf-8",
        )
    db = Database(tmp_path / "data.sqlite3")
    with db.connect() as conn:
        sid = conn.execute(
            "INSERT INTO sources(name,root_path) VALUES (?,?)", ("Vault", str(vault))
        ).lastrowid
        conn.execute("INSERT INTO goals(title) VALUES ('Entender mecanismos')")
        index_source(conn, sid)
        extract_concepts(conn)
        put_setting(
            conn,
            "provider",
            {
                "consent": True,
                "model": "fake",
                "base_url": "https://example.test/v1",
                "max_attempts": 2,
            },
        )
    return db, vault, sid


class FakeProvider:
    calls = 0

    def __init__(self, config):
        pass

    def request(self, system, payload):
        type(self).calls += 1
        if "exam" in payload:
            return {"approved": [True] * 10}
        questions = []
        for i, note in enumerate(payload["notes"][:10]):
            cid = next(c["id"] for c in payload["concepts"] if note["id"] in c["note_ids"])
            # Distinct scenarios avoid intentionally rejecting duplicates in test fixtures.
            scenarios = [
                "Um roteador inicia uma conexão",
                "Uma oficina recebe uma solicitação",
                "Durante uma migração de arquivos",
                "Uma equipe diagnostica um equipamento",
                "Ao configurar um serviço de nomes",
                "Uma pesquisa compara resultados",
                "O servidor atende uma nova estação",
                "Um aluno revisa a arquitetura",
                "Após uma falha de energia",
                "Um aplicativo recupera uma sessão",
            ]
            questions.append(
                {
                    "type": "single_select",
                    "stem": scenarios[i] + f": qual regra do mecanismo {i} deve ser aplicada?",
                    "difficulty": "introductory",
                    "concepts": [cid],
                    "options": [
                        {"key": k, "text": f"Alternativa {k} para o mecanismo {i}"} for k in "ABCD"
                    ],
                    "correct_key": "B",
                    "explanation": "A alternativa B está de acordo com a regra indicada no trecho fornecido.",
                    "source_note_ids": [note["id"]],
                    "evidence": {str(note["id"]): note["excerpt"][:100]},
                }
            )
        return {"questions": questions}
