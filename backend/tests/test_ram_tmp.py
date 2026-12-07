from pathlib import Path

import pytest

from tests.conftest import RAM_TMP


def test_tmp_path_is_on_the_ram_disk(request: pytest.FixtureRequest, tmp_path: Path) -> None:
    """Guards the conftest hook: if pytest starts reading --basetemp before it runs, the test
    databases quietly go back to disk and slow syncs slow the suite again (#111)."""
    if RAM_TMP not in request.config.stash:
        pytest.skip("no RAM disk here, or --basetemp given")
    assert tmp_path.is_relative_to(request.config.stash[RAM_TMP])
