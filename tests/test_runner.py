from unittest.mock import Mock, patch

import pytest

from brok.exceptions import RecipeExecutionError, UnknownRecipeError
from brok.registry import RecipeRegistryEntry, Registry
from brok.runner import run


@patch("brok.runner.get_registry")
class TestRun:
    def test_happy_path(self, mock_registry, db):
        callable_a = Mock(return_value=True)
        callable_b = Mock(return_value=True)
        callable_c = Mock(return_value=True)
        callable_d = Mock(return_value=True)
        recipe_a = RecipeRegistryEntry(callable=callable_a, depends_on=())
        recipe_b = RecipeRegistryEntry(callable=callable_b, depends_on=("A",))
        recipe_c = RecipeRegistryEntry(callable=callable_c, depends_on=("A",))
        recipe_d = RecipeRegistryEntry(callable=callable_d, depends_on=("B", "C"))
        registry: Registry = {
            "A": recipe_a,
            "B": recipe_b,
            "C": recipe_c,
            "D": recipe_d,
        }

        mock_registry.return_value = registry

        run()

        callable_a.assert_called_once()
        callable_b.assert_called_once()
        callable_c.assert_called_once()
        callable_d.assert_called_once()

    def test_execution_failure(self, mock_registry, db):
        callable_a = Mock(side_effect=Exception("Test error"))
        callable_b = Mock(return_value=True)
        callable_c = Mock(return_value=True)
        callable_d = Mock(return_value=True)
        recipe_a = RecipeRegistryEntry(callable=callable_a, depends_on=())
        recipe_b = RecipeRegistryEntry(callable=callable_b, depends_on=("A",))
        recipe_c = RecipeRegistryEntry(callable=callable_c, depends_on=("A",))
        recipe_d = RecipeRegistryEntry(callable=callable_d, depends_on=("B", "C"))
        registry: Registry = {
            "A": recipe_a,
            "B": recipe_b,
            "C": recipe_c,
            "D": recipe_d,
        }

        mock_registry.return_value = registry

        with pytest.raises(RecipeExecutionError):
            run()

        callable_a.assert_called_once()
        callable_b.assert_not_called()
        callable_c.assert_not_called()
        callable_d.assert_not_called()

    def test_unknown_dependency_fails_before_running_any_recipe(
        self, mock_registry, db
    ):
        callable_a = Mock(return_value=True)
        mock_registry.return_value = {
            "A": RecipeRegistryEntry(callable=callable_a, depends_on=()),
            "B": RecipeRegistryEntry(callable=Mock(), depends_on=("typo",)),
        }

        with pytest.raises(UnknownRecipeError):
            run()

        callable_a.assert_not_called()

    def test_runs_requested_recipes_with_their_dependencies(self, mock_registry, db):
        calls = []
        callable_a = Mock(side_effect=lambda: calls.append("A"))
        callable_b = Mock(side_effect=lambda: calls.append("B"))
        callable_c = Mock(side_effect=lambda: calls.append("C"))
        callable_d = Mock(side_effect=lambda: calls.append("D"))
        recipe_a = RecipeRegistryEntry(callable=callable_a, depends_on=())
        recipe_b = RecipeRegistryEntry(callable=callable_b, depends_on=("A",))
        recipe_c = RecipeRegistryEntry(callable=callable_c, depends_on=("B",))
        recipe_d = RecipeRegistryEntry(callable=callable_d, depends_on=())
        registry: Registry = {
            "A": recipe_a,
            "B": recipe_b,
            "C": recipe_c,
            "D": recipe_d,
        }

        mock_registry.return_value = registry

        run(["C"])

        assert calls == ["A", "B", "C"]
        callable_d.assert_not_called()

    def test_unknown_requested_recipe_fails_before_running_any_recipe(
        self, mock_registry, db
    ):
        callable_a = Mock(return_value=True)
        recipe_a = RecipeRegistryEntry(callable=callable_a, depends_on=())
        registry: Registry = {"A": recipe_a}

        mock_registry.return_value = registry

        with pytest.raises(UnknownRecipeError, match="'typo'"):
            run(["A", "typo"])

        callable_a.assert_not_called()

    @patch("brok.runner.apply_seed")
    def test_seed_is_applied_before_any_recipe(
        self, mock_apply_seed, mock_registry, db
    ):
        calls = []
        mock_apply_seed.side_effect = lambda seed: calls.append(f"seed {seed}")
        callable_a = Mock(side_effect=lambda: calls.append("A"))
        recipe_a = RecipeRegistryEntry(callable=callable_a, depends_on=())
        registry: Registry = {"A": recipe_a}

        mock_registry.return_value = registry

        run(seed=42)

        assert calls == ["seed 42", "A"]

    @patch("brok.runner.apply_seed")
    def test_no_seed_by_default(self, mock_apply_seed, mock_registry, db):
        callable_a = Mock(return_value=True)
        recipe_a = RecipeRegistryEntry(callable=callable_a, depends_on=())
        registry: Registry = {"A": recipe_a}

        mock_registry.return_value = registry

        run()

        mock_apply_seed.assert_not_called()
        callable_a.assert_called_once()

    @patch("brok.runner.apply_seed")
    def test_seed_is_not_applied_when_validation_fails(
        self, mock_apply_seed, mock_registry, db
    ):
        callable_a = Mock(return_value=True)
        recipe_a = RecipeRegistryEntry(callable=callable_a, depends_on=())
        registry: Registry = {"A": recipe_a}

        mock_registry.return_value = registry

        with pytest.raises(UnknownRecipeError):
            run(["typo"], seed=42)

        mock_apply_seed.assert_not_called()
