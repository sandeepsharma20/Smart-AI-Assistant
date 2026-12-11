def evaluate_tool_selection(
    expected_tool: str,
    actual_tool: str
):

    # Both are None: No tool should be called
    if expected_tool is None and actual_tool is None:
        passed = True
        reason = "Correctly answered without using a tool."

    # Expected tool was not called
    elif expected_tool is not None and actual_tool is None:
        passed = False
        reason = "Expected tool was not called."

    # Unexpected tool was called
    elif expected_tool is None and actual_tool is not None:
        passed = False
        reason = "Unexpected tool was called."

    # Compare selected tools
    elif expected_tool == actual_tool:
        passed = True
        reason = "Correct tool selected."

    else:
        passed = False
        reason = "Incorrect tool selected."

    return {
        "expected_tool": expected_tool,
        "actual_tool": actual_tool,
        "passed": passed,
        "reason": reason
    }