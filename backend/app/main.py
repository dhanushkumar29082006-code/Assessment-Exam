from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import auth, users, documents, exams, proctoring, analytics, faculty, students, questions, system
from .core.config import settings

app = FastAPI(title="AI Internal Assessment & Proctoring API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(documents.router, prefix="/api/documents", tags=["documents"])
app.include_router(exams.router, prefix="/api/exams", tags=["exams"])
app.include_router(proctoring.router, prefix="/api/proctoring", tags=["proctoring"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["analytics"])
app.include_router(faculty.router, prefix="/api/faculty", tags=["faculty"])
app.include_router(students.router, prefix="/api/students", tags=["students"])
app.include_router(questions.router, prefix="/api/questions", tags=["questions"])
app.include_router(system.router, prefix="/api/system", tags=["system"])


@app.get("/health")
def health():
    return {"status": "ok"}


