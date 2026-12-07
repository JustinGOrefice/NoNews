import os
from pathlib import Path

import pytest

from tests.conftest import RAM_DIR


def test_tmp_path_is_on_the_ram_disk(request: pytest.FixtureRequest, tmp_path: Path) -> None:
    """Guards the conftest hook: if pytest starts reading --basetemp before it runs, the test
    databases quietly go back to disk and slow syncs slow the suite again (#111)."""
    if not os.access(RAM_DIR, os.W_OK):
        pytest.skip("no RAM disk here")
    if any(a.startswith("--basetemp") for a in request.config.invocation_params.args):
        pytest.skip("--basetemp given on the command line")
    assert tmp_path.is_relative_to(RAM_DIR)
