from brok import seeder
from brok.contrib.factory_boy import seed_factory_boy

from . import catalog, commerce, identity


seeder(seed_factory_boy)

__all__ = ["catalog", "commerce", "identity"]
