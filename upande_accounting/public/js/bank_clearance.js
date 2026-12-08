// Bank Clearance: the Reference No and Reference Date columns can be corrected
// to what the bank shows. Changing them rewrites the reference on the Payment
// Entry / Journal Entry and reposts its ledger (upande_accounting/bank_clearance.py),
// so the user confirms those changes before they are applied.

const REFERENCE_EDITABLE = ["Payment Entry", "Journal Entry"];

// Row field -> hidden field holding the value as loaded
const REFERENCE_FIELDS = [
    { fieldname: "cheque_number", original: "custom_original_reference_no", label: __("Reference No") },
    { fieldname: "cheque_date", original: "custom_original_reference_date", label: __("Reference Date") },
];

frappe.ui.form.on("Bank Clearance", {
    refresh(frm) {
        if (!(frm.doc.payment_entries || []).length) return;

        // Replace ERPNext's button with one that confirms reference changes first
        frm.remove_custom_button(__("Update Clearance Date"));
        frm.add_custom_button(__("Update Clearance Date"), () => confirm_and_update(frm));
        frm.change_custom_button_type(__("Update Clearance Date"), null, "primary");
    },
});

function normalise(fieldname, value) {
    return fieldname === "cheque_date" ? value || "" : (value || "").trim();
}

function display(fieldname, value) {
    if (!value) return "-";
    return fieldname === "cheque_date" ? frappe.datetime.str_to_user(value) : value;
}

// [{ row, fields: [{ label, fieldname, old, new }] }] for rows the user changed
function get_reference_changes(frm) {
    return (frm.doc.payment_entries || [])
        .filter((row) => REFERENCE_EDITABLE.includes(row.payment_document))
        .map((row) => ({
            row,
            fields: REFERENCE_FIELDS.filter(
                (f) => normalise(f.fieldname, row[f.fieldname]) !== normalise(f.fieldname, row[f.original])
            ).map((f) => ({
                ...f,
                old: normalise(f.fieldname, row[f.original]),
                new: normalise(f.fieldname, row[f.fieldname]),
            })),
        }))
        .filter((change) => change.fields.length);
}

function confirm_and_update(frm) {
    const changes = get_reference_changes(frm);
    if (!changes.length) {
        update_clearance_date(frm);
        return;
    }

    const esc = frappe.utils.escape_html;
    const lines = changes
        .map(({ row, fields }) => {
            const details = fields
                .map(
                    (f) =>
                        `${esc(f.label)}: <s>${esc(display(f.fieldname, f.old))}</s> &rarr; ` +
                        `<b>${esc(display(f.fieldname, f.new))}</b>`
                )
                .join("<br>");
            return `<li>${esc(row.payment_entry)}<br>${details}</li>`;
        })
        .join("");

    frappe.confirm(
        __("These reference details will be changed on the voucher and its accounting ledger reposted:") +
            `<ul style="margin-top:8px">${lines}</ul>`,
        () => update_clearance_date(frm)
    );
}

function update_clearance_date(frm) {
    return frappe.call({
        method: "update_clearance_date",
        doc: frm.doc,
        freeze: true,
        callback: () => frm.refresh(),
    });
}
