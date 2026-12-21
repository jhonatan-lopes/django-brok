from io import StringIO
from unittest.mock import Mock, patch

import pytest

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from brok.exceptions import RecipeExecutionError
from brok.management.commands.brok import DjangoReporter
from brok.registry import RecipeRegistryEntry, Registry


@pytest.fixture
def command():
    return BaseCommand(stdout=StringIO(), stderr=StringIO(), no_color=True)


class TestDjangoReporter:
    @pytest.mark.parametrize(
        ("method", "verbosity", "expected"),
        [
            ("info", 0, ""),
            ("info", 1, "hello\n"),
            ("info", 2, "hello\n"),
            ("success", 0, ""),
            ("success", 1, "hello\n"),
            ("success", 2, "hello\n"),
            ("debug", 0, ""),
            ("debug", 1, ""),
            ("debug", 2, "hello\n"),
        ],
    )
    def test_writes_to_stdout(self, command, method, verbosity, expected):
        reporter = DjangoReporter(command, verbosity)

        getattr(reporter, method)("hello")

        assert command.stdout.getvalue() == expected
        assert command.stderr.getvalue() == ""

    @pytest.mark.parametrize(
        ("verbosity", "expected"),
        [(0, ""), (1, "hello\n"), (2, "hello\n")],
    )
    def test_error_writes_to_stderr(self, command, verbosity, expected):
        reporter = DjangoReporter(command, verbosity)

        reporter.error("hello")

        assert command.stderr.getvalue() == expected
        assert command.stdout.getvalue() == ""

    def test_success_and_error_are_styled(self):
        command = BaseCommand(stdout=StringIO(), stderr=StringIO(), force_color=True)
        reporter = DjangoReporter(command, verbosity=1)

        reporter.success("ok")
        reporter.error("ko")

        assert command.stdout.getvalue() == command.style.SUCCESS("ok") + "\n"
        assert command.stderr.getvalue() == command.style.ERROR("ko") + "\n"


def _call(*args, **kwargs):
    stdout, stderr = StringIO(), StringIO()
    call_command("brok", *args, stdout=stdout, stderr=stderr, no_color=True, **kwargs)
    return stdout.getvalue(), stderr.getvalue()


@pytest.mark.django_db
@patch("brok.runner.get_registry")
class TestBrokCommand:
    def _registry(self, callable_a=None, callable_b=None) -> Registry:
        return {
            "A": RecipeRegistryEntry(callable=callable_a or Mock(), depends_on=()),
            "B": RecipeRegistryEntry(callable=callable_b or Mock(), depends_on=("A",)),
        }

    def test_runs_all_recipes(self, mock_registry):
        callable_a, callable_b = Mock(), Mock()
        mock_registry.return_value = self._registry(callable_a, callable_b)

        _call()

        callable_a.assert_called_once()
        callable_b.assert_called_once()

    def test_default_verbosity_output(self, mock_registry):
        mock_registry.return_value = self._registry()

        stdout, stderr = _call()

        assert stdout.splitlines() == [
            "Running recipes...",
            "Running recipe: A",
            "Recipe 'A' completed successfully",
            "Running recipe: B",
            "Recipe 'B' completed successfully",
        ]
        assert stderr == ""

    def test_verbosity_0_is_silent(self, mock_registry):
        callable_a = Mock()
        mock_registry.return_value = self._registry(callable_a)

        stdout, stderr = _call(verbosity=0)

        callable_a.assert_called_once()
        assert stdout == ""
        assert stderr == ""

    def test_verbosity_2_shows_execution_order(self, mock_registry):
        mock_registry.return_value = self._registry()

        stdout, _ = _call(verbosity=2)

        assert "Execution order: ['A', 'B']" in stdout.splitlines()

    def test_recipe_failure(self, mock_registry):
        callable_a = Mock(side_effect=Exception("boom"))
        callable_b = Mock()
        mock_registry.return_value = self._registry(callable_a, callable_b)
        stdout, stderr = StringIO(), StringIO()

        with pytest.raises(RecipeExecutionError):
            call_command("brok", stdout=stdout, stderr=stderr, no_color=True)

        callable_b.assert_not_called()
        assert "Recipe 'A' completed successfully" not in stdout.getvalue()
        assert stderr.getvalue() == "An error occurred while running the 'A' recipe\n"

    def test_runs_only_requested_recipe(self, mock_registry):
        callable_a, callable_b = Mock(), Mock()
        mock_registry.return_value = self._registry(callable_a, callable_b)

        stdout, _ = _call("A")

        callable_a.assert_called_once()
        callable_b.assert_not_called()
        assert stdout.splitlines() == [
            "Running recipes...",
            "Running recipe: A",
            "Recipe 'A' completed successfully",
        ]

    def test_requested_recipe_runs_its_dependencies(self, mock_registry):
        callable_a, callable_b = Mock(), Mock()
        mock_registry.return_value = self._registry(callable_a, callable_b)

        _call("B")

        callable_a.assert_called_once()
        callable_b.assert_called_once()

    def test_unknown_recipe_is_a_command_error(self, mock_registry):
        callable_a = Mock()
        mock_registry.return_value = self._registry(callable_a)

        with pytest.raises(CommandError, match="^Unknown recipes requested: 'typo'$"):
            _call("A", "typo")

        callable_a.assert_not_called()

    @patch("brok.runner.apply_seed")
    def test_seed_option(self, mock_apply_seed, mock_registry):
        mock_registry.return_value = self._registry()

        stdout, _ = _call("--seed", "42")

        mock_apply_seed.assert_called_once_with(42)
        assert stdout.splitlines()[0] == "Seeding with 42"

    @patch("brok.runner.apply_seed")
    def test_no_seed_by_default(self, mock_apply_seed, mock_registry):
        mock_registry.return_value = self._registry()

        _call()

        mock_apply_seed.assert_not_called()

    def test_seed_must_be_an_integer(self, mock_registry):
        mock_registry.return_value = self._registry()

        with pytest.raises(CommandError, match="invalid int value: 'abc'"):
            _call("--seed", "abc")
