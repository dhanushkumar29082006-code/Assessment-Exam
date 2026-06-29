from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from sqlalchemy import func
from ..api.deps import get_db, get_current_user, require_role
from .. import models, schemas
from ..services.demo_store import log_demo_violation, list_demo_violations

router = APIRouter()


def _student_key(user: dict) -> str:
    return str(user.get("sub") or user.get("email") or "student")


@router.post("/log")
def log_violation(payload: schemas.ProctoringLogRequest, db: Session = Depends(get_db), user=Depends(require_role("STUDENT"))):
    try:
        profile = db.query(models.Profile).filter(models.Profile.supabase_id == user.get("sub")).first()
        student = db.query(models.Student).filter(models.Student.profile_id == profile.id).first() if profile else None
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")
        log = models.ProctoringLog(student_id=student.id, exam_id=payload.exam_id, violation_type=payload.violation_type, severity=payload.severity, confidence_score=max(0, min(payload.confidence_score, 1)), metadata_json=payload.metadata or {}, extra_data=payload.metadata or {})
        db.add(log)
        db.commit()
        db.refresh(log)
        count = db.query(func.count(models.ProctoringLog.id)).filter(models.ProctoringLog.student_id == student.id, models.ProctoringLog.exam_id == payload.exam_id).scalar() or 0
        return {"ok": True, "log_id": str(log.id), "warning_count": int(count), "threshold_exceeded": int(count) >= 5}
    except OperationalError as exc:
        print(f"Database unavailable during proctoring log, using demo store: {exc}")
        result = log_demo_violation(_student_key(user), payload.exam_id, payload.violation_type, payload.severity, payload.metadata, payload.attempt_id, payload.confidence_score)
        return {"ok": True, "log_id": result["log"]["id"], "warning_count": result["warning_count"], "threshold_exceeded": result["threshold_exceeded"]}


@router.get("/reports")
def proctoring_reports(exam_id: str | None = None, db: Session = Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    try:
        query = db.query(models.ProctoringLog)
        if exam_id:
            query = query.filter(models.ProctoringLog.exam_id == exam_id)
        logs = query.all()
        total = len(logs)
        high = len([log for log in logs if log.severity == "high"])
        return {"total_violations": total, "student_risk_level": "High" if total >= 5 or high else "Medium" if total else "Low", "exam_integrity_score": max(100 - total * 5 - high * 5, 0), "violations": logs}
    except OperationalError as exc:
        print(f"Database unavailable for proctoring reports, using demo store: {exc}")
        logs = list_demo_violations(exam_id)
        high = len([log for log in logs if log.get("severity") == "high"])
        total = len(logs)
        return {"total_violations": total, "student_risk_level": "High" if total >= 5 or high else "Medium" if total else "Low", "exam_integrity_score": max(100 - total * 5 - high * 5, 0), "violations": logs}


@router.post("/screen")
def screen_event(payload: schemas.ProctoringLogRequest, db: Session = Depends(get_db), user=Depends(require_role("STUDENT"))):
    payload.violation_type = payload.violation_type or "Screen Event"
    return log_violation(payload, db, user)

