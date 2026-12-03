/** @odoo-module **/

import { onWillDestroy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { ListRenderer } from "@web/views/list/list_renderer";
import { listView } from "@web/views/list/list_view";

class ZooListRenderer extends ListRenderer {
    setup() {
        super.setup();
        onWillDestroy(() => this.finishColumnResize?.());
    }

    onStartResize(event) {
        const handle = event.currentTarget;
        const column = handle.closest("th");
        const neighbor = column.nextElementSibling;
        if (event.button !== 0 || !neighbor?.matches("th[data-name]")) {
            return;
        }

        this.finishColumnResize?.();
        const table = this.tableRef.el;
        const firstWidth = column.getBoundingClientRect().width;
        const nextWidth = neighbor.getBoundingClientRect().width;
        const minimumWidth = (header, width) =>
            Math.min(width, Math.max(64, parseFloat(getComputedStyle(header).minWidth) || 0));
        const minDelta = minimumWidth(column, firstWidth) - firstWidth;
        const maxDelta = nextWidth - minimumWidth(neighbor, nextWidth);
        const startX = event.clientX;
        const direction = this.isRTL ? -1 : 1;
        const index = column.cellIndex;
        const cells = Array.from(table.rows)
            .filter((row) => row.cells.length === column.parentElement.cells.length)
            .flatMap((row) => [row.cells[index], row.cells[index + 1]]);
        const listeners = new AbortController();
        const options = { signal: listeners.signal };

        this.resizing = true;
        this.keepColumnWidths = true;
        table.classList.add("o_resizing");
        handle.classList.add("bg-primary", "opacity-100");
        handle.classList.remove("bg-black-25", "opacity-50-hover");
        for (const cell of cells) {
            cell.classList.add("o_column_resizing");
        }

        const finish = () => {
            listeners.abort();
            this.finishColumnResize = null;
            this.resizing = false;
            table.classList.remove("o_resizing");
            handle.classList.remove("bg-primary", "opacity-100");
            handle.classList.add("bg-black-25", "opacity-50-hover");
            for (const cell of cells) {
                cell.classList.remove("o_column_resizing");
            }
            this.columnWidths = Array.from(table.querySelectorAll("thead th:not(.o_list_actions_header)"))
                .map((header) => header.getBoundingClientRect().width);
        };
        this.finishColumnResize = finish;

        window.addEventListener("pointermove", (move) => {
            if (move.pointerId !== event.pointerId) {
                return;
            }
            move.preventDefault();
            // Fit the same two columns into their original combined width.
            const delta = Math.max(minDelta, Math.min(maxDelta, (move.clientX - startX) * direction));
            column.style.width = column.style.maxWidth = `${firstWidth + delta}px`;
            neighbor.style.width = neighbor.style.maxWidth = `${nextWidth - delta}px`;
        }, options);
        for (const type of ["pointerup", "pointercancel", "keydown", "blur", "resize"]) {
            window.addEventListener(type, finish, options);
        }
    }
}

registry.category("views").add("zoo_resizable_list", {
    ...listView,
    Renderer: ZooListRenderer,
});
