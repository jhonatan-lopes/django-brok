from brok import register
from tests.sample import constants, factories, models


@register("organisations")
def seed_organisations() -> None:
    factories.OrganisationFactory.create_batch(constants.ORGS)


@register("users", depends_on=["organisations"])
def seed_users() -> None:
    orgs = models.Organisation.objects.order_by("pk")

    for org in orgs:
        factories.UserFactory.create_batch(constants.USERS_PER_ORG, organisation=org)
