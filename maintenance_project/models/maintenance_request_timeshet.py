
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import datetime


class MaintenanceRequest(models.Model):
    _inherit = "maintenance.request"

    start_time = fields.Datetime("Start Time", copy=False, compute='_compute_start_time_test')
    timesheet_ids = fields.One2many(
        string="Timesheets",
        comodel_name="account.analytic.line",
        inverse_name="maintenance_request_id",
    )
    timesheet_total_hours = fields.Float(
        compute="_compute_timesheet_total_hours", readonly=True, store=True
    )
    planned_hours = fields.Float(tracking=True)
    progress = fields.Float(
        compute="_compute_progress_hours",
        group_operator="avg",
        store=True,
    )
    remaining_hours = fields.Float(
        compute="_compute_progress_hours",
        readonly=True,
        store=True,
    )
    maintenance_running = fields.Boolean(default=False)
    duration = fields.Float('Real Duration', compute='_compute_duration')
    ticket_run = fields.Boolean("Ticket run", compute='_check_ticket_run')
    file_attachment = fields.Binary("File Attachment")
    file_attachment_filename = fields.Char("File Attachment Filename")
   
    def _check_ticket_run(self):

        for rec in self:
            rec.ticket_run = False
            if self.env.user.sh_running_maintenance_id.id == rec.id:
                rec.ticket_run = True


    def _compute_end_time_test(self):
        for rec in self:
            rec.end_time = False
            timesheet_ids = self.env['account.analytic.line'].sudo().search([('ticket_id','=',rec.id),('end_date','=',False),('start_date','!=',False),('employee_id.user_id','=',self.env.user.id)])                            
            if timesheet_ids:
                if len(timesheet_ids) > 1: # Get The Latest Record's Start Date
                    rec.end_time = timesheet_ids[1].end_date
                else:
                    rec.end_time = timesheet_ids.end_date


    def _compute_start_time_test(self):
        for rec in self:
            timesheet_ids = self.env['account.analytic.line'].sudo().search([('ticket_id','=',rec.id),('end_date','=',False),('start_date','!=',False),('employee_id.user_id','=',self.env.user.id)])
            if timesheet_ids:                
                if len(timesheet_ids) > 1:
                    rec.start_time = timesheet_ids[1].start_date # Get The Latest Record's Start Date
                else:
                    rec.start_time = timesheet_ids.start_date                              
            else:
                rec.start_time = False


    def action_maintenance_start(self):
        if self.env.user.sh_running_maintenance_id:
            raise UserError(
                "No puedes iniciar múltiples mantenimientos."
            )
        else:
            if not self.env.company.sh_multiple_maintenance_allowed:
                timesheet_ids = self.env['account.analytic.line'].sudo().search([
                    ('maintenance_request_id', '=', self.id),
                    ('start_date', '!=', False),
                    ('end_date', '=', False),
                    ('employee_id.user_id', '!=', self.env.user.id)
                ], limit=1)
                if timesheet_ids:
                    raise UserError("Otro empleado ya trabaja en este mantenimiento.")

        if not self.env.company.project_id:
            raise UserError("Configure un proyecto")

        vals = {
            'name': 'Finalización del ticket',
            'start_date': datetime.now(),
            'maintenance_request_id': self.id
        }

        usr_id = self.env.user.id
        emp_search = self.env['hr.employee'].search([('user_id', '=', usr_id)], limit=1)
        if emp_search:
            vals.update({'employee_id': emp_search.id})
        else:
            raise UserError(_("No se encontró empleado para %s") % (self.env.user.name,))

        if self.env.company.project_id:
            vals.update({'project_id': self.env.company.project_id.id})
            analytic_account = self.env.company.project_id.analytic_account_id
            if analytic_account:
                vals.update({'account_id': analytic_account.id})

        self.env['account.analytic.line'].sudo().create(vals)
        self.sudo().write({
            'maintenance_running': True,
            'start_time': datetime.now()
        })
        self.env.user.write({'sh_running_maintenance_id': self.id})
        stage_in_progress = self.env['maintenance.stage'].search([('name', '=', 'En progreso')], limit=1)
        if stage_in_progress:
            self.stage_id = stage_in_progress.id
        return 


    def action_maintenance_end(self):
        active_timesheet = self.sudo().timesheet_ids.filtered(lambda x: 
            x.maintenance_request_id.id == self.id and 
            not x.end_date and 
            x.start_date and 
            x.employee_id.user_id.id == self.env.user.id
        )

        if not active_timesheet:
            raise UserError("No active maintenance timer found for this request.")
        

        end_time = datetime.now()
        for line in active_timesheet:
            duration_hours = (end_time - line.start_date).total_seconds() / 3600.0
            line.write({
                'end_date': end_time,
                'unit_amount': duration_hours,
                'amount': duration_hours,
                'date': end_time,
                'name': line.name or 'Trabajo realizado en mantenimiento'
            })

        # Cambiar estado del mantenimiento
        self.sudo().write({
            'maintenance_running': False,
            'start_time': False,
            'duration': 0.0
        })
        self.env.user.write({'sh_running_maintenance_id': False})
        return {
            'name': 'Archivos Adjuntos',
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'maintenance.request',
            'res_id': self.id,  # Se pasa el ID del mantenimiento para abrir la vista de ese mantenimiento
            'views': [(self.env.ref('maintenance_project.attachment_views_form').id, 'form')],  # Ref de la vista de adjuntos
            'target': 'new',  # Si lo deseas como un pop-up
        }



    def _compute_duration(self):
        for rec in self:
            rec.duration = 0.0
            if rec.timesheet_ids:
                timesheet_lines = self.env['account.analytic.line'].sudo().search([
                    ('id', 'in', rec.timesheet_ids.ids),
                    ('ticket_id', '=', rec.id),
                    ('start_date', '!=', False)  # Se mantiene para asegurar que haya una fecha válida
                ])
                # Sumar todas las duraciones de las líneas de tiempo
                rec.duration = sum(timesheet_lines.mapped('unit_amount'))


    @api.model
    def get_duration(self, ticket_id):
        ticket = self.browse(ticket_id)
        if ticket and ticket.start_time:
            diff = fields.Datetime.now() - ticket.start_time
            return diff.total_seconds()
        return 0.0
    
    @api.depends("planned_hours", "timesheet_total_hours")
    def _compute_progress_hours(self):
        for item in self:
            item.progress = 0.0
            if item.planned_hours > 0.0:
                if item.timesheet_total_hours > item.planned_hours:
                    item.progress = 100
                else:
                    item.progress = round(
                        100.0 * item.timesheet_total_hours / item.planned_hours, 2
                    )
            item.remaining_hours = item.planned_hours - item.timesheet_total_hours

    def _add_followers(self):
        """
        Members of maintenance team are included as followers to automatically
        grant request visibility and timesheet permissions for this request
        """
        res = super()._add_followers()
        for request in self:
            partner_ids = request.maintenance_team_id.member_ids.mapped(
                "partner_id"
            ).ids
            request.message_subscribe(partner_ids=partner_ids)
        return res

    @api.depends("timesheet_ids.unit_amount")
    def _compute_timesheet_total_hours(self):
        for request in self:
            request.timesheet_total_hours = sum(
                request.timesheet_ids.mapped("unit_amount")
            )

    def action_view_timesheet_ids(self):
        """
        Access to the current timesheets for this maintenance request
        The view will be restricted to the current request and only HR managers
        could create timesheets for every employee
        """
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "maintenance_project.timesheet_action_from_request"
        )
        action["domain"] = [("maintenance_request_id", "=", self.id)]
        action["context"] = {
            "default_project_id": self.project_id.id,
            "default_task_id": self.task_id.id,
            "default_maintenance_request_id": self.id,
            "readonly_employee_id": not self.env.user.has_group(
                "hr_timesheet.group_timesheet_manager"
            ),
        }
        return action
