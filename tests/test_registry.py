from unittest import TestCase
from unittest.mock import patch

from brok import exceptions
from brok.registry import (
    _REGISTRY,
    _duplicated_dependencies,
    _format_dependency_error_message,
    register,
)


@patch.dict("brok.registry._REGISTRY", clear=True)
class TestRegister(TestCase):
    def test_happy_path(self):
        @register("recipe-1")
        def recipe() -> bool:
            return True

        self.assertIn("recipe-1", _REGISTRY)
        entry = _REGISTRY["recipe-1"]
        self.assertIs(entry.callable, recipe)
        self.assertListEqual(entry.depends_on, [])

    def test_multiple_valid_registrations(self):
        @register("recipe-1")
        def recipe_1() -> bool:
            return True

        @register("recipe-2")
        def recipe_2() -> bool:
            return True

        self.assertIn("recipe-1", _REGISTRY)
        entry = _REGISTRY["recipe-1"]
        self.assertIs(entry.callable, recipe_1)
        self.assertListEqual(entry.depends_on, [])

        self.assertIn("recipe-2", _REGISTRY)
        entry = _REGISTRY["recipe-2"]
        self.assertIs(entry.callable, recipe_2)
        self.assertListEqual(entry.depends_on, [])

    def test_depends_on(self):
        @register("recipe-1", depends_on=["recipe-2", "recipe-3"])
        def recipe() -> bool:
            return True

        self.assertIn("recipe-1", _REGISTRY)
        entry = _REGISTRY["recipe-1"]
        self.assertIs(entry.callable, recipe)
        self.assertListEqual(entry.depends_on, ["recipe-2", "recipe-3"])

    def test_already_registered(self):
        @register("recipe-1")
        def recipe_1() -> bool:
            return True

        # Re-register the same recipe under a different name:
        with self.assertRaisesRegex(
            exceptions.RecipeAlreadyRegisteredException,
            "'recipe-1' recipe is already registered",
        ):

            @register("recipe-1")
            def recipe_2() -> bool:
                return True

    def test_duplicate_callable(self):
        @register("recipe-1")
        def recipe_callable() -> bool:
            return True

        # Re-register the same recipe under a different name:
        with self.assertRaisesRegex(
            exceptions.RecipeAlreadyRegisteredException,
            "'recipe_callable' already registered as 'recipe-1'",
        ):
            register("recipe-2")(recipe_callable)

    def test_duplicate_dependencies(self):
        with self.assertRaisesRegex(
            exceptions.DuplicatedDependenciesException,
            "Recipe 'recipe-1' lists dependency 'dep1' more than once",
        ):

            @register("recipe-1", depends_on=["dep1", "dep2", "dep1"])
            def recipe_callable() -> bool:
                return True


class TestDuplicatedDependencies(TestCase):
    def test_valid_case(self):
        dependencies = ["dep1", "dep2", "dep3"]
        duplicated_dependencies = _duplicated_dependencies(dependencies)
        self.assertListEqual(duplicated_dependencies, [])

    def test_no_dependencies(self):
        duplicated_dependencies = _duplicated_dependencies([])
        self.assertListEqual(duplicated_dependencies, [])

    def test_duplicates(self):
        duplicated_dependencies = _duplicated_dependencies(
            ["dep1", "dep3", "dep1", "dep2"]
        )
        self.assertListEqual(duplicated_dependencies, ["dep1"])

    def test_multiple_duplicates(self):
        duplicated_dependencies = _duplicated_dependencies(
            ["dep1", "dep3", "dep1", "dep1", "dep2", "dep3"]
        )
        self.assertListEqual(duplicated_dependencies, ["dep1", "dep3"])


class TestFormatDependencyErrorMessage(TestCase):
    def test_format_single(self):
        msg = _format_dependency_error_message(["dep1"], "foo")
        self.assertEqual(msg, "Recipe 'foo' lists dependency 'dep1' more than once")

    def test_format_double(self):
        msg = _format_dependency_error_message(["dep1", "dep2"], "foo")
        self.assertEqual(
            msg, "Recipe 'foo' lists dependencies 'dep1' and 'dep2' more than once"
        )

    def test_format_multiple(self):
        msg = _format_dependency_error_message(["dep1", "dep2", "dep3"], "foo")
        self.assertEqual(
            msg,
            "Recipe 'foo' lists dependencies 'dep1', 'dep2' and 'dep3' more than once",
        )

    def test_format_removes_duplicates(self):
        msg = _format_dependency_error_message(["dep1", "dep2", "dep2", "dep1"], "foo")
        self.assertEqual(
            msg, "Recipe 'foo' lists dependencies 'dep1' and 'dep2' more than once"
        )
