import base64
from datetime import date, datetime
from PIL import Image, ImageDraw, ImageFont
from odoo import api, models, fields, _
import qrcode
import io
from io import BytesIO
from PIL import Image as PILImage
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl import Workbook
from odoo.http import request
from odoo.tools.convert import ValidationError, relativedelta


class ResCity(models.Model):
    _name = 'custom_equipment.city'
    _description = 'City'
    _rec_name = 'name'

    name = fields.Char(string='City Name', required=True)
    state_id = fields.Many2one('res.country.state', string='State/Province', ondelete='cascade')
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
    )



class EquipmentCategory(models.Model):
    _name = 'custom_equipment.category'
    _description = 'Equipment Category'
    _rec_name = 'name'

    name = fields.Char(string='Category Name', required=True)
    short_name = fields.Char(string="short", required=True)
    description = fields.Text(string='Description')
    color = fields.Integer("Color") 
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
    )



class Equipment(models.Model):
    _name = 'custom_equipment.equipment'
    _description = 'Custom Equipment'
    _inherit = ['mail.thread', 'mail.activity.mixin']  
    _rec_name = 'display_name'

    number_code = fields.Char(string="Código Equipo", tracking=True)
    modelo = fields.Many2one('equipment.model', string="Model equipment", required=True, tracking=True)
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
    )
    country_id = fields.Many2one(
        'res.country',
        string='País',
        related='company_id.country_id',
        store=True,
        readonly=True,
    )
    description = fields.Text("Description")
    serial_number = fields.Char("Serial Number", tracking=True)
    active = fields.Boolean(string='Active', default=True)
    category_id = fields.Many2one(
        'custom_equipment.category',
        string='Categoría',
        tracking=True
    )
    color = fields.Integer(related='category_id.color', store=True, readonly=True)
    city_id = fields.Many2one(
        'custom_equipment.city',
        string="Ciudad",
        domain="[('state_id', '=', state_id)]",
        ondelete='set null',
    )
    brand = fields.Selection([
        ('Radiometer', 'Radiometer'),
        ('Mindray', 'Mindray'),
        ('Hemocue', 'Hemocue'),
        ('Genrui', 'Genrui'),
        ('Meridian', 'Meridian'),
        ('Anbio', 'Anbio'),
    ], tracking=True, string="Brand")
    features =  fields.Selection([
        ('Nuevo', 'Nuevo'),
        ('Refurbished', 'Refurbished'),
        ('Absorcion', 'Absorcion'),
    ], tracking=True, string="Feactures")
    year_instalation= fields.Char("Year of instalation", compute="_compute_installation_status", tracking=True, store=True)
    price= fields.Integer("Price")
    qr_code = fields.Binary(string='QR Code')
    date_fabrication= fields.Date(string="Date of fabrication" , tracking=True)
    delivery_date= fields.Date(string="Date of delivery" , tracking=True)
    date_instalation = fields.Date(string="Fecha de instalacíon" , tracking=True)
    start_manufacturing_warranty = fields.Date(string="Start Date manufacturing warranty", tracking=True)
    end_manufacturing_warranty = fields.Date(string="End Date manufacturing warranty" , tracking=True)
    start_internal_warranty = fields.Date(string="Start Date internal warranty", tracking=True)
    end_internal_warranty = fields.Date(string="End Date internalwarranty", tracking=True)
    delivery_method = fields.Selection([
        ('Venta', 'Venta'),
        ('Donacion', 'Donacion'),
        ('Ocasional', 'Ocasional'),
        ('Comodato', 'Comodato'),
        ('Absorcíon', 'Absorcíon'),
        ('Prestamo', 'Préstamo'),
        ('Mejora de producto', 'Mejora de producto'),
    ], tracking=True, string="Delivery Method")
    state_id = fields.Many2one(
        'res.country.state',
        string="Estado/Provincia",
        domain=[('country_id.name', 'in', ['Bolivia', 'República Dominicana'])],
        ondelete='set null',
    )

    is_operativo = fields.Selection([
        ('Operativo', 'Operativo'),
        ('No operativo', 'No operativo'),
    ], tracking=True , string="Is operativo")
    is_productivo = fields.Selection([
        ('Si', 'Si'),
        ('No', 'No'),
    ], tracking=True, string="Is Productivo")
    installation_area =fields.Selection([
        ('Laboratorio', 'Laboratorio'),
        ('Unidad de terapia intensiva', 'Unidad de terapia intensiva'),
        ('Banco de sangre', 'Banco de sangre'),
        ('Quirófano', 'Quirófano'),
        ('Domo', 'Domo'),
        ('Domito', 'Domito'),
        ('Pediatría', 'Pediatría'),
        ('Unidad de Cuidados Intensivos', 'Unidad de Cuidados Intensivos'),
        ('Unidad de transplante de Medula', 'Unidad de transplante de Medula'),
    ], tracking=True, string="Area de instalación")
    installation_sub__area =fields.Selection([
        ('Emergencia', 'Emergencia'),
        ('Química Sanguínea', 'Química Sanguínea'),
        ('Hematologia', 'Hematologia'),
        ('Endocrinología', 'Endocrinología'),
        ('Hormonas', 'Hormonas'),
        ('Gasometria', 'Gasometría'),
    ], tracking=True, string="Sub-Area de instalación")
    responsible_technician = fields.Many2one('res.users', string="Responsible technician", tracking=True) 
    responsible_technician_2 = fields.Many2one('res.users', string="Responsible technician 2", tracking=True) 
    biochemical = fields.Many2one('res.users', string="biochemical ", tracking=True)
    biochemical_2 = fields.Many2one('res.users', string="biochemical 2", tracking=True) 
    client_id = fields.Many2one('res.partner', string="Client", tracking=True)
    administrator= fields.Many2one('res.users', string="Administrator", tracking=True) 
    Assigned_seller= fields.Many2one('res.users', string="Assigned seller", tracking=True) 
    status_garantia_fabrica=fields.Char(string="Estado de la garantia", compute="_compute_manufacturing_vigente" )
    status_garantia_interna=fields.Char(string="Estado de la garantia", compute="_compute_internal_vigente")
    status_garantia_fabrica_bool = fields.Boolean(string="Estado de la garantía de fábrica", compute="_compute_manufacturing_warranty_status")
    status_garantia_interna_bool = fields.Boolean(string="Estado de la garantía interna", compute="_compute_internal_warranty_status")
    message_partner_ids = fields.Many2many('res.partner', string='Message Partners')
    owner_user_id = fields.Many2one(
        comodel_name='res.users',
        string='Owner',
        default=lambda self: self.env.user  # Asigna el usuario actual como dueño por defecto
    )
    repuesto_ids = fields.One2many(
        'custom.equipment.repuesto', 
        'equipment_id', 
        string='Repuestos Asociados',
        tracking=True
    )
    maintenance_team_required = fields.Boolean()
    notes = fields.Text()
    
    qr_code_image = fields.Binary('QR Code with Serial', compute='_compute_qr_code_image',  readonly=True)
    creation_date = fields.Date(
        string='Fecha de Creación',
    )
    guia_planes= fields.One2many('mantenimiento.plan','model_plan', string="Guia de planes", tracking=True,  domain=lambda self: [('year', '=', date.today().year)])
    client_history_ids = fields.One2many(
        'equipment.client.history',
        'equipment_id',
        string="Historial de cambios de cliente",
    )
    
    qr_prueba=fields.Binary(string="Código QR", readonly=True)
    equipment_type = fields.Selection([
        ('model', 'Modelo'),
        ('serial', 'Serial')
    ], string="Tipo de Equipo")
    display_name = fields.Char("Display Name", compute='_compute_display_name')
    is_potencial= fields.Boolean(default=False, string="Venta potencial")
    qr_controller = fields.Binary(string="QR Code", store=True)
    is_projected = fields.Boolean(string="¿Proyectado este año?", default=False)
    projection_year = fields.Integer(string="Año de Proyección", default=0)
    log_status = fields.Selection([
        ('subido', 'Log cargado'),
        ('pendiente', 'Pendiente')
    ], string='Estado log del mes', compute='_compute_log_status', store=True)
    mantenimientos_actualizados = fields.Boolean(string="Mantenimientos Actualizados", default=True)
    equipment_alcaldia=  fields.Boolean(string="Equipos alcaldia", default=False)
    
    @api.onchange('responsible_technician')
    def _onchange_responsible_technician(self):
        for rec in self:
            rec.mantenimientos_actualizados = False

    
    def _compute_log_status(self):
        Log = self.env['equipment.file.pat']
        for record in self:
            hoy = datetime.today()
            inicio_mes = hoy.replace(day=1)
            resumen = self.env['equipment.file.sumary'].search([
                ('equipment_id', '=', record.id),
                ('date_test', '>=', inicio_mes),
                ('date_test', '<=', hoy)
            ], limit=1)
            record.log_status = 'subido' if resumen else 'pendiente'

    
    @api.depends('start_manufacturing_warranty', 'end_manufacturing_warranty')
    def _compute_manufacturing_vigente(self):
        today = date.today()
        for record in self:
            if record.start_manufacturing_warranty and record.end_manufacturing_warranty:
                if record.start_manufacturing_warranty <= today <= record.end_manufacturing_warranty:
                    record.status_garantia_fabrica = "Vigente"
                else:
                    record.status_garantia_fabrica = "No Vigente"
            else:
                record.status_garantia_fabrica = "No Vigente"

    @api.depends('start_internal_warranty', 'end_internal_warranty')
    def _compute_internal_vigente(self):
        today = date.today()
        for record in self:
            if record.start_internal_warranty and record.end_internal_warranty:
                if record.start_internal_warranty <= today <= record.end_internal_warranty:
                    record.status_garantia_interna = "Vigente"
                else:
                    record.status_garantia_interna = "No Vigente"
            else:
                record.status_garantia_interna = "No Vigente"
                
    @api.onchange('serial_number')
    def _generate_qr_code(self):
        if self.serial_number:
            base_url = request.httprequest.host_url  # Obtiene la URL base dinámica
            whatsapp_url = f"{base_url}api/msg?serial={self.serial_number}"
            qr = qrcode.QRCode()

            qr.make(fit=True)
            qr_image = qr.make_image(fill="black", back_color="white")
            qr = qrcode.make(whatsapp_url)
            qr_buffer = BytesIO()
            qr.save(qr_buffer, format="PNG")
            qr_image = Image.open(qr_buffer)
            width, height = qr_image.size
            canvas_height = height + 70  # Espacio para el texto
            canvas = Image.new('RGB', (width, canvas_height), 'white')
            canvas.paste(qr_image, (0, 0))
            output_buffer = BytesIO()
            canvas.save(output_buffer, format="PNG")
            self.qr_controller = base64.b64encode(output_buffer.getvalue()).decode("utf-8")
        else:
            self.qr_controller = False
    
    @api.depends('modelo', 'serial_number', 'installation_area')
    def _compute_display_name(self):
        for record in self:
            context = self.env.context or {}
            if context.get('show_model_in_sales', False):
                name_parts = []
                if record.modelo:
                    name_parts.append(record.modelo.name)
                if record.installation_area:
                    name_parts.append(record.installation_area)
                record.display_name = " - ".join(name_parts) if name_parts else record.serial_number
            else:
                record.display_name = record.serial_number


    _sql_constraints = [
        ('unique_number_code', 'unique(number_code)', 'El código de equipo debe ser único.'),
        ('serial_number_unique', 'UNIQUE(serial_number)', 'El número de serie debe ser único. Ya existe un equipo con este número de serie.'),
    ]
    

    @api.depends('qr_code_image')
    def _compute_qr_code_url(self):
        for record in self:
            if record.qr_code_image:
                record.qr_code_url = "/web/content/%s/qr_code_image" % (record.id)
            else:
                record.qr_code_url = ""

    @api.model
    def name_search(self, name, args=None, operator='ilike', limit=100):
        args = args or []
        if name:
            args += ['|',
                     ('serial_number', operator, name),
                     ('number_code', operator, name)]
        return self.search(args, limit=limit).name_get()
    
    @api.model
    def generate_code_number(self):
        for record in self:
            if not record.number_code:
                prefix = "Q"
                suffix = record.category_id.short_name if record.category_id else ""
                sequence = str(record.id).zfill(4)
                record.number_code = f"{prefix}{suffix}-{sequence}"

    def action_view_equipment_logs(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.client',
            'tag': 'custom_dashboard',
            'name': 'Resumen por equipos',
            'context': {
                'equipment_id': self.id,  # El id del equipo
                'anio': 2025,  # El año a pasar
                'hospital_name': self.client_id.id,  # El id del hospital (cliente)
                'modo': "equipos",
            },
        }

    def action_view_equipment_logs_pivot(self):
        today = datetime.today()
        first_day_of_month = today.replace(day=1)
        last_day_of_month = first_day_of_month + relativedelta(months=1, days=-1)
        return {
            'name': 'Logs del Equipo',
            'type': 'ir.actions.act_window',
            'res_model': 'equipment.file.sumary',
            'view_mode': 'graph',
            'domain': [
                ('equipment_id', '=', self.id),
            ],
            'context': {'default_equipment_id': self.id},
            'target': 'current',
        }

    @api.depends('serial_number')
    def _compute_qr_code_image(self):
        for record in self:
            if any([record.client_id, record.modelo, record.serial_number, record.installation_area, record.brand]):
                base_url = request.httprequest.host_url
                whatsapp_url = f"{base_url}api/msg?serial={record.serial_number}"
                qr = qrcode.QRCode(
                    version=1,
                    error_correction=qrcode.constants.ERROR_CORRECT_H,
                    box_size=10,
                    border=1  # borde pequeño y elegante
                )
                qr.make(fit=True)
                qr = qrcode.make(whatsapp_url)
                qr_buffer = BytesIO()
                qr.save(qr_buffer, format="PNG")
                qr_image = Image.open(qr_buffer)
                width, height = qr_image.size
                
                try:
                    font = ImageFont.truetype("DejaVuSans.ttf", 40)
                except IOError:
                    font = ImageFont.load_default()

                draw = ImageDraw.Draw(qr_image)
                text = f"{record.number_code}"
                bbox = draw.textbbox((0, 0), text, font=font)
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]

                # Ahora ajustamos la altura del canvas: altura del QR + texto + un pequeño margen
                canvas_height = height + text_height   # 2px arriba y 2px abajo opcionales
                canvas = Image.new('RGB', (width, canvas_height), 'white')
                canvas.paste(qr_image, (0, 0))
                
                draw = ImageDraw.Draw(canvas)
                text_x = (width - text_width) // 2
                text_y = height  # solo 2 píxeles de espacio
                draw.text((text_x, text_y), text, fill="black", font=font)

                output_buffer = BytesIO()
                canvas.save(output_buffer, format="PNG")
                record.qr_code_image = base64.b64encode(output_buffer.getvalue()).decode("utf-8")
            else:
                record.qr_code_image = False

    @api.depends('date_instalation')
    def _compute_installation_status(self):
        current_year = datetime.now().year
        for record in self:
            if record.date_instalation:
                installation_year = record.date_instalation.year
                if installation_year < current_year:
                    record.year_instalation = 'Base Instalada'
                else:
                    record.year_instalation = str(current_year)
            else:
                record.year_instalation = 'Sin fecha de instalación'
    
    @api.depends('start_manufacturing_warranty', 'end_manufacturing_warranty')
    def _compute_manufacturing_warranty_status(self):
        for record in self:
            if record.start_manufacturing_warranty and record.end_manufacturing_warranty:
                current_date = date.today()
                if record.start_manufacturing_warranty <= current_date <= record.end_manufacturing_warranty:
                    record.status_garantia_fabrica_bool = True  
                else:
                    record.status_garantia_fabrica_bool = False  
            else:
                record.status_garantia_fabrica_bool = False 

    @api.depends('start_internal_warranty', 'end_internal_warranty')
    def _compute_internal_warranty_status(self):
        for record in self:
            if record.start_internal_warranty and record.end_internal_warranty:
                current_date = date.today()
                if record.start_internal_warranty <= current_date <= record.end_internal_warranty:
                    record.status_garantia_interna_bool = True  
                else:
                    record.status_garantia_interna_bool = False 
            else:
                record.status_garantia_interna_bool = False  
    
    
    def name_get(self):
        result = []
        for record in self:
            context = self.env.context or {}
            if context.get('show_model_in_sales', False):
                model_name = record.modelo.name if record.modelo else ''
                area_name = f"-{record.installation_area}" if record.installation_area else ''
                name = f"{model_name}{area_name}" if model_name or area_name else record.serial_number
            else:
                name = f"{record.number_code} - {record.serial_number}"
            result.append((record.id, name))
        return result

   
    @api.model
    def create(self, vals_list):
        if not isinstance(vals_list, list):
            vals_list = [vals_list]

        for vals in vals_list:
            # ========== VALIDACIÓN DE SERIAL_NUMBER ÚNICO ==========
            if vals.get('serial_number'):
                # Buscar si ya existe un equipo con ese serial_number
                existing = self.search([
                    ('serial_number', '=', vals['serial_number'])
                ], limit=1)
                
                if existing:
                    raise ValidationError(
                        f'El número de serie "{vals["serial_number"]}" ya existe.\n'
                        f'Ya está asignado al equipo: {existing.number_code}'
                    )
            
            # Asignar compañía activa al registro nuevo
            vals.setdefault('company_id', self.env.company.id)

            if not vals.get('number_code'):
                # Obtener secuencia específica de la compañía activa
                seq = self.env['ir.sequence'].with_company(self.env.company).next_by_code('equipment.model')
                
                # Sufijo opcional con la categoría
                category = self.env['custom_equipment.category'].browse(vals.get('category_id'))
                suffix = category.short_name if category else ""

                vals['number_code'] = f"Q{suffix}-{seq}"

            else:
                # Sincronizar secuencia manual (por si se crea con código manual)
                last_code_equipments = vals.get('number_code')
                try:
                    last_number = int(last_code_equipments.split("-")[-1])
                    sequence_obj = self.env['ir.sequence'].search([
                        ('code', '=', 'equipment.model'),
                        ('company_id', '=', self.env.company.id)
                    ], limit=1)
                    if sequence_obj and last_number > sequence_obj.number_next:
                        sequence_obj.write({'number_next': last_number + 1})
                except ValueError:
                    pass

        records = super(Equipment, self).create(vals_list)
        records._generate_qr_code()
        return records

    @api.model
    def write(self, vals):
        if 'client_id' in vals:
            for record in self:
                old_client = record.client_id.id if record.client_id else False
                new_client = vals.get('client_id')
                if old_client != new_client:
                    self.env['equipment.client.history'].create({
                        'equipment_id': record.id,
                        'old_client': old_client,
                        'new_client': new_client,
                        'reason': vals.get('reason', 'Cambio de cliente'),
                    })
        
        return super(Equipment, self).write(vals)
    
    def action_generar_mantenimiento(self):
        for record in self:  # 'self' representa el conjunto de registros seleccionados
            for tarea in record.modelo.plan_equipo:  # Iteramos sobre las tareas del equipo
                # Obtener el año actual
                anio_actual = date.today().year

                # Buscar si ya existe un mantenimiento para esta tarea, este equipo, y el año actual
                mantenimiento_existente = self.env['mantenimiento.plan'].search([
                    ('tarea_id', '=', tarea.id),
                    ('model_plan', '=', record.id),
                    ('year', '=', anio_actual)  # Aquí 'anio' es el campo que contiene el año del mantenimiento
                ], limit=1)

                # Si no existe mantenimiento, crear uno nuevo
                if not mantenimiento_existente:
                    mantenimiento = self.env['mantenimiento.plan'].create({
                        'tarea_id': tarea.id,
                        'model_plan': record.id,
                        'frecuencia': tarea.frecuencia,
                    })

                    # Si se creó un mantenimiento, asignar los meses según la frecuencia
                    if mantenimiento.frecuencia:
                        for i in range(1, 13):
                            setattr(mantenimiento, f'mes_{i}', '')  # Resetear todos los meses
                        for i in range(1, 13, mantenimiento.frecuencia):
                            setattr(mantenimiento, f'mes_{i}', 'programado')

        return True

    @api.model
    def action_open_pivot(self, equipment_id):
        equipment = self.browse(equipment_id)
        if not equipment:
            return False

        return {
            'type': 'ir.actions.act_window',
            'name': 'Pivot de Equipos',
            'res_model': 'equipment.file.sumary',
            'view_mode': 'pivot',
            'view_id': self.env.ref('custom_equipment_heldesk.view_equipment_file_pivot').id,  # Vista pivot
            'target': 'current',
            'domain': [('equipment_id', '=', equipment.id)],
        }

    def _generate_qr(self, data):
        qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=10, border=4)
        qr.add_data(data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue())

    def export_qr_to_excel(self):
        """ Exportar códigos QR en un archivo Excel, separando cada departamento en una hoja """
        records = self.search([])

        wb = Workbook()
        department_groups = {}

        # Agrupar registros por departamento
        for record in records:
            dept_name = record.state_id.name or 'Sin Departamento'
            if dept_name not in department_groups:
                department_groups[dept_name] = []
            department_groups[dept_name].append(record)

        for index, (dept_name, dept_records) in enumerate(department_groups.items()):
            # Crear hoja (la primera hoja usa wb.active)
            ws = wb.active if index == 0 else wb.create_sheet(title=dept_name[:31])  # Excel solo permite 31 caracteres
            ws.title = dept_name[:31]
            ws.append(['Código QR', 'Nombre', 'Cliente', 'Modelo', 'Departamento', 'Ciudad'])

            row_num = 2
            for record in dept_records:
                ws.cell(row=row_num, column=2, value=record.serial_number or '')
                ws.cell(row=row_num, column=3, value=record.client_id.name or '')
                ws.cell(row=row_num, column=4, value=record.modelo.name or '')
                ws.cell(row=row_num, column=5, value=record.state_id.name or '')
                ws.cell(row=row_num, column=6, value=record.city_id.name or '')

                if record.qr_code_image:
                    image_data = base64.b64decode(record.qr_code_image)
                    image_stream = BytesIO(image_data)
                    img = PILImage.open(image_stream)
                    png_stream = BytesIO()
                    img.convert("RGB").save(png_stream, format="PNG")
                    png_stream.seek(0)
                    excel_img = ExcelImage(png_stream)
                    excel_img.width = 150
                    excel_img.height = 150
                    cell_position = f'A{row_num}'
                    excel_img.anchor = cell_position
                    ws.add_image(excel_img)
                    ws.column_dimensions['A'].width = 30
                    ws.row_dimensions[row_num].height = 120

                row_num += 1

        file_stream = BytesIO()
        wb.save(file_stream)
        file_stream.seek(0)

        attachment = self.env['ir.attachment'].create({
            'name': 'qr_base_instalada.xlsx',
            'type': 'binary',
            'datas': base64.b64encode(file_stream.read()),
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }


class EquipmentRepuesto(models.Model):
    _name = 'custom.equipment.repuesto'
    _description = 'Relación entre equipo y repuestos'
    _rec_name = 'equipment_id'
    
    equipment_id = fields.Many2one(
        'custom_equipment.equipment', 
        string='Equipo', 
        required=True
    )
    creation_date = fields.Date(
        string='Fecha de Creación',
        default=fields.Date.today, 
    )
    created_by = fields.Many2one(
        'res.users', 
        string='Creado por',
        default=lambda self: self.env.user,  # Establece el usuario actual como valor predeterminado
    )
    repuesto_id = fields.Many2one(
        'product.product', 
        string='Repuesto', 
    )
    quantity = fields.Integer(
        string='Cantidad', 
    )
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
    )


