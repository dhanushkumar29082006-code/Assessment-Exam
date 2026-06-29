from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session
from .. import models, schemas
from .deps import get_db, require_role
from ..services.ai_service import ai_service
from ..services.demo_store import (
    add_demo_questions,
    delete_demo_question,
    get_demo_document,
    get_demo_exam,
    list_demo_question_banks,
    publish_demo_exam,
    update_demo_question,
)

router = APIRouter()


def _question_payload(question: models.Question) -> dict:
    return {
        "id": str(question.id),
        "exam_id": str(question.exam_id),
        "text": question.text,
        "option_a": question.option_a,
        "option_b": question.option_b,
        "option_c": question.option_c,
        "option_d": question.option_d,
        "correct_option": question.correct_option,
        "difficulty": question.difficulty,
        "question_type": question.question_type,
        "created_at": question.created_at,
    }


@router.get("/question-banks")
def question_banks(db: Session = Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    try:
        exams = db.query(models.Exam).order_by(models.Exam.created_at.desc()).all()
        if not exams:
            return list_demo_question_banks()
        banks = []
        for exam in exams:
            questions = db.query(models.Question).filter(models.Question.exam_id == exam.id).all()
            subject_name = exam.subject.name if getattr(exam, "subject", None) else "General"
            banks.append({
                "exam_id": str(exam.id),
                "exam_name": exam.name,
                "subject_name": subject_name,
                "created_at": exam.created_at,
                "published": bool(exam.published),
                "question_count": len(questions),
                "questions": [_question_payload(question) for question in questions],
            })
        return banks
    except OperationalError as exc:
        print(f"Database unavailable for question banks, using demo store: {exc}")
        return list_demo_question_banks()


@router.post("/exams/{exam_id}/generate_questions")
def generate_questions_for_exam(exam_id: str, document_id: str = None, db: Session = Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    demo_exam = get_demo_exam(exam_id)
    if demo_exam:
        if not document_id:
            raise HTTPException(status_code=400, detail="document_id required")
        demo_doc = get_demo_document(document_id)
        if not demo_doc:
            raise HTTPException(status_code=404, detail="Document not found")
        generated = ai_service.generate_mcq_from_text(demo_doc.get("content") or "", num_questions=demo_exam.get("num_questions") or 10)
        questions = add_demo_questions(exam_id, generated)
        return {"created_question_ids": [q["id"] for q in questions], "questions": questions}

    try:
        exam = db.query(models.Exam).filter(models.Exam.id == exam_id).first()
        if not exam:
            raise HTTPException(status_code=404, detail="Exam not found")
        if not document_id:
            raise HTTPException(status_code=400, detail="document_id required")
        doc = db.query(models.Document).filter(models.Document.id == document_id).first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        generated = ai_service.generate_mcq_from_text(doc.content, num_questions=exam.num_questions)
        created = []
        for raw in generated:
            question = models.Question(
                exam_id=exam.id,
                text=raw.get("question") or raw.get("text") or raw.get("raw"),
                option_a=raw.get("option_a"),
                option_b=raw.get("option_b"),
                option_c=raw.get("option_c"),
                option_d=raw.get("option_d"),
                correct_option=raw.get("answer") or raw.get("correct_option"),
                difficulty=raw.get("difficulty"),
                question_type=raw.get("question_type"),
            )
            db.add(question)
            db.commit()
            db.refresh(question)
            created.append(str(question.id))
        return {"created_question_ids": created}
    except OperationalError as exc:
        print(f"Database unavailable during faculty question generation: {exc}")
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Question generation save failed: {exc}") from exc


@router.post("/exams/{exam_id}/publish")
def publish_exam(exam_id: str, db: Session = Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    if publish_demo_exam(exam_id):
        return {"published": True, "exam_id": exam_id}
    try:
        exam = db.query(models.Exam).filter(models.Exam.id == exam_id).first()
        if not exam:
            raise HTTPException(status_code=404, detail="Exam not found")
        exam.published = True
        db.add(exam)
        db.commit()
        return {"published": True, "exam_id": exam_id}
    except OperationalError as exc:
        print(f"Database unavailable during faculty publish: {exc}")
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc


@router.put("/questions/{question_id}")
def edit_question(question_id: str, payload: schemas.FacultyQuestionUpdate, db: Session = Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    demo_question = update_demo_question(question_id, payload.model_dump(exclude_none=True))
    if demo_question:
        return {"question_id": demo_question["id"], "question": demo_question}
    try:
        q = db.query(models.Question).filter(models.Question.id == question_id).first()
        if not q:
            raise HTTPException(status_code=404, detail="Question not found")
        updates = payload.model_dump(exclude_none=True)
        for key, value in updates.items():
            if key == "correct_option":
                value = value.upper()[:1]
                if value not in {"A", "B", "C", "D"}:
                    raise HTTPException(status_code=400, detail="correct_option must be A, B, C, or D")
            setattr(q, key, value)
        db.add(q)
        db.commit()
        db.refresh(q)
        return {"question_id": str(q.id), "question": _question_payload(q)}
    except OperationalError as exc:
        print(f"Database unavailable during question edit: {exc}")
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc


@router.delete("/questions/{question_id}")
def delete_question(question_id: str, db: Session = Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    if delete_demo_question(question_id):
        return {"deleted": True}
    try:
        q = db.query(models.Question).filter(models.Question.id == question_id).first()
        if not q:
            raise HTTPException(status_code=404, detail="Question not found")
        db.delete(q)
        db.commit()
        return {"deleted": True}
    except OperationalError as exc:
        print(f"Database unavailable during question delete: {exc}")
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc


@router.post("/questions/{question_id}/regenerate")
def regenerate_question(question_id: str, document_id: str = None, db: Session = Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    try:
        q = db.query(models.Question).filter(models.Question.id == question_id).first()
        if not q:
            raise HTTPException(status_code=404, detail="Question not found")
        if not document_id:
            raise HTTPException(status_code=400, detail="document_id required")
        doc = db.query(models.Document).filter(models.Document.id == document_id).first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        generated = ai_service.generate_mcq_from_text(doc.content, num_questions=1)
        if not generated:
            raise HTTPException(status_code=500, detail="AI generation failed")
        newq = generated[0]
        q.text = newq.get("question") or q.text
        q.option_a = newq.get("option_a") or q.option_a
        q.option_b = newq.get("option_b") or q.option_b
        q.option_c = newq.get("option_c") or q.option_c
        q.option_d = newq.get("option_d") or q.option_d
        q.correct_option = newq.get("answer") or q.correct_option
        q.difficulty = newq.get("difficulty") or q.difficulty
        q.question_type = newq.get("question_type") or q.question_type
        db.add(q)
        db.commit()
        db.refresh(q)
        return {"question_id": str(q.id), "question": _question_payload(q)}
    except OperationalError as exc:
        print(f"Database unavailable during question regenerate: {exc}")
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc


@router.post("/create")
def create_faculty(supabase_id: str, email: str, full_name: str, db: Session = Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    profile = models.Profile(supabase_id=supabase_id, email=email, full_name=full_name, role="FACULTY_ADMIN")
    db.add(profile)
    db.commit()
    db.refresh(profile)
    fac = models.Faculty(profile_id=profile.id)
    db.add(fac)
    db.commit()
    db.refresh(fac)
    return {"faculty_id": fac.id}


@router.get("/{faculty_id}")
def get_faculty(faculty_id: str, db: Session = Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    f = db.query(models.Faculty).filter(models.Faculty.id == faculty_id).first()
    if not f:
        raise HTTPException(status_code=404, detail="Faculty not found")
    return f


@router.put("/{faculty_id}")
def update_faculty(faculty_id: str, email: str = None, full_name: str = None, db: Session = Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    f = db.query(models.Faculty).filter(models.Faculty.id == faculty_id).first()
    if not f:
        raise HTTPException(status_code=404, detail="Faculty not found")
    profile = db.query(models.Profile).filter(models.Profile.id == f.profile_id).first()
    if email:
        profile.email = email
    if full_name:
        profile.full_name = full_name
    db.add(profile)
    db.commit()
    return {"ok": True}


@router.delete("/{faculty_id}")
def delete_faculty(faculty_id: str, db: Session = Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    f = db.query(models.Faculty).filter(models.Faculty.id == faculty_id).first()
    if not f:
        raise HTTPException(status_code=404, detail="Faculty not found")
    db.delete(f)
    db.commit()
    return {"deleted": True}
