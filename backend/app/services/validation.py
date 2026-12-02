import re
from difflib import SequenceMatcher
from typing import Literal

from app.domain.errors import StudyError
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Option(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    key: Literal["A", "B", "C", "D"]
    text: str = Field(min_length=1, max_length=1500)


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    type: Literal["single_select"]
    stem: str = Field(min_length=15, max_length=2500)
    difficulty: Literal["introductory", "intermediate", "advanced"]
    concepts: list[int] = Field(min_length=1, max_length=6)
    options: list[Option] = Field(min_length=4, max_length=4)
    correct_key: Literal["A", "B", "C", "D"]
    explanation: str = Field(min_length=20, max_length=3000)
    source_note_ids: list[int] = Field(min_length=1, max_length=6)
    evidence: dict[str, str]


class Exam(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    questions: list[Question] = Field(min_length=10, max_length=10)


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    approved: list[bool] = Field(min_length=10, max_length=10)


def normalized(value):
    return re.sub(r"\W+", " ", value.casefold()).strip()


def validate_exam(raw, notes, concepts, recent):
    try:
        exam = Exam.model_validate(raw)
    except ValidationError:
        raise StudyError(
            "O provedor devolveu questões fora do contrato esperado. Tente novamente.",
            502,
        )
    stems = list(recent)
    for q in exam.questions:
        if (
            {o.key for o in q.options} != set("ABCD")
            or len({normalized(o.text) for o in q.options}) != 4
            or any(not o.text.strip() for o in q.options)
        ):
            raise StudyError("Alternativas vazias ou repetidas; prova rejeitada.", 502)
        if not set(q.source_note_ids) <= notes.keys() or not set(q.concepts) <= concepts.keys():
            raise StudyError("Questão sem proveniência autorizada; prova rejeitada.", 502)
        for cid in q.concepts:
            if not set(concepts[cid]["note_ids"]) & set(q.source_note_ids):
                raise StudyError("Conceito não sustentado pelas fontes da questão.", 502)
        for nid in q.source_note_ids:
            excerpt = q.evidence.get(str(nid), "")
            if len(excerpt.strip()) < 15 or excerpt not in notes[nid]["excerpt"]:
                raise StudyError("Evidência não encontrada no trecho autorizado.", 502)
        norm = normalized(q.stem)
        if any(SequenceMatcher(None, norm, normalized(s)).ratio() > 0.86 for s in stems):
            raise StudyError("Questões repetidas; prova rejeitada.", 502)
        words = norm.split()
        if any(
            " ".join(words[i : i + 35]) in normalized(n["excerpt"])
            for n in notes.values()
            for i in range(max(0, len(words) - 34))
        ):
            raise StudyError("Questão reproduz trecho extenso da fonte.", 502)
        stems.append(q.stem)
    return exam
