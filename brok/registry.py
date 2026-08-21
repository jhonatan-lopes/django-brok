from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol, TypeAlias, TypeVar

from brok.exceptions import (
    DuplicatedDependenciesException,
    RecipeAlreadyRegisteredException,
)


class NamedCallable(Protocol):
    """A callable with a name."""

    @property
    def __name__(self) -> str: ...

    def __call__(self, *args: Any, **kwargs: Any) -> Any:  # noqa: ANN401
        ...


F = TypeVar("F", bound=NamedCallable)
Dependencies: TypeAlias = tuple[str, ...]


@dataclass(frozen=True)
class RecipeRegistryEntry:
    """An entry in the registry mapping"""

    callable: NamedCallable
    depends_on: Dependencies


Registry: TypeAlias = dict[str, RecipeRegistryEntry]


_REGISTRY: Registry = {}


def register(
    name: str, *, depends_on: tuple[str, ...] | list[str] | None = None
) -> Callable[[F], F]:
    """Register a recipe

    Raises:
        RecipeAlreadyRegisteredException: if another recipe was already registered with
            this function/name.
        DuplicatedDependenciesException: if a dependency is specified more than once.
        TypeError: if 'depends_on' is not a list or tuple.

    Args:
        name (str): The name of the recipe registered. Must be unique across all
            registered recipes.
        depends_on (tuple[str, ...] | list[str] | None): a list of recipes that this recipe
            depends on (optional).
    """
    if depends_on is not None and not isinstance(depends_on, (list, tuple)):
        msg = f"'depends_on' must be a list or tuple, got {type(depends_on).__name__}"
        raise TypeError(msg)

    if depends_on is None:
        dependencies = ()
    else:
        dependencies = tuple(depends_on)

    duplicated_dependencies = _duplicated_dependencies(dependencies)
    if duplicated_dependencies:
        msg = _format_dependency_error_message(duplicated_dependencies, name)
        raise DuplicatedDependenciesException(msg)

    def decorator(fn: F) -> F:
        if name in _REGISTRY:
            msg = f"'{name}' recipe is already registered"
            raise RecipeAlreadyRegisteredException(msg)

        for existing_name, existing_entry in _REGISTRY.items():
            if existing_entry.callable is fn:
                msg = f"'{fn.__name__}' already registered as '{existing_name}'"
                raise RecipeAlreadyRegisteredException(msg)

        _REGISTRY[name] = RecipeRegistryEntry(callable=fn, depends_on=dependencies)

        return fn

    return decorator


def get_registry() -> Registry:
    """Get the registry.

    Returns:
        Registry: the registry.
    """
    return _REGISTRY.copy()


def _duplicated_dependencies(dependencies: Dependencies) -> Dependencies:
    """Validates that dependencies are unique for a given recipe.

    Raises:
        DuplicatedDependenciesException: if a dependency is specified more than once.

    Args:
        dependencies (Dependencies): a list of dependencies.

    Returns:
        Dependencies: a list of validated dependencies.
    """
    if not dependencies:
        return ()

    seen: list[str] = []
    duplicates: list[str] = []

    for dependency in dependencies:
        if dependency in seen:
            duplicates.append(dependency)
        else:
            seen.append(dependency)

    if duplicates:
        # Remove duplicates from the list while preserving order
        return tuple(dict.fromkeys(duplicates))

    return ()


def _format_dependency_error_message(duplicates: Dependencies, recipe_name: str) -> str:
    """Formats the error message when the dependencies are not unique.

    Args:
        duplicates (Dependencies): Set of duplicates found.
        recipe_name (str): The name of the recipe for these dependencies.

    Returns:
        str: The formatted error message.
    """
    # Remove duplicates from the list while preserving order
    quoted = [f"'{name}'" for name in list(dict.fromkeys(duplicates))]

    if len(quoted) == 1:
        noun = "dependency"
        names = quoted[0]
    else:
        noun = "dependencies"
        first_names = ", ".join(quoted[:-1])
        last_name = quoted[-1]
        names = f"{first_names} and {last_name}"

    return f"Recipe '{recipe_name}' lists {noun} {names} more than once"
