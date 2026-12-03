from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.sql import create_unique_index


class ZooPosition(models.Model):
    _name = "zoo.position"
    _description = "Position"
    _order = "name, id"

    name = fields.Char(required=True)
    zookeeper_ids = fields.One2many("zoo.zookeeper", "position_id", readonly=True)
    zookeeper_count = fields.Integer(compute="_compute_zookeeper_count")

    _sql_constraints = [
        ("name_unique_ci", "", "A position with this name already exists."),
    ]

    def init(self):
        create_unique_index(
            self.env.cr, "zoo_position_name_unique_ci", self._table, ["lower(btrim(name))"],
        )

    @api.depends("zookeeper_ids")
    def _compute_zookeeper_count(self):
        counts = dict(self.env["zoo.zookeeper"]._read_group(
            [("position_id", "in", self.ids)], ["position_id"], ["__count"],
        ))
        for position in self:
            position.zookeeper_count = counts.get(position, 0)

    @api.constrains("name")
    def _check_name(self):
        if any(not (record.name or "").strip() for record in self):
            raise ValidationError(_("Enter a name for the position."))
