from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session
try:
    from storage3.exceptions import StorageApiError
except Exception:
    StorageApiError = Exception
from ..api.deps import get_db, require_role
from ..core.config import settings
from ..services.ai_service import ai_service
from ..services.demo_store import create_demo_document_exam
from ..services.supabase_client import SupabaseClient
from ..services.pdf_processor import extract_text_from_file
from .. import models

router = APIRouter()
sb = SupabaseClient()


def _is_demo_user(user: dict) -> bool:
    return str(user.get("sub", "")) in {"faculty"} or str(user.get("email", "")).endswith("@demo.local")


def _ensure_profile_faculty_subject(db: Session, user: dict):
    profile = db.query(models.Profile).filter(models.Profile.supabase_id == user.get("sub")).first()
    if not profile:
        profile = models.Profile(
            supabase_id=user.get("sub"),
            email=user.get("email"),
            full_name=user.get("name") or user.get("email"),
            role="FACULTY_ADMIN",
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)

    faculty = db.query(models.Faculty).filter(models.Faculty.profile_id == profile.id).first()
    if not faculty:
        faculty = models.Faculty(profile_id=profile.id, employee_id=str(user.get("sub") or "faculty"))
        db.add(faculty)
        db.commit()
        db.refresh(faculty)

    subject = db.query(models.Subject).filter(models.Subject.faculty_id == faculty.id, models.Subject.name == "Uploaded Document").first()
    if not subject:
        subject = models.Subject(name="Uploaded Document", code="UPLOAD", faculty_id=faculty.id)
        db.add(subject)
        db.commit()
        db.refresh(subject)

    return profile, faculty, subject


@router.post("/upload")
async def upload_document(file: UploadFile = File(...), user=Depends(require_role("FACULTY_ADMIN")), db: Session = Depends(get_db)):
    print(f"POST /api/documents/upload hit: filename={file.filename!r}, content_type={file.content_type!r}, user={user.get('sub')!r}")
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing uploaded file name")
    if not file.filename.lower().endswith((".pdf", ".docx", ".txt")):
        raise HTTPException(status_code=400, detail="Only PDF/DOCX/TXT allowed")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    path = f"documents/{file.filename}"
    text = extract_text_from_file(file.filename, content)
    if not text and file.filename.lower().endswith(".txt"):
        text = content.decode("utf-8", errors="ignore")
    if not text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text from uploaded document")

    storage_saved = True
    storage_error = None
    try:
        sb.upload_file(path, content, settings.SUPABASE_STORAGE_BUCKET)
        print(f"Supabase storage upload ok: bucket={settings.SUPABASE_STORAGE_BUCKET!r}, path={path!r}")
    except (StorageApiError, Exception) as exc:
        storage_saved = False
        storage_error = str(getattr(exc, "message", None) or exc)
        print(f"Supabase storage upload failed: {storage_error}")
        if not _is_demo_user(user):
            raise HTTPException(status_code=502, detail=f"Supabase storage upload failed: {storage_error}") from exc

    generated = ai_service.generate_mcq_from_text(text, num_questions=10)
    if not generated:
        raise HTTPException(status_code=500, detail="AI question generation returned no questions")
    print(f"Generated {len(generated)} questions from uploaded document")

    if _is_demo_user(user):
        result = create_demo_document_exam(file.filename, path, text, user.get("sub") or "faculty", generated)
        return {
            "uploaded": True,
            "storage_saved": storage_saved,
            "storage_error": storage_error,
            "metadata_saved": True,
            "document_id": result["document"]["id"],
            "exam_id": result["exam"]["id"],
            "published": result["exam"]["published"],
            "question_count": len(result["questions"]),
            "path": path,
            "text_preview": text[:400],
        }

    try:
        profile, faculty, subject = _ensure_profile_faculty_subject(db, user)
        doc_obj = models.Document(filename=file.filename, supabase_path=path, uploaded_by=profile.id, content=text)
        db.add(doc_obj)
        db.commit()
        db.refresh(doc_obj)

        exam = models.Exam(
            name=f"Exam from {file.filename}",
            subject_id=subject.id,
            faculty_id=faculty.id,
            duration_minutes=30,
            num_questions=len(generated),
            marks_per_question=1,
            total_marks=len(generated),
            internal_weightage=40,
            published=True,
        )
        db.add(exam)
        db.commit()
        db.refresh(exam)

        for raw in generated:
            db.add(models.Question(
                exam_id=exam.id,
                text=raw["question"],
                option_a=raw["option_a"],
                option_b=raw["option_b"],
                option_c=raw["option_c"],
                option_d=raw["option_d"],
                correct_option=raw["answer"],
                difficulty=raw["difficulty"],
                question_type=raw["question_type"],
            ))
        db.commit()
    except OperationalError as exc:
        db.rollback()
        print(f"Database connection failed while saving document metadata: {exc}")
        fallback = create_demo_document_exam(file.filename, path, text, user.get("sub") or "faculty", generated)
        return {
            "uploaded": True,
            "storage_saved": storage_saved,
            "storage_error": storage_error,
            "metadata_saved": False,
            "metadata_error": "DATABASE_URL is not reachable; saved this workflow in demo runtime store.",
            "document_id": fallback["document"]["id"],
            "exam_id": fallback["exam"]["id"],
            "published": fallback["exam"]["published"],
            "question_count": len(fallback["questions"]),
            "path": path,
            "text_preview": text[:400],
        }
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Document workflow database save failed: {exc}") from exc

    return {
        "uploaded": True,
        "storage_saved": storage_saved,
        "storage_error": storage_error,
        "metadata_saved": True,
        "document_id": str(doc_obj.id),
        "exam_id": str(exam.id),
        "published": True,
        "question_count": len(generated),
        "path": path,
        "text_preview": text[:400],
    }

