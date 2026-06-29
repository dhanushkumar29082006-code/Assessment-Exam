from sqlalchemy.orm import Session
from . import models


def create_profile(db: Session, supabase_id: str, email: str, full_name: str, role: str):
    p = models.Profile(supabase_id=supabase_id, email=email, full_name=full_name, role=role)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def get_profile_by_email(db: Session, email: str):
    return db.query(models.Profile).filter(models.Profile.email == email).first()
