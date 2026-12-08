"""
Budget check on every save of a draft.

ERPNext only checks budgets when a document is submitted (Material Request /
Purchase Order after submit, Purchase Invoice / Journal Entry / Expense Claim
when their ledger is posted), so the approver who submits is the first to
find out. This runs the same check on every save of a draft, including each
workflow step, so creators and reviewers hit it first:

  - Stop  — the save is refused (the whole save is rolled back).
  - Warn  — the draft saves and an Over Budget alert is shown.

Users with the Company's Exception Budget Approver Role get a warning
instead of a Stop, as ERPNext does on submit.

It reuses ERPNext's own BudgetValidation, with the draft's amounts counted as
if it were submitted. The submit-time check is untouched.

Only for sites on the v16 budget controller (Accounts Settings > Use Legacy
Budget Controller off).
"""

from collections import OrderedDict

import frappe
from frappe import _
from frappe.utils import cint, flt

from erpnext.accounts.doctype.budget.budget import BudgetError
from erpnext.controllers.budget_controller import BudgetValidation


class BudgetAlert(BudgetValidation):
    """BudgetValidation that records Warn / Stop messages instead of acting on them."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.alerts = OrderedDict()  # message -> "Warn" | "Stop"

    def execute_action(self, action, msg):
        if action not in ("Warn", "Stop"):
            return
        # Same exception as ERPNext's own check: this role is only warned
        if action == "Stop" and self.exception_approver_role and self.exception_approver_role in frappe.get_roles(
            frappe.session.user
        ):
            action = "Warn"
        if self.alerts.get(msg) != "Stop":
            self.alerts[msg] = action

    def validate(self):
        self.build_validation_map()
        # ERPNext validates Purchase Orders / Material Requests after submit,
        # when the document is already in its "ordered / requested" totals.
        # A draft isn't, so count its items as the current amount.
        for v in self.to_validate.values():
            items = v.get("items_to_process") or []
            if self.document_type == "Purchase Order":
                v.current_ordered_amount = sum(
                    flt(i.base_amount) or flt(i.amount) * flt(self.doc.conversion_rate or 1) for i in items
                )
            elif self.document_type == "Material Request":
                v.current_requested_amount = sum(flt(i.amount) or flt(i.qty) * flt(i.rate) for i in items)
        self.validate_for_overbooking()


def check_budget_on_save(doc, method=None):
    """validate: work out the budget alerts and refuse the save on a Stop."""
    doc.flags.budget_alerts = None
    if not should_check(doc):
        return

    try:
        alerts = get_budget_alerts(doc)
    except Exception:
        # Never let a failure in the check itself get in the way of saving
        frappe.log_error(title=f"Budget check failed for {doc.doctype} {doc.name}")
        return

    if not alerts:
        return

    if any(a == "Stop" for a in alerts.values()):
        frappe.throw(
            _("This document can't be saved because it is over budget:")
            + format_alerts(alerts)
            + _("Please reduce the amounts or ask for the budget to be revised."),
            BudgetError,
            title=_("Over Budget"),
        )

    doc.flags.budget_alerts = alerts


def alert_on_save(doc, method=None):
    """on_update: the save went through; show any Warn alerts."""
    alerts = doc.flags.get("budget_alerts")
    if not alerts:
        return
    doc.flags.budget_alerts = None
    frappe.msgprint(
        _("This document has been saved, but it is over budget:") + format_alerts(alerts),
        title=_("Over Budget"),
        indicator="orange",
    )


def should_check(doc):
    if doc.docstatus != 0 or not doc.get("company"):
        return False
    if (
        frappe.flags.in_import
        or frappe.flags.in_migrate
        or frappe.flags.in_install
        or frappe.flags.in_patch
        or frappe.flags.in_test
    ):
        return False
    if cint(frappe.get_single_value("Accounts Settings", "use_legacy_budget_controller")):
        return False
    if not frappe.db.exists("Budget", {"docstatus": 1, "company": doc.company}):
        return False
    if doc.doctype == "Material Request" and doc.get("material_request_type") != "Purchase":
        return False
    return True


def format_alerts(alerts):
    lines = []
    for msg, action in alerts.items():
        if action == "Stop":
            note, colour = _("Stop"), "red"
        else:
            note, colour = _("Warning only"), "orange"
        lines.append(f'<li>{msg} <span style="color:var(--{colour}-600, {colour})">({note})</span></li>')
    return f'<ul style="margin-top:8px">{"".join(lines)}</ul>'


def get_budget_alerts(doc):
    if doc.doctype in ("Purchase Order", "Material Request"):
        # BudgetValidation reads transaction_date; a Material Request's budget
        # date is its schedule date in ERPNext's legacy check, but the v16
        # controller uses transaction_date for both, as here.
        val = BudgetAlert(doc=doc)
        val.validate()
        return val.alerts

    gl_map = get_draft_gl_map(doc)
    gl_map = [gle for gle in gl_map or [] if gle.get("account")]
    if not gl_map:
        return {}
    val = BudgetAlert(gl_map=gl_map)
    val.validate()
    return val.alerts


def get_draft_gl_map(doc):
    """
    The ledger entries the draft would post on submit, built on a copy of it
    inside a savepoint that is always rolled back, so nothing it touches sticks.
    """
    copy = frappe.get_doc(doc.as_dict())
    savepoint = "budget_alert_gl_preview"
    frappe.db.savepoint(savepoint)
    try:
        if copy.doctype == "Journal Entry":
            return copy.build_gl_map()
        return copy.get_gl_entries()
    finally:
        frappe.db.rollback(save_point=savepoint)


@frappe.whitelist()
def get_budget_banner(doctype: str, name: str):
    """
    For the form banner: the budget alerts of a saved draft, worked out
    afresh each time it is opened (other spending may have used up the
    budget since it was saved). Shown to everyone who can read the draft,
    reviewers and approvers included.
    """
    if doctype not in BANNER_DOCTYPES:
        return []
    doc = frappe.get_doc(doctype, name)
    doc.check_permission("read")
    if not should_check(doc):
        return []
    try:
        alerts = get_budget_alerts(doc)
    except Exception:
        frappe.log_error(title=f"Budget banner failed for {doctype} {name}")
        return []
    return [{"message": msg, "action": action} for msg, action in alerts.items()]


BANNER_DOCTYPES = ("Material Request", "Purchase Order", "Purchase Invoice", "Journal Entry", "Expense Claim")
