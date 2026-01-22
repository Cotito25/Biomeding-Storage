from odoo import models, fields, api
from datetime import date, datetime
from pytz import timezone, UTC
from odoo.fields import Datetime

class MaintenanceDashboard(models.Model):
    _name = 'maintenance.dashboard'
    _description = 'Dashboard Mantenimientos'


    @api.model
    def get_departments(self):
        print("imprimiendo fecha y hora actual", Datetime.now())
        return self.env['maintenance.team'].search_read([], ['id', 'name'])
       

    @api.model
    def get_users(self):
        return self.env['res.users'].search_read([], ['id', 'name'])

    @api.model
    def get_clients(self):
        return self.env['res.partner'].search_read([], ['id', 'name'])

    def get_semana(self, fecha):
        if isinstance(fecha, datetime):
            tz = timezone('America/La_Paz') # Cambia por tu zona real
            fecha = fecha.astimezone(tz).date()
        mes = fecha.month
        if 1 <= fecha.day <= 7:
            semana = 1
        elif 8 <= fecha.day <= 15:
            semana = 2
        elif 16 <= fecha.day <= 24:
            semana = 3
        else:
            semana = 4
        semana_mes = (mes - 1) * 4 + semana
        return semana_mes
    

    def build_domain(self, cliente_id=None, responsable_id=None, serial=None, equipo_id=None, year=None, start_date=None, end_date=None):
        def safe_get_id(value):
            if isinstance(value, dict):
                return value.get('id')
            return value

        domain = []
        cliente_id = safe_get_id(cliente_id)
        responsable_id = safe_get_id(responsable_id)
        equipo_id = safe_get_id(equipo_id)

        if cliente_id:
            domain.append(('soport_equip_Cliente.id', '=', int(cliente_id)))
        if responsable_id:
            domain.append(('soporte_responsable_tecnico.id', '=', int(responsable_id)))
        if serial:
            domain.append(('soport_equipments_id.serial_number', 'ilike', serial))
        if equipo_id:
            domain.append(('maintenance_team_id.id', '=', int(equipo_id)))
        if year:
            domain.append(('fecha_programada', '>=', f'{year}-01-01'))
            domain.append(('fecha_programada', '<', f'{int(year) + 1}-01-01'))
        if start_date:
            domain.append(('fecha_programada', '>=', start_date))
        if end_date:
            domain.append(('fecha_programada', '<=', end_date))
        return domain

    
    @api.model
    def get_mantenimientos(self, cliente_id=None, responsable_id=None, serial=None, equipo_id=None, year=None, start_date=None, end_date=None):
        user = self.env.user
        is_admin = user.has_group("maintenance_project.group_my_maintenance_admin")
        domain = []

        if cliente_id:
            domain.append(('soport_equip_Cliente.id', '=', int(cliente_id)))
        if responsable_id:  
            domain.append(('soporte_responsable_tecnico.id', '=', int(responsable_id)))
        if serial:
            domain.append(('soport_equipments_id.serial_number', 'ilike', serial))
        if equipo_id:
            domain.append(('maintenance_team_id.id', '=', int(equipo_id)))
        if year:
            domain.append(('fecha_programada', '>=', f'{year}-01-01'))
            domain.append(('fecha_programada', '<', f'{int(year) + 1}-01-01'))
        if start_date:
            domain.append(('fecha_programada', '>=', start_date))
        if end_date:
            domain.append(('fecha_programada', '<=', end_date))
        # Ahora, si no hay filtros, se debe devolver todo (el dominio estará vacío)
        if not domain:
            domain = []  # No agregar filtros al dominio, es decir, devolver todos los mantenimientos

        # Consultar todos los mantenimientos que cumplen con el dominio
        maintenance_requests = self.env['maintenance.request'].sudo().search(domain, order='fecha_programada asc')


        data = {}
        for rec in maintenance_requests:
            equipo_key = rec.soport_equipments_id.id
            if equipo_key not in data:
                data[equipo_key] = {
                    'equipo': rec.soport_equipments_id.id or 'Sin nombre',
                    'modelo': rec.soport_equip_model.name if rec.soport_equip_model else '',
                    'area': rec.soport_equip_area_inst if rec.soport_equip_area_inst else '',
                    'frequency': rec.frequency if rec.frequency else '',
                    'cliente': rec.soport_equip_Cliente.name if rec.soport_equip_Cliente else '',
                    'departamento': rec.maintenance_team_id.name if rec.maintenance_team_id else '',
                    'mantenimientos': [],
                    'serial': rec.soport_equipments_id.serial_number or '',
                    'user_id': rec.soporte_responsable_tecnico.name
                }
            fecha_mantenimiento = rec.fecha_programada 
            year_mantenimiento = fecha_mantenimiento.year
            semana = self.get_semana(fecha_mantenimiento)
            data[equipo_key]['mantenimientos'].append({
                'id': rec.id,
                'fecha_mantenimiento': fecha_mantenimiento.strftime('%Y-%m-%d'),
                'estado': rec.done,
                'parado': rec.mantenimiento_parado,
                'atrasado': rec.mantenimiento_atrasado,
                'programado': rec.is_programed,
                'no_completado': rec.is_not_completed,
                'semana': semana,
                'anio_mantenimiento': year_mantenimiento,
                'mantenimiento_key': f'{equipo_key}_{semana}'
            })

        return {
            'mantenimientos': list(data.values()),
            'clientes': self.get_clients(),
            'responsables': self.get_users(),
            'teams': self.get_departments(),
            'is_admin': is_admin, 
        }

    @api.model
    def get_mantenimiento_indicators(self, cliente_id=None, responsable_id=None, serial=None, equipo_id=None, year=None, start_date=None, end_date=None):
        try:
            cliente_id = int(cliente_id) if cliente_id else None
            responsable_id = int(responsable_id) if responsable_id else None
            equipo_id = int(equipo_id) if equipo_id else None
            year = int(year) if year else None

            domain = self.build_domain(cliente_id, responsable_id, serial, equipo_id, year, start_date, end_date)

            # Contabilizar "Completados"
            completados_count = self.env['maintenance.request'].search_count(domain + [
                ('stage_id', 'in', self.env['maintenance.stage'].search([('done', '=', True)]).ids),
                ('mantenimiento_atrasado', '=', False),
            ])

            # Contabilizar "Atrasados"
            atrasados_count = self.env['maintenance.request'].search_count(domain + [
                ('mantenimiento_parado', '=', False),  # Solo los que no están parados
                ('mantenimiento_atrasado', '=', True),
                ('is_not_completed', '=', False)
            ])

            # Contabilizar "Programados"
            programed_count = self.env['maintenance.request'].search_count(domain + [
                ('is_programed', '=', True),
                ('mantenimiento_atrasado', '=', False),
                ('stage_id', 'in', self.env['maintenance.stage'].search([('done', '=', False)]).ids),
            ])


            

            total_count = completados_count  + atrasados_count + programed_count 

            if total_count > 0:
                completados_percentage = (completados_count / total_count) * 100
                atrasados_percentage = (atrasados_count / total_count) * 100
                programed_percentage = (programed_count / total_count) * 100
            else:
                completados_percentage = 0
                atrasados_percentage = 0
                programed_percentage = 0
            print("indicadores", completados_count, atrasados_count, programed_count, total_count, completados_percentage, atrasados_percentage, programed_percentage)
            return {
                'completados': completados_count,
                'atrasados': atrasados_count,
                'programados': programed_count,
                'total': total_count,
                'completados_percentage': completados_percentage,
                'atrasados_percentage': atrasados_percentage,
                'programados_percentage': programed_percentage,
            }

        except Exception as e:
            print("Error en get_mantenimiento_indicators:", str(e))
            return {'error': str(e)}


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    tolerancia_1_mes = fields.Integer(
        string='Tolerancia 1 mes (días)',
        config_parameter='maintenance_project.tolerancia_1_mes',
        default=0,
        help='Días de tolerancia para mantenimientos programados cada mes'
    )
    
    tolerancia_2_meses = fields.Integer(
        string='Tolerancia 2 meses (días)',
        config_parameter='maintenance_project.tolerancia_2_meses',
        default=0,
        help='Días de tolerancia para mantenimientos programados cada 2 meses'
    )
    
    tolerancia_3_meses = fields.Integer(
        string='Tolerancia 3 meses (días)',
        config_parameter='maintenance_project.tolerancia_3_meses',
        default=0,
        help='Días de tolerancia para mantenimientos programados cada 3 meses'
    )
    
    tolerancia_6_meses = fields.Integer(
        string='Tolerancia 6 meses (días)',
        config_parameter='maintenance_project.tolerancia_6_meses',
        default=0,
        help='Días de tolerancia para mantenimientos programados cada 6 meses'
    )