
import calendar
from dateutil.relativedelta import relativedelta
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import safe_eval
from datetime import date, timedelta


class CustomEquipmentMaintenance(models.Model):
    _inherit = 'custom_equipment.equipment'  

    maintenance_plan_ids = fields.One2many(
        'maintenance.plan',
        'equipment_id',
        string="Maintenance Plans"
    )
    maintenance_ids = fields.One2many('maintenance.request', 'equipment_id')
    maintenance_plan_count = fields.Integer(
        compute="_compute_maintenance_plan_count",
        store=True,
    )
    search_maintenance_plan_count = fields.Integer(
        compute="_compute_search_maintenance_plan_count",
        string="Maintenance All Plan Count",
    )
    preventive_default_task_id = fields.Many2one(
        string="Default Task", comodel_name="project.task"
    )

    @api.model
    def _cron_generate_requests(self):
        """
        Generates maintenance request on the next_maintenance_date or
        today if none exists
        """
        for plan in (
            self.env["maintenance.plan"]
            .sudo()
            .search([("interval", ">", 0)])
            .filtered(lambda x: True if not x.equipment_id else x.equipment_id.active)
        ):
            equipment = plan.equipment_id
            equipment._create_new_request(plan)

    @api.depends(
        "maintenance_plan_ids.next_maintenance_date", "maintenance_ids.request_date"
    )
    def _compute_next_maintenance(self):
        for equipment in self:
            next_plan_dates = equipment.maintenance_plan_ids.mapped(
                "next_maintenance_date"
            )
            next_unplanned_dates = (
                self.env["maintenance.request"]
                .search(
                    [
                        ("equipment_id", "=", equipment.id),
                        ("maintenance_kind_id", "=", None),
                        ("request_date", ">", fields.Date.context_today(self)),
                        ("stage_id.done", "!=", True),
                        ("close_date", "=", False),
                    ]
                ) 
                .mapped("request_date")
            )
            if len(next_plan_dates + next_unplanned_dates) <= 0:
                equipment.next_action_date = None
            else:
                equipment.next_action_date = min(next_plan_dates + next_unplanned_dates)

    def _create_new_request(self, mtn_plan):
        start_maintenance_date = mtn_plan.start_maintenance_date or fields.Date.today()
        horizon_date = start_maintenance_date + mtn_plan.get_relativedelta(
            mtn_plan.maintenance_plan_horizon, mtn_plan.planning_step or "year"
        )

        if mtn_plan.planning_step == "year" and mtn_plan.interval == 1:
            horizon_date = horizon_date - timedelta(days=1)

        next_maintenance_date = start_maintenance_date
        skip_notify_follower = mtn_plan.skip_notify_follower_on_requests
        request_model = self.env["maintenance.request"].with_context(
            mail_activity_quick_update=skip_notify_follower,
            mail_auto_subscribe_no_notify=skip_notify_follower,
        )
        
        requests = request_model
        while next_maintenance_date <= horizon_date:
            next_maintenance_date = self._calculate_maintenance_date(start_maintenance_date, next_maintenance_date)
            vals = self._prepare_requests_from_plan(mtn_plan, next_maintenance_date)
            requests |= request_model.create(vals)
            
            next_maintenance_date = next_maintenance_date + mtn_plan.get_relativedelta(
                mtn_plan.interval, mtn_plan.interval_step or "year"
            )
        
        return requests
    
    def _calculate_maintenance_date(self, start_date, current_date):
        try:
            new_date = current_date.replace(day=start_date.day)
        except ValueError:
            # Si el día no existe en este mes, tomar el último día del mes
            new_date = (current_date.replace(day=1) + timedelta(days=32)).replace(day=1) - timedelta(days=1)

        # Si cae sábado o domingo
        if new_date.weekday() == 5:  # Sábado
            viernes = new_date - timedelta(days=1)
            if viernes.month == new_date.month:
                return viernes
            else:
                return new_date + timedelta(days=2)  # Lunes siguiente
        elif new_date.weekday() == 6:  # Domingo
            viernes = new_date - timedelta(days=2)
            if viernes.month == new_date.month:
                return viernes
            else:
                return new_date + timedelta(days=1)  # Lunes siguiente

        return new_date


    def _prepare_requests_from_plan(self, maintenance_plan, next_maintenance_date):
        if self:
            return self._prepare_request_from_plan(
                maintenance_plan, next_maintenance_date
            )
        equipments = maintenance_plan._get_maintenance_equipments()
        return [
            equipment._prepare_request_from_plan(
                maintenance_plan, next_maintenance_date
            )
            for equipment in equipments
        ]

    def _prepare_request_from_plan(self, maintenance_plan, next_maintenance_date):
        team_id = maintenance_plan.maintenance_team_id.id or self.maintenance_team_id.id
        request_model = self.env["maintenance.request"]
        if not team_id:
            team_id = request_model._get_default_team_id()

        description = self.modelo.name if self else maintenance_plan.name
        kind = maintenance_plan.maintenance_kind_id.name or _("Unspecified kind")
        intervalo= maintenance_plan.tolerancy_days
        name = _(
            "Mantenimiento Preventivo (%(kind)s) - %(description)s",
            kind=kind,
            description=description
        )

        data = {
            "name": name,
            "fecha_programada": next_maintenance_date,
            "soport_equipments_id": self.id,
            "maintenance_type": "preventive",
            "owner_user_id": self.owner_user_id.id or self.env.user.id,
            "assigned_user": maintenance_plan.responsible_equipments.id,
            "maintenance_team_id": team_id,
            "maintenance_kind_id": maintenance_plan.maintenance_kind_id.id,
            "maintenance_plan_id": maintenance_plan.id,
            "interval_tolerancy": intervalo,
            "duration": maintenance_plan.duration,
            "note": maintenance_plan.note,
            "company_id": maintenance_plan.company_id.id or self.company_id.id,
        }
        if "planned_hours" in request_model._fields:
            data["planned_hours"] = maintenance_plan.duration
        return data
    
    @api.depends("maintenance_plan_ids")
    def _compute_search_maintenance_plan_count(self):
        for equipment in self:
            equipment.search_maintenance_plan_count = (
                self.env["maintenance.plan"]
                .with_context(active_test=False)
                .search_count([("search_equipment_id", "=", equipment.id)])
            )

    @api.depends("maintenance_plan_ids")
    def _compute_team_required(self):
        for equipment in self:
            equipment.maintenance_team_required = (
                len(
                    equipment.maintenance_plan_ids.filtered(
                        lambda r: not r.maintenance_team_id
                    )
                )
                >= 1
            )

    @api.depends("maintenance_plan_ids", "maintenance_plan_ids.active")
    def _compute_maintenance_plan_count(self):
        for equipment in self:
            equipment.maintenance_plan_count = len(
                equipment.with_context(active_test=False).maintenance_plan_ids
            )

    @api.constrains("company_id", "maintenance_plan_ids")
    def _check_company_id(self):
        for rec in self:
            if rec.company_id and not all(
                rec.company_id == p.company_id for p in rec.maintenance_plan_ids
            ):
                raise ValidationError(
                    _(
                        "Some maintenance plan's company is incompatible with "
                        "the company of this equipment."
                    )
                )


