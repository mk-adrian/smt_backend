from chatbot.embeddings import find_best_match

def generate_response(user_message):
    if not user_message or not str(user_message).strip():
        return "Please share your question so I can help."

    match = find_best_match(user_message)
    if match:
        return match["answer"]

    return (
        "I could not find a close answer in my finance knowledge base yet. "
        "Please ask about budgeting, expenses, savings, or debt planning."
    )