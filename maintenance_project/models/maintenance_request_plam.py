from odoo import fields, models


class SoporteMaintenanceRequest(models.Model):
    _inherit = "maintenance.request"

    maintenance_kind_id = fields.Many2one(
        string="Maintenance kind", comodel_name="maintenance.kind", ondelete="restrict"
    )
    maintenance_plan_id = fields.Many2one(
        string="Maintenance plan", comodel_name="maintenance.plan", ondelete="restrict"
    )
    frequency = fields.Integer(
        string="Frecuencia",
        related="maintenance_plan_id.interval",
        store=True,
        readonly=True,
    )
    note = fields.Html()
