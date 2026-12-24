import pytest

from harness import runner

from stress_tests.common import check, params


@pytest.mark.parametrize("case_id", list(params("pipeline_inputs.json")))
def test_pipeline(case_id):
    check(case_id)


def test_original_unit_tests_still_pass_on_hardened_code():
    result = runner.run_unittests("after")
    assert result["run"] == 5 and not result["failed"], result["output"]
