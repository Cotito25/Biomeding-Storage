{
    'name': 'Custom Equipment Helpdesk',
    'version': '18.0.1.0.0',
    'license': 'AGPL-3',
    "category": "Sales/CRM",
    'depends': [
        'base',
        'mail',
        'web', 
        'contacts',
        'board',
    ],

    'data': [
        'data/sequence.xml',
        'security/security.xml',
        'views/equipment_views.xml',
        'views/menus.xml',

    ],
    


    
    'installable': True,
    'application': True,
    'description': 'Módulo para gestionar equipos, áreas de instalación, responsables, tipos de contrato y clientes asociados.',
}
