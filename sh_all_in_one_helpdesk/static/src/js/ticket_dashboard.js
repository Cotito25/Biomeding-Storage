/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState, onWillStart, useRef } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { session } from "@web/session";

export class TicketDashboardView extends Component {
    static template = "sh_all_in_one_helpdesk.TicketDashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        
        // ✅ NO usar useService("user") - usar session directamente
        this.userId = session.user_id;
        this.userName = session.name;
        
        this.rootRef = useRef("root");
        
        this.state = useState({
            teamLeaders: [],
            teams: [],
            assignUsers: [],
            selectedTeamLeader: 0,
            selectedTeam: 0,
            selectedAssignUser: 0,
            daysFilter: "today",
            startDate: "",
            endDate: "",
            ticketCountData: "",
            ticketTableData: "",
            userGroup: {
                user: false,
                leader: false,
                manager: false,
            },
            showCustomDates: false,
            selectedPartnerId: null,
            selectedMobile: "",
            showWhatsappModal: false,
        });

        onWillStart(async () => {
            await this.loadInitialData();
        });
    }

    async loadInitialData() {
        try {
            // Cargar grupos de usuario
            const userGroupData = await this.orm.call(
                "ticket.dashboard",
                "get_user_group",
                []
            );
            const groups = JSON.parse(userGroupData);
            this.state.userGroup = {
                user: groups.user === "1",
                leader: groups.leader === "1",
                manager: groups.manager === "1",
            };

            // Cargar team leaders
            const teamLeaders = await this.orm.call(
                "ticket.dashboard",
                "get_team_leader",
                []
            );
            this.state.teamLeaders = teamLeaders;

            // Renderizar datos iniciales
            await this.renderTicketData();
        } catch (error) {
            console.error("Error loading initial data:", error);
            this.notification.add(_t("Error loading dashboard data"), {
                type: "danger",
            });
        }
    }

    get showLeaderDiv() {
        return this.state.userGroup.manager;
    }

    get showTeamDiv() {
        return this.state.userGroup.leader || this.state.userGroup.manager;
    }

    get showAssignUserDiv() {
        return this.state.userGroup.leader || this.state.userGroup.manager;
    }

    async onTeamLeaderChange(ev) {
        this.state.selectedTeamLeader = parseInt(ev.target.value) || 0;
        this.state.teams = [];
        this.state.selectedTeam = 0;
        this.state.assignUsers = [];
        this.state.selectedAssignUser = 0;

        if (this.state.selectedTeamLeader > 0) {
            try {
                const teams = await this.orm.call(
                    "ticket.dashboard",
                    "get_team",
                    [this.state.selectedTeamLeader]
                );
                this.state.teams = teams;
            } catch (error) {
                console.error("Error loading teams:", error);
            }
        }
        
        await this.renderTicketData();
    }

    async onTeamChange(ev) {
        this.state.selectedTeam = parseInt(ev.target.value) || 0;
        this.state.assignUsers = [];
        this.state.selectedAssignUser = 0;

        if (this.state.selectedTeam > 0) {
            try {
                const members = await this.orm.call(
                    "ticket.dashboard",
                    "get_team_members",
                    [this.state.selectedTeam]
                );
                this.state.assignUsers = members;
            } catch (error) {
                console.error("Error loading team members:", error);
            }
        }
        
        await this.renderTicketData();
    }

    async onAssignUserChange(ev) {
        this.state.selectedAssignUser = parseInt(ev.target.value) || 0;
        await this.renderTicketData();
    }

    async onDaysFilterChange(ev) {
        this.state.daysFilter = ev.target.value;
        this.state.showCustomDates = this.state.daysFilter === "custom";
        
        if (!this.state.showCustomDates) {
            this.state.startDate = "";
            this.state.endDate = "";
        }
        
        await this.renderTicketData();
    }

    async onStartDateChange(ev) {
        this.state.startDate = ev.target.value;
        await this.renderTicketData();
    }

    async onEndDateChange(ev) {
        this.state.endDate = ev.target.value;
        await this.renderTicketData();
    }

    async renderTicketData() {
        try {
            // Obtener datos de contadores
            const counterData = await this.orm.call(
                "ticket.dashboard",
                "get_ticket_counter_data",
                [
                    this.state.selectedTeamLeader,
                    this.state.selectedTeam,
                    this.state.selectedAssignUser,
                    this.state.daysFilter,
                    this.state.startDate,
                    this.state.endDate,
                ]
            );
            this.state.ticketCountData = counterData;

            // Obtener datos de tabla
            const tableData = await this.orm.call(
                "ticket.dashboard",
                "get_ticket_table_data",
                [
                    this.state.selectedTeamLeader,
                    this.state.selectedTeam,
                    this.state.selectedAssignUser,
                    this.state.daysFilter,
                    this.state.startDate,
                    this.state.endDate,
                ]
            );
            this.state.ticketTableData = tableData;
        } catch (error) {
            console.error("Error rendering ticket data:", error);
            this.notification.add(_t("Error loading ticket data"), {
                type: "danger",
            });
        }
    }

    async onWhatsappClick(ev) {
        const button = ev.currentTarget;
        const partnerId = parseInt(button.dataset.partnerId);
        const mobile = button.dataset.mobile;

        this.state.selectedPartnerId = partnerId;
        this.state.selectedMobile = mobile;
        this.state.showWhatsappModal = true;
    }

    async onPartnerChange(ev) {
        const partnerId = parseInt(ev.target.value);
        
        try {
            const result = await this.orm.call(
                "ticket.dashboard",
                "get_mobile_no",
                [partnerId]
            );
            const data = JSON.parse(result);
            this.state.selectedMobile = data.mobile || "";
        } catch (error) {
            console.error("Error loading mobile:", error);
            this.state.selectedMobile = "";
        }
    }

    async onSendWhatsapp(ev) {
        ev.preventDefault();
        
        const partnerId = this.state.selectedPartnerId;
        const mobile = this.state.selectedMobile;
        const message = this.rootRef.el?.querySelector("#whatsapp_message")?.value;

        if (!mobile || !message) {
            this.notification.add(_t("Please fill mobile number and message"), {
                type: "warning",
            });
            return;
        }

        try {
            const result = await this.orm.call(
                "ticket.dashboard",
                "send_by_whatsapp",
                [partnerId, mobile, message]
            );
            const data = JSON.parse(result);

            if (data.msg) {
                this.notification.add(data.msg, {
                    type: "danger",
                });
            } else if (data.url) {
                window.open(data.url, "_blank");
                this.state.showWhatsappModal = false;
            }
        } catch (error) {
            console.error("Error sending WhatsApp:", error);
            this.notification.add(_t("Error sending WhatsApp message"), {
                type: "danger",
            });
        }
    }

    async onTileClick(ev) {
        const resIds = ev.currentTarget.dataset.res_ids;
        
        if (!resIds) {
            return;
        }

        const ticketIds = resIds.split(",").map(Number);

        try {
            const viewData = await this.orm.call(
                "ir.model.data",
                "xmlid_to_res_model_res_id",
                ["sh_all_in_one_helpdesk.sh_helpdesk_ticket_form_view"]
            );

            this.action.doAction({
                name: _t("Tickets"),
                type: "ir.actions.act_window",
                res_model: "sh.helpdesk.ticket",
                view_mode: "list,kanban,form",
                views: [
                    [false, "list"],
                    [false, "kanban"],
                    [viewData[1], "form"],
                ],
                domain: [
                    ["id", "in", ticketIds],
                    "|",
                    ["active", "=", false],
                    ["active", "=", true],
                ],
                target: "current",
            });
        } catch (error) {
            console.error("Error opening tickets:", error);
            this.notification.add(_t("Error opening tickets"), {
                type: "danger",
            });
        }
    }

    closeWhatsappModal() {
        this.state.showWhatsappModal = false;
        this.state.selectedPartnerId = null;
        this.state.selectedMobile = "";
    }
}

registry.category("actions").add("ticket_dashboard.dashboard", TicketDashboardView);