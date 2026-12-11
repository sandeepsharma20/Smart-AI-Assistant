from evaluation.answer_evaluator import calculate_precision_recall_f1


def test_answer_evaluation():

    reference = "Python is a programming language"

    actual = "Python is a programming language"

    result = calculate_precision_recall_f1(
        actual,
        reference
    )

    assert result["precision"] == 1.0
    assert result["recall"] == 1.0
    assert result["f1_score"] == 1.0