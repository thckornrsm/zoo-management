from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ZooAnimal(models.Model):
    _name = "zoo.animal"
    _description = "Animal"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name, id"

    name = fields.Char(required=True, index=True, tracking=True)
    species = fields.Char(string="Legacy Species", readonly=True, copy=False)
    category_id = fields.Many2one(
        "zoo.animal.category", string="Category", required=True, index=True,
        ondelete="restrict", tracking=True,
    )
    species_id = fields.Many2one(
        "zoo.species", string="Species", required=True, index=True,
        ondelete="restrict", tracking=True,
    )
    age = fields.Integer(required=True, tracking=True)
    image_1920 = fields.Image(string="Picture", max_width=1920, max_height=1920)
    zone_id = fields.Many2one(
        "zoo.living.zone",
        string="Living Zone",
        required=True,
        index=True,
        ondelete="restrict",
        tracking=True,
    )
    zookeeper_id = fields.Many2one(
        related="zone_id.zookeeper_id",
        string="Lead Zookeeper",
        readonly=True,
        store=True,
        precompute=True,
        index=True,
    )

    zookeeper_ids = fields.Many2many(
        related="zone_id.zookeeper_ids", string="Assigned Zookeepers", readonly=True,
    )

    _sql_constraints = [
        (
            "species_category_match",
            "FOREIGN KEY (species_id, category_id) REFERENCES zoo_species(id, category_id) "
            "ON UPDATE RESTRICT ON DELETE RESTRICT DEFERRABLE INITIALLY DEFERRED",
            "Choose a species that belongs to the animal's category.",
        ),
    ]

    @api.onchange("category_id")
    def _onchange_category_id(self):
        for animal in self:
            if animal.species_id and animal.species_id.category_id != animal.category_id:
                animal.species_id = False

    @api.constrains("category_id", "species_id")
    def _check_species_category(self):
        if any(animal.species_id.category_id != animal.category_id for animal in self):
            raise ValidationError(_("Choose a species that belongs to the animal's category."))

    @api.constrains("age")
    def _check_age(self):
        if any(animal.age < 0 for animal in self):
            raise ValidationError(_("An animal's age must be zero or greater."))

    def _check_readonly_values(self, vals):
        if vals.keys() & {"zookeeper_id", "zookeeper_ids"}:
            raise ValidationError(_("Zookeepers are assigned on the living zone."))
        if "species" in vals:
            raise ValidationError(_("Select a configured category and species."))

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access_rights("create")
        locked_zone = self.env.context.get("zoo_locked_zone_id")
        for vals in vals_list:
            self._check_readonly_values(vals)
            if locked_zone and vals.get("zone_id", locked_zone) != locked_zone:
                raise ValidationError(_("Create this animal in the originating living zone."))
        if locked_zone:
            vals_list = [dict(vals, zone_id=locked_zone) for vals in vals_list]
        return super().create(vals_list)

    def write(self, vals):
        self.check_access_rights("write")
        self._check_readonly_values(vals)
        return super().write(vals)
