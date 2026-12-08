"""
Budget against balance sheet Asset accounts (e.g. Fixed Asset or Capital
Work in Progress accounts for a capital expenditure budget).

ERPNext only allows Income / Expense accounts on a Budget. The v16 budget
check itself works on any account: it compares the account's ledger movement
(debit - credit) for the fiscal year against the budget, and asset items on
Material Requests / Purchase Orders already carry their asset category's
Fixed Asset (or CWIP) account. So only the account restriction is lifted
here, for Asset accounts.

Liability and Equity accounts stay excluded: spending against them reduces
the balance, so a budget would work the wrong way round.
"""

import frappe
from frappe import _

ALLOWED_ROOT_TYPES = ("Income", "Expense", "Asset")


class BudgetMixin:
    """Mixed in ahead of ERPNext's Budget (hooks.extend_doctype_class)."""

    def validate_account(self):
        if not self.account:
            frappe.throw(_("Account is mandatory"))

        account = frappe.get_cached_value(
            "Account", self.account, ["is_group", "company", "root_type"], as_dict=1
        )

        if account.is_group:
            frappe.throw(_("Budget cannot be assigned against Group Account {0}").format(self.account))
        elif account.company != self.company:
            frappe.throw(_("Account {0} does not belong to company {1}").format(self.account, self.company))
        elif account.root_type not in ALLOWED_ROOT_TYPES:
            frappe.throw(
                _("Budget cannot be assigned against {0}, as its Root Type is not Income, Expense or Asset").format(
                    self.account
                )
            )
