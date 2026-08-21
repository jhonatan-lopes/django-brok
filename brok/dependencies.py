from graphlib import CycleError, TopologicalSorter
from typing import TypeAlias

from brok.exceptions import CircularDependencyError
from brok.registry import Registry, get_registry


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


def get_execution_order() -> ExecutionOrder:
    """Gets the execution order for the dependencies in the registry.

    This is the static order for the equivalent DAG.

    Raises:
        CircularDependencyError: if a cycle (circular dependency) is detected in the recipes.

    Returns:
        ExecutionOrder: the order in which the graph must be executed to satisfy dependency requirements.
    """
    registry = get_registry()
    dag = _registry_to_dag(registry)

    try:
        ts = TopologicalSorter(dag)
        static_order = ts.static_order()
        return list(static_order)
    except CycleError as e:
        msg = "A circular dependency was detected in the registered recipes."
        raise CircularDependencyError(msg) from e
