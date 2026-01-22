from odoo import fields, models


class MaintenanceKind(models.Model):
    _name = "maintenance.kind"
    _description = "Maintenance Kind"

    name = fields.Char(required=True, translate=True)
    active = fields.Boolean("Active Kind", required=True, default=True)

    _sql_constraints = [
        ("name_uniq", "unique (name)", "Maintenance kind name already exists.")
    ]
