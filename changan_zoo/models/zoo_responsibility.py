from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.sql import create_unique_index


class ZooResponsibility(models.Model):
    _name = "zoo.responsibility"
    _description = "Responsibility"
    _order = "name, id"

    name = fields.Char(required=True)
    zookeeper_ids = fields.Many2many(
        "zoo.zookeeper", "zoo_responsibility_zoo_zookeeper_rel",
        "zoo_responsibility_id", "zoo_zookeeper_id",
        readonly=True, copy=False,
    )
    zookeeper_count = fields.Integer(compute="_compute_zookeeper_count")

    _sql_constraints = [
        ("name_unique_ci", "", "A responsibility with this name already exists."),
    ]

    def init(self):
        create_unique_index(
            self.env.cr, "zoo_responsibility_name_unique_ci", self._table, ["lower(btrim(name))"],
        )

    @api.depends("zookeeper_ids")
    def _compute_zookeeper_count(self):
        for responsibility in self:
            responsibility.zookeeper_count = len(responsibility.zookeeper_ids)

    @api.constrains("name")
    def _check_name(self):
        if any(not (record.name or "").strip() for record in self):
            raise ValidationError(_("Enter a name for the responsibility."))
