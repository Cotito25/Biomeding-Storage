# -*- coding: utf-8 -*-
# Part of Softhealer Technologies.

import logging
from odoo import models, fields, api, _
import random
from odoo.exceptions import UserError
_logger = logging.getLogger(__name__)



class HelpdeskTicket(models.Model):
    _name = 'sh.helpdesk.ticket'
    _inherit = ['portal.mixin','mail.activity.mixin']
    _description = "Helpdesk Ticket"
    _order = 'id DESC'
    _rec_name = 'name'
    _primary_email = 'email'

    enable_manual_add_timesheet = fields.Boolean(related='company_id.enable_manual_add_timesheet',string="Manual Add Timesheet")
    
    def unlink(self):
        for record in self:
            find_analysis_record = self.env['sh.helpdesk.sla.analysis'].sudo().search([('sh_helpdesk_ticket_id','=',record.id)])
            find_analysis_record.unlink()
        super(HelpdeskTicket, self).unlink()

    def get_deafult_company(self):
        company_id = self.env.company
        return company_id

    @api.model
    def get_default_stage(self):
        company_id = self.env.company
        stage_id = self.env['helpdesk.stages'].sudo().search(
            [('id', '=', company_id.new_stage_id.id)], limit=1)
        return stage_id.id

    @api.model
    def default_due_date(self):
        return fields.Datetime.now()

    name = fields.Char("Name", tracking=True)
    company_id = fields.Many2one('res.company',
                                 string="Company",
                                 default=get_deafult_company)
    equipment_id = fields.Many2one('custom_equipment.equipment', string="Equipo", help="Selecciona el equipo utilizando el código del equipo o el número de serie.")
    custom_maintennace_equipments = fields.Many2many(
        'maintenance.request',  
        compute='_compute_datos_relacionados',
        store=False,
        string='Solicitudes de Mantenimiento',
    )
    custom_guia_mant = fields.Many2many(
        'mantenimiento.plan',  
        compute='_compute_datos_relacionados',
        store=False,
        string='Guia de mantenimiento',
    )
    custom_repuesto = fields.Many2many(
        'custom.equipment.repuesto', 
        string='Repuestos Asociados',
        compute='_compute_custom_repuestos',
    )
    equipment_model = fields.Many2one(related='equipment_id.modelo', string="Modelo del Equipo", store=True)
    equipment_serial_number = fields.Char(related='equipment_id.serial_number', string="Número de Serie")
    equipment_cliente= fields.Many2one(related='equipment_id.client_id', readonly=True)
    equipment_area = fields.Char(related='equipment_id.category_id.name', readonly=True)
    equipment_responsible = fields.Many2one('res.users', related='equipment_id.responsible_technician', string="Responsable del Equipo")
    equipment_biochemist = fields.Many2one('res.users', related='equipment_id.biochemical', string="Aplicacionista")
    equipment_delivery_method= fields.Selection(related='equipment_id.delivery_method', string="Metodo de entrega")
    equipment_features= fields.Selection(related='equipment_id.features', string="Estado(Caracteristicas)")
    equipment_installation_area= fields.Selection(related='equipment_id.installation_area', string="Area de instlación")
    equipment_garantia_fabrica= fields.Boolean(related='equipment_id.status_garantia_fabrica_bool',string="Garantia fabrica")
    equipment_garantia_interna= fields.Boolean(related='equipment_id.status_garantia_interna_bool',string="Garantia interna")
    equipment_g_fabrica= fields.Char(related='equipment_id.status_garantia_fabrica', string="Garantia fabrica")
    equipment_g_interna= fields.Char(related='equipment_id.status_garantia_interna', string="Garantia interna")
    date_report = fields.Datetime(string="Fecha Reporte")
    type_caso= fields.Selection([
                ('Preanalítico', 'Preanalítico'),
                ('Electrónico', 'Electrónico'),
                ('Mecánico', 'Mecánico'),
                ('Software', 'Software'),
                ('consumible', 'Consumibles'),
            ], string="Tipo de caso",
            )
    call_type = fields.Selection([
        ('Consulta', 'Consulta'),
        ('Incidencia', 'Incidencia'),
        ('Problema', 'Problema'),
    ], string="Tipo de solicitud")  # Tipo de contrato
    form_resolucion = fields.Selection([
        ('Presencial', 'Presencial'),
        ('Remota', 'Remota'),
    ], string="Forma Resolucion")  # Tipo de contrato
    state = fields.Selection([('customer_replied', 'Cliente respondió'),
                              ('staff_replied', 'Cliente no respondió')],
                             string="Replied Status",
                             default='staff_replied',
                             required=True,
                             tracking=True)
    active = fields.Boolean(
        'Active',
        default=True,
        help="If unchecked, it will allow you to hide the product without removing it."
    )
    ticket_from_website = fields.Boolean('Ticket From Website')
    ticket_from_portal = fields.Boolean('Ticket From Portal')
    cancel_reason = fields.Char("Cancel Reason", tracking=True, translate=True)
    tag_ids = fields.Many2many('helpdesk.tags', string="Tags")
    priority = fields.Many2one('helpdesk.priority',
                               string='Priority',
                               tracking=True)
    stage_id = fields.Many2one('helpdesk.stages',
                               string="Stage",
                               default=get_default_stage,
                               tracking=True,
                               index=True)
    is_llamada_cliente = fields.Boolean(
        string="¿Es etapa llamada al cliente?",
        related='stage_id.is_llamada_cliente',
        store=True,  # opcional, si quieres poder filtrar/buscar
    )
    ticket_type = fields.Many2one('sh.helpdesk.ticket.type',
                                  string='Origen de ticket',
                                  tracking=True)
    team_head = fields.Many2one('res.users', "Team Head", tracking=True)
    team_id = fields.Many2one('sh.helpdesk.team', string='Team', tracking=True)
    user_id = fields.Many2one('res.users',
                              string="Assigned User",
                              tracking=True)
    subject_id = fields.Many2one('helpdesk.sub.type',
                                 string='Ticket Subject Type',
                                 tracking=True)
    category_id = fields.Many2one('helpdesk.category',
                                  string="Category",
                                  tracking=True)
    sub_category_id = fields.Many2one('helpdesk.subcategory',
                                      string="Sub Category")
    sub_category_id_domain = fields.Char("Sub category domain", compute="_compute_sub_category_id_domain", store=True)
    partner_id = fields.Many2one('res.partner', 
                                 related='equipment_id.client_id',
                                 string='Partner',
                                 store=True,
                                 tracking=True)
    person_name = fields.Char(string='Person Name', related='equipment_cliente.name',tracking=True)
    email = fields.Char(string='Email', related='equipment_cliente.email',tracking=True)
    close_date = fields.Datetime(string='Close Date', tracking=True)
    close_by = fields.Many2one('res.users', string='Closed By', tracking=True)
    cancel_date = fields.Datetime(string='Cancelled Date', tracking=True)
    cancel_by = fields.Many2one('res.users',
                                string='Cancelled By',
                                tracking=True)
    replied_date = fields.Datetime('Replied Date', tracking=True)
    comment = fields.Text(string="Comment", tracking=True, translate=True)
    description = fields.Html('Description')
    color = fields.Integer(string='Color Index')
    priority_new = fields.Selection([('1', 'Very Low'), ('2', 'Low'),
                                     ('3', 'Normal'), ('4', 'High'),
                                     ('5', 'Very High'), ('6', 'Excellent')],
                                    string="Customer Rating",
                                    tracking=True)
    customer_comment = fields.Text("Customer Comment", tracking=True)
    attachment_ids = fields.Many2many('ir.attachment', string="Attachments")
    category_bool = fields.Boolean(string='Category Setting',
                                   related='company_id.category',
                                   store=True)
    sub_category_bool = fields.Boolean(string='Sub Category Setting',
                                       related='company_id.sub_category',
                                       store=True)
    rating_bool = fields.Boolean(string='Rating Setting',
                                 related='company_id.customer_rating',
                                 store=True)
    ticket_allocated = fields.Boolean("Allocated")
    sh_user_ids = fields.Many2many('res.users', string="Assign Multi Users")
    sh_user_ids_domain = fields.Char("users domain", compute="_compute_sh_user_ids_domain", store=True)
    sh_display_multi_user = fields.Boolean(
        compute="_compute_sh_display_multi_user")
    sh_display_product = fields.Boolean(compute='_compute_sh_display_product')
    sh_status = fields.Selection([('sla_failed', 'Failed'),
                                  ('sla_passed', 'Passed'),
                                  ('sh_partially_passed', 'Partially Passed')],
                                 string="Status")
    sh_status_boolean = fields.Boolean(compute="_compute_state_boolean")  
    sh_days_to_reach = fields.Float(string='SLA reached duration')
    sh_days_to_late = fields.Float(string='SLA late duration')
    sh_due_date = fields.Datetime('Reminder Due Date',
                                  default=default_due_date)
    sh_ticket_alarm_ids = fields.Many2many('sh.ticket.alarm',
                                           string='Ticket Reminders')
    sh_ticket_report_url = fields.Char(compute='_compute_report_url')
    report_token = fields.Char("Access Token")
    portal_ticket_url_wp = fields.Char(compute='_compute_ticket_portal_url_wp')
    mobile_no = fields.Char('Mobile')
    email_subject = fields.Char('Subject')
    sh_merge_ticket_ids = fields.Many2many(
        'sh.helpdesk.ticket', relation='model_merge_sh_helpdesk_ticket', column1="helpdesk", column2="ticket", string='Merge Tickets')
    sh_merge_ticket_count = fields.Integer(
        compute="_compute_count_merge_ticket")
    contact_solictud = fields.Many2one('res.partner',
                                 string='Solicitante',
                                 tracking=True,
                                 domain="[('parent_id', '=', equipment_cliente)]")
    solucion = fields.Html('Solución del Problema')
    recom_observ = fields.Html('Recomendaciones y observaciones')
    request_data = fields.Datetime(string="Fecha de solicitud", default=fields.Datetime.now)
    seguimiento_ids = fields.One2many('helpdesk.ticket.log', 'ticket_id', string='Seguimiento')
    problem_id = fields.Many2one("helpdesk.problem", string="Problema relacionado")

    def action_crear_contacto_solicitante(self):
        self.ensure_one()
        if not self.partner_id:
            raise UserError("Debe seleccionar primero un cliente (partner) antes de crear un solicitante.")

        return {
            'type': 'ir.actions.act_window',
            'name': 'Nuevo Contacto Secundario',
            'res_model': 'res.partner',
            'view_mode': 'form',
            'views': [(self.env.ref('sh_all_in_one_helpdesk.view_partner_form').id, 'form')],
            'target': 'new',
            'context': {
                'default_parent_id': self.partner_id.id,
                'default_type': 'contact',
            }
        }

    def action_escalar_a_problema(self):
        self.ensure_one()
        seq = self.env["ir.sequence"].next_by_code("helpdesk.problem.sequence") or "New"
        year = fields.Date.today().year
        code = f"GP-{seq}-{year}"

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'helpdesk.problem',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_code': code,
                'default_tickets_id': self.id,             
                'default_description': self.description,
                'default_reported_by': self.partner_id.id,
                'default_equipment_id': self.equipment_id.id if self.equipment_id else False,
                'default_salesperson_id': self.user_id.id,
            }
        }


    @api.onchange('team_id')
    def _onchange_team_id(self):
        if self.team_id:
            user_ids = self.team_id.team_members.ids
            return {
                'domain': {
                    'user_id': [('id', 'in', user_ids)],
                    'sh_user_ids': [('id', 'in', user_ids)],
                }
            }
        else:
            return {
                'domain': {
                    'user_id': [],
                    'sh_user_ids': [],
                }
            }
    
    @api.depends('equipment_id')
    def _compute_custom_repuestos(self):
        for record in self:
            if record.equipment_id:
                repuestos = self.env['custom.equipment.repuesto'].search([
                    ('equipment_id', '=', record.equipment_id.id)
                ])
                record.custom_repuesto = [(6, 0, repuestos.ids)]
            else:
                record.custom_repuesto = [(5, 0, 0)] 

   
    @api.onchange('equipment_id')
    def _onchange_equipment_id(self):
        if self.equipment_id:
            if self.equipment_id:
                if 'maintenance.request' in self.env:
                    self.custom_maintennace_equipments = [(6, 0, self.env['maintenance.request'].search([('soport_equipments_id', '=', self.equipment_id.id)]).ids)]
                else:
                    self.custom_maintennace_equipments = [(6, 0, [])]
                if 'custom.equipment.repuesto' in self.env:
                    self.custom_repuesto = [(6, 0, self.env['custom.equipment.repuesto'].search([('equipment_id', '=', self.equipment_id.id)]).ids)] 
                else:
                    self.custom_repuesto = [(6, 0, [])]
                if 'mantenimiento.plan' in self.env:
                    self.custom_guia_mant = [(6, 0, self.env['mantenimiento.plan'].search([('model_plan', '=', self.equipment_id.id)]).ids)] 
                else:
                    self.custom_guia_mant = [(6, 0, [])]
                return {
                    'domain': {
                        'custom_maintennace_equipments': [('soport_equipments_id', '=', self.equipment_id.id)],
                        'custom_repuesto': [('equipment_id', '=', self.equipment_id.id)],
                        'custom_guia_mant': [('model_plan', '=', self.equipment_id.id)]
                    }
                }
        return {
            'domain': {
                'custom_maintennace_equipments': [],
                'custom_repuesto': [],
                'custom_guia_mant': []
            }
        }

    @api.depends('equipment_id')
    def _compute_datos_relacionados(self):
        for record in self:
            if record.equipment_id:
                record.custom_maintennace_equipments = self.env['maintenance.request'].search([
                    ('soport_equipments_id', '=', record.equipment_id.id)
                ])
                record.custom_guia_mant = self.env['mantenimiento.plan'].search([
                    ('model_plan', '=', record.equipment_id.id)
                ])
            else:
                record.custom_maintennace_equipments = [(6, 0, [])]
                record.custom_guia_mant = [(6, 0, [])]


    def action_open_repuesto_form(self):
        result = {
            'type': 'ir.actions.act_window',
            'name': 'Nuevo Repuesto',
            'res_model': 'custom.equipment.repuesto',  # El modelo del repuesto
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_equipment_id': self.equipment_id.id,
            }
        }
        if self.equipment_id:
            repuestos_ids = self.env['custom.equipment.repuesto'].search([('equipment_id', '=', self.equipment_id.id)]).ids
            self.custom_repuesto = [(6, 0, repuestos_ids)]
        return result

    
    def _compute_count_merge_ticket(self):
        for record in self:
            record.sh_merge_ticket_count = len(
                record.sh_merge_ticket_ids) if record.sh_merge_ticket_ids else 0


    def _allocate_team(self, vals):
        # this code when ticket create by support user default value add
        if self.env.user.has_group('sh_all_in_one_helpdesk.helpdesk_group_user') and not self.env.user.has_group('sh_all_in_one_helpdesk.helpdesk_group_team_leader'):
            find_team = self.env['sh.helpdesk.team'].search(['|', ('team_members', 'in', self.env.user.id), ('team_head', '=', self.env.user.id)], limit=1)
            if find_team:
                vals.update({
                    'team_id': find_team.id,
                    'team_head': find_team.team_head.id,
                    'user_id': self.env.user.id,
                })

    def _set_defaults(self, vals):
        # this code if in setting default team and assign user added than add that in ticket
        if self.env.company.sh_default_team_id and not vals.get('team_id') and not vals.get('user_id'):
            vals.update({
                'team_id': self.env.company.sh_default_team_id.id,
                'team_head': self.env.company.sh_default_team_id.sudo().team_head.id,
                'user_id': self.env.company.sh_default_user_id.id,
            })

    def _customize_ticket(self, vals):
        vals['color'] = random.randrange(1, 10)
        vals['name'] = self.env['ir.sequence'].next_by_code('sh.helpdesk.ticket') or _('New')
        company_id = self.env.company
        if 'company_id' in vals:
            self = self.with_company(vals['company_id'])
        if company_id.new_stage_id:
            vals['stage_id'] = company_id.new_stage_id.id
    
    def _send_mail(self, res):
        #send mail when create ticket
        if res.ticket_from_website and res.company_id.new_stage_id.mail_template_ids and res.partner_id:
            for template in res.company_id.new_stage_id.mail_template_ids:
                template.sudo().send_mail(res.id, force_send=True)
        elif not res.ticket_from_website and res.company_id.new_stage_id.mail_template_ids and res.partner_id:
            for template in res.company_id.new_stage_id.mail_template_ids:
                template.sudo().send_mail(res.id, force_send=True)

    def _allocate_mail(self, res):
        allocation_template = res.company_id.allocation_mail_template_id
        email_formatted = []
        if res.team_id and res.team_head and res.user_id and res.sh_user_ids: 
            if res.team_head.partner_id.email_formatted not in email_formatted:
                email_formatted.append(res.team_head.partner_id.email_formatted)
            if res.user_id.partner_id.email and res.user_id.partner_id.email_formatted not in email_formatted:
                email_formatted.append(res.user_id.partner_id.email_formatted)
            for user in res.sh_user_ids:
                if user.id != res.user_id.id:
                    if user.partner_id.email_formatted not in email_formatted:
                        email_formatted.append(user.partner_id.email_formatted)
            email_formatted_str = ','.join(email_formatted)
            email_values = {
                'email_from': str(res.team_head.partner_id.email_formatted),
                'email_to': email_formatted_str
            }
            if allocation_template:
                allocation_template.sudo().send_mail(res.id,force_send=True,email_values=email_values)
                res.ticket_allocated = True

        elif res.team_id and res.team_head and res.user_id and not res.sh_user_ids:
            if res.team_head.partner_id.email_formatted not in email_formatted:
                email_formatted.append(res.team_head.partner_id.email_formatted)
            if res.user_id.partner_id.email and res.user_id.partner_id.email_formatted not in email_formatted:
                email_formatted.append(res.user_id.partner_id.email_formatted)
            email_formatted_str = ','.join(email_formatted)
            email_values = {
                'email_from': str(res.team_head.partner_id.email_formatted),
                'email_to': email_formatted_str
            }
            if allocation_template:
                allocation_template.sudo().send_mail(res.id,force_send=True,email_values=email_values)
                res.ticket_allocated = True

        elif res.team_id and res.team_head and not res.user_id and res.sh_user_ids:
            for user in res.sh_user_ids:
                if user.partner_id.email and user.partner_id.email_formatted not in email_formatted:
                    email_formatted.append(user.partner_id.email_formatted)
            email_formatted_str = ','.join(email_formatted)
            email_values = {
                'email_from': str(res.team_head.partner_id.email_formatted),
                'email_to': email_formatted_str
            }
            if allocation_template:
                allocation_template.sudo().send_mail(res.id,force_send=True,email_values=email_values)
                res.ticket_allocated = True

        elif not res.team_id and not res.team_head and res.user_id and res.sh_user_ids:
            if res.user_id.partner_id.email_formatted not in email_formatted:
                email_formatted.append(res.user_id.partner_id.email_formatted)
            for user in res.sh_user_ids:
                if user.id != res.user_id.id:
                    if user.partner_id.email and user.partner_id.email_formatted not in email_formatted:
                        email_formatted.append(user.partner_id.email_formatted)
            email_formatted_str = ','.join(email_formatted)
            email_values = {
                'email_from': str(res.company_id.partner_id.email_formatted),
                'email_to': email_formatted_str
            }
            if allocation_template:
                allocation_template.sudo().send_mail(res.id,force_send=True,email_values=email_values)
                res.ticket_allocated = True

        elif not res.team_id and not res.team_head and res.user_id and not res.sh_user_ids:
            allocation_template.sudo().write({
                'email_from':
                str(res.company_id.partner_id.email_formatted),
                'email_to':
                str(res.user_id.partner_id.email_formatted),
                'partner_to':
                str(res.user_id.partner_id.id)
            })
            email_values = {
                        'email_from': str(res.company_id.partner_id.email_formatted),
                        'email_to': str(res.user_id.partner_id.email_formatted)
                    }
            if allocation_template:
                allocation_template.sudo().send_mail(res.id,force_send=True,email_values=email_values)
                res.ticket_allocated = True
            
        elif not res.team_id and not res.team_head and not res.user_id and res.sh_user_ids:
            for user in res.sh_user_ids:
                if user.partner_id.email and user.partner_id.email_formatted not in email_formatted:
                    email_formatted.append(user.partner_id.email_formatted)
            email_formatted_str = ','.join(email_formatted)
            email_values = {
                'email_from': str(res.company_id.partner_id.email_formatted),
                'email_to': email_formatted_str
            }
            if allocation_template:
                allocation_template.sudo().send_mail(res.id,force_send=True,email_values=email_values)
                res.ticket_allocated = True

    def _subscribe_partner(self,res):
        if self.env.company.sh_auto_add_customer_as_follower and res.partner_id:
                        res.message_subscribe(partner_ids=res.partner_id.ids)
        if res.sh_user_ids:
            if res.sh_user_ids.mapped('partner_id'):
                res.message_subscribe(partner_ids=res.sh_user_ids.mapped('partner_id').ids)
    
    def update_ir_attachment(self,result):
        if result.attachment_ids:
            result.attachment_ids.write({
                'res_id' : result.id,
                'res_model' : 'sh.helpdesk.ticket'
            })


    @api.model_create_multi
    def create(self, values):
        for value in values:
            try:
                self._allocate_team(value)
                self._set_defaults(value)
                self._customize_ticket(value)                
            except Exception as e:                                 
                _logger.exception("Error during ticket creation: %s", e)
                continue

        result = super(HelpdeskTicket, self).create(values)
        self.update_ir_attachment(result)
        self._subscribe_partner(result)
        result.sh_apply_sla()
        for each_result in result:
            self._send_mail(each_result)
            self._allocate_mail(each_result)

        return result

    

    def send_mail_on_partner_change(self, vals):
        if vals.get('partner_id') and self.env.company.new_stage_id.mail_template_ids:
            for rec in self:
                for template in rec.company_id.new_stage_id.mail_template_ids:
                    template.sudo().send_mail(rec.id, force_send=True)
    
    def allocate_ticket(self, vals):
        allocation_template = self.env.company.allocation_mail_template_id
        email_formatted = []
        if vals.get('team_id') and vals.get('team_head') and vals.get('user_id') and vals.get('sh_user_ids') and not vals.get('ticket_allocated'):
            team_head = self.env['res.users'].sudo().browse(vals.get('team_head'))
            user_id = self.env['res.users'].sudo().browse(vals.get('user_id'))
            if team_head.partner_id.email_formatted not in email_formatted:
                email_formatted.append(team_head.partner_id.email_formatted)
            if user_id.partner_id.email_formatted not in email_formatted:
                email_formatted.append(user_id.partner_id.email_formatted)
            users = vals.get('sh_user_ids')[0][2]
            user_ids = self.env['res.users'].sudo().browse(users)
            for user in user_ids:
                if user.id != user_id.id:
                    if user.partner_id.email and user.partner_id.email_formatted not in email_formatted:
                        email_formatted.append(user.partner_id.email_formatted)
            email_formatted_str = ','.join(email_formatted)
            email_values = {
                'email_from': str(team_head.partner_id.email_formatted),
                'email_to': email_formatted_str
            }
            if allocation_template:
                for rec in self:
                    allocation_template.sudo().send_mail(
                        rec.id, force_send=True, email_values=email_values)
                    rec.ticket_allocated = True

        elif vals.get('team_id') and vals.get('team_head') and vals.get('user_id') and not vals.get('sh_user_ids') and not vals.get('ticket_allocated'):
            team_head = self.env['res.users'].sudo().browse(vals.get('team_head'))
            user_id = self.env['res.users'].sudo().browse(vals.get('user_id'))
            if team_head.partner_id.email_formatted not in email_formatted:
                email_formatted.append(team_head.partner_id.email_formatted)
            if user_id.partner_id.email_formatted not in email_formatted:
                email_formatted.append(user_id.partner_id.email_formatted)
            email_formatted_str = ','.join(email_formatted)
            email_values = {
                'email_from': str(team_head.partner_id.email_formatted),
                'email_to': email_formatted_str
            }
            if allocation_template:
                for rec in self:
                    allocation_template.sudo().send_mail(
                        rec.id, force_send=True, email_values=email_values)
                    rec.ticket_allocated = True

        elif vals.get('team_id') and vals.get('team_head') and not vals.get('user_id') and vals.get('sh_user_ids') and not vals.get('ticket_allocated'):
            users = vals.get('sh_user_ids')[0][2]
            user_ids = self.env['res.users'].sudo().browse(users)
            team_head = self.env['res.users'].sudo().browse(vals.get('team_head'))
            for user in user_ids:
                if user.partner_id.email_formatted not in email_formatted:
                    email_formatted.append(user.partner_id.email_formatted)
            email_formatted_str = ','.join(email_formatted)
            email_values = {
                'email_from': str(team_head.partner_id.email_formatted),
                'email_to': email_formatted_str
            }
            if allocation_template:
                for rec in self:
                    allocation_template.sudo().send_mail(
                        rec.id, force_send=True, email_values=email_values)
                    rec.ticket_allocated = True

        elif not vals.get('team_id') and not vals.get('team_head') and vals.get('user_id') and vals.get('sh_user_ids') and not vals.get('ticket_allocated'):
            user_id = self.env['res.users'].sudo().browse(vals.get('user_id'))
            users = vals.get('sh_user_ids')[0][2]
            user_ids = self.env['res.users'].sudo().browse(users)
            if user_id.partner_id.email_formatted not in email_formatted:
                email_formatted.append(user_id.partner_id.email_formatted)
            for user in user_ids:
                if user.id != user_id.id:
                    if user.partner_id.email_formatted not in email_formatted:
                        email_formatted.append(user.partner_id.email_formatted)
            email_formatted_str = ','.join(email_formatted)
            email_values = {
                'email_from': str(team_head.partner_id.email_formatted),
                'email_to': email_formatted_str
            }
            if allocation_template:
                for rec in self:
                    allocation_template.sudo().send_mail(
                        rec.id, force_send=True, email_values=email_values)
                    rec.ticket_allocated = True
        elif not vals.get('team_id') and not vals.get('team_head') and vals.get('user_id') and not vals.get('sh_user_ids') and not vals.get('ticket_allocated'):
            user_id = self.env['res.users'].sudo().browse(vals.get('user_id'))
            email_values = {
                'email_from': str(self.env.company.partner_id.email_formatted),
                'email_to': str(user_id.partner_id.email_formatted)
            }
            if allocation_template:
                for rec in self:
                    allocation_template.sudo().send_mail(
                        rec.id, force_send=True, email_values=email_values)
                    rec.ticket_allocated = True
        elif not vals.get('team_id') and not vals.get('team_head') and not vals.get('user_id') and vals.get('sh_user_ids') and not vals.get('ticket_allocated'):
            users = vals.get('sh_user_ids')[0][2]
            user_ids = self.env['res.users'].sudo().browse(users)
            for user in user_ids:
                if user.partner_id.email and user.partner_id.email_formatted not in email_formatted:
                    email_formatted.append(user.partner_id.email_formatted)
            email_formatted_str = ','.join(email_formatted)
            email_values = {
                'email_from': str(self.env.company.partner_id.email_formatted),
                'email_to': email_formatted_str
            }
            if allocation_template:
                for rec in self:
                    allocation_template.sudo().send_mail(
                        rec.id, force_send=True, email_values=email_values)
                    rec.ticket_allocated = True
        
    def write(self, vals):
        for rec in self:
            new_stage_id = vals.get('stage_id')
        if vals.get('stage_id'):
            user_groups = self.env.user.groups_id.ids
            stage_id = self.env['helpdesk.stages'].sudo().search(
                [('id', '=', vals.get('stage_id'))], 
                limit=1
            )
            
            if stage_id and stage_id.sh_group_ids:
                # Verificar si el usuario tiene alguno de los grupos permitidos
                stage_group_ids = set(stage_id.sh_group_ids.ids)
                user_group_ids = set(user_groups)
                
                if not stage_group_ids.intersection(user_group_ids):
                    raise UserError(_('You do not have access to move this ticket to this stage.'))
        if new_stage_id:
            nueva_etapa = self.env['helpdesk.stages'].browse(new_stage_id)
            if nueva_etapa.ticket_completado:
                hay_notas_con_descripcion = self.env['helpdesk.ticket.log'].search_count([
                    ('ticket_id', '=', rec.id),
                    ('descripcion', '!=', False),
                    ('descripcion', '!=', ''),
                ]) > 0
                if not hay_notas_con_descripcion:
                    raise UserError("Debe agregar al menos una nota de seguimiento con descripción antes de completar el ticket.")
                tiene_adjunto = self.env['ir.attachment'].search_count([
                    ('res_model', '=', rec._name),
                    ('res_id', '=', rec.id)
                ]) > 0
                if self.form_resolucion == 'Presencial' and not tiene_adjunto:
                    raise UserError("Debe adjuntar al menos un archivo para completar el ticket.")

                tiene_adjunto = self.env['ir.attachment'].search_count([
                    ('res_model', '=', rec._name),
                    ('res_id', '=', rec.id)
                ]) > 0
                if self.form_resolucion == 'Presencial' and not tiene_adjunto:
                    raise UserError("Debe adjuntar al menos un archivo para completar el ticket.")
                tipo_caso = vals.get('type_caso', rec.type_caso)
                if not tipo_caso:
                    raise UserError("Debe seleccionar el Tipo de caso para completar el ticket.")
                forma_resolucion = vals.get('form_resolucion', rec.form_resolucion)
                if not forma_resolucion:
                    raise UserError("Debe seleccionar la Forma de resolución para completar el ticket.")
                tipo_solicitud = vals.get('call_type', rec.call_type)
                if not tipo_solicitud:
                    raise UserError("Debe seleccionar el Tipo de solicitud para completar el ticket.")
                if rec.ticket_running:
                    raise UserError("No puede completar el ticket mientras el contador esté activo. Detenga el tiempo antes de finalizar.")
            try:
                rec.check_access(vals)
                rec.send_mail_on_partner_change(vals)
            except Exception as e:
                _logger.exception("Error when partner not have email: %s", e)

        res = super(HelpdeskTicket, self).write(vals)
        self.update_ir_attachment(self)
        for rec in self:
            try:
                rec.allocate_ticket(vals)
            except Exception as e:
                _logger.exception("Error when partner not have email: %s", e)

        if vals.get('sh_user_ids'):
            if self.sh_user_ids:
                if self.sh_user_ids.mapped('partner_id'):
                    self.message_subscribe(partner_ids=self.sh_user_ids.mapped('partner_id').ids)
        # ***************************************************
        # SLA APPLY
        # ***************************************************
        if vals.get('ticket_type') or vals.get('team_id'):
            for each_record in self:                                    
                    each_record.sh_apply_sla()
        if vals.get('stage_id'):
            for each_record in self:
                each_record.sh_conclude_sla()
            if vals.get('sh_user_ids'):
                if rec.sh_user_ids:
                    if rec.sh_user_ids.mapped('partner_id'):
                        rec.message_subscribe(partner_ids=rec.sh_user_ids.mapped('partner_id').ids)
        return res
    
        # ***************************************************
        # SLA APPLY
        # ***************************************************
       
    @api.returns('self', lambda value: value.id)
    def copy(self, default=None):
        res = super(HelpdeskTicket, self).copy(default=default)
        res.state = 'customer_replied'
        return res
    

class HelpdeskTicketLog(models.Model):
    _name = 'helpdesk.ticket.log'
    _description = 'Notas por fecha en tickets de Helpdesk'

    ticket_id = fields.Many2one('sh.helpdesk.ticket', string='Ticket', required=True, ondelete='cascade')
    descripcion = fields.Text(string="Descripción", required="1")
    etapa = fields.Many2one('helpdesk.stages', store=True, string="Etapa")
    tickets_id = fields.Many2one("helpdesk.problem", string="Problema")

    
    @api.model
    def create(self, vals):
        if vals.get('ticket_id') and not vals.get('etapa'):
            ticket = self.env['sh.helpdesk.ticket'].browse(vals['ticket_id'])
            vals['etapa'] = ticket.stage_id.id
        return super().create(vals)