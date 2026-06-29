from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from .. import models, schemas
from .deps import get_db, get_current_user, require_role
from ..services.demo_store import create_demo_exam, get_demo_exam, list_demo_exams, publish_demo_exam, sanitize_question

router = APIRouter()


def _is_demo_user(user: dict) -> bool:
    return str(user.get("email", "")).endswith("@demo.local") or str(user.get("sub", "")) in {"faculty"}


def _role(user: dict) -> str | None:
    return user.get("role") or user.get("user_metadata", {}).get("role") or user.get("app_metadata", {}).get("role")


def _student_exam_payload(exam: dict) -> dict:
    return {
        "id": exam["id"],
        "name": exam["name"],
        "duration_minutes": exam["duration_minutes"],
        "num_questions": exam["num_questions"],
        "marks_per_question": exam["marks_per_question"],
        "total_marks": exam["total_marks"],
        "published": exam.get("published", False),
        "questions": [sanitize_question(question) for question in exam.get("questions", [])],
    }


def _db_student_question(question: models.Question) -> dict:
    return {
        "question_id": str(question.id),
        "question_text": question.text,
        "option_a": question.option_a,
        "option_b": question.option_b,
        "option_c": question.option_c,
        "option_d": question.option_d,
    }


@router.post("/")
def create_exam(payload: schemas.ExamCreate, user=Depends(require_role("FACULTY_ADMIN")), db: Session = Depends(get_db)):
    if _is_demo_user(user):
        exam = create_demo_exam({**payload.model_dump(), "published": False})
        return {"exam_id": exam["id"], "exam": exam}
    try:
        profile = db.query(models.Profile).filter(models.Profile.supabase_id == user.get("sub")).first()
        if not profile:
            profile = models.Profile(supabase_id=user.get("sub"), email=user.get("email"), full_name=user.get("name") or user.get("email"), role="FACULTY_ADMIN")
            db.add(profile)
            db.commit()
            db.refresh(profile)
        faculty = db.query(models.Faculty).filter(models.Faculty.profile_id == profile.id).first()
        if not faculty:
            faculty = models.Faculty(profile_id=profile.id)
            db.add(faculty)
            db.commit()
            db.refresh(faculty)
        subject = db.query(models.Subject).filter(models.Subject.id == payload.subject_id).first() if payload.subject_id else None
        if not subject:
            subject = models.Subject(name=payload.subject_name or "General", code="GEN", faculty_id=faculty.id)
            db.add(subject)
            db.commit()
            db.refresh(subject)
        exam = models.Exam(name=payload.name, subject_id=subject.id, faculty_id=faculty.id, duration_minutes=payload.duration_minutes, num_questions=payload.num_questions, marks_per_question=payload.marks_per_question, total_marks=payload.total_marks, internal_weightage=payload.internal_weightage, published=False)
        db.add(exam)
        db.commit()
        db.refresh(exam)
        return {"exam_id": str(exam.id), "exam": exam}
    except OperationalError as exc:
        print(f"Database unavailable during exam create, using demo store: {exc}")
        exam = create_demo_exam({**payload.model_dump(), "published": False})
        return {"exam_id": exam["id"], "exam": exam, "metadata_saved": False}


@router.get("/{exam_id}")
def get_exam(exam_id: str, user=Depends(get_current_user), db: Session = Depends(get_db)):
    demo_exam = get_demo_exam(exam_id)
    if demo_exam:
        return _student_exam_payload(demo_exam) if _role(user) == "STUDENT" else demo_exam
    try:
        exam = db.query(models.Exam).filter(models.Exam.id == exam_id).first()
        if not exam:
            raise HTTPException(status_code=404, detail="Exam not found")
        questions = db.query(models.Question).filter(models.Question.exam_id == exam.id).all()
        if _role(user) == "STUDENT":
            if not exam.published:
                raise HTTPException(status_code=403, detail="Exam is not published")
            return {"id": str(exam.id), "name": exam.name, "duration_minutes": exam.duration_minutes, "num_questions": exam.num_questions, "marks_per_question": float(exam.marks_per_question), "total_marks": float(exam.total_marks), "published": exam.published, "questions": [_db_student_question(question) for question in questions]}
        return {"exam": exam, "questions": questions}
    except OperationalError as exc:
        print(f"Database unavailable during exam fetch: {exc}")
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc


@router.get("/")
def list_exams(user=Depends(get_current_user), db: Session = Depends(get_db)):
    if _is_demo_user(user):
        return list_demo_exams()
    try:
        return db.query(models.Exam).all()
    except OperationalError:
        return list_demo_exams()


@router.post("/{exam_id}/publish")
def publish_exam(exam_id: str, user=Depends(require_role("FACULTY_ADMIN")), db: Session = Depends(get_db)):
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
        print(f"Database unavailable during publish: {exc}")
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc


@router.put("/{exam_id}")
def update_exam(exam_id: str, payload: schemas.ExamCreate, db=Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    exam = db.query(models.Exam).filter(models.Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    exam.name = payload.name or exam.name
    exam.subject_id = payload.subject_id or exam.subject_id
    exam.duration_minutes = payload.duration_minutes or exam.duration_minutes
    exam.num_questions = payload.num_questions or exam.num_questions
    exam.marks_per_question = payload.marks_per_question or exam.marks_per_question
    exam.total_marks = payload.total_marks or exam.total_marks
    exam.internal_weightage = payload.internal_weightage or exam.internal_weightage
    db.add(exam)
    db.commit()
    db.refresh(exam)
    return {"exam_id": exam.id}


@router.delete("/{exam_id}")
def delete_exam(exam_id: str, db=Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    exam = db.query(models.Exam).filter(models.Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    db.delete(exam)
    db.commit()
    return {"deleted": True}
