"""Without a database the API tests are skipped, unless the run declares that it needs one."""

from __future__ import annotations

import os
import socket
import subprocess
import sys

import pytest

from tests.api.conftest import REQUIRE_POSTGRES, ROOT, reachable_url


@pytest.fixture()
def no_database(monkeypatch: pytest.MonkeyPatch) -> str:
    """Point the tests at a local port that was bound once and released, so nothing listens there."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    url = f"postgresql+psycopg://postgres@127.0.0.1:{port}/ledger_test"
    monkeypatch.setenv("LEDGER_TEST_DATABASE_URL", url)
    return url


def _outcome() -> BaseException:
    """How the lookup ended. Caught by hand: a skip that escaped would end the calling test as skipped."""
    try:
        reachable_url()
    except (pytest.skip.Exception, pytest.fail.Exception) as outcome:
        return outcome
    raise AssertionError("a database answered at an address where nothing should listen")


@pytest.mark.parametrize("value", [None, "", "0", "true"])
def test_a_missing_database_is_a_skip_when_nothing_requires_it(
    no_database: str, monkeypatch: pytest.MonkeyPatch, value: str | None
) -> None:
    if value is None:
        monkeypatch.delenv(REQUIRE_POSTGRES, raising=False)
    else:
        monkeypatch.setenv(REQUIRE_POSTGRES, value)
    outcome = _outcome()
    assert isinstance(outcome, pytest.skip.Exception)
    assert str(outcome) == f"no Postgres reachable at {no_database}"


def test_a_missing_database_is_a_failure_when_the_run_requires_it(
    no_database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(REQUIRE_POSTGRES, "1")
    outcome = _outcome()
    assert isinstance(outcome, pytest.fail.Exception)
    assert str(outcome) == f"LEDGER_REQUIRE_POSTGRES=1 and no Postgres reachable at {no_database}"


def test_a_run_that_requires_the_database_ends_red(no_database: str) -> None:
    """The whole path in a pytest of its own: the fixture, not only the lookup, has to fail the run."""
    env = {**os.environ, "LEDGER_TEST_DATABASE_URL": no_database, REQUIRE_POSTGRES: "1"}
    env.pop("PYTEST_ADDOPTS", None)  # options meant for the outer run would change what the inner one selects
    run = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/api", "-m", "postgres", "-x", "-q", "-p", "no:cacheprovider"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert run.returncode == 1, run.stdout + run.stderr
    assert f"LEDGER_REQUIRE_POSTGRES=1 and no Postgres reachable at {no_database}" in run.stdout
