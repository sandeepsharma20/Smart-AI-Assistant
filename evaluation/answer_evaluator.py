import re


def tokenize(text: str):

    text = text.lower()

    words = re.findall(r"\b\w+\b", text)

    return set(words)


def calculate_precision_recall_f1(
    actual_answer: str,
    reference_answer: str
):

    actual_words = tokenize(actual_answer)
    reference_words = tokenize(reference_answer)

    if not actual_words or not reference_words:
        return {
            "precision": 0.0,
            "recall": 0.0,
            "f1_score": 0.0
        }

    common_words = actual_words.intersection(reference_words)

    true_positive = len(common_words)

    false_positive = len(actual_words - reference_words)

    false_negative = len(reference_words - actual_words)

    precision = true_positive / (true_positive + false_positive)

    recall = true_positive / (true_positive + false_negative)

    if precision + recall == 0:
        f1_score = 0.0

    else:
        f1_score = (
            2 * precision * recall
        ) / (precision + recall)

    return {
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1_score": round(f1_score, 3)
    }