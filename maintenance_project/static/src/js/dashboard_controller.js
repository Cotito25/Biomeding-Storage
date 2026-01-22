/** @odoo-module **/

import { Component, useState, onMounted, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { Many2XAutocomplete } from "@web/views/fields/relational_utils";
import { session } from "@web/session";

document.addEventListener("click", function(event) {
    var cell = event.target.closest(".mantenimiento-clickable");
    if (cell) {
        var mantenimientoId = cell.getAttribute("data-id");
        if (mantenimientoId) {
            window.open(`/web#id=${mantenimientoId}&model=maintenance.request&view_type=form`, '_blank');
        }
    }
});

function setMergedCellBorder(worksheet, range, borderStyle = 'thin', color = { argb: 'FF000000' }) {
    const [start, end] = range.split(':');
    const startCell = worksheet.getCell(start);
    const endCell = worksheet.getCell(end);

    const startCol = startCell.col;
    const startRow = startCell.row;
    const endCol = endCell.col;
    const endRow = endCell.row;

    for (let row = startRow; row <= endRow; row++) {
        for (let col = startCol; col <= endCol; col++) {
            const cell = worksheet.getRow(row).getCell(col);
            cell.border = {
                top: row === startRow ? { style: borderStyle, color } : undefined,
                bottom: row === endRow ? { style: borderStyle, color } : undefined,
                left: col === startCol ? { style: borderStyle, color } : undefined,
                right: col === endCol ? { style: borderStyle, color } : undefined,
            };
        }
    }
}

class Cronogram extends Component {
    static components = { Many2XAutocomplete };
    static template = "maintenance_project.dashboard_cronogram_template";

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        
        // ✅ Usar session en lugar de user service
        this.userId = session.user_id;
        this.userName = session.name;
        this.userContext = session.user_context;
        
        this.state = useState({
            mantenimientoData: [],
            clientes: [],
            responsables: [],
            equipos: [],
            serialSearch: '',
            selectedCliente: null,
            selectedResponsable: this.userId, // ✅ Usar session.user_id
            selectedEquipo: null,
            selectedYear: new Date().getFullYear().toString(),
            indicadores: [],
            currentYear: new Date().getFullYear(), 
            startDate: null,
            endDate: null,
        });

        onWillStart(async () => {
            await this.fetchMantenimientoData();
            await this.fetchMantenimientoIndicators();
        });

        onMounted(() => {
            this.renderMantenimientoChart();
        });
    }

    get many2XAutocompletePropsDepartamento() {
        const selected = this.state.equipos.find(e => e.id === this.state.selectedEquipo);
        return {
            resModel: "maintenance.team",
            value: selected ? selected.name : '',
            fieldString: _t("Select a Department"),
            getDomain: (search) => [['name', 'ilike', search]],
            update: this.updateDepartamento.bind(this),
            placeholder: _t("Select a Department..."),
            activeActions: {
                load_more: false
            },
            noSearchMore: true,
        };
    }

    get many2XAutocompletePropsResponsable() {
        const selected = this.state.responsables.find(r => r.id === this.state.selectedResponsable);
        return {
            resModel: "res.users",
            value: selected ? selected.name : '',
            fieldString: _t("Select a Responsable"),
            getDomain: (search) => [['name', 'ilike', search]],
            update: this.updateResponsable.bind(this),
            placeholder: _t("Select a Responsable..."),
            activeActions: {
                load_more: false
            },
            noSearchMore: true,
        };
    }

    get many2XAutocompletePropsCliente() {
        const selected = this.state.clientes.find(c => c.id === this.state.selectedCliente);
        return {
            resModel: "res.partner",
            value: selected ? selected.name : '',
            fieldString: _t("Select a Cliente"),
            getDomain: (search) => [
                ['name', 'ilike', search],
                ['is_company', '=', true],
            ],
            update: this.updateCliente.bind(this),
            placeholder: _t("Select a Cliente..."),
            activeActions: {
                load_more: false,
            },
            noSearchMore: true,
        };
    }

    updateDepartamento(selectedEquipo) {
        if (selectedEquipo && selectedEquipo.length > 0) {
            const equipoWithId = this.state.equipos.find(dep => dep.id === selectedEquipo[0].id);
            this.state.selectedEquipo = equipoWithId ? equipoWithId.id : null;
        } else {
            this.state.selectedEquipo = null;
        }
        this.fetchMantenimientoData(); 
        this.fetchMantenimientoIndicators();
        this.renderMantenimientoChart();
    }
    
    updateCliente(selectedCliente) {
        if (selectedCliente && selectedCliente.length > 0) {
            this.state.selectedCliente = selectedCliente[0].id;
        } else {
            this.state.selectedCliente = null;
        }
        this.fetchMantenimientoData(); 
        this.fetchMantenimientoIndicators(); 
        this.renderMantenimientoChart();
    }
    
    updateResponsable(selectedResponsable) {
        if (selectedResponsable) {
            this.state.selectedResponsable = selectedResponsable[0].id;
        } else {
            this.state.selectedResponsable = null;
        }
        this.fetchMantenimientoData();
        this.fetchMantenimientoIndicators();  
        this.renderMantenimientoChart();
    }
    
    updateYear(event) {
        const year = event.target.value;
        this.state.selectedYear = year;
        this.currentYear = parseInt(year);
    
        if (year) {
            this.fetchMantenimientoData();
            this.fetchMantenimientoIndicators();
            this.renderMantenimientoChart();
        }
    }
    
    onStartDateChange(ev) {
        this.state.startDate = ev.target.value;
        this.fetchMantenimientoData();
        this.fetchMantenimientoIndicators();
    }
    
    onEndDateChange(ev) {
        this.state.endDate = ev.target.value;
        this.fetchMantenimientoData();
        this.fetchMantenimientoIndicators();
    }
    
    async clearFilters() {
        this.state.serialSearch = '';
        this.state.selectedCliente = null;
        this.state.selectedResponsable = null;
        this.state.selectedEquipo = null;

        const currentYear = new Date().getFullYear();
        this.state.selectedYear = currentYear.toString();
        this.state.startDate = null;
        this.state.endDate = null;

        const startDateInput = document.getElementById('startDate');
        const endDateInput = document.getElementById('endDate');
        if (startDateInput) startDateInput.value = '';
        if (endDateInput) endDateInput.value = '';

        await this.fetchMantenimientoData();
        await this.fetchMantenimientoIndicators();
        this.renderMantenimientoChart();
    }

    async fetchMantenimientoData() {
        try {
            const year = this.state.selectedYear || null;  
            const result = await this.orm.call(
                'maintenance.dashboard',
                'get_mantenimientos',
                [
                    this.state.selectedCliente || null,
                    this.state.selectedResponsable || null,
                    this.state.serialSearch || '',
                    this.state.selectedEquipo || null,
                    year,
                    this.state.startDate || null,
                    this.state.endDate || null     
                ]
            );

            this.state.mantenimientoData = result.mantenimientos;
            this.state.clientes = result.clientes;
            this.state.responsables = result.responsables;
            this.state.equipos = result.teams;
            this.state.isAdmin = result.is_admin;  
        } catch (error) {
            console.error("Error al obtener datos de mantenimiento:", error);
            this.notification.add(_t("Error al cargar los datos de mantenimiento"), {
                type: "danger",
            });
        }
    }

    async fetchMantenimientoIndicators() {
        try {
            const year = this.state.selectedYear || null;  
            const result = await this.orm.call(
                'maintenance.dashboard', 
                'get_mantenimiento_indicators', 
                [
                    this.state.selectedCliente || null,
                    this.state.selectedResponsable || this.userId, // ✅ Usar this.userId
                    this.state.serialSearch || '',
                    this.state.selectedEquipo || null,
                    year,
                    this.state.startDate || null,
                    this.state.endDate || null
                ]
            );

            if (result && result.completados !== undefined && 
                result.atrasados !== undefined && 
                result.programados !== undefined) {

                const total = result.completados + result.atrasados + result.programados;

                const completadosPercentage = total > 0 ? ((result.completados / total) * 100).toFixed(2) : 0;
                const atrasadosPercentage = total > 0 ? ((result.atrasados / total) * 100).toFixed(2) : 0;
                const programadosPercentage = total > 0 ? ((result.programados / total) * 100).toFixed(2) : 0;

                this.state.indicadores = {
                    completados: result.completados,
                    atrasados: result.atrasados,
                    programados: result.programados,
                    completados_percentage: completadosPercentage,
                    atrasados_percentage: atrasadosPercentage,
                    programados_percentage: programadosPercentage
                };
            } else {
                console.error("Indicadores de mantenimiento no válidos:", result);
            }

            this.renderMantenimientoChart();
        } catch (error) {
            console.error("Error al obtener indicadores de mantenimiento:", error);
            this.notification.add(_t("Error al cargar los indicadores"), {
                type: "danger",
            });
        }
    }

    onSerialInputChange(event) {
        this.state.serialSearch = event.target.value;
        this.fetchMantenimientoData();
        this.fetchMantenimientoIndicators();
        this.renderMantenimientoChart();   
    }

    renderMantenimientoChart() {
        const oldCanvas = document.getElementById('mantenimientosChart');
        if (oldCanvas) {
            const newCanvas = document.createElement('canvas');
            newCanvas.id = 'mantenimientosChart';
            oldCanvas.parentNode.replaceChild(newCanvas, oldCanvas);
        }

        const canvas = document.getElementById('mantenimientosChart');
        if (!canvas) return;

        const ctx = canvas.getContext('2d');

        if (this.mantenimientosChart) {
            this.mantenimientosChart.destroy();
            this.mantenimientosChart = null;
        }

        const { completados, atrasados, programados } = this.state.indicadores;
        const total = completados + atrasados + programados;

        if (total === 0) return;

        this.mantenimientosChart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['Completados', 'Atrasados', 'Programados'],
                datasets: [{
                    data: [completados, atrasados, programados],
                    backgroundColor: ['#4caf50', '#ff9800', '#2f21f3ff'],
                    hoverOffset: 4
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { position: 'top' },
                }
            }
        });
    }

    async loadImageAsBase64(url) {
        const response = await fetch(url);
        const blob = await response.blob();

        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onloadend = () => resolve(reader.result.split(',')[1]);
            reader.onerror = reject;
            reader.readAsDataURL(blob);
        });
    }

    async exportToExcel() {
        let workbook = new ExcelJS.Workbook();
        let table = document.querySelector(".custom-cronograma-table");
        let worksheet = workbook.addWorksheet("Cronograma");
        const base64Image = await this.loadImageAsBase64('/maintenance_project/static/img/logoexcel.png');
        const imageId = workbook.addImage({
            base64: base64Image,
            extension: 'png',
        });

        worksheet.addImage(imageId, {
            tl: { col: 0.8, row: 0 },
            ext: { width: 130, height: 80 },
            editAs: 'oneCell'
        });
        worksheet.mergeCells('A1:A4');
        let leftTitleCell = worksheet.getCell('A1');
        leftTitleCell.value = '';
        leftTitleCell.alignment = { horizontal: 'center', vertical: 'middle' };
        leftTitleCell.font = { bold: true, size: 16, color: { argb: '000000' } };
        leftTitleCell.fill = {
            type: 'pattern',
            pattern: 'solid',
            fgColor: { argb: 'FFFFFF' }
        };
        setMergedCellBorder(worksheet, 'A1:A4', 'medium');

        worksheet.mergeCells('B1:AP4');
        let mainTitleCell = worksheet.getCell('B1');
        mainTitleCell.value = 'CRONOGRAMA DE MANTENIMIENTO PREVENTIVO DE EQUIPOS MEDICOS - GESTIÓN 2025 ';
        mainTitleCell.alignment = { horizontal: 'center', vertical: 'middle' };
        mainTitleCell.font = { bold: true, size: 16, color: { argb: '000000' } };
        mainTitleCell.fill = {
            type: 'pattern',
            pattern: 'solid',
            fgColor: { argb: 'FFFFFF' }
        };

        setMergedCellBorder(worksheet, 'B1:AP4', 'medium');
        const rightSectionContent = [
            'Cod.: QQM-CR-SPT-01-00',
            'Rev. 00',
            'Fecha: 27.03.2025',
            ' Pág.: 1 de 1',
        ];

        rightSectionContent.forEach((text, index) => {
            const row = index + 1;
            worksheet.mergeCells(`AQ${row}:AZ${row}`);
            let cell = worksheet.getCell(`AQ${row}`);
            cell.value = text;
            cell.alignment = {
                horizontal: 'left',
                vertical: 'middle',
                indent: 2
            };
            cell.font = { bold: true, size: 12, color: { argb: '000000' } };
            cell.fill = {
                type: 'pattern',
                pattern: 'solid',
                fgColor: { argb: 'FFFFFF' }
            };

            setMergedCellBorder(worksheet, `AQ${row}:AZ${row}`, 'medium');
        });

        let headerRow1 = worksheet.getRow(5);
        headerRow1.height = 20;

        let meses = [
            "ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO",
            "JULIO", "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"
        ];

        let starrtRow = 7;
        let dataRowCount = table.querySelectorAll("tbody tr").length;
        let lastRowIndex = starrtRow + dataRowCount - 1;

        let colIndex = 5;
        meses.forEach((mes) => {
            worksheet.mergeCells(5, colIndex, 5, colIndex + 3);
            let cell = headerRow1.getCell(colIndex);
            cell.value = mes;
            cell.alignment = { horizontal: "center", vertical: "middle" };
            cell.font = { bold: true };
            cell.fill = {
                type: "pattern",
                pattern: "solid",
                fgColor: { argb: "ffffff" },
            };
            const startCell = worksheet.getCell(5, colIndex).address;
            const endCell = worksheet.getCell(lastRowIndex, colIndex + 3).address;
            const range = `${startCell}:${endCell}`;

            setMergedCellBorder(worksheet, range, 'medium');

            colIndex += 4;
        });

        let headerRow2 = worksheet.getRow(6);
        const headerTitles = ["Hospital", "Equipo", "Serial","Frecuencia"];
        for (let i = 0; i < headerTitles.length; i++) {
            let cell = headerRow2.getCell(i + 1);
            cell.value = headerTitles[i];
            cell.alignment = { horizontal: "center" };
            cell.fill = {
                type: "pattern",
                pattern: "solid",
                fgColor: { argb: "13448c" },
            };
            cell.font = {
                bold: true,
                color: { argb: "FFFFFF" }
            };
        }

        for (let i = 1; i <= 48; i++) {
            let cell = headerRow2.getCell(i + 4);
            cell.value = (i % 4 === 0) ? 4 : i % 4;
            cell.alignment = { horizontal: "center" };
            cell.fill = {
                type: "pattern",
                pattern: "solid",
                fgColor: { argb: "13448c" },
            };
            cell.font = {
                bold: true,
                color: { argb: "FFFFFF" }
            };
        }
        const selected = this.state.clientes.find(c => c.id === this.state.selectedCliente);
        const nombreCliente = selected ? selected.name : "Cliente no seleccionado";

        worksheet.mergeCells('A5:D5');
        worksheet.getCell('A5').value = nombreCliente;
        worksheet.getCell('A5').alignment = { horizontal: 'center', vertical: 'middle' };
        worksheet.getCell('A5').font = { bold: true };

        let startRow = 7;
        let rows = table.querySelectorAll("tbody tr");
        for (let r = 0; r < rows.length; r++) {
            let excelRow = worksheet.getRow(startRow + r);
            let cells = rows[r].cells;

            for (let c = 0; c < cells.length; c++) {
                let cell = cells[c];
                let text = cell.innerText.trim();
                let bgColor = window.getComputedStyle(cell).backgroundColor;

                let excelCell = excelRow.getCell(c + 1);
                excelCell.value = text || "";

                if (bgColor.startsWith("rgb")) {
                    let rgb = bgColor.match(/\d+/g);
                    if (rgb) {
                        let hexColor = this.rgbToHex(parseInt(rgb[0]), parseInt(rgb[1]), parseInt(rgb[2]));
                        if (hexColor !== "000000" && hexColor !== "FFFFFF") {
                            excelCell.fill = {
                                type: "pattern",
                                pattern: "solid",
                                fgColor: { argb: hexColor },
                            };
                        }
                    }
                }

                excelCell.border = {
                    top: { style: "thin" },
                    left: { style: "thin" },
                    bottom: { style: "thin" },
                    right: { style: "thin" },
                };
            }
        }
        const totalColss = rows[0]?.cells.length || 0;
        const firstDataColl = 5;
        const lastDataColl = totalColss;
        const firstRoww = 5;
        const lastRoww = startRow + rows.length - 1;
        for (let row = firstRoww; row <= lastRoww; row++) {
            for (let col = firstDataColl; col <= lastDataColl; col++) {
                let cell = worksheet.getRow(row).getCell(col);

                let border = {};

                if (row === firstRoww) border.top = { style: 'medium' };
                if (row === lastRoww) border.bottom = { style: 'medium' };
                if (col === firstDataColl) border.left = { style: 'medium' };
                if (col === lastDataColl) border.right = { style: 'medium' };

                if ((col - firstDataColl) % 4 === 0) {
                    border.left = { style: 'medium' };
                }
                if ((col - firstDataColl + 1) % 4 === 0) {
                    border.right = { style: 'medium' };
                }

                const existingBorder = cell.border || {};
                cell.border = {
                    top: border.top || existingBorder.top,
                    bottom: border.bottom || existingBorder.bottom,
                    left: border.left || existingBorder.left,
                    right: border.right || existingBorder.right,
                };
            }
        }
        const totalCols = rows[0]?.cells.length || 0;
        const firstDataCol = 4;
        const lastDataCol = totalCols;
        const firstRow = 5;
        const lastRow = startRow + rows.length - 1;

        for (let row = firstRow; row <= lastRow; row++) {
            for (let col = firstDataCol; col <= lastDataCol; col++) {
                let cell = worksheet.getRow(row).getCell(col);
                let border = {};
                if (row === firstRow) border.top = { style: 'medium' };
                if (row === lastRow) border.bottom = { style: 'medium' };
                if (col === firstDataCol) border.left = { style: 'medium' };
                if (col === lastDataCol) border.right = { style: 'medium' };
                const existingBorder = cell.border || {};
                cell.border = {
                    top: border.top || existingBorder.top,
                    bottom: border.bottom || existingBorder.bottom,
                    left: border.left || existingBorder.left,
                    right: border.right || existingBorder.right,
                };
            }
        }
        for (let col = 5; col <= 52; col++) {
            worksheet.getColumn(col).width = 3;
        }
        const footerStartRow = lastRow + 5;

        const semanasTexto = [
            "Semana 1: Día 1 - 7",
            "Semana 2: Día 8 - 15",
            "Semana 3: Día 16 - 23",
            "Semana 4: Día 24 - 31",
        ];

        semanasTexto.forEach((texto, index) => {
            const row = worksheet.getRow(footerStartRow + index);
            const cellA = row.getCell(1);
            const cellB = row.getCell(2);
            cellA.value = texto;
            cellB.value = "";
            cellA.font = { bold: true };
            row.commit();
        });

        const firmaStart = footerStartRow + semanasTexto.length + 2;

        worksheet.getRow(firmaStart).getCell(1).value = "Entregado Por :";
        worksheet.getRow(firmaStart).getCell(1).font = { bold: true };

        worksheet.getRow(firmaStart).getCell(2).value = "Recibido Por :";
        worksheet.getRow(firmaStart).getCell(2).font = { bold: true };

        const labels = ["Firma :", "Nombre :", "Fechas :"];

        labels.forEach((label, i) => {
            const row = worksheet.getRow(firmaStart + 1 + i);
            const entregadoCell = row.getCell(1);
            entregadoCell.value = label;
            entregadoCell.font = { bold: true };

            const recibidoCell = row.getCell(2);
            recibidoCell.value = label;
            recibidoCell.font = { bold: true };

            row.commit();
        });

        worksheet.getColumn(1).width = 40;
        worksheet.getColumn(2).width = 20;
        worksheet.getColumn(3).width = 20;
        worksheet.getColumn(4).width = 10;
        
        let buffer = await workbook.xlsx.writeBuffer();
        let blob = new Blob([buffer], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
        let link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = "Cronograma.xlsx";
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    }

    async exportResumenPorTecnico() {
        const resumen = {};
    
        this.state.mantenimientoData.forEach(equipo => {
            const tecnico = equipo.user_id || 'Sin Técnico';
    
            equipo.mantenimientos.forEach(mantenimiento => {
                if (!resumen[tecnico]) {
                    resumen[tecnico] = {
                        completado: 0,
                        atrasado: 0,
                        programado: 0,
                    };
                }
    
                if (mantenimiento.atrasado) {
                    resumen[tecnico].atrasado += 1;
                } else if (mantenimiento.estado) {
                    resumen[tecnico].completado += 1;
                } else {
                    resumen[tecnico].programado += 1;
                }
            });
        });
    
        const data = [['Técnico', 'Completado', 'Atrasado', 'Programado','Total']];
        for (const [tecnico, counts] of Object.entries(resumen)) {
            const total = counts.completado + counts.atrasado + counts.programado;
            data.push([
                tecnico,
                counts.completado,
                counts.atrasado,
                counts.programado,
                total,
            ]);
        }
    
        const ws = XLSX.utils.aoa_to_sheet(data);
        const wb = XLSX.utils.book_new();
        XLSX.utils.book_append_sheet(wb, ws, 'Resumen por Técnico');
        XLSX.writeFile(wb, 'resumen_mantenimientos_tecnico.xlsx');
    }
    
    rgbToHex(r, g, b) {
        return ((1 << 24) | (r << 16) | (g << 8) | b).toString(16).slice(1).toUpperCase();
    }
}

registry.category("actions").add("custom_cronogram", Cronogram);
export default Cronogram;