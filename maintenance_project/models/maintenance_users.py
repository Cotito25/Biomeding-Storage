from odoo import models, fields
from datetime import datetime
from odoo import models, fields, api,_

class ResManteUsers(models.Model):
    _inherit = 'res.users'

    sh_running_maintenance_id = fields.Many2one(
        'maintenance.request',
        string='Running Maintenance Timer'
    )

class MaintenanceTimeAccountLine(models.Model):
    _name = 'maintenance.time.account.line'
    _description = 'Maintenance Time Account Line'

    def _get_default_start_time(self):
        active_model = self.env.context.get('active_model')
        if active_model == 'maintenance.request':
            active_id = self.env.context.get('active_id')
            if active_id:
                request = self.env['maintenance.request'].search([('id', '=', active_id)], limit=1)
                return request.start_time

    def _get_default_end_time(self):
        return datetime.now()

    def _get_default_duration(self):
        active_model = self.env.context.get('active_model')
        if active_model == 'maintenance.request':
            active_id = self.env.context.get('active_id')
            if active_id:
                request = self.env['maintenance.request'].search([('id', '=', active_id)], limit=1)
                if request.start_time:
                    diff = fields.Datetime.now() - request.start_time
                    duration = float(diff.days) * 24 + (float(diff.seconds) / 3600)
                    return round(duration, 2)

    name = fields.Char("Description", required=True)
    start_date = fields.Datetime("Start Date", default=_get_default_start_time, readonly=True)
    end_date = fields.Datetime("End Date", default=_get_default_end_time, readonly=True)
    duration = fields.Float("Duration (HH:MM)", default=_get_default_duration, readonly=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    project_id = fields.Many2one('project.project', string='Project')
    maintenance_request_id = fields.Many2one('maintenance.request', string='Maintenance Request')

    @api.model
    def default_get(self, fields_list):
        res = super(MaintenanceTimeAccountLine, self).default_get(fields_list)
        active_id = self.env.context.get('active_id')
        maintenance_request = self.env['maintenance.request'].sudo().browse(active_id)
        if maintenance_request:
            timesheet_line = maintenance_request.timesheet_ids.filtered(
                lambda x: x.maintenance_request_id.id == maintenance_request.id and not x.end_date and x.start_date
            )
            if timesheet_line and timesheet_line.project_id:
                res.update({'project_id': timesheet_line.project_id.id})
            elif self.env.company.project_id:
                res.update({'project_id': self.env.company.project_id.id})
        return res

    def end_maintenance(self):
        context = dict(self.env.context or {})
        active_model = context.get('active_model', False)
        active_id = context.get('active_id', False)

        vals = {
            'name': self.name,
            'unit_amount': self.duration,
            'amount': self.duration,
            'date': datetime.now(),
        }

        maintenance_request = False
        if active_model == 'maintenance.request' and active_id:
            maintenance_request = self.env['maintenance.request'].search([('id', '=', active_id)], limit=1)
            if maintenance_request:
                vals.update({
                    'start_date': maintenance_request.start_time,
                    'end_date': datetime.now(),
                    'maintenance_request_id': maintenance_request.id,
                })
                if self.project_id:
                    vals.update({'project_id': self.project_id.id})
                    analytic_account = self.project_id.analytic_account_id
                    if analytic_account:
                        vals.update({'account_id': analytic_account.id})
                elif self.env.company.project_id:
                    vals.update({'project_id': self.env.company.project_id.id})
                    analytic_account = self.env.company.project_id.analytic_account_id
                    if analytic_account:
                        vals.update({'account_id': analytic_account.id})

        timesheet_line = self.env['account.analytic.line'].sudo().search([
            ('maintenance_request_id', '=', maintenance_request.id),
            ('end_date', '=', False),
            ('employee_id.user_id', '=', self.env.user.id)
        ], limit=1)

        if timesheet_line:
            timesheet_line.write(vals)
            if maintenance_request:
                maintenance_request.sudo().write({
                    'start_time': False,
                    'duration': 0.0,
                    'maintenance_running': False,
                })

        self.sudo()._cr.commit()
        self.env.user.write({'sh_running_maintenance_id': False})

        return {'type': 'ir.actions.client', 'tag': 'reload'}

class ResManteCompany(models.Model):
    _inherit = 'res.company'

    sh_multiple_maintenance_allowed = fields.Boolean(
        string='Allow Multiple Maintenance Timers'
    )
    sh_default_maintenance_description = fields.Boolean(
        string='Default Description for Ending Maintenance Timer'
    )