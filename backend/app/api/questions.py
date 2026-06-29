from pydantic import BaseModel
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session

from .. import models
from .deps import get_db, require_role
from ..services.ai_service import ai_service
from ..services.demo_store import add_demo_questions, get_demo_document, get_demo_exam

router = APIRouter()


class GenerateQuestionsRequest(BaseModel):
    document_id: Optional[str] = None
    exam_id: Optional[str] = None
    text: Optional[str] = None
    num_questions: int = 10


@router.post("/generate")
def generate_questions(payload: GenerateQuestionsRequest, user=Depends(require_role("FACULTY_ADMIN")), db: Session = Depends(get_db)):
    print(f"POST /api/questions/generate hit: exam_id={payload.exam_id!r}, document_id={payload.document_id!r}")
    source_text = payload.text

    demo_exam = get_demo_exam(payload.exam_id) if payload.exam_id else None
    if payload.document_id and not source_text:
        demo_doc = get_demo_document(payload.document_id)
        if demo_doc:
            source_text = demo_doc.get("content")

    try:
        exam = None
        if payload.exam_id and not demo_exam:
            exam = db.query(models.Exam).filter(models.Exam.id == payload.exam_id).first()
            if not exam:
                raise HTTPException(status_code=404, detail="Exam not found")
        if payload.document_id and not source_text:
            document = db.query(models.Document).filter(models.Document.id == payload.document_id).first()
            if not document:
                raise HTTPException(status_code=404, detail="Document not found")
            source_text = document.content
    except OperationalError as exc:
        print(f"Database unavailable during question generation lookup: {exc}")

    if not source_text:
        raise HTTPException(status_code=400, detail="Provide document_id with extracted content or text")

    generated = ai_service.generate_mcq_from_text(source_text, payload.num_questions)
    if not generated:
        raise HTTPException(status_code=500, detail="AI question generation returned no questions")

    if demo_exam:
        questions = add_demo_questions(payload.exam_id, generated)
        return {"created_question_ids": [q["id"] for q in questions], "questions": questions}

    if payload.exam_id:
        try:
            created = []
            for raw in generated:
                question = models.Question(
                    exam_id=payload.exam_id,
                    text=raw["question"],
                    option_a=raw["option_a"],
                    option_b=raw["option_b"],
                    option_c=raw["option_c"],
                    option_d=raw["option_d"],
                    correct_option=raw["answer"],
                    difficulty=raw["difficulty"],
                    question_type=raw["question_type"],
                )
                db.add(question)
                db.commit()
                db.refresh(question)
                created.append(str(question.id))
            return {"created_question_ids": created}
        except OperationalError as exc:
            print(f"Database unavailable while saving generated questions: {exc}")
            raise HTTPException(status_code=503, detail="Database is unavailable while saving generated questions") from exc
        except SQLAlchemyError as exc:
            db.rollback()
            raise HTTPException(status_code=500, detail=f"Question save failed: {exc}") from exc

    return {"questions": generated}

