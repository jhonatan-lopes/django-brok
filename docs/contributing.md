# Contributing

The project uses [uv](https://docs.astral.sh/uv/) for environments and a `Makefile` for
common tasks. Run `make` on its own to list them.

```console
$ make install     # uv sync + pre-commit hooks
$ make check       # ruff + ty
$ make format      # apply ruff fixes and formatting
$ make cov         # pytest with coverage on the current Python
$ make test        # full tox matrix (Python × Django)
$ make docs        # build these docs into docs/_build/html
```

## Layout

```text
src/brok/            the package
tests/               the test suite
tests/sample/        a sample app with models, factories and recipes, used by the tests
docs/                this documentation (Sphinx + MyST Markdown)
```

The sample app in `tests/sample/` is a complete, working example of brok with factory-boy.
It's a good place to start when changing behaviour.

## Releasing

1. Open a pull request named "Prepare release vX.Y.Z". In it, set `version` in
   `pyproject.toml`, run `uv lock`, and move the `[Unreleased]` entries in `CHANGELOG.md`
   under a new `## [X.Y.Z] - YYYY-MM-DD` heading.
2. Merge it.
3. On GitHub, go to Releases → Draft a new release. Create the tag `vX.Y.Z` targeting
   `main`, use `vX.Y.Z` as the title, paste the version's changelog entry as the notes,
   and publish.

Publishing the release starts the `Release` workflow. It checks that the tag matches the
version in `pyproject.toml`, points to a commit on `main`, and has a `CHANGELOG.md` entry,
then publishes to PyPI.
