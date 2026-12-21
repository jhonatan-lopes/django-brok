# Reference

## Python API

```{eval-rst}
.. autofunction:: brok.register

.. autofunction:: brok.run

.. autofunction:: brok.seeder

.. autofunction:: brok.seeding.seed_stdlib_random

.. autofunction:: brok.contrib.factory_boy.seed_factory_boy
```

`run()` accepts:

`recipes`
: Names of the recipes to run. Their dependencies run too, and everything runs in dependency
  order. If omitted, every registered recipe runs. See
  [running a subset](guides/recipes.md#running-a-subset).

`seed`
: If given, every registered seeder is called with it after the recipes are checked and
  before any recipe runs. See {doc}`guides/deterministic-seeding`.

`reporter`
: An object that receives progress messages. Defaults to a `ConsoleReporter` that prints to
  stdout. It needs a `verbosity: int` attribute and `info`, `success`, `error` and `debug`
  methods that each take a message string.

All recipes in one call run inside a single
{func}`transaction.atomic() <django.db.transaction.atomic>` block.

## Management command

```console
$ python manage.py brok [recipe ...] [--seed SEED] [--flush] [--no-input] [-v {0,1,2,3}]
```

Runs every registered recipe in dependency order. If you name recipes, only those and their
dependencies run. An unknown name exits with a `CommandError`.

`--seed SEED`
: Call every registered seeder with `SEED` before running recipes.

`--flush`
: Delete all data in the default database before running recipes, using Django's `flush`.
  The recipes are checked first, so an unknown name or a cycle fails before anything is
  deleted. Asks for confirmation unless `--no-input` is given; any answer other than `yes`
  cancels without deleting or running anything.

`--no-input`, `--noinput`
: Don't ask for confirmation before flushing.

Steps run in this order: check recipes, flush, seed, run recipes.

| Verbosity | Output |
| --- | --- |
| `0` | Nothing |
| `1` (default) | Each recipe as it starts and finishes; errors to stderr |
| `2`+ | Also the resolved execution order |

## Recipe discovery

When the `brok` app is ready, it imports the `recipes` module of every app in
`INSTALLED_APPS`, using {func}`django.utils.module_loading.autodiscover_modules`.

## Exceptions

All exceptions live in `brok.exceptions` and inherit from `BrokException`.

```{eval-rst}
.. autoexception:: brok.exceptions.BrokException

.. autoexception:: brok.exceptions.RecipeAlreadyRegisteredException

.. autoexception:: brok.exceptions.DuplicatedDependenciesException

.. autoexception:: brok.exceptions.UnknownRecipeError

.. autoexception:: brok.exceptions.CircularDependencyError

.. autoexception:: brok.exceptions.RecipeExecutionError
```

`RecipeExecutionError` is raised from the original exception, so the traceback shows both
the recipe that failed and the underlying cause.
