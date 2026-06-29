from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from sqlalchemy import func
from ..api.deps import get_db, get_current_user
from .. import models
from ..services.demo_store import demo_analytics_summary, list_demo_questions

router = APIRouter()


@router.get("/summary")
def analytics_summary(db: Session = Depends(get_db), user=Depends(get_current_user)):
    try:
        exams = db.query(models.Exam).all()
        data = []
        for exam in exams:
            agg = db.query(
                func.max(models.ExamAttempt.score),
                func.min(models.ExamAttempt.score),
                func.avg(models.ExamAttempt.score),
            ).filter(models.ExamAttempt.exam_id == exam.id).one()
            viol_count = db.query(func.count(models.ProctoringLog.id)).filter(models.ProctoringLog.exam_id == exam.id).scalar()
            result_count = db.query(func.count(models.Result.id)).filter(models.Result.exam_id == exam.id).scalar() or 0
            pass_count = db.query(func.count(models.Result.id)).filter(models.Result.exam_id == exam.id, models.Result.percentage >= 50).scalar() or 0
            internal_avg = db.query(func.avg(models.InternalMark.internal_mark)).filter(models.InternalMark.exam_id == exam.id).scalar()
            top_rows = db.query(models.Result).filter(models.Result.exam_id == exam.id).order_by(models.Result.percentage.desc()).limit(5).all()
            data.append({
                "exam_id": str(exam.id),
                "exam_name": exam.name,
                "max_score": float(agg[0]) if agg[0] is not None else None,
                "min_score": float(agg[1]) if agg[1] is not None else None,
                "avg_score": float(agg[2]) if agg[2] is not None else None,
                "violation_count": int(viol_count or 0),
                "pass_percentage": round((int(pass_count) / int(result_count) * 100), 2) if result_count else None,
                "internal_mark_average": float(internal_avg) if internal_avg is not None else None,
                "top_students": [{"student_id": str(row.student_id), "percentage": float(row.percentage), "score": float(row.score)} for row in top_rows],
            })
        return {"exams": data}
    except OperationalError as exc:
        print(f"Database unavailable for analytics summary, using demo store: {exc}")
        return demo_analytics_summary()


@router.get("/question-stats/{exam_id}")
def question_stats(exam_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    try:
        questions = db.query(models.Question).filter(models.Question.exam_id == exam_id).all()
        if not questions:
            demo_questions = list_demo_questions(exam_id)
            if demo_questions:
                return {"questions": [{"question_id": q["id"], "total": 0, "correct": 0, "percent_correct": None} for q in demo_questions]}
            raise HTTPException(status_code=404, detail="No questions for exam")
        out = []
        for question in questions:
            total = db.query(func.count(models.StudentAnswer.id)).filter(models.StudentAnswer.question_id == question.id).scalar() or 0
            correct = db.query(func.count(models.StudentAnswer.id)).filter(models.StudentAnswer.question_id == question.id, models.StudentAnswer.is_correct == True).scalar() or 0
            pct = (correct / total * 100) if total > 0 else None
            out.append({"question_id": str(question.id), "total": int(total), "correct": int(correct), "percent_correct": pct})
        return {"questions": out}
    except OperationalError as exc:
        print(f"Database unavailable for question stats, using demo store: {exc}")
        demo_questions = list_demo_questions(exam_id)
        if not demo_questions:
            raise HTTPException(status_code=404, detail="No questions for exam") from exc
        return {"questions": [{"question_id": q["id"], "total": 0, "correct": 0, "percent_correct": None} for q in demo_questions]}
