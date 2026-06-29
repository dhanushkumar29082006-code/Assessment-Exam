def calculate_internal_mark(student_score: float, total_marks: float, internal_weightage: float) -> float:
    if total_marks == 0:
        return 0.0
    return (student_score / total_marks) * internal_weightage
