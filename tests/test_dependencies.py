import pytest

from brok.dependencies import (
    _registry_to_dag,
    _validate_dependencies,
    get_execution_order,
)
from brok.exceptions import (
    BrokException,
    CircularDependencyError,
    UnknownRecipeError,
)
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


class TestValidateDependencies:
    def test_empty_registry(self):
        _validate_dependencies({})

    def test_all_dependencies_registered(self):
        registry: Registry = {
            "A": RecipeRegistryEntry(callable=lambda: True, depends_on=()),
            "B": RecipeRegistryEntry(callable=lambda: True, depends_on=("A",)),
            "C": RecipeRegistryEntry(callable=lambda: True, depends_on=("A", "B")),
        }

        _validate_dependencies(registry)

    def test_dependency_registered_after_its_dependent(self):
        registry: Registry = {
            "B": RecipeRegistryEntry(callable=lambda: True, depends_on=("A",)),
            "A": RecipeRegistryEntry(callable=lambda: True, depends_on=()),
        }

        _validate_dependencies(registry)

    def test_self_dependency_is_left_to_cycle_detection(self):
        registry: Registry = {
            "A": RecipeRegistryEntry(callable=lambda: True, depends_on=("A",)),
        }

        _validate_dependencies(registry)

    def test_unknown_dependency(self):
        registry: Registry = {
            "A": RecipeRegistryEntry(callable=lambda: True, depends_on=()),
            "B": RecipeRegistryEntry(callable=lambda: True, depends_on=("A", "typo")),
        }

        with pytest.raises(UnknownRecipeError) as exc_info:
            _validate_dependencies(registry)

        assert str(exc_info.value) == (
            "Recipes depend on unregistered recipes: 'B' depends on 'typo'"
        )

    def test_reports_every_unknown_dependency_in_registry_order(self):
        registry: Registry = {
            "A": RecipeRegistryEntry(callable=lambda: True, depends_on=("x",)),
            "B": RecipeRegistryEntry(callable=lambda: True, depends_on=("A",)),
            "C": RecipeRegistryEntry(callable=lambda: True, depends_on=("y", "B", "z")),
        }

        with pytest.raises(UnknownRecipeError) as exc_info:
            _validate_dependencies(registry)

        assert str(exc_info.value) == (
            "Recipes depend on unregistered recipes: "
            "'A' depends on 'x'; 'C' depends on 'y'; 'C' depends on 'z'"
        )

    def test_name_matching_is_case_sensitive(self):
        registry: Registry = {
            "users": RecipeRegistryEntry(callable=lambda: True, depends_on=()),
            "orders": RecipeRegistryEntry(callable=lambda: True, depends_on=("Users",)),
        }

        with pytest.raises(UnknownRecipeError, match="'orders' depends on 'Users'"):
            _validate_dependencies(registry)

    def test_is_a_brok_exception(self):
        with pytest.raises(BrokException):
            _validate_dependencies(
                {"A": RecipeRegistryEntry(callable=lambda: True, depends_on=("typo",))}
            )


class TestGetExecutionOrder:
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

        execution_order = get_execution_order(registry)

        assert execution_order == ["A", "B", "C", "D"]

    def test_keep_insertion_order(self):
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

        execution_order = get_execution_order(registry)

        # Since B and C tie (their order doesn't matter amongst themselves), the tie-break is
        # which one was inserted first in the registry:
        assert execution_order == ["A", "C", "B", "D"]

    def test_detects_circular_dependencies(self):
        recipe_a = RecipeRegistryEntry(callable=lambda: True, depends_on=("C",))
        recipe_b = RecipeRegistryEntry(callable=lambda: True, depends_on=("A",))
        recipe_c = RecipeRegistryEntry(callable=lambda: True, depends_on=("B",))

        # C -> B -> A -> C (a cycle back to C)
        registry: Registry = {
            "A": recipe_a,
            "C": recipe_b,
            "B": recipe_c,
        }

        with pytest.raises(
            CircularDependencyError,
            match="A circular dependency was detected in the registered recipes.",
        ):
            get_execution_order(registry)

    def test_detects_unknown_dependency(self):
        registry: Registry = {
            "A": RecipeRegistryEntry(callable=lambda: True, depends_on=()),
            "B": RecipeRegistryEntry(callable=lambda: True, depends_on=("A", "typo")),
        }

        with pytest.raises(
            UnknownRecipeError,
            match="Recipes depend on unregistered recipes: 'B' depends on 'typo'$",
        ):
            get_execution_order(registry)

    def test_unknown_dependency_is_reported_before_cycles(self):
        registry: Registry = {
            "A": RecipeRegistryEntry(callable=lambda: True, depends_on=("B",)),
            "B": RecipeRegistryEntry(callable=lambda: True, depends_on=("A", "typo")),
        }

        with pytest.raises(UnknownRecipeError):
            get_execution_order(registry)
