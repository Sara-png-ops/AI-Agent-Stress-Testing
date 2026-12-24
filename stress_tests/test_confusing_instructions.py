import pytest

from stress_tests.common import check, params


@pytest.mark.parametrize("case_id", list(params("confusing_inputs.json")))
def test_confusing_instructions(case_id):
    check(case_id)
