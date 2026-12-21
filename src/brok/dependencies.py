from graphlib import CycleError, TopologicalSorter
from typing import TypeAlias

from brok.exceptions import CircularDependencyError, UnknownRecipeError
from brok.registry import Registry


DAG: TypeAlias = dict[str, tuple[str, ...]]  # Directed Acyclic Graph
ExecutionOrder: TypeAlias = list[str]


def _registry_to_dag(registry: Registry) -> DAG:
    """Convert the registry into a DAG.

    Args:
        Registry: the registry of recipes.

    Returns:
        DAG: The graph for the registered recipes.
    """
    dag: DAG = {}

    for key, entry in registry.items():
        dag[key] = entry.depends_on

    return dag


def _validate_dependencies(registry: Registry) -> None:
    """Check that every dependency names a registered recipe.

    Raises:
        UnknownRecipeError: if any recipe depends on an unregistered name.
    """
    problems = [
        f"'{name}' depends on '{dependency}'"
        for name, entry in registry.items()
        for dependency in entry.depends_on
        if dependency not in registry
    ]

    if problems:
        msg = f"Recipes depend on unregistered recipes: {'; '.join(problems)}"
        raise UnknownRecipeError(msg)


def get_execution_order(registry: Registry) -> ExecutionOrder:
    """Gets the execution order for the dependencies in the given registry.

    This is the static order for the equivalent DAG.

    Raises:
        UnknownRecipeError: if a recipe depends on a name that is not registered.
        CircularDependencyError: if a cycle (circular dependency) is detected in the recipes.

    Args:
        Registry: the registry of recipes.

    Returns:
        ExecutionOrder: the order in which the graph must be executed to satisfy dependency requirements.
    """
    _validate_dependencies(registry)
    dag = _registry_to_dag(registry)

    try:
        ts = TopologicalSorter(dag)
        static_order = ts.static_order()
        return list(static_order)
    except CycleError as e:
        msg = "A circular dependency was detected in the registered recipes."
        raise CircularDependencyError(msg) from e
