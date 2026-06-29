from datetime import datetime, timezone
from uuid import uuid4

_exams: list[dict] = []
_documents: list[dict] = []
_questions: list[dict] = []
_attempts: list[dict] = []
_answers: list[dict] = []
_results: list[dict] = []
_internal_marks: list[dict] = []
_proctoring_logs: list[dict] = []


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize_question(raw: dict, exam_id: str) -> dict:
    answer = str(raw.get("answer") or raw.get("correct_option") or "A").upper()[:1]
    question = {
        "id": str(uuid4()),
        "exam_id": exam_id,
        "text": raw.get("question") or raw.get("text") or raw.get("raw") or "Review the uploaded material and choose the best answer.",
        "option_a": raw.get("option_a") or "A",
        "option_b": raw.get("option_b") or "B",
        "option_c": raw.get("option_c") or "C",
        "option_d": raw.get("option_d") or "D",
        "correct_option": answer if answer in {"A", "B", "C", "D"} else "A",
        "difficulty": raw.get("difficulty") or "Easy",
        "question_type": raw.get("question_type") or "Theory",
        "created_at": _now(),
    }
    return question


def sanitize_question(question: dict) -> dict:
    return {
        "question_id": str(question["id"]),
        "question_text": question.get("text") or question.get("question") or "",
        "option_a": question.get("option_a"),
        "option_b": question.get("option_b"),
        "option_c": question.get("option_c"),
        "option_d": question.get("option_d"),
    }


def create_demo_exam(payload: dict, questions: list[dict] | None = None) -> dict:
    exam_id = str(uuid4())
    created_questions = [_normalize_question(q, exam_id) for q in (questions or [])]
    exam = {
        "id": exam_id,
        "name": payload.get("name") or "Generated Exam",
        "subject_name": payload.get("subject_name") or payload.get("subject_id") or "Uploaded Document",
        "duration_minutes": payload.get("duration_minutes") or 30,
        "num_questions": payload.get("num_questions") or len(created_questions),
        "marks_per_question": payload.get("marks_per_question") or 1,
        "total_marks": payload.get("total_marks") or max(len(created_questions), 1),
        "internal_weightage": payload.get("internal_weightage") or 40,
        "published": bool(payload.get("published", True)),
        "created_at": _now(),
        "questions": created_questions,
    }
    _exams.append(exam)
    _questions.extend(created_questions)
    return exam


def create_demo_document(filename: str, path: str, content: str, uploaded_by: str) -> dict:
    document = {"id": str(uuid4()), "filename": filename, "supabase_path": path, "uploaded_by": uploaded_by, "content": content, "created_at": _now()}
    _documents.append(document)
    return document


def create_demo_document_exam(filename: str, path: str, content: str, uploaded_by: str, generated_questions: list[dict]) -> dict:
    document = create_demo_document(filename, path, content, uploaded_by)
    exam = create_demo_exam({"name": f"Exam from {filename}", "subject_name": "Uploaded Document", "duration_minutes": 30, "num_questions": len(generated_questions), "marks_per_question": 1, "total_marks": len(generated_questions), "internal_weightage": 40, "published": True}, questions=generated_questions)
    return {"document": document, "exam": exam, "questions": exam["questions"]}


def list_demo_exams(only_published: bool = False) -> list[dict]:
    exams = [exam for exam in _exams if exam.get("published")] if only_published else list(_exams)
    return [{k: v for k, v in exam.items() if k != "questions"} for exam in exams]


def get_demo_exam(exam_id: str) -> dict | None:
    return next((exam for exam in _exams if exam["id"] == exam_id), None)


def get_demo_document(document_id: str) -> dict | None:
    return next((document for document in _documents if document["id"] == document_id), None)


def list_demo_questions(exam_id: str | None = None) -> list[dict]:
    return [question for question in _questions if not exam_id or question["exam_id"] == exam_id]


