from unittest.mock import patch

import pytest

from brok.dependencies import _registry_to_dag, get_execution_order
from brok.exceptions import CircularDependencyError
from brok.registry import RecipeRegistryEntry, Registry


class TestRegistryToDAG:
    def test_happy_path(self):
        recipe_a = RecipeRegistryEntry(callable=lambda: True, depends_on=())
        recipe_b = RecipeRegistryEntry(callable=lambda: True, depends_on=("A",))
        recipe_c = RecipeRegistryEntry(callable=lambda: True, depends_on=("A",))
        recipe_d = RecipeRegistryEntry(callable=lambda: True, depends_on=("B", "C"))
        registry: Registry = {
            "A": recipe_a,
            "B": recipe_b,
            "C": recipe_c,
            "D": recipe_d,
        }

        dag = _registry_to_dag(registry)

        assert dag == {"A": (), "B": ("A",), "C": ("A",), "D": ("B", "C")}


@patch("brok.dependencies.get_registry")
class TestGetExecutionOrder:
    def test_happy_path(self, mock_get_registry):
        recipe_a = RecipeRegistryEntry(callable=lambda: True, depends_on=())
        recipe_b = RecipeRegistryEntry(callable=lambda: True, depends_on=("A",))
        recipe_c = RecipeRegistryEntry(callable=lambda: True, depends_on=("A",))
        recipe_d = RecipeRegistryEntry(callable=lambda: True, depends_on=("B", "C"))
        registry: Registry = {
            "A": recipe_a,
            "B": recipe_b,
            "C": recipe_c,
            "D": recipe_d,
        }

        mock_get_registry.return_value = registry

        execution_order = get_execution_order()

        assert execution_order == ["A", "B", "C", "D"]

    def test_keep_insertion_order(self, mock_get_registry):
        recipe_a = RecipeRegistryEntry(callable=lambda: True, depends_on=())
        recipe_b = RecipeRegistryEntry(callable=lambda: True, depends_on=("A",))
        recipe_c = RecipeRegistryEntry(callable=lambda: True, depends_on=("A",))
        recipe_d = RecipeRegistryEntry(callable=lambda: True, depends_on=("B", "C"))
        # Insert C before B
        registry: Registry = {
            "A": recipe_a,
            "C": recipe_b,
            "B": recipe_c,
            "D": recipe_d,
        }

        mock_get_registry.return_value = registry

        execution_order = get_execution_order()

        # Since B and C tie (their order doesn't matter amongst themselves), the tie-break is
        # which one was inserted first in the registry:
        assert execution_order == ["A", "C", "B", "D"]

    def test_detects_circular_dependencies(self, mock_get_registry):
        recipe_a = RecipeRegistryEntry(callable=lambda: True, depends_on=("C",))
        recipe_b = RecipeRegistryEntry(callable=lambda: True, depends_on=("A",))
        recipe_c = RecipeRegistryEntry(callable=lambda: True, depends_on=("B",))

        # C -> B -> A -> C (a cycle back to C)
        registry: Registry = {
            "A": recipe_a,
            "C": recipe_b,
            "B": recipe_c,
        }

        mock_get_registry.return_value = registry

        with pytest.raises(
            CircularDependencyError,
            match="A circular dependency was detected in the registered recipes.",
        ):
            get_execution_order()
