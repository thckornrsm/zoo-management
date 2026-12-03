from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase


class TestZooZookeeper(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Keeper = cls.env["zoo.zookeeper"]
        cls.Zone = cls.env["zoo.living.zone"].with_context(tracking_disable=True)
        cls.Animal = cls.env["zoo.animal"].with_context(tracking_disable=True)
        position = cls.env["zoo.position"].create({"name": "Mammal Keeper"})
        cls.values = {
            "name": "Arden Thistle", "position_id": position.id,
            "age": 31, "monthly_salary": 2200,
        }
        cls.keeper = cls.Keeper.create(cls.values)

    def test_create_profile_and_default_currency(self):
        self.assertEqual(self.keeper.position_id.name, "Mammal Keeper")
        self.assertEqual(self.keeper.currency_id, self.env.company.currency_id)
        self.assertEqual(self.keeper.monthly_salary, 2200)
        self.assertFalse(self.keeper.responsibility_ids)

    def test_reject_negative_salary(self):
        with self.assertRaises(ValidationError):
            self.Keeper.create(dict(self.values, monthly_salary=-1))
        with self.assertRaises(ValidationError):
            self.keeper.monthly_salary = -1

    def test_reject_negative_age(self):
        with self.assertRaises(ValidationError):
            self.Keeper.create(dict(self.values, age=-1))
        with self.assertRaises(ValidationError):
            self.keeper.age = -1

    def test_count_multiple_zones_and_animals_and_filter_actions(self):
        self.assertEqual((self.keeper.zone_count, self.keeper.animal_count), (0, 0))
        zone_a, zone_b = self.Zone.create([
            {
                "name": name, "zookeeper_id": self.keeper.id,
                "zookeeper_ids": [Command.link(self.keeper.id)],
            }
            for name in ("North", "South")
        ])
        category = self.env.ref("changan_zoo.category_mammals")
        species = self.env["zoo.species"].create({"name": "Goat", "category_id": category.id})
        self.Animal.create([
            {
                "name": name, "age": 2, "zone_id": zone.id,
                "category_id": category.id, "species_id": species.id,
            }
            for name, zone in (("One", zone_a), ("Two", zone_a), ("Three", zone_b))
        ])

        self.assertEqual(self.keeper.zone_count, 2)
        self.assertEqual(self.keeper.animal_count, 3)
        self.assertEqual(self.Zone.search(self.keeper.action_view_zones()["domain"]), zone_a | zone_b)
        self.assertEqual(self.Animal.search_count(self.keeper.action_view_animals()["domain"]), 3)

    def test_cannot_delete_assigned_keeper(self):
        zone = self.Zone.create({
            "name": "Pasture", "zookeeper_id": self.keeper.id,
            "zookeeper_ids": [Command.link(self.keeper.id)],
        })
        with self.assertRaises(UserError):
            self.keeper.unlink()
        self.assertTrue(self.keeper.exists())
        zone.unlink()
        self.keeper.unlink()
        self.assertFalse(self.keeper.exists())
