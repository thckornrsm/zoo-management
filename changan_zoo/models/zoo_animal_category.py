from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.sql import create_unique_index


class ZooAnimalCategory(models.Model):
    _name = "zoo.animal.category"
    _description = "Animal Category"
    _order = "name, id"

    name = fields.Char(string="Animal Category Name", required=True)
    species_ids = fields.One2many("zoo.species", "category_id", readonly=True)
    animal_ids = fields.One2many("zoo.animal", "category_id", readonly=True)
    species_count = fields.Integer(compute="_compute_usage_counts")
    animal_count = fields.Integer(compute="_compute_usage_counts")

    _sql_constraints = [
        ("name_unique_ci", "", "An animal category with this name already exists."),
    ]

    def init(self):
        create_unique_index(
            self.env.cr, "zoo_animal_category_name_unique_ci", self._table,
            ["lower(btrim(name))"],
        )

    @api.depends("species_ids", "animal_ids")
    def _compute_usage_counts(self):
        domain = [("category_id", "in", self.ids)]
        species_counts = dict(self.env["zoo.species"]._read_group(
            domain, ["category_id"], ["__count"],
        ))
        animal_counts = dict(self.env["zoo.animal"]._read_group(
            domain, ["category_id"], ["__count"],
        ))
        for category in self:
            category.species_count = species_counts.get(category, 0)
            category.animal_count = animal_counts.get(category, 0)

    @api.constrains("name")
    def _check_name(self):
        if any(not category.name.strip() for category in self):
            raise ValidationError(_("Enter a name for the animal category."))
