import pytest

from django.core.management import call_command
from django.db.models import Count

from brok import run
from tests.sample import models
from tests.sample.constants import (
    CATEGORIES,
    MAX_ITEMS_PER_ORDER,
    MIN_ITEMS_PER_ORDER,
    ORDERS_PER_USER,
    ORGS,
    PRODUCTS_PER_CATEGORY,
    USERS_PER_ORG,
)


@pytest.mark.django_db
class TestSampleRecipes:
    def test_run_creates_expected_instances(self):
        run()

        total_order_items = models.OrderItem.objects.count()
        n_orders = models.Order.objects.count()

        assert models.Organisation.objects.count() == ORGS
        assert models.User.objects.count() == ORGS * USERS_PER_ORG
        assert models.Category.objects.count() == CATEGORIES
        assert models.Product.objects.count() == CATEGORIES * PRODUCTS_PER_CATEGORY
        assert n_orders == ORGS * USERS_PER_ORG * ORDERS_PER_USER

        assert (
            MIN_ITEMS_PER_ORDER * n_orders
            <= total_order_items
            <= MAX_ITEMS_PER_ORDER * n_orders
        )

        assert not models.User.objects.filter(organisation__isnull=True).exists()
        assert not models.Product.objects.filter(category__isnull=True).exists()
        assert not models.Order.objects.filter(user__isnull=True).exists()
        assert not models.OrderItem.objects.filter(order__isnull=True).exists()
        assert not models.OrderItem.objects.filter(product__isnull=True).exists()

        duplicates = (
            models.OrderItem.objects.values("order_id", "product_id")
            .annotate(n=Count("id"))
            .filter(n__gt=1)
        )
        assert not duplicates.exists()


def _snapshot() -> dict[str, list[tuple]]:
    return {
        "organisations": list(models.Organisation.objects.values_list().order_by("pk")),
        "users": list(models.User.objects.values_list().order_by("pk")),
        "categories": list(models.Category.objects.values_list().order_by("pk")),
        "products": list(models.Product.objects.values_list().order_by("pk")),
        "orders": list(models.Order.objects.values_list().order_by("pk")),
        "order_items": list(models.OrderItem.objects.values_list().order_by("pk")),
    }


@pytest.mark.django_db(transaction=True, reset_sequences=True)
class TestSampleRecipesDeterminism:
    def test_same_seed_produces_same_data(self):
        call_command("brok", "--seed", "42", verbosity=0)
        first = _snapshot()

        call_command("flush", interactive=False, verbosity=0)
        call_command("brok", "--seed", "42", verbosity=0)

        assert _snapshot() == first

    def test_different_seed_produces_different_data(self):
        call_command("brok", "--seed", "42", verbosity=0)
        first = _snapshot()

        call_command("flush", interactive=False, verbosity=0)
        call_command("brok", "--seed", "7", verbosity=0)

        assert _snapshot() != first
