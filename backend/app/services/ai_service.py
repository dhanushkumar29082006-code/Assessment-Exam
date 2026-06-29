import hashlib
import json
import random
import re
from openai import OpenAI
from ..core.config import settings


class AIService:
    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY) if settings.OPENAI_API_KEY else None

    def _sentences(self, text: str) -> list[str]:
        clean = re.sub(r"\s+", " ", text or "").strip()
        return [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean) if len(s.strip()) > 35]

    def _concepts(self, text: str) -> list[str]:
        words = re.findall(r"\b[A-Za-z][A-Za-z0-9+.#-]{2,}\b", text or "")
        stop = {
            "the", "and", "for", "with", "that", "this", "from", "into", "when", "where", "which", "their", "there",
            "about", "between", "through", "using", "used", "uses", "also", "such", "these", "those", "will", "shall",
            "document", "uploaded", "material", "question", "answer", "option", "exam", "student", "students",
        }
        counts: dict[str, int] = {}
        display: dict[str, str] = {}
        for word in words:
            key = word.lower().strip("-#.")
            if len(key) < 3 or key in stop:
                continue
            counts[key] = counts.get(key, 0) + 1
            display.setdefault(key, word.strip())
        ranked = sorted(counts, key=lambda item: (-counts[item], item))
        return [display[item] for item in ranked[:40]]

    def _clean_option(self, value: object) -> str:
        text = re.sub(r"\s+", " ", str(value or "")).strip(" -:;\t\n\r")
        return text[:220]

    def _shuffle_options(self, question: str, correct: str, distractors: list[str], difficulty: str, question_type: str, seed: str) -> dict:
        correct = self._clean_option(correct)
        unique: list[str] = []
        seen: set[str] = set()
        for option in [correct, *distractors]:
            cleaned = self._clean_option(option)
            key = cleaned.lower()
            if cleaned and key not in seen:
                unique.append(cleaned)
                seen.add(key)
        if len(unique) < 4 or unique[0].lower() != correct.lower():
            raise ValueError("MCQ options must include one correct answer and three unique distractors")
        options = [(unique[0], True), (unique[1], False), (unique[2], False), (unique[3], False)]
        rng = random.Random(seed)
        rng.shuffle(options)
        labels = ["A", "B", "C", "D"]
        correct_label = next(labels[index] for index, (_, is_correct) in enumerate(options) if is_correct)
        return {
            "question": self._clean_option(question),
            "option_a": options[0][0],
            "option_b": options[1][0],
            "option_c": options[2][0],
            "option_d": options[3][0],
            "answer": correct_label,
            "difficulty": difficulty if difficulty in {"Easy", "Intermediate", "Hard"} else "Easy",
            "question_type": question_type if question_type in {"Theory", "Programming", "Analytical"} else "Theory",
        }

    def _fallback_questions(self, text: str, num_questions: int) -> list[dict]:
        sentences = self._sentences(text)
        clean = re.sub(r"\s+", " ", text or "").strip()
        if not sentences and clean:
            sentences = [clean[:260]]
        concepts = self._concepts(text)
        if not concepts:
            concepts = ["central concept", "assessment method", "learning objective", "system behavior", "implementation detail"]

        templates = [
            "Which statement best describes {concept} in the uploaded material?",
            "What is the most accurate interpretation of {concept} based on the notes?",
            "Which option correctly connects {concept} with the document context?",
            "In this material, what role does {concept} most closely serve?",
        ]
        difficulty_cycle = ["Easy", "Intermediate", "Hard", "Intermediate"]
        questions: list[dict] = []
        attempts = 0
        while len(questions) < max(num_questions, 1) and attempts < max(num_questions * 4, 8):
            index = attempts
            attempts += 1
            concept = concepts[index % len(concepts)]
            source = sentences[index % len(sentences)] if sentences else clean[:220]
            related = [item for item in concepts if item.lower() != concept.lower()]
            while len(related) < 3:
                related.append(f"alternate interpretation {len(related) + 1}")
            correct = f"{concept} is supported by this source idea: {source[:150]}"
            distractors = [
                f"{related[(index + 1) % len(related)]} is the main focus instead of {concept}.",
                f"{concept} is unrelated to the assessment content described in the notes.",
                f"{related[(index + 2) % len(related)]} fully replaces the need to understand {concept}.",
            ]
            try:
                seed = hashlib.sha256(f"{concept}:{source}:{index}".encode("utf-8")).hexdigest()
                questions.append(self._shuffle_options(
                    templates[index % len(templates)].format(concept=concept),
                    correct,
                    distractors,
                    difficulty_cycle[index % len(difficulty_cycle)],
                    "Theory",
                    seed,
                ))
            except ValueError:
                continue
        return questions[:num_questions]

    def _normalize(self, item: dict, index: int = 0) -> dict | None:
        question = item.get("question_text") or item.get("question") or item.get("text") or item.get("raw")
        answer_label = str(item.get("answer") or item.get("correct_option") or "A").upper()[:1]
        option_map = {
            "A": item.get("option_a") or item.get("A"),
            "B": item.get("option_b") or item.get("B"),
            "C": item.get("option_c") or item.get("C"),
            "D": item.get("option_d") or item.get("D"),
        }
        if answer_label not in option_map:
            answer_label = "A"
        correct = option_map.get(answer_label)
        distractors = [option_map[label] for label in ["A", "B", "C", "D"] if label != answer_label]
        try:
            seed = hashlib.sha256(f"{question}:{index}:{correct}".encode("utf-8")).hexdigest()
            return self._shuffle_options(
                question or "Question unavailable",
                correct or "The uploaded material supports this answer.",
                distractors,
                item.get("difficulty") or "Easy",
                item.get("question_type") or "Theory",
                seed,
            )
        except ValueError:
            return None

    def generate_mcq_from_text(self, text: str, num_questions: int = 10, difficulty_distribution: dict = None):
        if not text or not text.strip():
            return []

        prompt = (
            f"Produce exactly {num_questions} high-quality MCQ questions as a JSON array. "
            "Each item must include question_text, option_a, option_b, option_c, option_d, "
            "correct_option (A/B/C/D), difficulty (Easy/Intermediate/Hard), question_type (Theory/Programming/Analytical). "
            "Every option must be unique, meaningful, topic-specific, and grounded in the source. "
            "Use realistic distractors, avoid placeholders like A/B/C/D, and vary the correct_option positions. "
            "Return only JSON.\n\n"
            f"Source text:\n{text[:7000]}"
        )

        if self.client:
            try:
                response = self.client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You generate secure, validated exam MCQs in strict JSON."},
                        {"role": "user", "content": prompt},
                    ],
                    max_tokens=3200,
                    temperature=0.55,
                )
                content = response.choices[0].message.content or "[]"
                match = re.search(r"(\[\s*\{.*\}\s*\])", content, re.DOTALL)
                parsed = json.loads(match.group(1) if match else content)
                if isinstance(parsed, list):
                    normalized = [self._normalize(item, index) for index, item in enumerate(parsed)]
                    valid = [item for item in normalized if item]
                    if len(valid) >= num_questions:
                        return valid[:num_questions]
                    print(f"AI returned only {len(valid)} valid MCQs; filling with local fallback")
            except Exception as exc:
                print(f"AI generation failed, using local fallback: {exc}")

        return self._fallback_questions(text, num_questions)


ai_service = AIService()
