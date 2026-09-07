# ruff: noqa: B018
# pyright: reportUnusedExpression=false
{
    "name": "Comunaww Revenue Reports",
    "summary": "Read-only municipal billing and collection reports by service, zone, and journal.",
    "version": "19.0.1.0.0",
    "category": "Accounting/Reporting",
    "author": "Comunaww",
    "license": "LGPL-3",
    "depends": ["account"],
    "data": [
        "security/ir.model.access.csv",
        "views/comunaww_revenue_report_views.xml",
    ],
    "installable": True,
    "application": False,
}
