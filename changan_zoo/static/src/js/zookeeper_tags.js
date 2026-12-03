/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import {
    Many2ManyTagsFieldColorEditable,
    many2ManyTagsFieldColorEditable,
} from "@web/views/fields/many2many_tags/many2many_tags_field";

class ZookeeperTags extends Many2ManyTagsFieldColorEditable {
    setup() {
        super.setup();
        this.action = useService("action");
    }

    async onBadgeClick(ev, record) {
        ev.stopPropagation();
        if (!record.resId) {
            return;
        }

        const action = await this.orm.call(this.relation, "get_formview_action", [[record.resId]], {
            context: { form_view_ref: "changan_zoo.view_zoo_zookeeper_form" },
        });
        await this.action.doAction(action);
    }
}

registry.category("fields").add("zoo_zookeeper_tags", {
    ...many2ManyTagsFieldColorEditable,
    component: ZookeeperTags,
    additionalClasses: ["o_field_many2many_tags"],
});
