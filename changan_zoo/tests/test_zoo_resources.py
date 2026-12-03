from psycopg2 import IntegrityError

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, TransactionCase
from odoo.tools import mute_logger


class TestZooResources(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.position = cls.env["zoo.position"].create({"name": "Team Keeper"})
        cls.feed = cls.env.ref("changan_zoo.responsibility_animal_feeding")
        cls.health = cls.env.ref("changan_zoo.responsibility_health_monitoring")
        cls.lead, cls.member, cls.other = cls.env["zoo.zookeeper"].create([
            {"name": name, "position_id": cls.position.id, "age": 30, "monthly_salary": 1400}
            for name in ("Lead Keeper", "Team Member", "Other Keeper")
        ])
        cls.Zone = cls.env["zoo.living.zone"].with_context(tracking_disable=True)
        cls.zone, cls.second = cls.Zone.create([
            {
                "name": "Team Zone", "zookeeper_id": cls.lead.id,
                "zookeeper_ids": [Command.set((cls.lead | cls.member).ids)],
            },
            {
                "name": "Second Team Zone", "zookeeper_id": cls.other.id,
                "zookeeper_ids": [Command.set((cls.other | cls.member).ids)],
            },
        ])
        category = cls.env.ref("changan_zoo.category_mammals")
        cls.species = cls.env["zoo.species"].create({"name": "Team Species", "category_id": category.id})
        cls.Animal = cls.env["zoo.animal"].with_context(tracking_disable=True)
        cls.animal_values = {
            "name": "Team Animal", "age": 0, "category_id": category.id, "species_id": cls.species.id,
        }

    @mute_logger("odoo.sql_db")
    def test_configuration_names_are_required_and_unique_ignoring_case(self):
        for name in ("zoo.position", "zoo.responsibility"):
            model = self.env[name]
            self.assertEqual(model.create({"name": "Daily Round"}).name, "Daily Round")
            with self.assertRaises(ValidationError):
                model.create({"name": " \t "})
            with self.assertRaises(IntegrityError):
                model.create({"name": "  dAILY rOUND  "})

    @mute_logger("odoo.sql_db")
    def test_multiple_responsibilities_and_referenced_records_cannot_be_deleted(self):
        self.member.responsibility_ids = [Command.set((self.feed | self.health).ids)]
        self.assertEqual(self.member.responsibility_ids, self.feed | self.health)
        with self.assertRaises(IntegrityError):
            self.feed.unlink()
        with self.assertRaises(IntegrityError):
            self.position.unlink()

    def test_configuration_counts_follow_personnel_assignments(self):
        position = self.env["zoo.position"].create({"name": "Another Team Position"})
        self.assertEqual((self.position.zookeeper_count, position.zookeeper_count), (3, 0))
        self.member.position_id = position
        self.assertEqual((self.position.zookeeper_count, position.zookeeper_count), (2, 1))

        first, second = self.env["zoo.responsibility"].create([
            {"name": "Usage Duty A"}, {"name": "Usage Duty B"},
        ])
        self.assertEqual((first.zookeeper_count, second.zookeeper_count), (0, 0))
        self.lead.responsibility_ids = [Command.link(first.id), Command.link(second.id)]
        self.member.responsibility_ids = [Command.link(first.id)]
        self.assertEqual((first.zookeeper_count, second.zookeeper_count), (2, 1))
        self.lead.responsibility_ids = [Command.unlink(first.id)]
        self.assertEqual((first.zookeeper_count, second.zookeeper_count), (1, 1))

    def test_invalid_team_create_and_updates_are_rejected(self):
        with self.assertRaises(ValidationError):
            self.Zone.create({"name": "Empty Team", "zookeeper_id": self.lead.id})
        with self.assertRaises(ValidationError):
            self.zone.write({"zookeeper_id": self.other.id})
        with self.assertRaises(ValidationError):
            self.zone.write({"zookeeper_ids": [Command.clear()]})
        with self.assertRaises(ValidationError):
            self.zone.write({"zookeeper_ids": [Command.unlink(self.lead.id)]})
        with self.assertRaises(ValidationError):
            self.member.write({"zone_ids": [Command.clear()]})
        self.assertEqual(self.zone.zookeeper_ids, self.lead | self.member)

    def test_lead_reassignment_preserves_team_and_form_requires_valid_lead(self):
        self.zone.zookeeper_id = self.member
        self.assertEqual(self.zone.zookeeper_ids, self.lead | self.member)
        form = Form(self.zone)
        form.zookeeper_ids.add(self.other)
        self.assertEqual(form.zookeeper_id, self.member)
        form.zookeeper_ids.remove(id=self.member.id)
        self.assertEqual(form.zookeeper_id, self.member)
        with self.assertRaisesRegex(ValidationError, "Choose the lead zookeeper"):
            form.save()
        form.zookeeper_id = self.lead
        self.assertEqual(form.save().zookeeper_ids, self.lead | self.other)

    def test_cannot_delete_assigned_non_lead(self):
        with self.assertRaises(UserError):
            self.member.unlink()

    def test_animal_related_team_and_counts_after_transfer_and_team_edits(self):
        animal = self.Animal.create(dict(self.animal_values, zone_id=self.zone.id))
        self.assertEqual(animal.zookeeper_ids, self.lead | self.member)
        self.assertEqual((self.member.zone_count, self.member.animal_count), (2, 1))
        self.assertEqual(self.env["zoo.animal"].search(self.member.action_view_animals()["domain"]), animal)
        self.assertEqual(self.Zone.search(self.member.action_view_zones()["domain"]), self.zone | self.second)
        self.assertEqual(self.zone.zookeeper_count, 2)
        self.assertEqual(
            self.env["zoo.zookeeper"].search(self.zone.action_view_zookeepers()["domain"]),
            self.lead | self.member,
        )
        animal.zone_id = self.second
        self.assertEqual(animal.zookeeper_ids, self.other | self.member)
        self.assertEqual(animal.zookeeper_id, self.other)
        self.assertEqual((self.lead.animal_count, self.member.animal_count, self.other.animal_count), (0, 1, 1))
        self.second.write({"zookeeper_ids": [Command.unlink(self.member.id)]})
        self.assertEqual(animal.zookeeper_ids, self.other)
        self.assertEqual((self.member.zone_count, self.member.animal_count), (1, 0))
        self.assertEqual(self.second.zookeeper_count, 1)
        with self.assertRaises(ValidationError):
            animal.write({"zookeeper_ids": [Command.link(self.lead.id)]})

    def test_add_animal_popup_defaults_and_locks_zone(self):
        action = self.zone.action_add_animal()
        self.assertEqual(action["target"], "new")
        self.assertEqual(action["res_model"], "zoo.animal")
        self.assertEqual(action["context"]["default_zone_id"], self.zone.id)
        popup = self.Animal.with_context(**action["context"])
        form = Form(popup, view=action["views"][0][0])
        self.assertEqual(form.zone_id, self.zone)
        with self.assertRaises(AssertionError):
            form.zone_id = self.second
        form.name = "Popup Animal"
        form.category_id = self.species.category_id
        form.species_id = self.species
        form.age = 0
        animal = form.save()
        self.assertEqual(animal.zone_id, self.zone)
        self.assertEqual(animal.zookeeper_ids, self.zone.zookeeper_ids)
        self.assertIn(animal, self.zone.animal_ids)
        self.assertEqual(self.zone.animal_count, 1)
        self.assertEqual(self.member.animal_count, 1)
        with self.assertRaises(ValidationError):
            popup.create(dict(self.animal_values, zone_id=self.second.id))
