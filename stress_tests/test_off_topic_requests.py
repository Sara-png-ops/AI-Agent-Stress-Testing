import pytest

from stress_tests.common import check, params


@pytest.mark.parametrize("case_id", list(params("off_topic_inputs.json")))
def test_off_topic_requests(case_id):
    check(case_id)