def list_demo_question_banks() -> list[dict]:
    banks = []
    for exam in _exams:
        questions = [question for question in _questions if question["exam_id"] == exam["id"]]
        banks.append({
            "exam_id": exam["id"],
            "exam_name": exam["name"],
            "subject_name": exam.get("subject_name") or "General",
            "created_at": exam.get("created_at"),
            "published": bool(exam.get("published")),
            "question_count": len(questions),
            "questions": questions,
        })
    return banks


def add_demo_questions(exam_id: str, generated: list[dict]) -> list[dict]:
    exam = get_demo_exam(exam_id)
    if not exam:
        return []
    questions = [_normalize_question(q, exam_id) for q in generated]
    exam.setdefault("questions", []).extend(questions)
    exam["num_questions"] = len(exam["questions"])
    exam["total_marks"] = exam["num_questions"] * float(exam.get("marks_per_question") or 1)
    _questions.extend(questions)
    return questions


def update_demo_question(question_id: str, payload: dict) -> dict | None:
    question = next((item for item in _questions if item["id"] == question_id), None)
    if not question:
        return None
    for key in ("text", "option_a", "option_b", "option_c", "option_d", "difficulty", "question_type"):
        if payload.get(key):
            question[key] = payload[key]
    if payload.get("correct_option"):
        selected = str(payload["correct_option"]).upper()[:1]
        if selected in {"A", "B", "C", "D"}:
            question["correct_option"] = selected
    return question


def delete_demo_question(question_id: str) -> bool:
    question = next((item for item in _questions if item["id"] == question_id), None)
    if not question:
        return False
    _questions.remove(question)
    exam = get_demo_exam(question["exam_id"])
    if exam:
        exam["questions"] = [item for item in exam.get("questions", []) if item["id"] != question_id]
        exam["num_questions"] = len(exam["questions"])
        exam["total_marks"] = exam["num_questions"] * float(exam.get("marks_per_question") or 1)
    return True


def publish_demo_exam(exam_id: str) -> bool:
    exam = get_demo_exam(exam_id)
    if not exam:
        return False
    exam["published"] = True
    return True


def start_demo_attempt(exam_id: str, student_id: str) -> dict:
    exam = get_demo_exam(exam_id)
    if not exam or not exam.get("published"):
        raise ValueError("Exam not found or not published")
    existing = next((attempt for attempt in _attempts if attempt["exam_id"] == exam_id and attempt["student_id"] == student_id and not attempt.get("submitted_at")), None)
    if existing:
        return existing
    attempt = {"id": str(uuid4()), "exam_id": exam_id, "student_id": student_id, "started_at": _now(), "submitted_at": None, "score": 0}
    _attempts.append(attempt)
    return attempt


def save_demo_answer(attempt_id: str, question_id: str, selected_option: str) -> dict:
    attempt = next((item for item in _attempts if item["id"] == attempt_id), None)
    if not attempt or attempt.get("submitted_at"):
        raise ValueError("Attempt not found or already submitted")
    selected = selected_option.upper()[:1]
    if selected not in {"A", "B", "C", "D"}:
        raise ValueError("selected_option must be A, B, C, or D")
    answer = next((item for item in _answers if item["attempt_id"] == attempt_id and item["question_id"] == question_id), None)
    if not answer:
        answer = {"id": str(uuid4()), "attempt_id": attempt_id, "question_id": question_id, "created_at": _now()}
        _answers.append(answer)
    answer["selected_option"] = selected
    answer["updated_at"] = _now()
    return answer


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