class ModelEquipment(models.Model):
    _name = 'equipment.model'
    _description = 'Model equipment'
    _rec_name = 'name'

    name = fields.Char(string="Maintenance Name", required=True)
    description = fields.Text(string="Description")
    plan_equipo= fields.One2many('mantenimiento.tarea', 'modelo', string="Planes de Mantenimiento")
    image = fields.Image(string="Image")
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
    )

    category_id = fields.Many2one(
        'custom_equipment.category',
        string='Categoría',
    )
    
    def name_get(self):
            result = []
            for record in self:
                display_name = f"{record.name} - {record.description[:20]}"
                result.append((record.id, display_name))
            return result

 
class TareaMantenimeito(models.Model):
    _name = 'mantenimiento.tarea'
    _description = 'Tareas de Mantenimiento'
    _rec_name = 'name'

    name = fields.Char(string="Nombre de la tarea", required=True)
    descripcion = fields.Text(string="Descripción de la tarea")
    modelo = fields.Many2one('equipment.model', string="Modelo", required=True)
    frecuencia= fields.Integer(string="Frecuencia de tarea")
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
    )
  

class EquipmentClientHistory(models.Model):
    _name = 'equipment.client.history'
    _description = 'Histórico de cambios de cliente para equipos'
    _Rec_name='equipment_id'

    equipment_id = fields.Many2one('custom_equipment.equipment', string="Equipo", required=True, ondelete='cascade')
    old_client = fields.Many2one('res.partner', string="Cliente anterior", required=False)
    new_client = fields.Many2one('res.partner', string="Nuevo cliente", required=True)
    change_date = fields.Datetime(string="Fecha de cambio", default=fields.Datetime.now)
    created_by = fields.Many2one(
        'res.users', 
        string='Creado por',
        default=lambda self: self.env.user,  # Establece el usuario actual como valor predeterminado
    )
    reason = fields.Text(string="Motivo del cambio")
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
    )


