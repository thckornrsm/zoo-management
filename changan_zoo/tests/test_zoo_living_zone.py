from psycopg2 import IntegrityError

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import TransactionCase


class TestZooLivingZone(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Zone = cls.env["zoo.living.zone"].with_context(tracking_disable=True)
        cls.Animal = cls.env["zoo.animal"].with_context(tracking_disable=True)
        position = cls.env["zoo.position"].create({"name": "Keeper"})
        cls.keeper, cls.next_keeper = cls.env["zoo.zookeeper"].create([
            {"name": name, "position_id": position.id, "age": 30, "monthly_salary": 1200}
            for name in ("First Keeper", "Next Keeper")
        ])
        category = cls.env.ref("changan_zoo.category_mammals")
        cls.species = cls.env["zoo.species"].create({
            "name": "Red Panda", "category_id": category.id,
        })
        cls.zone = cls.Zone.create({
            "name": "Forest", "zookeeper_id": cls.keeper.id,
            "zookeeper_ids": [Command.link(cls.keeper.id)],
        })

    def _create_animal(self):
        return self.Animal.create({
            "name": "Hazel", "age": 5, "zone_id": self.zone.id,
            "category_id": self.species.category_id.id, "species_id": self.species.id,
        })

    def test_create_zone_and_read_inverse_relationships(self):
        self.assertEqual(self.zone.name, "Forest")
        self.assertEqual(self.zone.zookeeper_id, self.keeper)
        self.assertIn(self.zone, self.keeper.zone_ids)
        self.assertEqual(self.zone.animal_count, 0)

        animal = self._create_animal()

        self.assertEqual(self.zone.animal_ids, animal)
        self.assertEqual(self.zone.animal_count, 1)
        action = self.zone.action_view_animals()
        self.assertEqual(action["domain"], [("zone_id", "=", self.zone.id)])
        self.assertEqual(action["context"], {"default_zone_id": self.zone.id})

    def test_require_zookeeper(self):
        with self.assertRaises(IntegrityError):
            self.Zone.create({"name": "Missing Keeper"})

    def test_reassignment_updates_animals_and_both_profiles(self):
        animal = self._create_animal()
        self.assertEqual(animal.zookeeper_id, self.keeper)
        self.assertEqual((self.keeper.zone_count, self.keeper.animal_count), (1, 1))
        self.assertEqual((self.next_keeper.zone_count, self.next_keeper.animal_count), (0, 0))

        self.zone.write({
            "zookeeper_id": self.next_keeper.id,
            "zookeeper_ids": [Command.set(self.next_keeper.ids)],
        })

        self.assertEqual(animal.zookeeper_id, self.next_keeper)
        self.assertEqual(self.zone.animal_count, 1)
        self.assertEqual((self.keeper.zone_count, self.keeper.animal_count), (0, 0))
        self.assertEqual((self.next_keeper.zone_count, self.next_keeper.animal_count), (1, 1))

    def test_cannot_delete_occupied_zone(self):
        animal = self._create_animal()
        with self.assertRaises(UserError):
            self.zone.unlink()
        self.assertTrue(self.zone.exists())
        animal.unlink()
        self.zone.unlink()
        self.assertFalse(self.zone.exists())
