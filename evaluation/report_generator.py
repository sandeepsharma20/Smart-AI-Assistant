import json
from pathlib import Path


def generate_evaluation_report(
    evaluation_results: list,
    judge_results: list = None
):

    if judge_results is None:
        judge_results = []

    total_tests = len(evaluation_results)

    passed_tests = sum(
        1 for result in evaluation_results
        if result["passed"] is True
    )

    failed_tests = total_tests - passed_tests

    # Calculate pass rate
    pass_rate = (
        (passed_tests / total_tests) * 100
        if total_tests > 0
        else 0
    )

    # Calculate average judge score
    if judge_results:

        average_score = sum(
            result["overall_score"]
            for result in judge_results
        ) / len(judge_results)

    else:
        average_score = 0

    # Collect failed tests
    failures = [
        result
        for result in evaluation_results
        if result["passed"] is False
    ]

    report = {

        "summary": {

            "total_tests": total_tests,

            "passed": passed_tests,

            "failed": failed_tests,

            "pass_rate": round(pass_rate, 2),

            "average_judge_score": round(
                average_score, 2
            )
        },

        "failures": failures,

        "judge_results": judge_results
    }

    return report


def save_evaluation_report(
    report: dict,
    output_path: str = "evaluation/evaluation_report.json"
):

    path = Path(output_path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with path.open("w", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4
        )

    return path