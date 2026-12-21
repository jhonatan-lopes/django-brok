# Writing recipes

## Registering a recipe

Decorate any callable that takes no arguments with {func}`brok.register`:

```python
from brok import register


@register("organisations")
def seed_organisations() -> None: ...
```

Rules enforced when your recipe modules are imported:

- Each name can be registered only once (`RecipeAlreadyRegisteredException`).
- Each function can be registered under only one name (`RecipeAlreadyRegisteredException`).
- `depends_on` must be a list or tuple (`TypeError`) with no repeated entries
  (`DuplicatedDependenciesException`).

## Dependencies

`depends_on` lists the names of recipes that must have run before this one. brok builds a
dependency graph from all registered recipes and runs them in topological order:

```python
@register("organisations")
def seed_organisations() -> None: ...


@register("users", depends_on=["organisations"])
def seed_users() -> None: ...


@register("products")
def seed_products() -> None: ...


@register("orders", depends_on=["users", "products"])
def seed_orders() -> None: ...
```

Dependencies can cross app boundaries: a recipe in `commerce` can depend on a recipe in
`identity`. Before any recipe runs, brok checks the whole graph:

- A name in `depends_on` that doesn't match a registered recipe (usually a typo) raises
  `UnknownRecipeError`. The error lists every offending recipe and dependency.
- A cycle (`a → b → a`) raises `CircularDependencyError`.

## Where recipes live

When Django starts, brok imports the `recipes` module of every app in `INSTALLED_APPS`. That
can be a single file or a package:

```text
shop/
├── models.py
├── factories.py
└── recipes/
    ├── __init__.py      # from . import catalog, commerce
    ├── catalog.py
    └── commerce.py
```

If you use a package, import its submodules in `__init__.py`, or their recipes won't be
registered.

## Keep recipes small and focused

A good recipe creates one kind of thing and reads what it needs from the database:

```python
@register("users", depends_on=["organisations"])
def seed_users() -> None:
    for org in Organisation.objects.order_by("pk"):
        UserFactory.create_batch(5, organisation=org)
```

This keeps recipes reusable: a test that only needs users can run just the `users` recipe,
which brings in `organisations` (see [running a subset](#running-a-subset)).

Put the counts in one constants module so the whole dataset can be resized in one place:

```python
# shop/recipes/constants.py
ORGS = 4
USERS_PER_ORG = 5
```

## Running a subset

Name the recipes you want, and brok runs them along with everything they depend on,
directly or indirectly:

```console
$ python manage.py brok users products
```

```python
brok.run(["users", "products"])
```

Here brok runs `organisations`, `users`, `categories` and `products`, and nothing else.

- The subset runs in the **same relative order as a full run**, whatever order you list the
  names in, so seeded data stays reproducible.
- An unknown name raises `UnknownRecipeError` before anything runs. On the command line, it
  exits with a one-line error instead of a traceback.
- The whole registry is still checked, so a typo or a cycle in an unrelated recipe still
  fails the run.

## Running recipes from Python

The management command is a thin wrapper around {func}`brok.run`, which you can call
anywhere you have database access, for example in a test fixture or a custom command:

```python
import brok

brok.run()
```

### Controlling output

`run()` prints progress to stdout by default. To silence it, for example in tests, pass a
reporter with verbosity `0`:

```python
from brok.runner import ConsoleReporter

brok.run(reporter=ConsoleReporter(verbosity=0))
```

Any object with a `verbosity` attribute and `info`, `success`, `error` and `debug` methods
can serve as a reporter.
