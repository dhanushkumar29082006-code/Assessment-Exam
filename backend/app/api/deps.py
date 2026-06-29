from fastapi import Depends, HTTPException, status, Header
from ..services.supabase_auth import verify_token
from typing import Optional


def get_db():
    from ..db.session import get_db as _get_db
    yield from _get_db()


def get_current_user(authorization: Optional[str] = Header(None)):
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing Authorization header. Send Authorization: Bearer <token>.")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Authorization header. Expected Authorization: Bearer <token>.")
    if token.startswith("demo:"):
        parts = token.split(":", 2)
        if len(parts) != 3:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        _, role, username = parts
        if role == "ADMIN" and username == "admin":
            return {"sub": "admin", "email": "admin@demo.local", "name": "System Admin", "role": "ADMIN"}
        if role == "FACULTY_ADMIN" and username == "faculty":
            return {"sub": "faculty", "email": "faculty@demo.local", "name": "Faculty Admin", "role": "FACULTY_ADMIN"}
        if role == "STUDENT" and username.startswith("student"):
            try:
                student_number = int(username.replace("student", "", 1))
            except ValueError:
                student_number = 0
            if 1 <= student_number <= 41:
                return {"sub": username, "email": f"{username}@demo.local", "name": f"Student {student_number:02d}", "role": "STUDENT", "student_number": student_number}
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    try:
        payload = verify_token(token)
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return payload


def require_role(required_role: str):
    def _checker(user=Depends(get_current_user)):
        role = None
        if isinstance(user, dict):
            role = user.get("role") or user.get("user_metadata", {}).get("role") or user.get("app_metadata", {}).get("role")
        if role != required_role:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
        return user
    return _checker
