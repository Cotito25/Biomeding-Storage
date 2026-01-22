from odoo import models, fields, api
from odoo.exceptions import UserError

class HelpdeskProblemSeverity(models.Model):
    _name = "helpdesk.problem.severity"
    _description = "Catálogo de Severidad de Problemas"

    name = fields.Char("Nombre", required=True)
    code = fields.Char("Código", required=True)
    description = fields.Text("Descripción")
    active = fields.Boolean(default=True)

class HelpdeskProblemState(models.Model):
    _name = "helpdesk.problem.state"
    _description = "Catálogo de Estados de Problemas"

    name = fields.Char("Estado", required=True)
    sequence = fields.Integer("Secuencia", default=10)
    is_closed = fields.Boolean("Es estado final", default=False)
    active = fields.Boolean(default=True)


class HelpdeskProblem(models.Model):
    _name = "helpdesk.problem"
    _description = "Gestión de Problemas"

    name= fields.Char("Título del problema", required=True)
    description= fields.Text("Descripción detallada")
    tickets_id= fields.Many2one("sh.helpdesk.ticket", string="Ticket", required=True, ondelete="cascade")
    code = fields.Char("Código", required=True, copy=False, readonly=True, index=True, default="New")
    
    equipment_id= fields.Many2one("custom_equipment.equipment", string="Equipo", related="tickets_id.equipment_id", store=True)
    custom_maintennace_equipments= fields.Many2many("maintenance.request", string="Solicitudes de Mantenimiento", related="tickets_id.custom_maintennace_equipments")
    custom_guia_mant= fields.Many2many("mantenimiento.plan", string="Guías de Mantenimiento", related="tickets_id.custom_guia_mant")
    custom_repuesto= fields.Many2many("custom.equipment.repuesto", string="Repuestos Asociados", related="tickets_id.custom_repuesto")

    equipment_model= fields.Many2one("equipment.model", string="Modelo del Equipo", related="tickets_id.equipment_model", store=True)
    equipment_serial_number= fields.Char(string="Número de Serie", related="tickets_id.equipment_serial_number")
    equipment_cliente= fields.Many2one("res.partner", string="Cliente", related="tickets_id.equipment_cliente", store=True)
    equipment_area= fields.Char(string="Área", related="tickets_id.equipment_area")
    equipment_responsible= fields.Many2one("res.users", string="Responsable", related="tickets_id.equipment_responsible")
    equipment_biochemist= fields.Many2one("res.users", string="Aplicacionista", related="tickets_id.equipment_biochemist")
    equipment_delivery_method= fields.Selection(related="tickets_id.equipment_delivery_method", string="Método de entrega")
    equipment_features= fields.Selection(related="tickets_id.equipment_features", string="Estado (Características)")
    equipment_installation_area= fields.Selection(related="tickets_id.equipment_installation_area", string="Área de instalación")

    equipment_garantia_fabrica = fields.Boolean(related="tickets_id.equipment_garantia_fabrica", string="Garantía fábrica")
    equipment_garantia_interna = fields.Boolean(related="tickets_id.equipment_garantia_interna", string="Garantía interna")
    equipment_g_fabrica = fields.Char(related="tickets_id.equipment_g_fabrica", string="Garantía fábrica")
    equipment_g_interna= fields.Char(related="tickets_id.equipment_g_interna", string="Garantía interna")
    seguimiento_ids= fields.One2many("helpdesk.ticket.log", "tickets_id", string="Seguimientos del Ticket", related="tickets_id.seguimiento_ids", store=False)
    reported_by= fields.Many2one("res.partner", string="Reportado por", related="tickets_id.partner_id", store=True)
    type_caso= fields.Selection([('Preanalítico', 'Preanalítico'), ('Electrónico', 'Electrónico'), ('Mecánico', 'Mecánico'), ('Software', 'Software'), ('consumible', 'Consumibles')], string="Tipo de caso", related="tickets_id.type_caso", store=True)
    call_type= fields.Selection([('Consulta', 'Consulta'), ('Incidencia', 'Incidencia'), ('Problema', 'Problema')], string="Tipo de solicitud", related="tickets_id.call_type", store=True)
    form_resolucion= fields.Selection([('Presencial', 'Presencial'), ('Remota', 'Remota')], string="Forma de Resolución", related="tickets_id.form_resolucion", store=True)
    date_report= fields.Datetime(string="Fecha Reporte", related="tickets_id.date_report", store=True)
    salesperson_id= fields.Many2one("res.users", string="Vendedor", related="tickets_id.user_id", store=True)
    participant_ids = fields.Many2many("res.users", string="Técnicos participantes")
    severity_id = fields.Many2one("helpdesk.problem.severity", string="Severidad")
    state_id = fields.Many2one("helpdesk.problem.state", string="Estado")

    @api.model
    def create(self, vals):
        if vals.get("code", "New") == "New":
            seq = self.env["ir.sequence"].next_by_code("helpdesk.problem.sequence") or "New"
            year = fields.Date.today().year
            vals["code"] = f"GP-{seq}-{year}"
        return super().create(vals)
    

    @api.constrains("tickets_id")
    def _check_unique_ticket(self):
        for rec in self:
            if rec.tickets_id and self.search([("tickets_id", "=", rec.tickets_id.id), ("id", "!=", rec.id)], limit=1):
                raise UserError("Este ticket ya está escalado a un problema y no puede escalarse otra vez.")