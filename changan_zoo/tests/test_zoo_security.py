from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


ZOO_GROUP = "changan_zoo.group_zoo_user_full"
MODELS = (
    "zoo.animal", "zoo.living.zone", "zoo.zookeeper", "zoo.animal.category",
    "zoo.species", "zoo.position", "zoo.responsibility",
)


@tagged("post_install", "-at_install")
class TestZooSecurity(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.authorized = new_test_user(
            cls.env, login="resource_zoo_user", groups=ZOO_GROUP,
            context={"no_reset_password": True},
        )
        cls.internal = new_test_user(
            cls.env, login="resource_internal", groups="base.group_user",
            context={"no_reset_password": True},
        )
        cls.portal = new_test_user(
            cls.env, login="resource_portal", groups="base.group_portal",
            context={"no_reset_password": True},
        )

    def test_user_can_manage_all_seven_models_and_read_salary(self):
        def create(model, **values):
            return self.env[model].with_user(self.authorized).with_context(
                tracking_disable=True,
            ).create(values)

        position = create("zoo.position", name="Security Position")
        responsibility = create("zoo.responsibility", name="Security Duty")
        category = create("zoo.animal.category", name="Security Category")
        species = create("zoo.species", name="Security Species", category_id=category.id)
        keeper = create(
            "zoo.zookeeper", name="Security Keeper", position_id=position.id, age=28,
            monthly_salary=1250, responsibility_ids=[Command.link(responsibility.id)],
        )
        zone = create(
            "zoo.living.zone", name="Security Zone", zookeeper_id=keeper.id,
            zookeeper_ids=[Command.link(keeper.id)],
        )
        other = create(
            "zoo.living.zone", name="Another Security Zone", zookeeper_id=keeper.id,
            zookeeper_ids=[Command.link(keeper.id)],
        )
        animal = create(
            "zoo.animal", name="Security Animal", age=0, category_id=category.id,
            species_id=species.id, zone_id=zone.id,
        )
        self.assertEqual(keeper.read(["monthly_salary"])[0]["monthly_salary"], 1250)
        keeper.monthly_salary = 1500
        self.assertEqual(keeper.monthly_salary, 1500)
        animal.zone_id = other
        self.assertEqual(animal.zone_id, other)

        for record in (animal, zone, other, keeper, species, category, responsibility, position):
            self.assertTrue(record.read(["name"])[0]["name"])
            record.name += " Updated"
            record.unlink()

    def test_no_access_for_internal_portal_or_public_without_the_group(self):
        for user in (self.internal, self.portal, self.env.ref("base.public_user")):
            for name in MODELS:
                model = self.env[name].with_user(user)
                for operation in ("read", "create", "write", "unlink"):
                    with self.subTest(user=user.id, model=name, operation=operation):
                        self.assertFalse(model.check_access_rights(operation, raise_exception=False))
                with self.assertRaises(AccessError):
                    model.search([])

    def test_zoo_menus_are_visible_only_to_group_members(self):
        menus = {
            self.env.ref(f"changan_zoo.menu_zoo_{name}").id
            for name in (
                "root", "animals", "living_zones", "zookeepers", "configuration",
                "animal_categories", "species", "positions", "responsibilities",
            )
        }
        menu_model = self.env["ir.ui.menu"]
        self.assertTrue(menus <= menu_model.with_user(self.authorized)._visible_menu_ids())
        self.assertFalse(menus & menu_model.with_user(self.internal)._visible_menu_ids())
