from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class ZooZookeeper(models.Model):
    _name = "zoo.zookeeper"
    _description = "Zookeeper"
    _order = "name, id"

    name = fields.Char(required=True, index=True)
    position_id = fields.Many2one("zoo.position", required=True, index=True, ondelete="restrict")
    age = fields.Integer(required=True)
    image_1920 = fields.Image(string="Picture", max_width=1920, max_height=1920)
    monthly_salary = fields.Monetary(required=True)
    currency_id = fields.Many2one(
        "res.currency", required=True, default=lambda self: self.env.company.currency_id,
    )
    responsibility_ids = fields.Many2many(
        "zoo.responsibility", string="Responsibilities", ondelete="restrict",
    )
    zone_ids = fields.Many2many(
        "zoo.living.zone", "zoo_living_zone_zookeeper_rel", "zookeeper_id", "zone_id",
        string="Living Zones", readonly=True, copy=False,
    )
    zone_count = fields.Integer(compute="_compute_zone_counts")
    animal_count = fields.Integer(compute="_compute_zone_counts")

    @api.constrains("age", "monthly_salary")
    def _check_age_and_salary(self):
        for zookeeper in self:
            if zookeeper.age < 0:
                raise ValidationError(_("A zookeeper's age must be zero or greater."))
            if zookeeper.monthly_salary < 0:
                raise ValidationError(_("Monthly salary must be zero or greater."))

    @api.model_create_multi
    def create(self, vals_list):
        if any("zone_ids" in vals for vals in vals_list) or self.env.context.get("default_zone_ids"):
            raise ValidationError(_("Assign zookeepers from the living zone form."))
        return super().create(vals_list)

    def write(self, vals):
        if "zone_ids" in vals:
            raise ValidationError(_("Assign zookeepers from the living zone form."))
        return super().write(vals)

    @api.depends("zone_ids", "zone_ids.animal_ids")
    def _compute_zone_counts(self):
        counts = dict(self.env["zoo.animal"]._read_group(
            [("zone_id", "in", self.zone_ids.ids)], ["zone_id"], ["__count"],
        ))
        for keeper in self:
            keeper.zone_count = len(keeper.zone_ids)
            keeper.animal_count = sum(counts.get(zone, 0) for zone in keeper.zone_ids)

    @api.ondelete(at_uninstall=False)
    def _unlink_if_unassigned(self):
        if self.zone_ids:
            raise UserError(_("Remove these zookeepers from their living zone teams before deleting them."))

    def action_view_zones(self):
        self.ensure_one()
        self.check_access_rights("read")
        self.check_access_rule("read")
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "changan_zoo.action_zoo_living_zone",
        )
        action.update(
            domain=[("zookeeper_ids", "in", self.ids)],
            context={
                "default_zookeeper_id": self.id,
                "default_zookeeper_ids": self.ids,
            },
        )
        return action

    def action_view_animals(self):
        self.ensure_one()
        self.check_access_rights("read")
        self.check_access_rule("read")
        action = self.env["ir.actions.act_window"]._for_xml_id("changan_zoo.action_zoo_animal")
        action.update(domain=[("zone_id.zookeeper_ids", "in", self.ids)])
        return action
