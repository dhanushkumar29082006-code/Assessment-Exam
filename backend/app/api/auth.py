from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from ..api.deps import get_current_user

router = APIRouter()


class LoginRequest(BaseModel):
    role: str
    username: str
    password: str


def _student_payload(student_number: int):
    username = f"student{student_number:02d}"
    return {
        "sub": username,
        "email": f"{username}@demo.local",
        "name": f"Student {student_number:02d}",
        "role": "STUDENT",
        "student_number": student_number,
    }


@router.post("/login")
def login(payload: LoginRequest):
    role = payload.role.upper()
    username = payload.username.strip().lower()

    if role == "ADMIN":
        if username == "admin" and payload.password == "admin123":
            user = {"sub": "admin", "email": "admin@demo.local", "name": "System Admin", "role": "ADMIN"}
            return {"access_token": "demo:ADMIN:admin", "token_type": "bearer", "user": user}
        raise HTTPException(status_code=401, detail="Invalid admin login")

    if role == "FACULTY":
        if username == "faculty" and payload.password == "faculty123":
            user = {"sub": "faculty", "email": "faculty@demo.local", "name": "Faculty Admin", "role": "FACULTY_ADMIN"}
            return {"access_token": "demo:FACULTY_ADMIN:faculty", "token_type": "bearer", "user": user}
        raise HTTPException(status_code=401, detail="Invalid faculty login")

    if role == "STUDENT":
        if username.startswith("student") and payload.password == "student123":
            try:
                student_number = int(username.replace("student", "", 1))
            except ValueError:
                student_number = 0
            if 1 <= student_number <= 41:
                user = _student_payload(student_number)
                return {"access_token": f"demo:STUDENT:{username}", "token_type": "bearer", "user": user}
        raise HTTPException(status_code=401, detail="Invalid student login")

    raise HTTPException(status_code=400, detail="Choose STUDENT, FACULTY, or ADMIN")


@router.get("/me")
def me(payload=Depends(get_current_user)):
    return {"user": payload}
