"""
Buying Settings > Maintain Same Rate Throughout Purchase Cycle, made
friendlier on Purchase Order / Purchase Receipt / Purchase Invoice:

  - A draft always saves, even when the action is Stop. The rows whose rate
    differs from their reference (Supplier Quotation / Purchase Order /
    Purchase Receipt) are shown as a table with the over-billed amount, and
    the form keeps a banner about it for everyone who opens the draft
    (get_rate_banner, public/js/rate_check.js).
  - On submit the setting applies as before: Stop blocks, Warn only warns,
    now with the same table. Allowed past a Stop:
      * Buying Settings > Role Allowed to Override Stop Action, any rows;
      * Accounts Settings > Role Allowed to Over Bill, when every differing
        row is above its reference rate (over-billing). That role also
        passes ERPNext's Over Billing Allowance check, so one role covers
        both checks for over-billing.
  - The table shows whatever the Over Billing Allowance is: it compares
    rates, not the allowance.

ERPNext's message was one line per row ("Row #1: Rate must be same as
Purchase Order: PUR-ORD-... (200500.0 / 100000.0)").
"""

import frappe
from frappe import _
from frappe.utils import flt, fmt_money, get_url_to_form

# Which reference each document checks its rates against, as ERPNext does
REFERENCES = {
    "Purchase Order": [["Supplier Quotation", "supplier_quotation", "supplier_quotation_item"]],
    "Purchase Receipt": [["Purchase Order", "purchase_order", "purchase_order_item"]],
    "Purchase Invoice": [
        ["Purchase Order", "purchase_order", "po_detail"],
        ["Purchase Receipt", "purchase_receipt", "pr_detail"],
    ],
}


class RateCheckMixin:
    """Mixed in ahead of the buying documents (hooks.extend_doctype_class)."""

    def validate_rate_with_reference_doc(self, ref_details):
        if self.get("is_internal_supplier"):
            return

        rows = get_rate_differences(self, ref_details)
        if not rows:
            return

        status = get_submit_status(rows)
        table = format_rate_table(self, rows)
        summary = rate_summary(rows)

        # The table is built from our own values (user text escaped), and
        # Frappe's sanitiser would strip its headings, footer and styling.
        options = dict(title=_("Rate Differs from Reference"), wide=True, allow_dangerous_html=True)

        if self.docstatus == 0:
            # Draft: always save; the banner keeps it visible on the form
            frappe.msgprint(
                f"<p>{_('Draft saved.')} {summary}</p>" + table + note(status.note),
                indicator="red" if status.blocks else "orange",
                **options,
            )
            return

        if status.blocks:
            frappe.throw(
                f"<p>{_('This document can not be submitted.')} {summary}</p>" + table + note(status.note),
                **options,
            )

        frappe.msgprint(f"<p>{summary}</p>" + table + note(status.note), indicator="orange", **options)


def rate_summary(rows):
    if len(rows) == 1:
        return _("1 item's rate differs from its reference document.")
    return _("{0} items' rates differ from their reference documents.").format(len(rows))


def note(text):
    return f'<p class="text-muted small" style="margin: 0">{text}</p>'


def get_submit_status(rows):
    """
    Whether the current user may submit with these rate differences, and the
    note telling them so: {"blocks": bool, "note": str}.
    """
    action, stop_role = frappe.get_cached_value(
        "Buying Settings", "Buying Settings", ["maintain_same_rate_action", "role_to_override_stop_action"]
    )
    if action != "Stop":
        return frappe._dict(blocks=False, note=_("Warning only."))

    over_bill_role = frappe.get_cached_value("Accounts Settings", "Accounts Settings", "role_allowed_to_over_bill")
    all_over_billed = all(r.over_billed > 0 for r in rows)
    roles = frappe.get_roles()

    if stop_role and stop_role in roles:
        return frappe._dict(
            blocks=False, note=_("You can submit this because you have the {0} role.").format(frappe.bold(_(stop_role)))
        )
    if all_over_billed and over_bill_role and over_bill_role in roles:
        return frappe._dict(
            blocks=False,
            note=_("You can submit this because you have the {0} role.").format(frappe.bold(_(over_bill_role))),
        )

    allowed = [r for r in (over_bill_role if all_over_billed else None, stop_role) if r]
    if allowed:
        who = _(" or ").join(frappe.bold(_(r)) for r in dict.fromkeys(allowed))
        return frappe._dict(
            blocks=True,
            note=_("Only a user with the {0} role can submit this until the rates match.").format(who),
        )
    return frappe._dict(blocks=True, note=_("Submission will be blocked until the rates match."))


