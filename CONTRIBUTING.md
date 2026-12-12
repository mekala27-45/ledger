# Contributing

## Setup

```bash
uv sync                      # Python 3.12 workspace, dev and warehouse groups
npm --prefix web ci          # site dependencies
make check                   # lint, types, gates, tests
```

`make fetch` needs network access to the public data hosts listed in
`data/PROVENANCE.md`. Everything else runs offline.

`make check` needs a Postgres for the API tests in `tests/api`. They connect to
`postgresql+psycopg://postgres@127.0.0.1:5433/ledger_test`, or to
`LEDGER_TEST_DATABASE_URL` when it is set. CI runs them against the `postgres:16`
image, and the same image works locally:

```bash
docker run --rm -d --name ledger-test-db -p 127.0.0.1:5433:5432 \
  -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_DB=ledger_test postgres:16
```

`trust` lets the default address connect without a password, and the port is
published on the loopback interface only. `docker stop ledger-test-db` removes the
container. Without a reachable Postgres the tests that use it are skipped, and
`make test` then stops at the coverage floor although no test failed. The CI test
job sets `LEDGER_REQUIRE_POSTGRES=1`. With it those tests are not skipped: each ends
in an error that names the address it tried, and the run fails.
`make lint types gates` does not need the database.

## Rules the gates enforce

- No em or en dashes in authored files (`scripts/check_no_em_dash.py`).
- No filler vocabulary (`scripts/check_vocabulary.py`).
- Both statements on every page, report and API response (`scripts/check_statements.py`,
  `tests/api/test_statements_on_every_endpoint.py`).
- No number typed by hand into a document. Documents are rendered from
  `results/manifest.json` by `scripts/check_published_numbers.py --write`, and CI
  re-renders and diffs every file.
- No card number, SSN pattern or generator person name in anything published
  (`scripts/scan_for_planted_identifiers.py`).
- The bank name stays fictional (`scripts/check_bank_name.py`).

Each gate has three tests: it passes clean input, it fails on the defect it
exists for, and it refuses to report a pass when it was given nothing to check.

## Commits

Conventional commits: `feat(scope):`, `fix(scope):`, `test(scope):`, `docs:`, `ci:`,
`chore:`. One logical change per commit.
