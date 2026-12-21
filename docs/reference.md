# Reference

## Python API

```{eval-rst}
.. autofunction:: brok.register

.. autofunction:: brok.run
```

`run()` accepts:

`recipes`
: A list of recipe names to run in the given order. If omitted, every registered recipe runs
  in dependency order. A list is not dependency-resolved; see
  [running a subset](guides/recipes.md#running-a-subset).

`reporter`
: An object that receives progress messages. Defaults to a `ConsoleReporter` that prints to
  stdout. It needs a `verbosity: int` attribute and `info`, `success`, `error` and `debug`
  methods that each take a message string.

All recipes in one call run inside a single
{func}`transaction.atomic() <django.db.transaction.atomic>` block.

## Management command

```console
$ python manage.py brok [-v {0,1,2,3}]
```

Runs every registered recipe in dependency order.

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
