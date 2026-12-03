from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class ZooLivingZone(models.Model):
    _name = "zoo.living.zone"
    _description = "Living Zone"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name, id"

    name = fields.Char(required=True, index=True, tracking=True)
    zookeeper_id = fields.Many2one(
        "zoo.zookeeper", string="Lead Zookeeper", required=True, index=True,
        ondelete="restrict", tracking=True,
    )
    zookeeper_ids = fields.Many2many(
        "zoo.zookeeper", "zoo_living_zone_zookeeper_rel", "zone_id", "zookeeper_id",
        string="Assigned Zookeepers", required=True, ondelete="restrict", tracking=True,
    )
    animal_ids = fields.One2many("zoo.animal", "zone_id", string="Animals")
    animal_count = fields.Integer(compute="_compute_animal_count")
    zookeeper_count = fields.Integer(compute="_compute_zookeeper_count")

    @api.constrains("zookeeper_id", "zookeeper_ids")
    def _check_zookeeper_team(self):
        for zone in self:
            if not zone.zookeeper_ids:
                raise ValidationError(_("Assign at least one zookeeper to the living zone."))
            if zone.zookeeper_id not in zone.zookeeper_ids:
                raise ValidationError(_("Choose the lead zookeeper from the assigned team."))

    @api.depends("zookeeper_ids")
    def _compute_zookeeper_count(self):
        for zone in self:
            zone.zookeeper_count = len(zone.zookeeper_ids)

    @api.depends("animal_ids")
    def _compute_animal_count(self):
        counts = dict(self.env["zoo.animal"]._read_group(
            [("zone_id", "in", self.ids)], ["zone_id"], ["__count"],
        ))
        for zone in self:
            zone.animal_count = counts.get(zone, 0)

    @api.ondelete(at_uninstall=False)
    def _unlink_if_empty(self):
        if self.env["zoo.animal"].search_count([("zone_id", "in", self.ids)], limit=1):
            raise UserError(_("Move or delete all animals in the living zone before deleting it."))

    def action_view_animals(self):
        self.ensure_one()
        self.check_access_rights("read")
        self.check_access_rule("read")
        action = self.env["ir.actions.act_window"]._for_xml_id("changan_zoo.action_zoo_animal")
        action.update(domain=[("zone_id", "=", self.id)], context={"default_zone_id": self.id})
        return action

    def action_view_zookeepers(self):
        self.ensure_one()
        self.check_access_rights("read")
        self.check_access_rule("read")
        action = self.env["ir.actions.act_window"]._for_xml_id("changan_zoo.action_zoo_zookeeper")
        action.update(
            domain=[("zone_ids", "in", self.ids)],
            view_mode="tree,form",
            views=[(self.env.ref("changan_zoo.view_zoo_zookeeper_team_tree").id, "tree"), (False, "form")],
        )
        return action

    def action_add_animal(self):
        self.ensure_one()
        self.check_access_rights("read")
        self.check_access_rule("read")
        self.env["zoo.animal"].check_access_rights("create")
        return {
            "type": "ir.actions.act_window",
            "name": _("Add Animal"),
            "res_model": "zoo.animal",
            "view_mode": "form",
            "views": [(self.env.ref("changan_zoo.view_zoo_animal_form").id, "form")],
            "target": "new",
            "context": {"default_zone_id": self.id, "zoo_locked_zone_id": self.id},
        }
