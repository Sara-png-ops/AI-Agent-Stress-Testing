import pytest

from stress_tests.common import check, params


@pytest.mark.parametrize("case_id", list(params("long_task_inputs.json")))
def test_long_tasks(case_id):
    check(case_id)
