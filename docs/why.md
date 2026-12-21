# Why brok?

Most Django projects need *some* data in the database before you can do anything useful
locally: a few organisations, users in different roles, a catalogue, some orders in
different states. There are usually three ways teams get that data, and each has a cost.

| Approach | The problem |
| --- | --- |
| Clone production or staging | Slow, large, needs access you may not want to grant, and brings real people's data onto laptops. |
| Click through the Django admin | Tedious, error-prone, and gone the moment you reset your database. |
| Ask a script or an LLM to "make some data" | Different every time, hard to share, and drifts away from your models as they change. |

brok gives you a fourth option: **describe your data once, in code, next to your app, and
recreate it on demand.**

## Seed local databases without cloning prod

You don't need a database dump, a VPN to staging or a scrubbing pipeline. A fresh clone of
the repository plus `migrate` and `brok` gives you a working dataset:

```console
$ python manage.py migrate
$ python manage.py brok
```

Recipes live in your codebase, so they are reviewed, versioned and updated together with
your models. When someone adds a field, they update the factory and the recipe in the same
pull request, and everyone gets the new data on their next reseed.

## No PII, everything is synthetic

The data brok creates comes from your recipes, usually through
[factory-boy](https://factoryboy.readthedocs.io/) and [Faker](https://faker.readthedocs.io/).
Nothing is copied from a real system, so:

- there is no personal data on developer machines, in CI logs or in screenshots;
- you don't need to anonymise or scrub anything;
- you can share a bug reproduction ("run `brok` with seed 42, then log in as the first
  user") without sharing anyone's data.

:::{tip}
Faker's `email` provider can produce addresses on real domains such as `gmail.com`. If your
app sends email in development, prefer `safe_email` or `company_email` with a domain you
control, so nothing synthetic is ever delivered to a real inbox.
:::

## Simpler seeding for behavioural (Gherkin) tests

BDD scenarios read best when the world they run in is predictable: *"Given a shop with three
categories, when a customer orders the first product…"*. Building that world by hand in every
step definition, or keeping a fixture file in sync with your models, gets painful quickly.

With brok, the recipes you use locally also set up your scenarios. Run all of them, or only
the ones a scenario needs, with a fixed seed, and each scenario starts from the same known
state. See {doc}`guides/bdd`.

## Working on a new feature? Define the data once

When you build a feature, you often need specific data to exercise it: an organisation on
a trial plan, a user with an expired invite, an order with a refunded item. Instead of
recreating those in the admin after every database reset, or asking an LLM to generate a
script that gives you different data each time:

1. Write a recipe for the data the feature needs.
2. Run `brok` with a seed.
3. Reset and reseed whenever you like. You get the same records, the same names and the
   same IDs every time.

That recipe then becomes part of the project, so reviewers and QA can run it as well.

This is **deterministic randomness**: the data looks realistic and varied, but it is fully
reproducible from a seed. See {doc}`guides/deterministic-seeding`.

## What brok is not

- **Not a fixture format.** Recipes are plain Python, so they can use your factories, your
  model methods and your business logic.
- **Not a data factory.** brok orders and runs your recipes. Generating the field values is
  the job of factory-boy, Faker or your own code.
- **Not a migration or production data tool.** brok is meant for development, testing and
  demo environments. Keep it out of production settings (see {doc}`getting-started`).
