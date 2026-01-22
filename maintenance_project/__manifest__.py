# Copyright 2019 Solvos Consultoría Informática (<http://www.solvos.es>)
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
{
    "name": "Maintenance Projects",
    "summary": "Adds projects to maintenance equipments and requests",
    "version": "18.0.0.0.0",
    "author": "Odoo Community Association (OCA), Solvos",
    "license": "AGPL-3",
    "category": "Maintenance",
    "website": "https://github.com/OCA/maintenance",
    "depends": [ "maintenance", "project", "custom_equipment_heldesk", "hr_timesheet"],
    "data": [
        "views/maintenance_equipment_views.xml",
        "views/maintenance_request_views.xml",
        "views/project_project_views.xml",
        "views/reporte_views.xml",
        "report/maintenance_request_report.xml",
        "data/maintenance_sequence.xml",


        "views/maintenance_team_views.xml",
        "views/maintenance_request_views_base.xml",
        "views/maintenance_equipment_views.xml",
        "views/report_maintenance_request.xml",
        "data/ir_cron.xml",


        "security/ir.model.access.csv",
        "security/maintenance_security.xml",
        "views/maintenance_kind_views.xml",
        "views/maintenance_plan_views.xml",
        "views/report_maintenance_request_plam.xml",


        "security/maintenance_timesheet_security.xml",
        "views/hr_timesheet_views.xml",
        "views/maintenance_request_views_timesheet.xml",
        "report/maintenance_request_report_timesheet.xml",
    ],

    'assets': {
        
        'web.assets_backend': [
            'maintenance_project/static/src/xml/dashboard.xml',
            'maintenance_project/static/src/xml/TaskTimeCounter.xml',
            'maintenance_project/static/src/js/dashboard_controller.js',
            'maintenance_project/static/src/js/maitenance_counter.js',
            'maintenance_project/static/src/css/styles.css',
            'https://cdn.jsdelivr.net/npm/chart.js@2.9.3/dist/Chart.min.js',
            'https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js',
            'https://cdnjs.cloudflare.com/ajax/libs/exceljs/4.2.0/exceljs.min.js', 

        ]
    },


    "demo": ["demo/demo_maintenance_project.xml"],
    "installable": True,
}
