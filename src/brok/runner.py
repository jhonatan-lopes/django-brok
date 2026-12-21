from typing import Protocol

from django.db import transaction

from brok.dependencies import get_execution_order
from brok.exceptions import RecipeExecutionError
from brok.registry import get_registry


class Reporter(Protocol):
    verbosity: int

    def info(self, message: str) -> None: ...

    def success(self, message: str) -> None: ...

    def error(self, message: str) -> None: ...

    def debug(self, message: str) -> None: ...


class ConsoleReporter(Reporter):
    def __init__(self, verbosity: int = 1) -> None:
        self.verbosity = verbosity

    def info(self, message: str) -> None:
        if self.verbosity >= 1:
            print(message)  # noqa: T201

    def debug(self, message: str) -> None:
        if self.verbosity >= 2:
            print(message)  # noqa: T201

    success = error = info


def run(recipes: list[str] | None = None, reporter: Reporter | None = None) -> None:
    """Run the collected recipes."""
    if reporter is None:
        reporter = ConsoleReporter()

    registry = get_registry()
    if recipes is None:
        execution_order = get_execution_order(registry)
    else:
        execution_order = recipes

    reporter.info("Running recipes...")

    reporter.debug(f"Execution order: {execution_order}")

    with transaction.atomic():
        for recipe_key in execution_order:
            reporter.info(f"Running recipe: {recipe_key}")

            recipe = registry[recipe_key]
            try:
                recipe.callable()
            except (KeyboardInterrupt, SystemExit):
                reporter.error("Recipe execution interrupted")
                raise
            except Exception as e:
                msg = f"An error occurred while running the '{recipe_key}' recipe"
                reporter.error(msg)
                raise RecipeExecutionError(msg) from e

            reporter.success(f"Recipe '{recipe_key}' completed successfully")
