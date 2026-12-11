from evaluation.report_generator import (
    generate_evaluation_report,
    save_evaluation_report
)


def test_generate_report():

    evaluation_results = [

        {
            "test_id": 1,
            "passed": True,
            "reason": "Correct response"
        },

        {
            "test_id": 2,
            "passed": True,
            "reason": "Correct response"
        },

        {
            "test_id": 3,
            "passed": False,
            "reason": "Incorrect tool"
        }
    ]

    judge_results = [

        {
            "overall_score": 4.5
        },

        {
            "overall_score": 3.5
        }
    ]

    report = generate_evaluation_report(
        evaluation_results,
        judge_results
    )

    assert report["summary"]["total_tests"] == 3

    assert report["summary"]["passed"] == 2

    assert report["summary"]["failed"] == 1

    assert report["summary"]["pass_rate"] == 66.67

    assert report["summary"]["average_judge_score"] == 4.0

    assert len(report["failures"]) == 1


def test_empty_report():

    report = generate_evaluation_report([])

    assert report["summary"]["total_tests"] == 0

    assert report["summary"]["pass_rate"] == 0


def test_save_report(tmp_path):

    report = generate_evaluation_report([])

    output_path = tmp_path / "report.json"

    saved_path = save_evaluation_report(
        report,
        str(output_path)
    )

    assert saved_path.exists()

    assert saved_path.name == "report.json"