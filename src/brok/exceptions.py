class BrokException(Exception):
    """Base exception for django-brok"""


class RecipeAlreadyRegisteredException(BrokException):
    """A recipe is already registered under this name"""


class DuplicatedDependenciesException(BrokException):
    """A recipe has a duplicated dependency"""


class UnknownRecipeError(BrokException):
    """A recipe name does not match any registered recipe"""


class CircularDependencyError(BrokException):
    """A cycle was detected in the registered recipes"""


class RecipeExecutionError(BrokException):
    """An error occurred while running a recipe"""
