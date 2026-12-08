"""
Bank Clearance: let the Reference No and Reference Date on each row be
corrected to what the bank statement shows, alongside the clearance date.

When Update Clearance Date is clicked, every row whose reference or date
differs from its voucher's is written back to that voucher (Payment Entry
reference_no / reference_date, Journal Entry cheque_no / cheque_date), its
remarks are rebuilt (they quote both and are copied onto the ledger), and the
voucher is reposted through ERPNext's Repost Accounting Ledger so the GL /
Payment Ledger remarks follow.

The references are updated before ERPNext's own clearance step, so its
"Clearance Date can't be before the Reference Date" check sees the new date.

Reposting is never switched on here: if Payment Entry / Journal Entry are not
in Accounts Settings > Repost Allowed Types, nothing is changed and the user
is told to ask for it to be enabled.
"""

import frappe
from frappe import _
from frappe.utils import formatdate, get_link_to_form, getdate

from erpnext.accounts.doctype.repost_accounting_ledger.repost_accounting_ledger import (
    get_allowed_types_from_settings,
)

# Voucher type -> {row field: voucher field}. Paid Purchase Invoices (bill_no
# is the supplier's invoice number) and POS Sales Invoices also list here but
# are not bank references this tool should rewrite.
REFERENCE_FIELDS = {
    "Payment Entry": {"cheque_number": "reference_no", "cheque_date": "reference_date"},
    "Journal Entry": {"cheque_number": "cheque_no", "cheque_date": "cheque_date"},
}

# Row field -> hidden field holding the value as loaded
ORIGINAL_FIELDS = {
    "cheque_number": "custom_original_reference_no",
    "cheque_date": "custom_original_reference_date",
}

LABELS = {
    "cheque_number": "Reference No",
    "cheque_date": "Reference Date",
}


def _normalise(fieldname, value):
    if fieldname == "cheque_date":
        return str(getdate(value)) if value else None
    return (value or "").strip() or None


def _display(fieldname, value):
    if not value:
        return "-"
    return formatdate(value) if fieldname == "cheque_date" else value


class BankClearanceMixin:
    """Mixed in ahead of ERPNext's BankClearance (hooks.extend_doctype_class)."""

    @frappe.whitelist()
    def get_payment_entries(self):
        super().get_payment_entries()
        # What the voucher held when loaded, so the form can tell which
        # references the user has changed.
        for row in self.payment_entries:
            for fieldname, original in ORIGINAL_FIELDS.items():
                row.set(original, row.get(fieldname))

    @frappe.whitelist()
    def update_clearance_date(self):
        changed = self.update_reference_details()
        if changed and not self.include_reconciled_entries and not any(
            row.clearance_date for row in self.payment_entries
        ):
            # Only references were corrected; ERPNext's own step would just
            # report "Clearance Date not mentioned". Reload the rows instead.
            self.get_payment_entries()
            return
        super().update_clearance_date()

    def update_reference_details(self):
        changes = self.get_reference_changes()
        if not changes:
            return False

        not_allowed = sorted({row.payment_document for row, _c in changes} - set(get_allowed_types_from_settings()))
        if not_allowed:
            frappe.throw(
                _(
                    "Reference details can't be changed because {0} can't be reposted on this site. "
                    "Ask an administrator to add {0} to Repost Allowed Types in {1}. Nothing has been changed."
                ).format(
                    frappe.bold(", ".join(_(dt) for dt in not_allowed)),
                    get_link_to_form("Accounts Settings", "Accounts Settings"),
                ),
                title=_("Reposting Not Enabled"),
            )

        updated = []
        for row, row_changes in changes:
            voucher = frappe.get_doc(row.payment_document, row.payment_entry)
            voucher.check_permission("write")
            if voucher.docstatus != 1:
                frappe.throw(
                    _("Row {0}: Only a submitted voucher's reference details can be changed.").format(row.idx),
                    title=_("Invalid Voucher"),
                )

            fields = REFERENCE_FIELDS[voucher.doctype]
            values = {fields[f]: new for f, (_old, new) in row_changes.items()}
            voucher.update(values)

            # Rebuild the remarks that quote the reference and its date; each
            # skips itself when the user wrote custom remarks.
            if voucher.doctype == "Payment Entry":
                voucher.set_remarks()
                values["remarks"] = voucher.remarks
            else:
                voucher.create_remarks()
                values["remark"] = voucher.remark
            voucher.db_set(values)

            for fieldname, (old, new) in row_changes.items():
                voucher.add_comment(
                    "Comment",
                    _("{0} changed from {1} to {2} via Bank Clearance Tool").format(
                        _(LABELS[fieldname]), _display(fieldname, old), _display(fieldname, new)
                    ),
                )
            voucher.repost_accounting_entries()
            updated.append(get_link_to_form(voucher.doctype, voucher.name))

        frappe.msgprint(
            _("Reference details updated and the ledger is being reposted in the background for: {0}").format(
                ", ".join(updated)
            ),
            title=_("Reference Details Updated"),
            indicator="green",
        )
        return True

    def get_reference_changes(self):
        """[(row, {row field: (old, new)})] for rows whose reference or date differs from the voucher's."""
        changes = []
        for row in self.payment_entries:
            fields = REFERENCE_FIELDS.get(row.payment_document)
            voucher_values = (
                frappe.db.get_value(row.payment_document, row.payment_entry, list(fields.values()), as_dict=True)
                if fields else None
            ) or {}

            row_changes = {}
            for fieldname, original_field in ORIGINAL_FIELDS.items():
                new = _normalise(fieldname, row.get(fieldname))
                if fields:
                    old = _normalise(fieldname, voucher_values.get(fields[fieldname]))
                else:
                    # Not stored anywhere this tool writes to; only a value the
                    # user typed over (vs. the one loaded) counts as a change.
                    if row.get(original_field) is None and new is None:
                        continue
                    old = _normalise(fieldname, row.get(original_field))
                if new != old:
                    row_changes[fieldname] = (old, new)

            if not row_changes:
                continue

            if not fields:
                frappe.throw(
                    _("Row {0}: Reference details can only be changed on Payment Entry and Journal Entry rows.").format(
                        row.idx
                    ),
                    title=_("Reference Not Editable"),
                )
            for fieldname, (_old, new) in row_changes.items():
                if not new:
                    frappe.throw(
                        _("Row {0}: {1} can't be blank.").format(row.idx, _(LABELS[fieldname])),
                        title=_("Missing {0}").format(_(LABELS[fieldname])),
                    )

            if "cheque_date" in row_changes:
                self.validate_reference_date(row, row_changes["cheque_date"][1])

            changes.append((row, row_changes))
        return changes

    def validate_reference_date(self, row, reference_date):
        """A cleared voucher can't have its reference dated after it cleared."""
        clearance_date = row.clearance_date or frappe.db.get_value(
            row.payment_document, row.payment_entry, "clearance_date"
        )
        if clearance_date and getdate(reference_date) > getdate(clearance_date):
            frappe.throw(
                _("Row {0}: Reference Date {1} can't be after the Clearance Date {2}.").format(
                    row.idx, formatdate(reference_date), formatdate(clearance_date)
                ),
                title=_("Invalid Reference Date"),
            )
