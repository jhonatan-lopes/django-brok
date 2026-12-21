from typing import Any

from django.core.management.base import BaseCommand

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

    def handle(self, *args: Any, **options: Any) -> None:  # noqa: ANN401
        verbosity = options.get("verbosity", 1)
        reporter = DjangoReporter(self, verbosity)
        run(reporter=reporter)
