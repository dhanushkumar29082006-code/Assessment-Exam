from pydantic import BaseModel, ConfigDict
from typing import Optional, Any
from uuid import UUID


class ProfileBase(BaseModel):
    supabase_id: Optional[str]
    email: Optional[str]
    full_name: Optional[str]
    role: Optional[str]


class ProfileCreate(ProfileBase):
    pass


class Profile(ProfileBase):
    id: UUID
    model_config = ConfigDict(from_attributes=True)


class StudentCreate(BaseModel):
    profile_id: UUID
    roll_number: Optional[str]


class Student(BaseModel):
    id: UUID
    profile_id: UUID
    model_config = ConfigDict(from_attributes=True)


class DocumentCreate(BaseModel):
    filename: str
    uploaded_by: UUID


class QuestionCreate(BaseModel):
    exam_id: UUID
    text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str
    difficulty: str
    question_type: str


class StudentQuestion(BaseModel):
    question_id: str
    question_text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str



class FacultyQuestionUpdate(BaseModel):
    text: Optional[str] = None
    option_a: Optional[str] = None
    option_b: Optional[str] = None
    option_c: Optional[str] = None
    option_d: Optional[str] = None
    correct_option: Optional[str] = None
    difficulty: Optional[str] = None
    question_type: Optional[str] = None
class ExamCreate(BaseModel):
    name: str
    subject_id: Optional[UUID] = None
    subject_name: Optional[str] = None
    duration_minutes: int
    num_questions: int
    marks_per_question: float
    total_marks: float
    internal_weightage: float


class SaveAnswerRequest(BaseModel):
    attempt_id: str
    question_id: str
    selected_option: str


class SubmitExamRequest(BaseModel):
    attempt_id: str


class ProctoringLogRequest(BaseModel):
    exam_id: str
    attempt_id: Optional[str] = None
    violation_type: str
    severity: str = "medium"
    confidence_score: float = 1.0
    metadata: Optional[dict[str, Any]] = None



