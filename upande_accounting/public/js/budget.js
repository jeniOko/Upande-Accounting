// Budget: also offer Asset accounts (e.g. Fixed Asset / Capital Work in
// Progress for a capital expenditure budget). Runs after ERPNext's own
// onload, which limits the list to Income / Expense.
// Server side: upande_accounting/budget_account.py

frappe.ui.form.on("Budget", {
    onload(frm) {
        frm.set_query("account", () => ({
            filters: {
                is_group: 0,
                company: frm.doc.company,
                root_type: ["in", ["Income", "Expense", "Asset"]],
            },
        }));
    },
});
