/** @odoo-module */

import { registry } from "@web/core/registry";
import { Component, useState, onWillStart, onWillDestroy } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

function formatDuration(duration) {
    const seconds = Math.floor(duration / 1000);
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const remainingSeconds = seconds % 60;

    const formattedHours = String(hours).padStart(2, '0');
    const formattedMinutes = String(minutes).padStart(2, '0');
    const formattedSeconds = String(remainingSeconds).padStart(2, '0');

    return `${formattedHours}:${formattedMinutes}:${formattedSeconds}`;
}

class ChangeLine extends Component {
    static template = "account.ResequenceChangeLine";
    static props = ["changeLine", "ordering"];
}

class TimeCounter extends Component {
    static template = "web.TaskTimeCounter";
    static components = { ChangeLine };

    setup() {
        this.orm = useService('orm');
        this.actionService = useService("action");

        this.state = useState({
            duration: this.props.value !== undefined 
                ? this.props.value 
                : this.props.record.data.duration || 0,
        });

        this.timer = null;

        onWillStart(async () => {
            const sh_id = this._getRecordId();
            
            if (sh_id) {
                try {
                    const result = await this.orm.call(
                        'sh.helpdesk.ticket', 
                        'get_duration', 
                        [sh_id]
                    );
                    this.state.duration += result;
                } catch (error) {
                    console.error("Error al obtener duración:", error);
                }
            }

            if (this.props.record.data.start_time) {
                this._runTimer();
            }
        });

        onWillDestroy(() => {
            if (this.timer) {
                clearTimeout(this.timer);
                this.timer = null;
            }
        });
    }

    _getRecordId() {
        // Obtener ID del registro de forma más limpia
        if (this.props.record.resId) {
            return this.props.record.resId;
        }
        
        const recordId = this.props.record.data.id;
        if (typeof recordId === 'number') {
            return recordId;
        }
        
        // Para IDs virtuales (NewRecord), retornar null
        return null;
    }

    get sh_duration() {
        if (this.state.duration) {
            return formatDuration(this.state.duration);
        }
        return "00:00:00";
    }

    _runTimer() {
        if (this.timer) {
            clearTimeout(this.timer);
        }
        
        this.timer = setTimeout(() => {
            if (this.props.record.data.start_time) {
                this.state.duration += 1000;
                this._runTimer();
            }
        }, 1000);
    }
}

registry.category("fields").add("task_time_counter", {
    component: TimeCounter,
});