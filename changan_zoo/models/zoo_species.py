from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.sql import create_unique_index


class ZooSpecies(models.Model):
    _name = "zoo.species"
    _description = "Species"
    _order = "name, id"

    name = fields.Char(string="Species Name", required=True)
    category_id = fields.Many2one(
        "zoo.animal.category", string="Animal Category",
        required=True, index=True, ondelete="restrict",
    )
    animal_ids = fields.One2many("zoo.animal", "species_id", readonly=True)
    animal_count = fields.Integer(compute="_compute_animal_count")

    _sql_constraints = [
        ("name_unique_ci", "", "This species name already exists in this animal category."),
        ("id_category_unique", "UNIQUE(id, category_id)", "A species has only one category."),
    ]

    def init(self):
        create_unique_index(
            self.env.cr, "zoo_species_name_unique_ci", self._table,
            ["category_id", "lower(btrim(name))"],
        )

    @api.depends("animal_ids")
    def _compute_animal_count(self):
        counts = dict(self.env["zoo.animal"]._read_group(
            [("species_id", "in", self.ids)], ["species_id"], ["__count"],
        ))
        for species in self:
            species.animal_count = counts.get(species, 0)

    @api.constrains("name")
    def _check_name(self):
        if any(not species.name.strip() for species in self):
            raise ValidationError(_("Enter a name for the species."))

    def write(self, vals):
        if "category_id" in vals:
            self.check_access_rights("write")
            category_id = self._fields["category_id"].convert_to_cache(vals["category_id"], self)
            moved = self.filtered(lambda species: species.category_id.id != category_id)
            if moved and self.env["zoo.animal"].search_count(
                [("species_id", "in", moved.ids)], limit=1,
            ):
                raise ValidationError(
                    _("Reassign the animals using this species before changing its category.")
                )
        return super().write(vals)
