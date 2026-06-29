from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from sqlalchemy.sql import func
from .. import models, schemas
from .deps import get_db, require_role, get_current_user
from ..services.demo_store import list_demo_exams, start_demo_attempt, save_demo_answer, submit_demo_attempt, list_demo_results

router = APIRouter()


def _student_key(user: dict) -> str:
    return str(user.get("sub") or user.get("email") or "student")


def _internal_components_from_percentage(percentage: float) -> dict:
    exam_mark = round((percentage / 100) * 70, 2)
    attendance_mark = 20
    assignment_mark = 10
    return {
        "exam_mark": exam_mark,
        "attendance_mark": attendance_mark,
        "assignment_mark": assignment_mark,
        "internal_mark": round(exam_mark + attendance_mark + assignment_mark, 2),
    }


@router.get("/me")
def me(user=Depends(get_current_user)):
    return {"claims": user}


@router.get("/exams/active")
def list_active_exams(user=Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    try:
        exams = db.query(models.Exam).filter(models.Exam.published == True).all()
        return exams or list_demo_exams(only_published=True)
    except OperationalError as exc:
        print(f"Database unavailable for active exams, using demo store: {exc}")
        return list_demo_exams(only_published=True)


@router.post("/exams/{exam_id}/start")
def start_exam(exam_id: str, db: Session = Depends(get_db), user=Depends(require_role("STUDENT"))):
    try:
        sub = user.get("sub")
        profile = db.query(models.Profile).filter(models.Profile.supabase_id == sub).first()
        if not profile:
            raise HTTPException(status_code=404, detail="Profile not found")
        student = db.query(models.Student).filter(models.Student.profile_id == profile.id).first()
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")
        exam = db.query(models.Exam).filter(models.Exam.id == exam_id, models.Exam.published == True).first()
        if not exam:
            raise HTTPException(status_code=404, detail="Published exam not found")
        attempt = models.ExamAttempt(exam_id=exam_id, student_id=student.id)
        db.add(attempt)
        db.commit()
        db.refresh(attempt)
        return {"attempt_id": str(attempt.id), "started_at": attempt.started_at}
    except OperationalError as exc:
        print(f"Database unavailable during start exam, using demo store: {exc}")
        attempt = start_demo_attempt(exam_id, _student_key(user))
        return {"attempt_id": attempt["id"], "started_at": attempt["started_at"]}


@router.post("/exams/{exam_id}/answers")
def save_answer(exam_id: str, payload: schemas.SaveAnswerRequest, db: Session = Depends(get_db), user=Depends(require_role("STUDENT"))):
    if payload.selected_option.upper()[:1] not in {"A", "B", "C", "D"}:
        raise HTTPException(status_code=400, detail="selected_option must be A, B, C, or D")
    try:
        attempt = db.query(models.ExamAttempt).filter(models.ExamAttempt.id == payload.attempt_id, models.ExamAttempt.exam_id == exam_id).first()
        if not attempt or attempt.submitted_at:
            raise HTTPException(status_code=404, detail="Active attempt not found")
        existing = db.query(models.StudentAnswer).filter(models.StudentAnswer.attempt_id == payload.attempt_id, models.StudentAnswer.question_id == payload.question_id).first()
        if not existing:
            existing = models.StudentAnswer(attempt_id=payload.attempt_id, question_id=payload.question_id, selected_option=payload.selected_option.upper()[:1], is_correct=None)
        else:
            existing.selected_option = payload.selected_option.upper()[:1]
            existing.is_correct = None
        db.add(existing)
        db.commit()
        return {"saved": True}
    except OperationalError as exc:
        print(f"Database unavailable during answer autosave, using demo store: {exc}")
        save_demo_answer(payload.attempt_id, payload.question_id, payload.selected_option)
        return {"saved": True}


@router.post("/exams/{exam_id}/submit")
def submit_exam(exam_id: str, payload: schemas.SubmitExamRequest, db: Session = Depends(get_db), user=Depends(require_role("STUDENT"))):
    try:
        sub = user.get("sub")
        profile = db.query(models.Profile).filter(models.Profile.supabase_id == sub).first()
        student = db.query(models.Student).filter(models.Student.profile_id == profile.id).first() if profile else None
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")
        exam = db.query(models.Exam).filter(models.Exam.id == exam_id).first()
        questions = db.query(models.Question).filter(models.Question.exam_id == exam_id).all()
        answers = {str(a.question_id): a for a in db.query(models.StudentAnswer).filter(models.StudentAnswer.attempt_id == payload.attempt_id).all()}
        correct_count = 0
        for question in questions:
            answer = answers.get(str(question.id))
            is_correct = bool(answer and answer.selected_option == question.correct_option)
            if answer:
                answer.is_correct = is_correct
                db.add(answer)
            if is_correct:
                correct_count += 1
        total = len(questions)
        marks_per_q = float(exam.marks_per_question or 1)
        score = correct_count * marks_per_q
        max_score = total * marks_per_q
        percentage = (score / max_score * 100) if max_score else 0
        attempt = db.query(models.ExamAttempt).filter(models.ExamAttempt.id == payload.attempt_id).first()
        attempt.score = score
        attempt.submitted_at = func.now()
        db.add(attempt)
        result = models.Result(exam_id=exam.id, student_id=student.id, attempt_id=attempt.id, score=score, percentage=percentage, status="completed")
        db.add(result)
        db.commit()
        db.refresh(result)
        components = _internal_components_from_percentage(percentage)
        mark = models.InternalMark(student_id=student.id, exam_id=exam.id, result_id=result.id, **components)
        db.add(mark)
        db.commit()
        db.refresh(mark)
        rank = (db.query(func.count(models.Result.id)).filter(models.Result.exam_id == exam.id, models.Result.percentage > percentage).scalar() or 0) + 1
        return {"score": score, "percentage": round(percentage, 2), "correct": correct_count, "wrong": max(total - correct_count, 0), "total": total, "internal_mark": float(mark.internal_mark), "exam_mark": float(mark.exam_mark), "attendance_mark": float(mark.attendance_mark), "assignment_mark": float(mark.assignment_mark), "rank": int(rank), "result_id": str(result.id)}
    except OperationalError as exc:
        print(f"Database unavailable during submit exam, using demo store: {exc}")
        outcome = submit_demo_attempt(exam_id, payload.attempt_id, _student_key(user))
        result = outcome["result"]
        mark = outcome["internal_mark"]
        return {"score": result["score"], "percentage": result["percentage"], "correct": outcome["correct"], "wrong": outcome["wrong"], "total": outcome["total"], "internal_mark": mark["internal_mark"], "exam_mark": mark.get("exam_mark"), "attendance_mark": mark.get("attendance_mark"), "assignment_mark": mark.get("assignment_mark"), "rank": outcome.get("rank", 1), "result_id": result["id"]}


@router.get("/results")
def my_results(user=Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    try:
        sub = user.get("sub")
        profile = db.query(models.Profile).filter(models.Profile.supabase_id == sub).first()
        student = db.query(models.Student).filter(models.Student.profile_id == profile.id).first() if profile else None
        if not student:
            return list_demo_results(_student_key(user))
        rows = db.query(models.Result, models.Exam, models.InternalMark).join(models.Exam, models.Result.exam_id == models.Exam.id).outerjoin(models.InternalMark, models.InternalMark.result_id == models.Result.id).filter(models.Result.student_id == student.id).all()
        return [{"result_id": str(result.id), "exam_id": str(exam.id), "exam_name": exam.name, "score": float(result.score), "percentage": float(result.percentage), "internal_mark": float(mark.internal_mark) if mark else None, "exam_mark": float(mark.exam_mark) if mark else None, "attendance_mark": float(mark.attendance_mark) if mark else None, "assignment_mark": float(mark.assignment_mark) if mark else None, "status": result.status, "created_at": result.created_at} for result, exam, mark in rows]
    except OperationalError as exc:
        print(f"Database unavailable for results, using demo store: {exc}")
        return list_demo_results(_student_key(user))


@router.get("/attempts/{attempt_id}")
def get_attempt(attempt_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    attempt = db.query(models.ExamAttempt).filter(models.ExamAttempt.id == attempt_id).first()
    if not attempt:
        raise HTTPException(status_code=404, detail="Attempt not found")
    answers = db.query(models.StudentAnswer).filter(models.StudentAnswer.attempt_id == attempt_id).all()
    return {"attempt": attempt, "answers": answers}
