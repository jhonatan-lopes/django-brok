from django.apps import AppConfig
from django.utils.module_loading import autodiscover_modules


class BrokConfig(AppConfig):
    name = "brok"
    default = True

    def ready(self) -> None:
        # Brok will auto-discover recipes that are in a `myapp.recipes` module:
        autodiscover_modules("recipes")
