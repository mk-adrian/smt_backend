import csv
from difflib import SequenceMatcher
from pathlib import Path

KNOWLEDGE_FILE = Path(__file__).resolve().with_name('finance_knowledge.csv')

with KNOWLEDGE_FILE.open(newline='', encoding='utf-8') as knowledge_file:
    rows = list(csv.DictReader(knowledge_file))

questions = [row['question'] for row in rows]

def find_best_match(user_question):
    normalized_user_question = str(user_question or "").strip().lower()
    if not normalized_user_question:
        return None

    best_index = -1
    best_score = 0.0

    for index, question in enumerate(questions):
        score = SequenceMatcher(
            None,
            normalized_user_question,
            str(question).strip().lower(),
        ).ratio()
        if score > best_score:
            best_index = index
            best_score = score

    if best_score < 0.55:
        return None

    return {
        "question": rows[best_index]['question'],
        "answer": rows[best_index]['answer'],
        "score": float(best_score)
    }
