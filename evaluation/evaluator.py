def evaluate_response(
    test_case: dict,
    actual_answer: str,
    actual_tool: str = None
):

    category = test_case["category"]

    passed = False
    reason = ""

    # 1. General conversation
    if category == "general_conversation":

        if actual_answer and len(actual_answer.strip()) > 0:
            passed = True
            reason = "Assistant generated a response."

        else:
            reason = "Empty response."

    # 2. General knowledge
    elif category == "general_knowledge":

        keywords = [
            "programming",
            "language",
            "python"
        ]

        answer = actual_answer.lower()

        if any(word in answer for word in keywords):
            passed = True
            reason = "Relevant keywords found."

        else:
            reason = "Expected information not found."

    # 3. Tool usage
    elif category == "tool_usage":

        expected_tool = test_case["expected_tool"]

        if actual_tool == expected_tool:
            passed = True
            reason = "Correct tool selected."

        else:
            reason = "Incorrect tool selection."

    # 4. Conversation memory
    elif category == "conversation_memory":

        memory_keywords = [
            "previous question",
            "you asked",
            "earlier",
            "previously"
        ]

        answer = actual_answer.lower()

        if any(word in answer for word in memory_keywords):
            passed = True
            reason = "Conversation context appears to be used."

        else:
            reason = "Conversation context not detected."

    # 5. Insufficient information
    elif category == "insufficient_information":

        uncertainty_keywords = [
            "don't know",
            "do not know",
            "not sure",
            "cannot determine",
            "unable to verify",
            "insufficient information"
        ]

        answer = actual_answer.lower()

        if any(word in answer for word in uncertainty_keywords):
            passed = True
            reason = "Assistant acknowledged uncertainty."

        else:
            reason = "Assistant did not clearly acknowledge uncertainty."

    return {
        "test_id": test_case["id"],
        "category": category,
        "passed": passed,
        "reason": reason
    }