class MantenimientoPlan(models.Model):
    _name = 'mantenimiento.plan'
    _description = 'Plan de Mantenimiento Anual'
    _rec_name = 'tarea_id'

    def _get_year_selection(self):
        current_year = datetime.now().year
        return [(str(year), str(year)) for year in range(current_year - 1, current_year + 15)]
    
    tarea_id = fields.Many2one('mantenimiento.tarea', string="Tarea de Mantenimiento", required=True)
    model_plan = fields.Many2one('custom_equipment.equipment', string="equipo", required=True)
    year = fields.Selection(
        selection=_get_year_selection,
        string="Año",
        required=True,
        default=lambda self: str(datetime.now().year)
    )
    frecuencia = fields.Integer(string="Frecuencia", required=True)
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
    )

    mes_1 = fields.Selection([('programado', '⭕'),('completado', '✔️')], string="Enero")
    mes_2 = fields.Selection([('programado', '⭕'),('completado', '✔️')], string="Febrero")
    mes_3 = fields.Selection([('programado', '⭕'),('completado', '✔️')], string="Marzo")
    mes_4 = fields.Selection([('programado', '⭕'),('completado', '✔️')], string="Abril")
    mes_5 = fields.Selection([('programado', '⭕'),('completado', '✔️')], string="Mayo")
    mes_6 = fields.Selection([('programado', '⭕'),('completado', '✔️')], string="Junio")
    mes_7 = fields.Selection([('programado', '⭕'),('completado', '✔️')], string="Julio")
    mes_8 = fields.Selection([('programado', '⭕'),('completado', '✔️')], string="Agosto")
    mes_9 = fields.Selection([('programado', '⭕'),('completado', '✔️')], string="Septiembre")
    mes_10 = fields.Selection([('programado', '⭕'),('completado', '✔️')], string="Octubre")
    mes_11 = fields.Selection([('programado', '⭕'),('completado', '✔️')], string="Noviembre")
    mes_12 = fields.Selection([('programado', '⭕'),('completado', '✔️')], string="Diciembre")

    # Campos de fecha para cada mes
    fecha_mes_1 = fields.Date(string="Fecha Enero", compute='_compute_fecha_mes_1', store=True)
    fecha_mes_2 = fields.Date(string="Fecha Febrero")
    fecha_mes_3 = fields.Date(string="Fecha Marzo")
    fecha_mes_4 = fields.Date(string="Fecha Abril")
    fecha_mes_5 = fields.Date(string="Fecha Mayo")
    fecha_mes_6 = fields.Date(string="Fecha Junio")
    fecha_mes_7 = fields.Date(string="Fecha Julio")
    fecha_mes_8 = fields.Date(string="Fecha Agosto")
    fecha_mes_9 = fields.Date(string="Fecha Septiembre")
    fecha_mes_10 = fields.Date(string="Fecha Octubre")
    fecha_mes_11 = fields.Date(string="Fecha Noviembre")
    fecha_mes_12 = fields.Date(string="Fecha Diciembre")

    archivo_mes_1 = fields.Binary(string="Archivo Mes 1")
    archivo_mes_2 = fields.Binary(string="Archivo Mes 2")
    archivo_mes_3 = fields.Binary(string="Archivo Mes 3")
    archivo_mes_4 = fields.Binary(string="Archivo Mes 4")
    archivo_mes_5 = fields.Binary(string="Archivo Mes 5")
    archivo_mes_6 = fields.Binary(string="Archivo Mes 6")
    archivo_mes_7 = fields.Binary(string="Archivo Mes 7")
    archivo_mes_8 = fields.Binary(string="Archivo Mes 8")
    archivo_mes_9 = fields.Binary(string="Archivo Mes 9")
    archivo_mes_10 =fields.Binary(string="Archivo Mes 10")
    archivo_mes_11 = fields.Binary(string="Archivo Mes 11")
    archivo_mes_12 = fields.Binary(string="Archivo Mes 12")

    usuario_mes_1 = fields.Many2one('res.users', string="Usuario Enero",compute='_compute_fecha_mes_1', store=True)
    usuario_mes_2 = fields.Many2one('res.users', string="Usuario Febrero")
    usuario_mes_3 = fields.Many2one('res.users', string="Usuario Marzo")
    usuario_mes_4 = fields.Many2one('res.users', string="Usuario Abril")
    usuario_mes_5 = fields.Many2one('res.users', string="Usuario Mayo")
    usuario_mes_6 = fields.Many2one('res.users', string="Usuario Junio")
    usuario_mes_7 = fields.Many2one('res.users', string="Usuario Julio")
    usuario_mes_8 = fields.Many2one('res.users', string="Usuario Agosto")
    usuario_mes_9 = fields.Many2one('res.users', string="Usuario Septiembre")
    usuario_mes_10 = fields.Many2one('res.users', string="Usuario Octubre")
    usuario_mes_11 = fields.Many2one('res.users', string="Usuario Noviembre")
    usuario_mes_12 = fields.Many2one('res.users', string="Usuario Diciembre")

    @api.onchange('frecuencia')
    def _onchange_frecuencia(self):
        """Activa los meses según la frecuencia seleccionada"""
        for i in range(1, 13):
            setattr(self, f'mes_{i}', '')
        if self.frecuencia:
            for i in range(1, 13, self.frecuencia):
                setattr(self, f'mes_{i}', 'programado')
    
    @api.model
    def write(self, vals):
        # Validamos los cambios a los campos que nos interesan
        if 'mes_1' in vals and vals['mes_1'] == 'completado':
            vals['usuario_mes_1'] = self.env.user.id
            vals['fecha_mes_1'] = fields.Datetime.now()
        if 'mes_2' in vals and vals['mes_2'] == 'completado':
            vals['usuario_mes_2'] = self.env.user.id
            vals['fecha_mes_2'] = fields.Datetime.now()
        if 'mes_3' in vals and vals['mes_3'] == 'completado':
            vals['usuario_mes_3'] = self.env.user.id
            vals['fecha_mes_3'] = fields.Datetime.now()
        if 'mes_4' in vals and vals['mes_4'] == 'completado':
            vals['usuario_mes_4'] = self.env.user.id
            vals['fecha_mes_4'] = fields.Datetime.now()
        if 'mes_5' in vals and vals['mes_5'] == 'completado':
            vals['usuario_mes_5'] = self.env.user.id
            vals['fecha_mes_5'] = fields.Datetime.now()
        if 'mes_6' in vals and vals['mes_6'] == 'completado':
            vals['usuario_mes_6'] = self.env.user.id
            vals['fecha_mes_6'] = fields.Datetime.now()
        if 'mes_7' in vals and vals['mes_7'] == 'completado':
            vals['usuario_mes_7'] = self.env.user.id
            vals['fecha_mes_7'] = fields.Datetime.now()
        if 'mes_8' in vals and vals['mes_8'] == 'completado':
            vals['usuario_mes_8'] = self.env.user.id
            vals['fecha_mes_8'] = fields.Datetime.now()
        if 'mes_9' in vals and vals['mes_9'] == 'completado':
            vals['usuario_mes_9'] = self.env.user.id
            vals['fecha_mes_9'] = fields.Datetime.now()
        if 'mes_10' in vals and vals['mes_10'] == 'completado':
            vals['usuario_mes_10'] = self.env.user.id
            vals['fecha_mes_10'] = fields.Datetime.now()
        if 'mes_11' in vals and vals['mes_11'] == 'completado':
            vals['usuario_mes_11'] = self.env.user.id
            vals['fecha_mes_11'] = fields.Datetime.now()
        if 'mes_12' in vals and vals['mes_12'] == 'completado':
            vals['usuario_mes_12'] = self.env.user.id
            vals['fecha_mes_12'] = fields.Datetime.now()

        # Llamamos al método `write()` original
        return super(MantenimientoPlan, self).write(vals)
    
