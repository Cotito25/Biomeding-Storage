from odoo import http
from odoo.http import request
import urllib.parse
from werkzeug.utils import redirect
from odoo.service import db as service_db

class DashboardController(http.Controller):

    @http.route('/custom_equipment_heldesk/total_equipos', type='json', auth='user', cors="*")
    def total_equipos(self):
        total = request.env['custom_equipment.equipment'].search_count([])
        total_no_productivos = request.env['custom_equipment.equipment'].search_count([('is_productivo', '=', False)])
        total_base_instalada = request.env['custom_equipment.equipment'].search_count([('year_instalation', '=', "Base Instalada")])
        print(total_base_instalada)
        return {
            "total": total,
            "total_no_productivos": total_no_productivos,
            "total_base_instalada": total_base_instalada
        }
    
    
class EquipmentController(http.Controller):

    @http.route('/api/msg', type='http', auth='public')
    def whatsapp_message(self, serial):
        equipo = request.env['custom_equipment.equipment'].sudo().search([('serial_number', '=', serial)], limit=1)
        if not equipo:
            return "Equipo no encontrado"
        telefono_soporte = "+59177618735"  # Número de WhatsApp del call center
        mensaje = (
            f"¡Hola!! Soy de *{equipo.client_id.name or '-'}*.\n\n"
            f"Departamento: *{equipo.state_id.name or '-'}*.\n"
            f"Ciudad: *{equipo.city_id.name or '-'}*.\n"
            f"Modelo: *{equipo.modelo.name or '-'}*.\n"
            f"Marca: *{equipo.brand or '-'}*.\n"
            f"Serial: *{equipo.serial_number or '-'}*.\n"
            f"Código: *{equipo.number_code or '-'}*.\n"
            f"Área de instalación: *{equipo.installation_area or '-'} - {equipo.installation_sub__area or '-'}*.\n"
            f"Posible técnico: *{equipo.responsible_technician.name or '-'}*.\n"
            f"El motivo es:\n"
            f"Soy el doctor: \n"
        )
        mensaje_encoded = urllib.parse.quote(mensaje)
        whatsapp_url = f"https://wa.me/{telefono_soporte}?text={mensaje_encoded}"
        return redirect(whatsapp_url)



