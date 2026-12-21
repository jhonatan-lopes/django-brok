# Getting started

## Requirements

- Python 3.10 to 3.14
- Django 5.2, 6.0 or 6.1

## Installation

brok is a development tool, so install it as a development dependency. The `factory-boy`
extra adds [factory-boy](https://factoryboy.readthedocs.io/), which is recommended but not
required:

```console
$ uv add --dev "django-brok[factory-boy]"
# or
$ pip install "django-brok[factory-boy]"
```

Then add `brok` to `INSTALLED_APPS`, **in your development and test settings only**:

```python
# settings/dev.py
INSTALLED_APPS += ["brok"]
```

brok finds recipes when its app loads. If `brok` isn't installed in your production
settings, your `recipes` modules (and the factory-boy imports in them) are never imported
there.

## Your first recipe

Create a `recipes.py` module (or a `recipes/` package) in any installed app. brok
auto-discovers it, the same way the Django admin discovers `admin.py`.

```python
# library/recipes.py
from brok import register

from library.models import Author, Book


@register("authors")
def seed_authors() -> None:
    Author.objects.create(name="Ada Example")
    Author.objects.create(name="Grace Sample")


@register("books", depends_on=["authors"])
def seed_books() -> None:
    for author in Author.objects.order_by("pk"):
        Book.objects.create(title=f"A book by {author.name}", author=author)
```

A recipe is any callable that takes no arguments. Give each one a **unique name**, and use
`depends_on` to list the names of the recipes that must run before it.

## Running recipes

```console
$ python manage.py brok
Running recipes...
Running recipe: authors
Recipe 'authors' completed successfully
Running recipe: books
Recipe 'books' completed successfully
```

- Recipes run in **dependency order**. Recipes that don't depend on each other run in a
  stable order based on registration.
- All recipes run in **one database transaction**. If any recipe fails, everything is rolled
  back and the command raises a `RecipeExecutionError` that names the failing recipe.
- Name recipes to run only those and their dependencies: `python manage.py brok books`.
- Pass `--seed 42` to get the same data on every run (see {doc}`guides/deterministic-seeding`).
- Use `-v 0` to silence the output, or `-v 2` to also print the execution order.

## Resetting

By default, brok **adds** data; it does not clear it first. Running it twice creates
everything twice, or fails on unique constraints. To start over, pass `--flush`:

```console
$ python manage.py brok --flush
```

brok asks for confirmation, deletes all data in the database (like Django's `flush`), and
then runs the recipes. Add `--no-input` to skip the prompt, for example in scripts.

brok checks the recipes **before** flushing, so a typo in a recipe name fails without
deleting anything.

## Next steps

- Generate realistic data with {doc}`guides/factory-boy`.
- Make every run produce the same data with {doc}`guides/deterministic-seeding`.
- Reuse your recipes in {doc}`guides/bdd`.
