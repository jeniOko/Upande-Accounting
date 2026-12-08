// Over-budget banner on draft Material Requests, Purchase Orders, Purchase
// Invoices, Journal Entries and Expense Claims. Worked out afresh every time
// the form loads (upande_accounting/budget_alert.py: get_budget_banner), so
// everyone who opens the draft sees it, workflow reviewers and approvers too.

["Material Request", "Purchase Order", "Purchase Invoice", "Journal Entry", "Expense Claim"].forEach(
    (doctype) => {
        frappe.ui.form.on(doctype, {
            refresh(frm) {
                show_budget_banner(frm);
            },
        });
    }
);

function show_budget_banner(frm) {
    if (frm.is_new() || frm.doc.docstatus !== 0) {
        clear_budget_banner(frm);
        return;
    }

    frappe
        .xcall("upande_accounting.budget_alert.get_budget_banner", {
            doctype: frm.doctype,
            name: frm.doc.name,
        })
        .then((alerts) => {
            clear_budget_banner(frm);
            if (!alerts || !alerts.length) return;

            const blocks = alerts.some((a) => a.action === "Stop");
            const items = alerts
                .map((a) => {
                    const note = a.action === "Stop" ? __("Stop") : __("Warning only");
                    return `<li>${a.message} <b>(${note})</b></li>`;
                })
                .join("");

            // Its own block at the top of the form (not set_intro, which other
            // scripts share), styled like Frappe's form messages, no close button
            $(`<div class="form-message border-bottom budget-alert-banner ${blocks ? "red" : "orange"}">
                    <b>${__("Over Budget")}</b>
                    <ul style="margin: 4px 0 0; padding-left: 18px;">${items}</ul>
                </div>`).prependTo(frm.layout.wrapper);
        });
}

function clear_budget_banner(frm) {
    frm.layout.wrapper.find(".budget-alert-banner").remove();
}
