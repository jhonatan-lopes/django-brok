from django.db import transaction

from brok.dependencies import get_execution_order
from brok.exceptions import RecipeExecutionError
from brok.registry import get_registry


def run() -> None:
    """Run the collected recipes."""
    registry = get_registry()
    execution_order = get_execution_order(registry)

    with transaction.atomic():
        for recipe_key in execution_order:
            recipe = registry[recipe_key]
            try:
                recipe.callable()
            except (KeyboardInterrupt, SystemExit):
                raise
            except Exception as e:
                msg = f"An error occurred while running the '{recipe_key}' recipe"
                raise RecipeExecutionError(msg) from e
