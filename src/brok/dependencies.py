from collections.abc import Collection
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


def _validate_targets(registry: Registry, targets: Collection[str]) -> None:
    """Check that every requested recipe is registered.

    Raises:
        UnknownRecipeError: if any requested name is not registered.
    """
    unknown = [name for name in dict.fromkeys(targets) if name not in registry]

    if unknown:
        names = ", ".join(f"'{name}'" for name in unknown)
        msg = f"Unknown recipes requested: {names}"
        raise UnknownRecipeError(msg)


def _with_dependencies(registry: Registry, targets: Collection[str]) -> set[str]:
    """Collect the targets and every recipe they depend on, directly or transitively."""
    collected: set[str] = set()
    pending = list(targets)

    while pending:
        name = pending.pop()
        if name not in collected:
            collected.add(name)
            pending.extend(registry[name].depends_on)

    return collected


def get_execution_order(
    registry: Registry, targets: Collection[str] | None = None
) -> ExecutionOrder:
    """Gets the execution order for the dependencies in the given registry.

    This is the static order for the equivalent DAG. With `targets`, it is that same
    order restricted to the targets and their dependencies, so a subset always runs in
    the same relative order as a full run.

    Raises:
        UnknownRecipeError: if a recipe depends on a name that is not registered, or a
            target is not registered.
        CircularDependencyError: if a cycle (circular dependency) is detected in the recipes.

    Args:
        Registry: the registry of recipes.
        targets: names of the recipes to run (optional). Defaults to every recipe.

    Returns:
        ExecutionOrder: the order in which the graph must be executed to satisfy dependency requirements.
    """
    _validate_dependencies(registry)
    if targets is not None:
        _validate_targets(registry, targets)

    dag = _registry_to_dag(registry)

    try:
        ts = TopologicalSorter(dag)
        static_order = list(ts.static_order())
    except CycleError as e:
        msg = "A circular dependency was detected in the registered recipes."
        raise CircularDependencyError(msg) from e

    if targets is None:
        return static_order

    needed = _with_dependencies(registry, targets)
    return [name for name in static_order if name in needed]
