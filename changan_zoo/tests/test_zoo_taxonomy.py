from psycopg2 import IntegrityError

from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools import mute_logger


@tagged("post_install", "-at_install")
class TestZooTaxonomy(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Category = cls.env["zoo.animal.category"]
        cls.Species = cls.env["zoo.species"]
        cls.Animal = cls.env["zoo.animal"].with_context(tracking_disable=True)
        cls.mammals = cls.env.ref("changan_zoo.category_mammals")
        cls.reptiles = cls.env.ref("changan_zoo.category_reptiles")
        cls.cobra = cls.Species.create({"name": "Test Cobra", "category_id": cls.reptiles.id})
        cls.zebra = cls.Species.create({"name": "Test Zebra", "category_id": cls.mammals.id})

        cls.user = new_test_user(
            cls.env, login="taxonomy_user", groups="changan_zoo.group_zoo_user_full",
            context={"no_reset_password": True},
        )
        position = cls.env["zoo.position"].create({"name": "Taxonomy Keeper"})
        cls.keeper = cls.env["zoo.zookeeper"].create({
            "name": "Taxonomy Keeper", "position_id": position.id, "age": 30,
            "monthly_salary": 2000,
        })
        cls.zone = cls.env["zoo.living.zone"].with_context(tracking_disable=True).create({
            "name": "Taxonomy Zone", "zookeeper_id": cls.keeper.id,
            "zookeeper_ids": [Command.link(cls.keeper.id)],
        })
        cls.animal_vals = {
            "name": "Pip", "age": 0, "zone_id": cls.zone.id,
            "category_id": cls.reptiles.id, "species_id": cls.cobra.id,
        }

    def test_create_category_and_species(self):
        category = self.Category.create({"name": "Test Category"})
        species = self.Species.create({"name": "Test Species", "category_id": category.id})
        self.assertEqual(category.name, "Test Category")
        self.assertEqual(species.category_id, category)

    def test_configuration_counts_update_after_taxonomy_changes(self):
        first, second = self.Category.create([
            {"name": "Usage Category A"}, {"name": "Usage Category B"},
        ])
        self.assertEqual((first.species_count, first.animal_count), (0, 0))
        first_species, second_species = self.Species.create([
            {"name": "Usage Species A", "category_id": first.id},
            {"name": "Usage Species B", "category_id": second.id},
        ])
        self.assertEqual((first.species_count, second.species_count), (1, 1))
        self.assertEqual((first_species.animal_count, second_species.animal_count), (0, 0))

        animal = self.Animal.create(dict(
            self.animal_vals, category_id=first.id, species_id=first_species.id,
        ))
        self.assertEqual((first.animal_count, first_species.animal_count), (1, 1))
        animal.write({"category_id": second.id, "species_id": second_species.id})
        self.assertEqual((first.animal_count, first_species.animal_count), (0, 0))
        self.assertEqual((second.animal_count, second_species.animal_count), (1, 1))
        animal.unlink()
        self.assertEqual((second.animal_count, second_species.animal_count), (0, 0))

        first_species.category_id = second
        self.assertEqual((first.species_count, second.species_count), (0, 2))

    def test_reject_whitespace_names(self):
        with self.assertRaises(ValidationError):
            self.Category.create({"name": " \t "})
        with self.assertRaises(ValidationError):
            self.Species.create({"name": " \t ", "category_id": self.mammals.id})
        with self.assertRaises(ValidationError):
            self.cobra.write({"name": "   "})

    @mute_logger("odoo.sql_db")
    def test_category_name_is_case_insensitively_unique(self):
        with self.assertRaises(IntegrityError):
            self.Category.create({"name": " mAMMALS "})
        category = self.Category.create({"name": "Different Category"})
        with self.assertRaises(IntegrityError):
            category.write({"name": "RePTILES"})

    @mute_logger("odoo.sql_db")
    def test_species_name_is_case_insensitively_unique_per_category(self):
        with self.assertRaises(IntegrityError):
            self.Species.create({"name": " tEST cOBRA ", "category_id": self.reptiles.id})
        independent = self.Species.create({
            "name": "tEST cOBRA", "category_id": self.mammals.id,
        })
        self.assertEqual(independent.category_id, self.mammals)
        with self.assertRaises(IntegrityError):
            independent.write({"category_id": self.reptiles.id})

    def test_create_animal_with_matching_taxonomy(self):
        animal = self.Animal.with_user(self.user).create(self.animal_vals)
        self.assertEqual(animal.category_id, self.reptiles)
        self.assertEqual(animal.species_id, self.cobra)
        self.assertEqual(animal.zone_id, self.zone)
        self.assertEqual(animal.zookeeper_id, self.keeper)
        self.assertIn(animal, self.zone.animal_ids)
        self.assertEqual(self.zone.animal_count, 1)
        self.assertFalse(animal.species)

    def test_reject_mismatched_animal_create_and_write(self):
        with self.assertRaises(ValidationError):
            self.Animal.create(dict(self.animal_vals, category_id=self.mammals.id))
        animal = self.Animal.create(self.animal_vals)
        with self.assertRaises(ValidationError):
            animal.write({"category_id": self.mammals.id})
        with self.assertRaises(ValidationError):
            animal.write({"species_id": self.zebra.id})
        animal.write({"category_id": self.mammals.id, "species_id": self.zebra.id})
        self.assertEqual(animal.species_id, self.zebra)
        self.assertEqual(animal.zone_id, self.zone)
        self.assertEqual(animal.zookeeper_id, self.keeper)

    def test_native_csv_import_rejects_mismatched_taxonomy(self):
        fields = ["name", "age", "zone_id/.id", "category_id/.id", "species_id/.id"]
        data = [["CSV Mismatch", "0", str(self.zone.id), str(self.mammals.id), str(self.cobra.id)]]
        result = self.Animal.with_user(self.user).load(fields, data)
        self.assertFalse(result["ids"])
        self.assertTrue(any(
            message["type"] == "error" and "belongs to the animal" in message["message"]
            for message in result["messages"]
        ), result["messages"])

    def test_category_onchange_preserves_only_compatible_species(self):
        animal = self.Animal.new(self.animal_vals)
        animal._onchange_category_id()
        self.assertEqual(animal.species_id, self.cobra)
        animal.category_id = self.mammals
        animal._onchange_category_id()
        self.assertFalse(animal.species_id)

    @mute_logger("odoo.sql_db")
    def test_cannot_delete_used_category_or_species(self):
        animal = self.Animal.create(self.animal_vals)
        with self.assertRaises(IntegrityError):
            self.reptiles.unlink()
        with self.assertRaises(IntegrityError):
            self.cobra.unlink()
        self.assertTrue(animal.exists())

    def test_cannot_reclassify_species_used_by_animals(self):
        animal = self.Animal.create(self.animal_vals)
        with self.assertRaises(ValidationError):
            self.cobra.with_user(self.user).write({"category_id": self.mammals.id})
        self.cobra.with_user(self.user).write({"category_id": self.reptiles.id})
        self.assertEqual(animal.category_id, self.reptiles)
        self.zebra.with_user(self.user).write({"category_id": self.reptiles.id})
        self.assertEqual(self.zebra.category_id, self.reptiles)
