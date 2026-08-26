import pytest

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
