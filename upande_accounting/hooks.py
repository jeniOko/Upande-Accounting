app_name = "upande_accounting"
app_title = "Upande Accounting"
app_publisher = "jeniffer@upande.com"
app_description = "Upande erpnext customization for the accounting module"
app_email = "okothjeniffer10@gmail.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "upande_accounting",
# 		"logo": "/assets/upande_accounting/logo.png",
# 		"title": "Upande Accounting Customizations",
# 		"route": "/upande_accounting",
# 		"has_permission": "upande_accounting.api.permission.has_app_permission"
# 	}
# ]
fixtures = [
    {
        "dt": "Custom Field",
        "filters": [
            ["dt", "in", ["Account", "Payment Entry Reference", "Tax Withholding Category"]],
            ["fieldname", "in", [
                "is_tax_report_account",
                "tax_report_type",
                "custom_cu_invoice_no",
                "custom_applicable_for_services",
                "nature_of_transaction",
            ]],
        ],
    },
]
doc_events = {
    "Cost Center": {
        "validate": "upande_accounting.cost_center_dimensions.validate_related_dimensions",
    },
    "Item": {
        "validate": [
            "upande_accounting.utils.validate_item_type",
            "upande_accounting.product_cost_analysis.validate_item",
        ],
    },
    "Purchase Invoice": {
        "before_validate": [
            "upande_accounting.utils.capture_manual_tax_amounts",
            "upande_accounting.utils.strip_ignored_withholding_category_from_items",
            "upande_accounting.utils.sync_is_service_item_on_pi",
            "upande_accounting.utils.sync_tds_from_item_tax_template",
            "upande_accounting.utils.normalize_withholding_categories_on_items",
            "upande_accounting.utils.sync_header_apply_tds_from_items",
            "upande_accounting.utils.sync_additional_withholding_categories_to_items",
        ],
        "validate": [
            "upande_accounting.utils.restore_manual_tax_amounts",
            "upande_accounting.utils.remove_orphaned_withholding_tax_rows",
            "upande_accounting.utils.apply_additional_withholding_rows",
            "upande_accounting.utils.recalculate_withholding_tax_amounts",
            "upande_accounting.utils.apply_withholding_override_rows",
            "upande_accounting.utils.recalculate_withholding_override_amounts",
            "upande_accounting.utils.finalize_additional_withholding_totals",
            "upande_accounting.utils.validate_additional_withholding_defaults",
            "upande_accounting.utils.set_withholding_tax_rates",
            "upande_accounting.utils.validate_withholding_in_taxes_table",
            "upande_accounting.budget_alert.check_budget_on_save",
        ],
        "before_save": "upande_accounting.utils.set_gross_amount",
        "on_update": "upande_accounting.budget_alert.alert_on_save",
        "on_submit": "upande_accounting.withholding_tax_management.create_wtm_records_for_invoice",
        "on_cancel": "upande_accounting.withholding_tax_management.cancel_wtm_records_for_invoice",
        # "on_submit": "upande_accounting.withholding_tax_register.create_unpaid_wtp_on_submit",
        # "on_cancel": "upande_accounting.withholding_tax_register.cancel_wtp_on_invoice_cancel",
    },
    "Purchase Order": {
        "before_validate": [
            "upande_accounting.utils.sync_is_service_item_on_pi",
            "upande_accounting.utils.sync_tds_from_item_tax_template",
        ],
        "validate": "upande_accounting.budget_alert.check_budget_on_save",
        "on_update": "upande_accounting.budget_alert.alert_on_save",
    },
    # Budget check on every draft save: Stop blocks, Warn alerts (budget_alert.py)
    "Material Request": {
        "validate": "upande_accounting.budget_alert.check_budget_on_save",
        "on_update": "upande_accounting.budget_alert.alert_on_save",
    },
    "Journal Entry": {
        "validate": "upande_accounting.budget_alert.check_budget_on_save",
        "on_update": "upande_accounting.budget_alert.alert_on_save",
    },
    "Expense Claim": {
        "validate": "upande_accounting.budget_alert.check_budget_on_save",
        "on_update": "upande_accounting.budget_alert.alert_on_save",
    },
    "Payment Entry": {
        "on_submit": "upande_accounting.withholding_tax_management.on_payment_entry_submit",
        "on_update_after_submit": "upande_accounting.withholding_tax_management.on_payment_entry_update_after_submit",
        "on_cancel": "upande_accounting.withholding_tax_management.on_payment_entry_cancel",
        "on_trash": "upande_accounting.withholding_tax_management.on_payment_entry_trash",
    },
}
# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/upande_accounting/css/upande_accounting.css"
# app_include_js = "/assets/upande_accounting/js/upande_accounting.js"

# include js, css files in header of web template
# web_include_css = "/assets/upande_accounting/css/upande_accounting.css"
# web_include_js = "/assets/upande_accounting/js/upande_accounting.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "upande_accounting/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {
    "Bank Clearance": "public/js/bank_clearance.js",
    "Budget": "public/js/budget.js",
    "Cost Center": "public/js/cost_center.js",
    "Item": "public/js/item.js",
    "Expense Claim": "public/js/budget_alert.js",
    "Journal Entry": ["public/js/journal_entry.js", "public/js/budget_alert.js"],
    "Material Request": "public/js/budget_alert.js",
    "Payment Entry": "public/js/payment_entry.js",
    "Purchase Invoice": ["public/js/purchase_invoice.js", "public/js/budget_alert.js", "public/js/rate_check.js"],
    "Purchase Order": ["public/js/budget_alert.js", "public/js/rate_check.js"],
    "Purchase Receipt": "public/js/rate_check.js",
    "Withholding Tax Management": "public/js/withholding_tax_management.js",
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "upande_accounting/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "upande_accounting.utils.jinja_methods",
# 	"filters": "upande_accounting.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "upande_accounting.install.before_install"
# after_install = "upande_accounting.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "upande_accounting.uninstall.before_uninstall"
# after_uninstall = "upande_accounting.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "upande_accounting.utils.before_app_install"
# after_app_install = "upande_accounting.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "upande_accounting.utils.before_app_uninstall"
# after_app_uninstall = "upande_accounting.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "upande_accounting.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"upande_accounting.tasks.all"
# 	],
# 	"daily": [
# 		"upande_accounting.tasks.daily"
# 	],
# 	"hourly": [
# 		"upande_accounting.tasks.hourly"
# 	],
# 	"weekly": [
# 		"upande_accounting.tasks.weekly"
# 	],
# 	"monthly": [
# 		"upande_accounting.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "upande_accounting.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
extend_doctype_class = {
    "Bank Clearance": "upande_accounting.bank_clearance.BankClearanceMixin",
    "Budget": "upande_accounting.budget_account.BudgetMixin",
    "Purchase Order": "upande_accounting.rate_check.RateCheckMixin",
    "Purchase Receipt": "upande_accounting.rate_check.RateCheckMixin",
    "Purchase Invoice": "upande_accounting.rate_check.RateCheckMixin",
    "Report": "upande_accounting.budget_variance.ReportMixin",
}
# extend_doctype_class = {
# 	"Task": "upande_accounting.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
override_whitelisted_methods = {
    "frappe.desk.query_report.run": "upande_accounting.report_formatting.run_query_report",
    "frappe.desk.query_report.get_script": "upande_accounting.budget_variance.get_report_script",
}
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "upande_accounting.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "upande_accounting.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["upande_accounting.utils.before_request"]
# after_request = ["upande_accounting.utils.after_request"]

# Job Events
# ----------
# before_job = ["upande_accounting.utils.before_job"]
# after_job = ["upande_accounting.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"upande_accounting.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

