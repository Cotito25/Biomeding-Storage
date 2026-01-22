import base64
from odoo import api, fields, models, tools
from odoo.exceptions import UserError, ValidationError
from datetime import date, timedelta


class MaintenanceRequest(models.Model):
    _inherit = "maintenance.request" 
    _rec_name = 'full_name'
    _order = 'fecha_programada asc'

    @api.depends('soport_equip_model', 'soport_equip_Cliente')
    def _compute_full_name(self):
        for record in self:
            record.full_name = "{} - {}".format(
                record.soport_equip_model.name if record.soport_equip_model else '', 
                record.soport_equip_Cliente.name if record.soport_equip_Cliente else ''
            )


    full_name = fields.Char(compute='_compute_full_name', store=True)
    project_id = fields.Many2one(comodel_name="project.project")
    task_id = fields.Many2one(comodel_name="project.task")
    soport_equipments_id = fields.Many2one(
        'custom_equipment.equipment',
        string="Analizadores", 
        ondelete='cascade',
    )
    soport_equip_model = fields.Many2one(
        string="Modelo", 
        related='soport_equipments_id.modelo',
        store=True,
        readonly=True
    )
    soport_equip_marca = fields.Selection(
        string="Marca", 
        related='soport_equipments_id.brand',
        store=True,
        readonly=True
    )
    soport_equip_category = fields.Many2one(
        string="Categoria", 
        related='soport_equipments_id.category_id',
        store=True,
        readonly=True
    )
    soport_equip_is_operativo = fields.Selection(
        string="Equipo operativo", 
        related='soport_equipments_id.is_operativo', 
        store=True,
        readonly=True
    )
    soport_equip_Cliente = fields.Many2one(
        'res.partner', 
        string="Client", 
        related='soport_equipments_id.client_id', 
        store=True,
        readonly=True
    )
    soport_equip_area_inst = fields.Selection(
        string="Area de instalacion", 
        related='soport_equipments_id.installation_area', 
        store=True,
        readonly=True
    )
    soport_equip_year_inst = fields.Char(
        string="Año instalacion", 
        related='soport_equipments_id.year_instalation', 
        store=True,
        readonly=True
    )
    soport_equip_type_contrat = fields.Selection(
        string="Tipo de contrato", 
        related='soport_equipments_id.delivery_method', 
        store=True,
        readonly=True
    )
    soporte_estatus_garantia_fabrica = fields.Boolean( string="Estado garantia fabrica", related='soport_equipments_id.status_garantia_fabrica_bool', store=True, readonly=True )
    soporte_estatus_garantia_interna = fields.Boolean( string="Estado garantia interna", related='soport_equipments_id.status_garantia_interna_bool', store=True, readonly=True )
    soporte_responsable_tecnico = fields.Many2one( 'res.users', string="Responsible technician", related='soport_equipments_id.responsible_technician', store=True, readonly=True )
    assigned_user = fields.Many2one('res.users', string="Usuario asignado", store=True)
    guia_planes_equipos = fields.Many2many( 'mantenimiento.plan', string="Guia de equipos", compute='_compute_datos_relacionados', store=False, readonly=False )
    observation = fields.Html(string="Observacion")
    informe_tecnico = fields.Html(string="Informe Técnico")
    is_programed = fields.Boolean(string="Visita programada", default=True)
    contacto_secundario = fields.Many2one( 'res.partner', string="Contactos secundarios", domain="[('parent_id', '=', soport_equip_Cliente)]" )
    telefono_movil_medico = fields.Char("Teléfono Móvil")
    attachment_ids = fields.One2many( 'ir.attachment', 'res_id', string='Attachments', domain=lambda self: [('res_model', '=', self._name)] )
    attachment_file = fields.Binary(string='Archivo Adjunto')
    attachment_filename = fields.Char(string='Nombre del archivo')
    report_link_mantenance = fields.Char( string="Enlace al Reporte", compute="_compute_report_link", )
    custom_repuesto_mantennace = fields.Many2many( 'custom.equipment.repuesto', compute='_compute_custom_repuestos', string='Repuestos Asociados', store=False )
    soporte_estatus_garantia_fabrica_display = fields.Selection( [('vigente', 'Vigente'), ('no_vigente', 'No Vigente')], compute='_compute_soporte_estatus_garantia_fabrica', string="Estado Garantía Fábrica", store=True )
    soporte_estatus_garantia_interna_display = fields.Selection( [('vigente', 'Vigente'), ('no_vigente', 'No Vigente')], compute='_compute_soporte_estatus_garantia_interna', string="Estado Garantía Interna", store=True )
    equipment_is_operativo = fields.Selection( string="Equipo parado", related='soport_equipments_id.is_operativo', store=True, readonly=True )
    equipo_parado = fields.Selection( string="Equipo parados", related='soport_equipments_id.is_operativo', store=True, readonly=True )
    mantenimiento_atrasado = fields.Boolean( string="Mantenimiento Atrasado", compute="_compute_is_atrasado", store=True )
    mantenimiento_parado = fields.Boolean(string="¿Parado?", store=True)
    is_not_completed = fields.Boolean( string="No completado", default=False, compute="_compute_not_completado", store=True )
    interval_tolerancy = fields.Integer( string="Tolerancia", help="Interval between each maintenance" )
    fecha_programada = fields.Date(string="Fecha programada")
    active = fields.Boolean( default=True, help="Set active to false to hide the maintenance request without deleting it." )
    fecha_programada_tolerancia = fields.Date( string="Fecha con tolerancia", compute="_compute_fecha_tolerancia", store=True )

    @api.depends("fecha_programada", "maintenance_plan_id", "maintenance_plan_id.interval")
    def _compute_fecha_tolerancia(self):
        """
        Calcula la fecha programada + tolerancia en base al plan y parámetros globales.
        """
        IrConfig = self.env["ir.config_parameter"].sudo()

        for record in self:
            if record.fecha_programada:
                tolerancia_dias = 0

                if record.maintenance_plan_id:
                    interval = record.maintenance_plan_id.interval or 0

                    if interval == 1:
                        tolerancia_dias = int(IrConfig.get_param(
                            "maintenance_project.tolerancia_1_mes", default=0))
                    elif interval == 2:
                        tolerancia_dias = int(IrConfig.get_param(
                            "maintenance_project.tolerancia_2_meses", default=0))
                    elif interval == 3:
                        tolerancia_dias = int(IrConfig.get_param(
                            "maintenance_project.tolerancia_3_meses", default=0))
                    elif interval == 6:
                        tolerancia_dias = int(IrConfig.get_param(
                            "maintenance_project.tolerancia_6_meses", default=0))
                    elif interval == 12:  # un año
                        tolerancia_dias = 30

                record.fecha_programada_tolerancia = record.fecha_programada + timedelta(
                    days=tolerancia_dias)
            else:
                record.fecha_programada_tolerancia = False

    def _cron_update_fecha_tolerancia(self):
        """Cron job: recalcula tolerancia SOLO para mantenimientos sin cierre"""
        IrConfig = self.env["ir.config_parameter"].sudo()
        hoy = fields.Date.today()

        # Buscar mantenimientos programados (sin fecha de cierre)
        programados = self.search([
            ("close_date", "=", False), 
            ("fecha_programada", "!=", False)
        ])
        
        for rec in programados:
            tolerancia_dias = 0
            if rec.maintenance_plan_id:
                interval_step = rec.maintenance_plan_id.interval or 0

                if interval_step == 1:
                    tolerancia_dias = int(IrConfig.get_param(
                        "maintenance_project.tolerancia_1_mes", default=0))
                elif interval_step == 2:
                    tolerancia_dias = int(IrConfig.get_param(
                        "maintenance_project.tolerancia_2_meses", default=0))
                elif interval_step == 3:
                    tolerancia_dias = int(IrConfig.get_param(
                        "maintenance_project.tolerancia_3_meses", default=0))
                elif interval_step == 6:
                    tolerancia_dias = int(IrConfig.get_param(
                        "maintenance_project.tolerancia_6_meses", default=0))
                elif interval_step == 12:
                    tolerancia_dias = 30

            # Actualizar fecha de tolerancia
            rec.fecha_programada_tolerancia = rec.fecha_programada + timedelta(
                days=tolerancia_dias)

    def es_mantenimiento_atrasado(self):
        """Retorna True si el mantenimiento está atrasado"""
        self.ensure_one()
        if self.fecha_programada_tolerancia and self.close_date:
            return self.close_date > self.fecha_programada_tolerancia
        return False

    @api.depends("fecha_programada_tolerancia", "close_date")
    def _compute_is_atrasado(self):
        for record in self:
            record.mantenimiento_atrasado = False  # default

            if record.fecha_programada_tolerancia and record.close_date:
                if record.close_date > record.fecha_programada_tolerancia:
                    record.mantenimiento_atrasado = True
    
    @api.depends('soporte_estatus_garantia_fabrica')
    def _compute_soporte_estatus_garantia_fabrica(self):
        for record in self:
            if record.soporte_estatus_garantia_fabrica:
                record.soporte_estatus_garantia_fabrica_display = 'vigente'
            else:
                record.soporte_estatus_garantia_fabrica_display = 'no_vigente'

    @api.depends('soporte_estatus_garantia_interna')
    def _compute_soporte_estatus_garantia_interna(self):
        for record in self:
            if record.soporte_estatus_garantia_interna:
                record.soporte_estatus_garantia_interna_display = 'vigente'
            else:
                record.soporte_estatus_garantia_interna_display = 'no_vigente'

    @api.depends('stage_id', 'stage_id.done')
    def _compute_not_completado(self):
        """Calcula si el mantenimiento no fue completado"""
        for record in self:
            record.is_not_completed = False
            # Implementa tu lógica aquí

    @api.onchange('soporte_responsable_tecnico')
    def _onchange_soport_equipments_id(self):
        if self.soport_equipments_id:
            self.assigned_user = self.soport_equipments_id.responsible_technician

    def action_open_repuesto_form(self):
        """Abre formulario para agregar repuesto"""
        result = {
            'type': 'ir.actions.act_window',
            'name': 'Nuevo Repuesto',
            'res_model': 'custom.equipment.repuesto',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_equipment_id': self.soport_equipments_id.id,
            }
        }
        if self.soport_equipments_id:
            repuestos_ids = self.env['custom.equipment.repuesto'].search([
                ('equipment_id', '=', self.soport_equipments_id.id)
            ]).ids
            self.custom_repuesto_mantennace = [(6, 0, repuestos_ids)]
        return result
    
    def _compute_report_link(self):
        for record in self:
            attachment = self.env['ir.attachment'].search([
                ('res_model', '=', self._name),
                ('res_id', '=', record.id),
            ], limit=1, order="create_date desc")
            if attachment:
                record.report_link_mantenance = (
                    f"/web/content/{attachment.id}?download=true"
                )
            else:
                record.report_link_mantenance = False

    def action_send_wp(self):
        """Envía notificación por WhatsApp"""
        self.ensure_one()
        
        text = tools.html2plaintext(self.name)
        
        if not self.contacto_secundario.mobile:
            raise UserError(
                'El cliente asociado al mantenimiento no tiene un número de móvil.'
            )
        
        phone = str(self.contacto_secundario.mobile)
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        
        # Generar enlace de descarga de los attachments
        if self.attachment_ids:
            text += '%0A%0A *Descarga el Comprobante de Mantenimiento:*'
            for attachment in self.attachment_ids:
                attachment.generate_access_token()
                attachment_url = (
                    f"{base_url}/web/content/ir.attachment/{attachment.id}/datas"
                    f"?access_token={attachment.access_token}"
                )
                text += f"%0A *Link:* {attachment_url}"

        # Agregar detalles del mantenimiento al mensaje
        text += f"%0A%0A*Detalles del Mantenimiento:*"
        text += f"%0A *Equipo:* {self.soport_equipments_id.serial_number or ''}"
        text += f"%0A *Marca:* {self.soport_equipments_id.brand or ''}"
        text += f"%0A *Cliente:* {self.soport_equip_Cliente.name or ''}"
        text += f"%0A *Area de instalación:* {self.soport_equip_area_inst or ''}"
        
        if self.fecha_programada:
            text += f"%0A *Fecha Programada:* {self.fecha_programada.strftime('%d-%m-%Y')}"
        
        text += f"%0A *Descripción:* {self.observation or 'No especificada'}"
        
        # Formatear el enlace de WhatsApp
        url = f"https://web.whatsapp.com/send?l=&phone={phone}&text={text}"
        
        if self.company_id.sh_display_in_chatter:
            self.env['mail.message'].create({
                'partner_ids': [(6, 0, [self.soport_equip_Cliente.id])],
                'model': 'maintenance.request',
                'res_id': self.id,
                'author_id': self.env.user.partner_id.id,
                'body': text.replace('%0A', '<br/>'),
                'message_type': 'comment',
            })

        return {
            'type': 'ir.actions.act_url',
            'url': url,
            'target': 'new',
        }

    @api.onchange('contacto_secundario')
    def _onchange_contacto_secundario(self):
        if self.contacto_secundario:
            self.telefono_movil_medico = self.contacto_secundario.mobile
        else:
            self.telefono_movil_medico = ''

    @api.onchange('soport_equipments_id')
    def _onchange_equipment_id(self):
        if self.soport_equipments_id:
            # Actualizar planes de mantenimiento
            if 'mantenimiento.plan' in self.env:
                planes = self.env['mantenimiento.plan'].search([
                    ('model_plan', '=', self.soport_equipments_id.id)
                ])
                self.guia_planes_equipos = [(6, 0, planes.ids)]
            else:
                self.guia_planes_equipos = [(6, 0, [])]
            
            # Actualizar repuestos
            if 'custom.equipment.repuesto' in self.env:
                repuestos = self.env['custom.equipment.repuesto'].search([
                    ('equipment_id', '=', self.soport_equipments_id.id)
                ])
                self.custom_repuesto_mantennace = [(6, 0, repuestos.ids)]
            else:
                self.custom_repuesto_mantennace = [(6, 0, [])]
            
            return {
                'domain': {
                    'guia_planes_equipos': [
                        ('model_plan', '=', self.soport_equipments_id.id)
                    ],
                    'custom_repuesto_mantennace': [
                        ('equipment_id', '=', self.soport_equipments_id.id)
                    ],
                }
            }
        return {
            'domain': {
                'guia_planes_equipos': [],
                'custom_repuesto_mantennace': [],
            }
        }
    
    @api.depends('soport_equipments_id')
    def _compute_custom_repuestos(self):
        for record in self:
            if record.soport_equipments_id:
                repuestos = self.env['custom.equipment.repuesto'].search([
                    ('equipment_id', '=', record.soport_equipments_id.id)
                ])
                record.custom_repuesto_mantennace = repuestos
            else:
                record.custom_repuesto_mantennace = [(5, 0, 0)]
    
    @api.depends('soport_equipments_id')
    def _compute_datos_relacionados(self):
        for record in self:
            if record.soport_equipments_id:
                planes = self.env['mantenimiento.plan'].search([
                    ('model_plan', '=', record.soport_equipments_id.id)
                ])
                record.guia_planes_equipos = planes
            else:
                record.guia_planes_equipos = [(6, 0, [])]
    
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if 'contacto_secundario' in vals:
                contacto = self.env['res.partner'].browse(vals['contacto_secundario'])
                vals['telefono_movil_medico'] = contacto.mobile if contacto else ''
            
            if 'maintenance_type' not in vals:
                vals['maintenance_type'] = 'preventive'
            
            # CAMBIAR ESTA LÍNEA ↓↓↓
            if not vals.get('name'):  # ← Verifica si no existe O si está vacío/None
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'maintenance.request'
                ) or 'New'
        
        newreqs = super().create(vals_list)
        
        for newreq in newreqs:
            # Reemplazamos equipment_id por soport_equipments_id
            if not newreq.project_id and newreq.soport_equipments_id:
                newreq.project_id = newreq.soport_equipments_id.project_id
            
            if not newreq.task_id and newreq.maintenance_type == "preventive":
                if newreq.soport_equipments_id:
                    newreq.task_id = (
                        newreq.soport_equipments_id.preventive_default_task_id
                    )
        
        return newreqs

    def write(self, vals):
        for record in self:
            # Verificar y actualizar valores relacionados con `contacto_secundario`
            if 'contacto_secundario' in vals:
                contacto = self.env['res.partner'].browse(vals['contacto_secundario'])
                vals['telefono_movil_medico'] = contacto.mobile

            # Si se adjunta archivo, se pasa a "Mantenimiento culminado"
            if 'attachment_file' in vals and vals['attachment_file']:
                stage_done = self.env['maintenance.stage'].search([
                    ('name', '=', 'Mantenimiento culminado')
                ], limit=1)
                if stage_done:
                    vals['stage_id'] = stage_done.id
                vals['mantenimiento_atrasado'] = record.es_mantenimiento_atrasado()

            # Default para tipo de mantenimiento
            if 'maintenance_type' not in vals:
                vals['maintenance_type'] = record.maintenance_type or 'preventive'

            # Default para nombre
            if 'name' not in vals:
                vals['name'] = record.name or "Mantenimiento preventivo"

            # Validación de transición a "culminado"
            if 'stage_id' in vals:
                new_stage = self.env['maintenance.stage'].browse(vals['stage_id'])
                if new_stage.done:
                    # Validar si hay respaldo adjunto
                    if not vals.get('attachment_file') and not record.attachment_file:
                        raise UserError(
                            "Para completar el mantenimiento y pasar a la etapa de "
                            "Culminado, es necesario adjuntar el respaldo correspondiente."
                        )
                    # Validar si el equipo está parado
                    if record.soport_equipments_id and record.mantenimiento_parado:
                        raise UserError(
                            f"No se puede marcar el mantenimiento como culminado, "
                            f"porque el equipo figura como NO OPERATIVO en la Base "
                            f"instalada. Por favor, verifique su estado o contacte "
                            f"al administrador."
                        )

        return super().write(vals)

    @api.onchange("soport_equipments_id")
    def onchange_soport_equipments_id(self):
        if self.soport_equipments_id and self.soport_equipments_id.project_id:
            self.project_id = self.soport_equipments_id.project_id