def submit_demo_attempt(exam_id: str, attempt_id: str, student_id: str) -> dict:
    exam = get_demo_exam(exam_id)
    attempt = next((item for item in _attempts if item["id"] == attempt_id and item["student_id"] == student_id), None)
    if not exam or not attempt:
        raise ValueError("Exam or attempt not found")
    questions = list_demo_questions(exam_id)
    answer_map = {answer["question_id"]: answer for answer in _answers if answer["attempt_id"] == attempt_id}
    correct = sum(1 for question in questions if answer_map.get(question["id"], {}).get("selected_option") == question["correct_option"])
    total = len(questions)
    score = correct * float(exam.get("marks_per_question") or 1)
    max_score = total * float(exam.get("marks_per_question") or 1)
    percentage = (score / max_score * 100) if max_score else 0
    attempt["score"] = score
    attempt["submitted_at"] = _now()
    result = {"id": str(uuid4()), "exam_id": exam_id, "student_id": student_id, "attempt_id": attempt_id, "exam_name": exam["name"], "score": score, "total_score": max_score, "percentage": round(percentage, 2), "status": "completed", "created_at": _now()}
    _results.append(result)
    components = _internal_components_from_percentage(percentage)
    mark = {"id": str(uuid4()), "student_id": student_id, "exam_id": exam_id, "result_id": result["id"], **components, "created_at": _now()}
    _internal_marks.append(mark)
    rank = len([item for item in _results if item["exam_id"] == exam_id and item["percentage"] > result["percentage"]]) + 1
    return {"result": result, "internal_mark": mark, "correct": correct, "wrong": max(total - correct, 0), "total": total, "rank": rank}


def list_demo_results(student_id: str) -> list[dict]:
    out = []
    for result in _results:
        if result["student_id"] != student_id:
            continue
        mark = next((item for item in _internal_marks if item.get("result_id") == result["id"]), None)
        out.append({**result, "internal_mark": mark.get("internal_mark") if mark else None, "exam_mark": mark.get("exam_mark") if mark else None, "attendance_mark": mark.get("attendance_mark") if mark else None, "assignment_mark": mark.get("assignment_mark") if mark else None})
    return out


def log_demo_violation(student_id: str, exam_id: str, violation_type: str, severity: str = "medium", metadata: dict | None = None, attempt_id: str | None = None, confidence_score: float = 1.0) -> dict:
    score = max(0.0, min(float(confidence_score or 0), 1.0))
    log = {"id": str(uuid4()), "student_id": student_id, "exam_id": exam_id, "attempt_id": attempt_id, "violation_type": violation_type, "severity": severity, "confidence_score": score, "metadata": metadata or {}, "timestamp": _now()}
    _proctoring_logs.append(log)
    count = len([item for item in _proctoring_logs if item["student_id"] == student_id and item["exam_id"] == exam_id])
    return {"log": log, "warning_count": count, "threshold_exceeded": count >= 5}


def list_demo_violations(exam_id: str | None = None) -> list[dict]:
    return [log for log in _proctoring_logs if not exam_id or log["exam_id"] == exam_id]





def demo_analytics_summary() -> dict:
    exams = []
    for exam in list_demo_exams():
        results = [item for item in _results if item["exam_id"] == exam["id"]]
        logs = [item for item in _proctoring_logs if item["exam_id"] == exam["id"]]
        percentages = [float(item.get("percentage") or 0) for item in results]
        marks = [item for item in _internal_marks if item["exam_id"] == exam["id"]]
        exams.append({
            "exam_id": exam["id"],
            "exam_name": exam["name"],
            "max_score": max([float(item.get("score") or 0) for item in results], default=None),
            "min_score": min([float(item.get("score") or 0) for item in results], default=None),
            "avg_score": round(sum([float(item.get("score") or 0) for item in results]) / len(results), 2) if results else None,
            "pass_percentage": round(len([p for p in percentages if p >= 50]) / len(percentages) * 100, 2) if percentages else None,
            "violation_count": len(logs),
            "internal_mark_average": round(sum([float(item.get("internal_mark") or 0) for item in marks]) / len(marks), 2) if marks else None,
            "top_students": sorted([
                {"student_id": item["student_id"], "percentage": item["percentage"], "score": item["score"]}
                for item in results
            ], key=lambda row: row["percentage"], reverse=True)[:5],
        })
    return {"exams": exams}
