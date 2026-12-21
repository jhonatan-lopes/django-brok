from typing import Any

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import DEFAULT_DB_ALIAS, connections

from brok.dependencies import get_execution_order
from brok.exceptions import UnknownRecipeError
from brok.registry import get_registry
from brok.runner import Reporter, run


class DjangoReporter(Reporter):
    def __init__(self, command: BaseCommand, verbosity: int) -> None:
        self.command = command
        self.verbosity = verbosity

    def info(self, message: str) -> None:
        if self.verbosity >= 1:
            self.command.stdout.write(message)

    def success(self, message: str) -> None:
        if self.verbosity >= 1:
            self.command.stdout.write(self.command.style.SUCCESS(message))

    def error(self, message: str) -> None:
        if self.verbosity >= 1:
            self.command.stderr.write(self.command.style.ERROR(message))

    def debug(self, message: str) -> None:
        if self.verbosity >= 2:
            self.command.stdout.write(message)


class Command(BaseCommand):
    help = "Run the collected recipes using brok"

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "recipes",
            nargs="*",
            metavar="recipe",
            help=(
                "Run only these recipes and the recipes they depend on. "
                "Defaults to every registered recipe."
            ),
        )
        parser.add_argument(
            "--seed",
            type=int,
            help="Call every registered seeder with this value before running recipes.",
        )
        parser.add_argument(
            "--flush",
            action="store_true",
            help="Delete all data in the database before running recipes.",
        )
        parser.add_argument(
            "--noinput",
            "--no-input",
            action="store_false",
            dest="interactive",
            help="Do not ask for confirmation before flushing.",
        )

    def handle(self, *args: Any, **options: Any) -> None:  # noqa: ANN401
        verbosity = options.get("verbosity", 1)
        reporter = DjangoReporter(self, verbosity)
        recipes = options.get("recipes") or None

        try:
            if options.get("flush"):
                # Check first, so a typo in a recipe name cannot wipe the database.
                get_execution_order(get_registry(), recipes)

                if options.get("interactive", True) and not self._confirm_flush():
                    self.stdout.write("Flush cancelled.")
                    return

                reporter.info("Flushing database...")
                call_command("flush", interactive=False, verbosity=0)

            run(recipes, reporter=reporter, seed=options.get("seed"))
        except UnknownRecipeError as e:
            raise CommandError(str(e)) from e

    def _confirm_flush(self) -> bool:
        name = connections[DEFAULT_DB_ALIAS].settings_dict["NAME"]
        answer = input(
            f"This will IRREVERSIBLY DELETE all data in the '{name}' database "
            "before running recipes.\n"
            "Type 'yes' to continue, or 'no' to cancel: "
        )
        return answer.lower() == "yes"
