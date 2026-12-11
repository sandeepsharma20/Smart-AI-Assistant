from evaluation.tool_evaluator import evaluate_tool_selection


def test_correct_tool():

    result = evaluate_tool_selection(
        expected_tool="wikipedia",
        actual_tool="wikipedia"
    )

    assert result["passed"] is True


def test_incorrect_tool():

    result = evaluate_tool_selection(
        expected_tool="wikipedia",
        actual_tool="calculator"
    )

    assert result["passed"] is False


def test_no_tool_required():

    result = evaluate_tool_selection(
        expected_tool=None,
        actual_tool=None
    )

    assert result["passed"] is True


def test_expected_tool_missing():

    result = evaluate_tool_selection(
        expected_tool="wikipedia",
        actual_tool=None
    )

    assert result["passed"] is False


def test_unexpected_tool():

    result = evaluate_tool_selection(
        expected_tool=None,
        actual_tool="calculator"
    )

    assert result["passed"] is False