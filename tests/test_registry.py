from unittest.mock import patch

import pytest

from brok import exceptions
from brok.registry import (
    _REGISTRY,
    RecipeRegistryEntry,
    _duplicated_dependencies,
    _format_dependency_error_message,
    get_registry,
    register,
)


@patch.dict("brok.registry._REGISTRY", clear=True)
class TestRegister:
    def test_happy_path(self):
        @register("recipe-1")
        def recipe() -> bool:
            return True

        assert "recipe-1" in _REGISTRY
        entry = _REGISTRY["recipe-1"]
        assert entry.callable is recipe
        assert entry.depends_on == ()

    def test_multiple_valid_registrations(self):
        @register("recipe-1")
        def recipe_1() -> bool:
            return True

        @register("recipe-2")
        def recipe_2() -> bool:
            return True

        assert "recipe-1" in _REGISTRY
        entry = _REGISTRY["recipe-1"]
        assert entry.callable is recipe_1
        assert entry.depends_on == ()

        assert "recipe-2" in _REGISTRY
        entry = _REGISTRY["recipe-2"]
        assert entry.callable is recipe_2
        assert entry.depends_on == ()

    def test_depends_on(self):
        @register("recipe-1", depends_on=["recipe-2", "recipe-3"])
        def recipe() -> bool:
            return True

        assert "recipe-1" in _REGISTRY
        entry = _REGISTRY["recipe-1"]
        assert entry.callable is recipe
        assert entry.depends_on == ("recipe-2", "recipe-3")

    def test_already_registered(self):
        @register("recipe-1")
        def recipe_1() -> bool:
            return True

        # Re-register the same recipe under a different name:
        with pytest.raises(
            exceptions.RecipeAlreadyRegisteredException,
            match="'recipe-1' recipe is already registered",
        ):

            @register("recipe-1")
            def recipe_2() -> bool:
                return True

    def test_duplicate_callable(self):
        @register("recipe-1")
        def recipe_callable() -> bool:
            return True

        # Re-register the same recipe under a different name:
        with pytest.raises(
            exceptions.RecipeAlreadyRegisteredException,
            match="'recipe_callable' already registered as 'recipe-1'",
        ):
            register("recipe-2")(recipe_callable)

    def test_duplicate_dependencies(self):
        with pytest.raises(
            exceptions.DuplicatedDependenciesException,
            match="Recipe 'recipe-1' lists dependency 'dep1' more than once",
        ):

            @register("recipe-1", depends_on=["dep1", "dep2", "dep1"])
            def recipe_callable() -> bool:
                return True

    @pytest.mark.parametrize(
        "dependencies",
        [
            ["dep1", "dep2"],
            ("dep1", "dep2"),
        ],
        ids=["list", "tuple"],
    )
    def test_dependencies_types_converts_to_tuple(self, dependencies):
        @register("recipe-1", depends_on=dependencies)
        def recipe_callable() -> bool:
            return True

        assert "recipe-1" in _REGISTRY
        entry = _REGISTRY["recipe-1"]
        assert entry.depends_on == ("dep1", "dep2")

    @pytest.mark.parametrize(
        "dependencies",
        [
            {"dep1", "dep2"},
            "a string",  # technically a sequence
        ],
        ids=["set", "string"],
    )
    def test_rejects_non_list_or_tuple_dependencies(self, dependencies):
        with pytest.raises(
            TypeError,
            match=f"'depends_on' must be a list or tuple, got {type(dependencies).__name__}",
        ):

            @register("recipe-1", depends_on=dependencies)
            def recipe_callable() -> bool:
                return True


@patch.dict("brok.registry._REGISTRY", clear=True)
class TestGetRegistry:
    def test_happy_path(self):
        @register("recipe-1", depends_on=("dep1", "dep2"))
        def recipe_callable() -> bool:
            return True

        assert get_registry() == {
            "recipe-1": RecipeRegistryEntry(
                callable=recipe_callable,
                depends_on=("dep1", "dep2"),
            ),
        }

    def test_do_not_modify_original_registry(self):
        registry = get_registry()
        assert registry == {}

        recipe = RecipeRegistryEntry(
            callable=lambda: True,
            depends_on=(),
        )
        registry["recipe-1"] = recipe
        assert _REGISTRY == {}
        assert registry == {
            "recipe-1": recipe,
        }


class TestDuplicatedDependencies:
    def test_valid_case(self):
        dependencies = ("dep1", "dep2", "dep3")
        duplicated_dependencies = _duplicated_dependencies(dependencies)
        assert duplicated_dependencies == ()

    def test_no_dependencies(self):
        duplicated_dependencies = _duplicated_dependencies([])
        assert duplicated_dependencies == ()

    def test_duplicates(self):
        duplicated_dependencies = _duplicated_dependencies(
            ("dep1", "dep3", "dep1", "dep2")
        )
        assert duplicated_dependencies == ("dep1",)

    def test_multiple_duplicates(self):
        duplicated_dependencies = _duplicated_dependencies(
            ("dep1", "dep3", "dep1", "dep1", "dep2", "dep3")
        )
        assert duplicated_dependencies == ("dep1", "dep3")


class TestFormatDependencyErrorMessage:
    def test_format_single(self):
        msg = _format_dependency_error_message(("dep1",), "foo")
        assert msg == "Recipe 'foo' lists dependency 'dep1' more than once"

    def test_format_double(self):
        msg = _format_dependency_error_message(("dep1", "dep2"), "foo")
        assert msg == "Recipe 'foo' lists dependencies 'dep1' and 'dep2' more than once"

    def test_format_multiple(self):
        msg = _format_dependency_error_message(("dep1", "dep2", "dep3"), "foo")
        assert (
            msg
            == "Recipe 'foo' lists dependencies 'dep1', 'dep2' and 'dep3' more than once"
        )

    def test_format_removes_duplicates(self):
        msg = _format_dependency_error_message(("dep1", "dep2", "dep2", "dep1"), "foo")
        assert msg == "Recipe 'foo' lists dependencies 'dep1' and 'dep2' more than once"
