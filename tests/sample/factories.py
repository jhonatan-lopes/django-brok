import factory

from factory.django import DjangoModelFactory

from django.utils.text import slugify

from tests.sample import models


class OrganisationFactory(DjangoModelFactory):
    class Meta:
        model = models.Organisation

    name = factory.Faker("company")
    slug = factory.LazyAttributeSequence(lambda obj, n: f"{slugify(obj.name)}-{n}")


class UserFactory(DjangoModelFactory):
    class Meta:
        model = models.User

    email = factory.Faker("safe_email")
    organisation = factory.SubFactory(OrganisationFactory)


class CategoryFactory(DjangoModelFactory):
    class Meta:
        model = models.Category

    slug = factory.Faker("slug")
    name = factory.LazyAttribute(lambda obj: obj.slug.replace("-", " ").title())


class ProductFactory(DjangoModelFactory):
    class Meta:
        model = models.Product

    sku = factory.Faker("numerify", text="SKU-#####")
    name = factory.Faker("catch_phrase")
    category = factory.SubFactory(CategoryFactory)


class OrderFactory(DjangoModelFactory):
    class Meta:
        model = models.Order

    reference = factory.Faker("numerify", text="REF-#####")
    user = factory.SubFactory(UserFactory)


class OrderItemFactory(DjangoModelFactory):
    class Meta:
        model = models.OrderItem

    order = factory.SubFactory(OrderFactory)
    product = factory.SubFactory(ProductFactory)
    quantity = factory.Faker("random_digit_not_null")
