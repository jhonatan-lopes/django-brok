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
