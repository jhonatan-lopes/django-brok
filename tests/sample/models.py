from django.db import models


class Organisation(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=100)

    def __str__(self) -> str:
        return f"Org {self.name} ({self.slug})"


class User(models.Model):
    email = models.EmailField(unique=True)
    organisation = models.ForeignKey(
        Organisation, on_delete=models.CASCADE, related_name="users"
    )

    def __str__(self) -> str:
        return f"{self.email} @ {self.organisation.slug}"


class Category(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=100)

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    sku = models.CharField(max_length=32)
    name = models.CharField(max_length=100)
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="products",
    )

    def __str__(self) -> str:
        return self.name


class Order(models.Model):
    reference = models.CharField(max_length=32, unique=True)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="orders",
    )

    def __str__(self) -> str:
        return f"{self.reference} by {self.user}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="order_items"
    )
    quantity = models.PositiveSmallIntegerField(default=1)

    def __str__(self) -> str:
        return f"{self.order} - {self.product} x {self.quantity}"
