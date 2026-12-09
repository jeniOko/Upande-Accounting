// Rate differs from reference (Buying Settings > Maintain Same Rate): banner
// on draft Purchase Orders / Receipts / Invoices whose rates differ from their
// Supplier Quotation / Purchase Order / Purchase Receipt, with the over-billed
// amount per row. Seen by everyone who opens the draft.
// Server side: upande_accounting/rate_check.py (get_rate_banner)

["Purchase Order", "Purchase Receipt", "Purchase Invoice"].forEach((doctype) => {
    frappe.ui.form.on(doctype, {
        refresh(frm) {
            show_rate_banner(frm);
        },
    });
});

function show_rate_banner(frm) {
    const clear = () => frm.layout.wrapper.find(".rate-check-banner").remove();
    if (frm.is_new() || frm.doc.docstatus !== 0) {
        clear();
        return;
    }

    frappe
        .xcall("upande_accounting.rate_check.get_rate_banner", {
            doctype: frm.doctype,
            name: frm.doc.name,
        })
        .then((banner) => {
            clear();
            if (!banner) return;

            const note = banner.note;
            $(`<div class="form-message border-bottom rate-check-banner ${banner.blocks ? "red" : "orange"}">
                    <b>${__("Rate Differs from Reference")}</b> &middot; ${note}
                    <div style="overflow-x: auto">${banner.table}</div>
                </div>`).prependTo(frm.layout.wrapper);
        });
}
