from psycopg2 import IntegrityError

from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase


class TestZooAnimal(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Animal = cls.env["zoo.animal"].with_context(tracking_disable=True)
        position = cls.env["zoo.position"].create({"name": "Keeper"})
        cls.keeper_a, cls.keeper_b = cls.env["zoo.zookeeper"].create([
            {"name": name, "position_id": position.id, "age": 27, "monthly_salary": 1000}
            for name in ("Keeper A", "Keeper B")
        ])
        cls.zone_a, cls.zone_b = cls.env["zoo.living.zone"].create([
            {
                "name": name, "zookeeper_id": keeper.id,
                "zookeeper_ids": [Command.link(keeper.id)],
            }
            for name, keeper in (("Zone A", cls.keeper_a), ("Zone B", cls.keeper_b))
        ])
        cls.category = cls.env.ref("changan_zoo.category_mammals")
        cls.species = cls.env["zoo.species"].create({
            "name": "Meerkat", "category_id": cls.category.id,
        })
        cls.animal_values = {
            "name": "Flint", "age": 4, "zone_id": cls.zone_a.id,
            "category_id": cls.category.id, "species_id": cls.species.id,
        }

    def test_create_animal_and_derive_zookeeper(self):
        animal = self.Animal.create(self.animal_values)
        self.assertEqual(animal.species_id, self.species)
        self.assertEqual(animal.zone_id, self.zone_a)
        self.assertEqual(animal.zookeeper_id, self.keeper_a)
        self.assertFalse(animal.image_1920)

    def test_accept_zero_age(self):
        animal = self.Animal.create(dict(self.animal_values, age=0))
        self.assertEqual(animal.age, 0)

    def test_reject_negative_age(self):
        with self.assertRaises(ValidationError):
            self.Animal.create(dict(self.animal_values, age=-1))
        animal = self.Animal.create(self.animal_values)
        with self.assertRaises(ValidationError):
            animal.age = -1

    def test_require_living_zone(self):
        values = self.animal_values.copy()
        del values["zone_id"]
        with self.assertRaises(IntegrityError):
            self.Animal.create(values)

    def test_transfer_updates_keepers_and_counts(self):
        animal = self.Animal.create(self.animal_values)
        self.assertEqual((self.zone_a.animal_count, self.zone_b.animal_count), (1, 0))
        self.assertEqual((self.keeper_a.animal_count, self.keeper_b.animal_count), (1, 0))

        animal.zone_id = self.zone_b

        self.assertEqual(animal.zookeeper_id, self.keeper_b)
        self.assertEqual((self.zone_a.animal_count, self.zone_b.animal_count), (0, 1))
        self.assertEqual((self.keeper_a.animal_count, self.keeper_b.animal_count), (0, 1))

        animal.unlink()

        self.assertEqual(self.zone_b.animal_count, 0)
        self.assertEqual(self.keeper_b.animal_count, 0)

    def test_cannot_set_related_zookeeper_directly(self):
        with self.assertRaises(ValidationError):
            self.Animal.create(dict(self.animal_values, zookeeper_id=self.keeper_b.id))

        animal = self.Animal.with_context(default_zookeeper_id=self.keeper_b.id).create(
            self.animal_values,
        )
        self.assertEqual(animal.zookeeper_id, self.keeper_a)

        with self.assertRaises(ValidationError):
            animal.write({"zookeeper_id": self.keeper_b.id})