def get_rate_differences(doc, ref_details):
    """Rows whose rate differs from their reference row's, as ERPNext compares them."""
    rows = []
    for ref_doctype, ref_name_field, ref_row_field in ref_details:
        ref_rows = [d.get(ref_row_field) for d in doc.get("items") if d.get(ref_row_field)]
        if not ref_rows:
            continue
        ref_rates = dict(
            frappe.get_all(
                ref_doctype + " Item", filters={"name": ("in", ref_rows)}, fields=["name", "rate"], as_list=1
            )
        )
        for d in doc.get("items"):
            if not d.get(ref_row_field) or d.get(ref_row_field) not in ref_rates:
                continue
            ref_rate = flt(ref_rates[d.get(ref_row_field)])
            if abs(flt(flt(d.rate) - ref_rate, d.precision("rate"))) < 0.01:
                continue
            rows.append(
                frappe._dict(
                    idx=d.idx,
                    item_code=d.item_code,
                    item_name=d.get("item_name"),
                    ref_doctype=ref_doctype,
                    ref_name=d.get(ref_name_field),
                    ref_rate=ref_rate,
                    rate=flt(d.rate),
                    qty=flt(d.qty),
                    over_billed=flt((flt(d.rate) - ref_rate) * flt(d.qty), d.precision("amount")),
                )
            )
    return sorted(rows, key=lambda r: r.idx)


def form_path(doctype, name):
    """Site-relative link to a form (get_url_to_form gives an absolute URL with the site's host name)."""
    return "/" + get_url_to_form(doctype, name).split("/", 3)[3]


def format_rate_table(doc, rows):
    currency = doc.get("currency")
    esc = frappe.utils.escape_html

    def money(value):
        return fmt_money(value, currency=currency)

    def cell(content, right=False, style=""):
        align = "text-align: right; white-space: nowrap;" if right else ""
        return f'<td style="padding: 6px 10px; vertical-align: top; {align} {style}">{content}</td>'

    def head(label, right=False):
        align = "text-align: right;" if right else "text-align: left;"
        return (
            f'<th style="padding: 6px 10px; font-weight: 600; white-space: nowrap; '
            f'border-bottom: 1px solid var(--border-color); {align}">{label}</th>'
        )

    body = []
    for r in rows:
        item = f"<b>{esc(r.item_code)}</b>"
        if r.item_name and r.item_name != r.item_code:
            item += f'<div class="text-muted small">{esc(r.item_name)}</div>'
        ref = esc(r.ref_name or "")
        if r.ref_name:
            ref = f'<a href="{esc(form_path(r.ref_doctype, r.ref_name))}" target="_blank" style="white-space: nowrap">{ref}</a>'
        ref += f'<div class="text-muted small">{_(r.ref_doctype)}</div>'
        colour = "var(--red-600)" if r.over_billed > 0 else "var(--green-600)"
        body.append(
            "<tr>"
            + cell(f'<span class="text-muted">{r.idx}</span>')
            + cell(item)
            + cell(ref)
            + cell(money(r.ref_rate), right=True)
            + cell(money(r.rate), right=True)
            + cell(frappe.format(r.qty, {"fieldtype": "Float"}), right=True)
            + cell(f"<b>{money(r.over_billed)}</b>", right=True, style=f"color: {colour};")
            + "</tr>"
        )

    total = sum(r.over_billed for r in rows)
    total_row = (
        '<tr style="border-top: 1px solid var(--border-color);">'
        + f'<td colspan="6" style="padding: 6px 10px; text-align: right; font-weight: 600;">{_("Total Over-billed")}</td>'
        + cell(f"<b>{money(total)}</b>", right=True)
        + "</tr>"
    )

    return (
        '<div style="overflow-x: auto; margin: 8px 0 12px;">'
        '<table style="width: 100%; border-collapse: collapse; font-size: var(--text-sm);">'
        "<thead><tr>"
        + head("#")
        + head(_("Item"))
        + head(_("Reference"))
        + head(_("Reference Rate"), right=True)
        + head(_("Rate"), right=True)
        + head(_("Qty"), right=True)
        + head(_("Over-billed"), right=True)
        + "</tr></thead>"
        + f"<tbody>{''.join(body)}{total_row}</tbody>"
        + "</table></div>"
    )


@frappe.whitelist()
def get_rate_banner(doctype: str, name: str):
    """For the form banner on a saved draft: the rate table, or nothing."""
    if doctype not in REFERENCES:
        return None
    doc = frappe.get_doc(doctype, name)
    doc.check_permission("read")
    if doc.docstatus != 0 or doc.get("is_internal_supplier") or doc.get("is_return"):
        return None
    if not frappe.db.get_single_value("Buying Settings", "maintain_same_rate"):
        return None

    rows = get_rate_differences(doc, REFERENCES[doctype])
    if not rows:
        return None
    status = get_submit_status(rows)
    return {"table": format_rate_table(doc, rows), "blocks": status.blocks, "note": status.note}