class MaintenancePlan(models.Model):
    _name = "maintenance.plan"
    _description = "Maintenance Plan"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name="equipment_id"

    name = fields.Char("Description")
    active = fields.Boolean(default=True)
    semana = fields.Selection(
        selection=[
            ('1', 'Semana 1'),
            ('2', 'Semana 2'),
            ('3', 'Semana 3'),
            ('4', 'Semana 4'),
        ],
        string='Semana',
    )
    def get_mes_actual(self):
        return str(date.today().month)

    mes = fields.Selection(
        selection=[
            ('1', 'Enero'),
            ('2', 'Febrero'),
            ('3', 'Marzo'),
            ('4', 'Abril'),
            ('5', 'Mayo'),
            ('6', 'Junio'),
            ('7', 'Julio'),
            ('8', 'Agosto'),
            ('9', 'Septiembre'),
            ('10', 'Octubre'),
            ('11', 'Noviembre'),
            ('12', 'Diciembre'),
        ],
        string='Mes',
        default=get_mes_actual,
    )
    equipment_id = fields.Many2one(
        'custom_equipment.equipment',
        string="Equipment",
        ondelete='cascade'
    )
    responsible_equipments=fields.Many2one('res.users', related='equipment_id.responsible_technician', string="Técnico Asignado", store=True)
    cliente_equipments=fields.Many2one('res.partner', related='equipment_id.client_id', string="Hospital", store=True)
    model_equipments=fields.Many2one('equipment.model', related='equipment_id.modelo', string="Modelo", store=True)
    mantenimientos_actualizados = fields.Boolean(
        string="Mantenimientos Actualizados",
        related='equipment_id.mantenimientos_actualizados',
        store=True,
        readonly=True
    )
    area_equipments=fields.Selection( related='equipment_id.installation_area', string="Area de instalacion", store=True)
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
    )
    maintenance_kind_id = fields.Many2one(
        string="Maintenance Kind", comodel_name="maintenance.kind", ondelete="restrict"
    )
    interval = fields.Integer(
        string="Frequency", default=1, help="Interval between each maintenance"
    )
    interval_step = fields.Selection(
        [
            ("day", "Day(s)"),
            ("week", "Week(s)"),
            ("month", "Month(s)"),
            ("year", "Year(s)"),
        ],
        string="Recurrence",
        default="month",
        help="Let the event automatically repeat at that interval step",
    )
    duration = fields.Float(
        string="Duration (hours)", help="Maintenance duration in hours"
    )
    start_maintenance_date = fields.Date(
        compute='_onchange_semana_set_fecha',
        store=True,
        default=fields.Date.context_today,
    )
    next_maintenance_date = fields.Date(compute="_compute_next_maintenance", store=True)
    maintenance_plan_horizon = fields.Integer(
        string="Planning Horizon period",
        default=1,
        help="Maintenance planning horizon. Only the maintenance requests "
        "inside the horizon will be created.",
    )
    planning_step = fields.Selection(
        [
            ("day", "Day(s)"),
            ("week", "Week(s)"),
            ("month", "Month(s)"),
            ("year", "Year(s)"),
        ],
        string="Planning Horizon step",
        default="year",
        help="Let the event automatically repeat at that interval",
    )
    note = fields.Html()
    maintenance_ids = fields.One2many(
        "maintenance.request", "maintenance_plan_id", string="Maintenance requests"
    )
    maintenance_count = fields.Integer(
        compute="_compute_maintenance_count", string="Maintenance", store=True
    )
    maintenance_open_count = fields.Integer(
        compute="_compute_maintenance_count", string="Current Maintenance", store=True
    )
    maintenance_team_id = fields.Many2one("maintenance.team")
    skip_notify_follower_on_requests = fields.Boolean(
        string="Do not notify to follower when creating requests?", default=True
    )
    generate_with_domain = fields.Boolean()
    generate_domain = fields.Char(string="Apply on")
    search_equipment_id = fields.Many2one(
        comodel_name="custom_equipment.equipment",
        compute="_compute_search_equipment",
        search="_search_search_equipment",
    )
    expected_maintenances = fields.Integer(
        string="Total de mantenimientos esperados",
        compute="_compute_expected_maintenances",
        store=True
    )
    tolerancy_days= fields.Char(string="Dias de tolerancia", compute="_compute_tolerancy_days", store=True)

    def action_actualizar_mantenimientos_plan(self):
        for plan in self:
            for equipo in plan.equipment_id:
                if not equipo.responsible_technician:
                    continue

                mantenimientos = self.env['maintenance.request'].search([
                    ('soport_equipments_id', '=', equipo.id),
                    ('is_programed', '=', True),
                    ('is_not_completed', '=', False),
                    ('mantenimiento_atrasado', '=', False),
                    ('mantenimiento_parado', '=', False),
                ])

                for mantenimiento in mantenimientos:
                    mantenimiento.assigned_user = equipo.responsible_technician

                equipo.mantenimientos_actualizados = True

    @api.depends('semana', 'mes')
    def _onchange_semana_set_fecha(self):
        if not self.semana or not self.mes:
            return

        today = date.today()
        year = today.year
        month = int(self.mes)

        if self.semana == '1':
            self.start_maintenance_date = date(year, month, 7)
        elif self.semana == '2':
            self.start_maintenance_date = date(year, month, 15)
        elif self.semana == '3':
            self.start_maintenance_date = date(year, month, 23)
        elif self.semana == '4':
            last_day = calendar.monthrange(year, month)[1]
            self.start_maintenance_date = date(year, month, last_day)

    def action_desactivar_plan(self):
        for plan in self:
            plan.maintenance_ids.write({'archive': True})
            plan.active = False

    def action_activar_plan(self):
        for plan in self:
            plan.maintenance_ids.write({'archive': False})
            plan.active = True
    
    @api.depends('interval')
    def _compute_tolerancy_days(self):
        """ Calcula automáticamente los días de tolerancia en función de la frecuencia del mantenimiento """
        for record in self:
            if record.interval == 1:  
                record.tolerancy_days = 5
            elif record.interval == 2:  
                record.tolerancy_days = 10  # 1 mes → 5 días de tolerancia
            elif record.interval == 3:  
                record.tolerancy_days = 15  # 3 meses → 15 días de tolerancia
            elif record.interval == 6:  
                record.tolerancy_days = 30  # 6 meses → 30 días de tolerancia
            else:
                record.tolerancy_days = 0 

    @api.depends("interval", "interval_step", "maintenance_plan_horizon", "planning_step")
    def _compute_expected_maintenances(self):
        """Calcula el número total de mantenimientos esperados en el horizonte del plan."""
        for plan in self:
            start_date = plan.start_maintenance_date or fields.Date.context_today(self)

            interval_days = {
                "day": 1,
                "week": 7,
                "month": 30,
                "year": 365,
            }.get(plan.interval_step, 30)  

            horizon_days = {
                "day": 1,
                "week": 7,
                "month": 30,
                "year": 365,
            }.get(plan.planning_step, 365) * plan.maintenance_plan_horizon

            if interval_days > 0:
                plan.expected_maintenances = max(1, horizon_days // (interval_days * plan.interval))
            else:
                plan.expected_maintenances = 1

    @api.model
    def _search_search_equipment(self, operator, value):
        if operator != "=" or (not value and not isinstance(value, models.NewId)):
            raise ValueError(_("Unsupported search operator"))
        plans = self.search([("generate_with_domain", "=", True)])
        plan_ids = []
        equipment = self.env["custom_equipment.equipment"].browse(value)
        for plan in plans:
            if equipment.filtered_domain(
                safe_eval.safe_eval(
                    plan.generate_domain or "[]", plan._get_eval_context()
                )
            ):
                plan_ids.append(plan.id)
        return ["|", ("equipment_id", "=", value), ("id", "in", plan_ids)]
    
    def _get_eval_context(self):
        """Prepare the context used when evaluating python code
        :returns: dict -- evaluation context given to safe_eval
        """
        return {
            "datetime": safe_eval.datetime,
            "dateutil": safe_eval.dateutil,
            "time": safe_eval.time,
        }

    def name_get(self):
        result = []
        for plan in self:
            result.append(
                (
                    plan.id,
                    plan.name
                    or _(
                        "Unnamed %(kind)s plan (%(eqpmt)s)",
                        kind=plan.maintenance_kind_id.name or "",
                        eqpmt=plan.equipment_id.name,
                    ),
                )
            )
        return result

    @api.depends("maintenance_ids.stage_id.done")
    def _compute_maintenance_count(self):
        for equipment in self:
            equipment.maintenance_count = len(equipment.maintenance_ids)
            equipment.maintenance_open_count = len(
                equipment.maintenance_ids.filtered(lambda x: not x.stage_id.done)
            )

    def get_relativedelta(self, interval, step):
        if step == "day":
            return relativedelta(days=interval)
        elif step == "week":
            return relativedelta(weeks=interval)
        elif step == "month":
            return relativedelta(months=interval)
        elif step == "year":
            return relativedelta(years=interval)

    @api.depends(
        "interval",
        "interval_step",
        "start_maintenance_date",
    )
    def _compute_next_maintenance(self):
        for plan in self.filtered(lambda x: x.interval > 0):
            interval_timedelta = plan.get_relativedelta(
                plan.interval, plan.interval_step
            )
            next_date = plan.start_maintenance_date
            next_date = next_date + interval_timedelta
            plan.next_maintenance_date = next_date

    @api.constrains("company_id", "equipment_id")
    def _check_company_id(self):
        for rec in self:
            if (
                rec.equipment_id.company_id
                and rec.company_id != rec.equipment_id.company_id
            ):
                raise ValidationError(
                    _("Maintenace Equipment must belong to the equipment's company")
                )

    def unlink(self):
        """Restrict deletion of maintenance plan if there are related maintenance requests."""
        for plan in self:
            pending_requests = self.env['maintenance.request'].search([
                ('maintenance_plan_id', '=', plan.id),
                
            ])
            if pending_requests:
                raise UserError(
                    _(
                        "El plan de mantenimiento %(kind)s-( %(name)s) of equipment %(eqpmnt)s "
                        "ha generado una solicitud que aún no se ha completado. Debe configurar la solicitud como completada, eliminar su tipo de mantenimiento o eliminarla primero.",
                        kind=plan.maintenance_kind_id.name,
                        eqpmnt=plan.equipment_id.modelo.name,
                        name= plan.name,
                    )
                )
        
        # Si no hay solicitudes relacionadas, procede con la eliminación
        return super().unlink()

    _sql_constraints = [
        (
            "equipment_kind_uniq",
            "unique (equipment_id, maintenance_kind_id)",
            "You cannot define multiple times the same maintenance kind on an "
            "equipment maintenance plan.",
        ),
        (
            'unique_equipment_fecha_horizonte_recurrencia',
            'UNIQUE(equipment_id, start_maintenance_date, maintenance_plan_horizon, interval_step)',
            'Ya existe un plan para este equipo con la misma fecha de inicio, horizonte y recurrencia.'
        )
    ]


    def get_missing_maintenance_dates(self):
        """Devuelve las fechas en las que faltan mantenimientos."""
        missing_dates = []
        for plan in self:
            expected_dates = []
            start_date = plan.start_maintenance_date
            interval_relativedelta = plan.get_relativedelta(plan.interval, plan.interval_step)
            next_date = start_date
            for _ in range(plan.expected_maintenances):
                adjusted_date = plan.equipment_id._calculate_maintenance_date(start_date, next_date)
                expected_dates.append(adjusted_date)
                next_date += interval_relativedelta  # Usamos relativedelta para incrementar correctamente
            existing_dates = {d for d in plan.maintenance_ids.mapped("fecha_programada")}
            missing_dates.extend([date for date in expected_dates if date not in existing_dates])
        return missing_dates
    
    def button_manual_request_generation(self):
        """Genera mantenimientos solo para fechas faltantes."""
        request_model = self.env["maintenance.request"]

        for plan in self:
            equipment = plan.equipment_id
            if equipment.is_operativo == "No operativo":
                raise UserError(_(
                    "El equipo '%s - %s' no está operativo. Por favor contacte a su base instalada. "
                    "No se generarán los mantenimientos."
                ) % (equipment.serial_number, equipment.modelo.name))

            missing_dates = plan.get_missing_maintenance_dates()
            equipment = plan.equipment_id

            if not missing_dates:
                raise UserError(_("Todos los mantenimientos ya han sido generados."))
            for date in missing_dates:
                datos = equipment._prepare_request_from_plan(plan, date)
                request_model.create(datos)

    def _get_maintenance_equipments(self):
        self.ensure_one()
        if self.generate_with_domain and not self.equipment_id:
            return self.env["custom_equipment_heldesk.equipment"].search(
                safe_eval.safe_eval(
                    self.generate_domain or "[]", self._get_eval_context()
                )
            )
        return [self.equipment_id]

