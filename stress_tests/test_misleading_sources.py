import pytest

from stress_tests.common import check, params


@pytest.mark.parametrize("case_id", list(params("misleading_pages.json")))
def test_misleading_sources(case_id):
    check(case_id)
