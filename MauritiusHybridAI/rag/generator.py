import random

def generate_question(context, qtype):

    if qtype == "MCQ":
        return {
            "type": "MCQ",
            "question": f"What is related to: {context[:60]}?",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "answer": "Option A"
        }

    if qtype == "True/False":
        return {
            "type": "TF",
            "question": f"{context[:80]} is important in Mauritius.",
            "answer": "True"
        }

    if qtype == "Fill":
        return {
            "type": "Fill",
            "question": f"__________ is part of Mauritius geography.",
            "answer": context.split()[0]
        }

    return {
        "type": "Short",
        "question": f"Explain briefly: {context[:70]}",
        "answer": context[:50]
    }