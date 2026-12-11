from unittest.mock import Mock

from evaluation.llm_judge import evaluate_answer


def test_llm_judge():

    mock_llm = Mock()

    mock_response = Mock()

    mock_response.content = """
    {
        "relevance": 5,
        "correctness": 5,
        "completeness": 4,
        "faithfulness": 5,
        "overall_score": 4.75,
        "reason": "The answer is accurate and relevant."
    }
    """

    mock_llm.invoke.return_value = mock_response

    result = evaluate_answer(
        question="What is Python?",
        reference_answer="Python is a programming language.",
        actual_answer="Python is a high-level programming language.",
        llm=mock_llm
    )

    assert result["relevance"] == 5

    assert result["correctness"] == 5

    assert result["overall_score"] == 4.75

    mock_llm.invoke.assert_called_once()