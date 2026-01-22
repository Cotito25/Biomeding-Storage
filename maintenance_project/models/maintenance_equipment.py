
from odoo import fields, models


class CustonMaintenanceEquipment(models.Model):
    _inherit = 'custom_equipment.equipment'  

    project_id = fields.Many2one(comodel_name="project.project", ondelete="restrict")
    preventive_default_task_id = fields.Many2one(
        string="Default Task", comodel_name="project.task"
    )
    maintenance_request_ids = fields.One2many(
        'maintenance.request', 
        'soport_equipments_id',
        string='Mantenimientos Relacionados'
    )

    def action_create_project(self):
        self.ensure_one()
        if not self.project_id:
            self.project_id = self.env["project.project"].create(
                self._prepare_project_from_equipment_values()
            )

    def _prepare_project_from_equipment_values(self):
        """
        Default project data creation hook
        """
        return {"name": self.modelo}
