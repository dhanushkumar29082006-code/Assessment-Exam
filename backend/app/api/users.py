from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
import csv
import io
from .. import models, schemas
from .deps import get_db, get_current_user, require_role

router = APIRouter()


@router.post("/students", response_model=schemas.Student)
def create_student(student: schemas.StudentCreate, db: Session = Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    s = models.Student(profile_id=student.profile_id, roll_number=student.roll_number)
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@router.get("/students/{student_id}")
def get_student(student_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    s = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Student not found")
    return s


@router.put("/students/{student_id}")
def update_student(student_id: str, payload: schemas.StudentCreate, db: Session = Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    s = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Student not found")
    s.roll_number = payload.roll_number or s.roll_number
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@router.delete("/students/{student_id}")
def delete_student(student_id: str, db: Session = Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    s = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Student not found")
    db.delete(s)
    db.commit()
    return {"deleted": True}


@router.post("/students/import_csv")
async def import_students_csv(file: UploadFile = File(...), db: Session = Depends(get_db), user=Depends(require_role("FACULTY_ADMIN"))):
    content = await file.read()
    s = io.StringIO(content.decode("utf-8"))
    reader = csv.DictReader(s)
    created = []
    for row in reader:
        # expected columns: supabase_id, email, full_name, role, roll_number
        profile = models.Profile(supabase_id=row.get("supabase_id"), email=row.get("email"), full_name=row.get("full_name"), role=row.get("role") or "STUDENT")
        db.add(profile)
        db.commit()
        db.refresh(profile)
        student = models.Student(profile_id=profile.id, roll_number=row.get("roll_number"))
        db.add(student)
        db.commit()
        db.refresh(student)
        created.append({"profile_id": str(profile.id), "student_id": str(student.id)})
    return {"created": created}
