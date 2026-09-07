# pyright: reportMissingImports=false
from odoo import api, fields, models, tools  # type: ignore[import-not-found]
from odoo.exceptions import UserError  # type: ignore[import-not-found]


class ComunawwInvoiceRevenueReport(models.Model):
    _name = "comunaww.invoice.revenue.report"
    _description = "Comunaww Invoice Revenue Report"
    _auto = False
    _order = "invoice_date desc, legacy_receipt desc"

    move_id = fields.Many2one("account.move", string="Invoice", readonly=True)
    partner_id = fields.Many2one("res.partner", string="Customer", readonly=True)
    company_id = fields.Many2one("res.company", readonly=True)
    currency_id = fields.Many2one("res.currency", readonly=True)
    invoice_date = fields.Date(string="Invoice Date", readonly=True)
    invoice_month = fields.Char(string="Period", readonly=True)
    invoice_year = fields.Char(string="Year", readonly=True)
    name = fields.Char(string="Document Number", readonly=True)
    legacy_receipt = fields.Char(string="Legacy Receipt", readonly=True)
    ref = fields.Char(string="Reference", readonly=True)
    zone_code = fields.Selection(
        [("1", "Urban"), ("2", "Rural")],
        string="Zone",
        readonly=True,
    )
    zone_label = fields.Char(string="Zone Label", readonly=True)
    journal_id = fields.Many2one("account.journal", string="Journal", readonly=True)
    journal_code = fields.Char(string="Journal Code", readonly=True)
    payment_state = fields.Selection(
        [
            ("not_paid", "Not Paid"),
            ("in_payment", "In Payment"),
            ("paid", "Paid"),
            ("partial", "Partially Paid"),
            ("reversed", "Reversed"),
            ("invoicing_legacy", "Invoicing App Legacy"),
        ],
        string="Payment Status",
        readonly=True,
    )
    line_count = fields.Integer(string="Lines", readonly=True)
    amount_total = fields.Monetary(string="Invoiced", readonly=True)
    amount_paid = fields.Monetary(string="Collected", readonly=True)
    amount_residual = fields.Monetary(string="Residual", readonly=True)
    collection_rate = fields.Float(
        string="Collection %", readonly=True, group_operator="avg"
    )

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(
            """
            CREATE OR REPLACE VIEW comunaww_invoice_revenue_report AS (
                WITH invoice_base AS (
                    SELECT
                        am.id,
                        am.id AS move_id,
                        am.partner_id,
                        am.company_id,
                        am.currency_id,
                        am.invoice_date,
                        TO_CHAR(am.invoice_date, 'YYYY-MM') AS invoice_month,
                        TO_CHAR(am.invoice_date, 'YYYY') AS invoice_year,
                        am.name,
                        REGEXP_REPLACE(am.ref, '^COMUNAWW-RECIBO-', '') AS legacy_receipt,
                        am.ref,
                        am.journal_id,
                        aj.code AS journal_code,
                        am.payment_state,
                        am.amount_total,
                        GREATEST(am.amount_total - am.amount_residual, 0) AS amount_paid,
                        am.amount_residual,
                        COUNT(aml.id) AS line_count,
                        BOOL_OR(COALESCE(pp.default_code, '') LIKE 'COMUNAWW-RURAL-ZONA-%') AS has_rural_product
                    FROM account_move am
                    JOIN account_journal aj ON aj.id = am.journal_id
                    LEFT JOIN account_move_line aml
                        ON aml.move_id = am.id
                        AND COALESCE(aml.display_type, 'product') = 'product'
                    LEFT JOIN product_product pp ON pp.id = aml.product_id
                    WHERE am.move_type = 'out_invoice'
                        AND am.state = 'posted'
                        AND am.ref LIKE 'COMUNAWW-RECIBO-%'
                    GROUP BY
                        am.id,
                        am.partner_id,
                        am.company_id,
                        am.currency_id,
                        am.invoice_date,
                        am.name,
                        am.ref,
                        am.journal_id,
                        aj.code,
                        am.payment_state,
                        am.amount_total,
                        am.amount_residual
                )
                SELECT
                    id,
                    move_id,
                    partner_id,
                    company_id,
                    currency_id,
                    invoice_date,
                    invoice_month,
                    invoice_year,
                    name,
                    legacy_receipt,
                    ref,
                    CASE
                        WHEN has_rural_product OR journal_code = '0002' THEN '2'
                        ELSE '1'
                    END AS zone_code,
                    CASE
                        WHEN has_rural_product OR journal_code = '0002' THEN 'rural'
                        ELSE 'urban'
                    END AS zone_label,
                    journal_id,
                    journal_code,
                    payment_state,
                    line_count,
                    amount_total,
                    amount_paid,
                    amount_residual,
                    CASE
                        WHEN amount_total = 0 THEN 0
                        ELSE ROUND((amount_paid / amount_total * 100)::numeric, 2)
                    END AS collection_rate
                FROM invoice_base
            )
            """
        )

    @api.model_create_multi
    def create(self, vals_list):
        raise UserError("Comunaww invoice revenue report is read-only.")

    def write(self, vals):
        raise UserError("Comunaww invoice revenue report is read-only.")

    def unlink(self):
        raise UserError("Comunaww invoice revenue report is read-only.")
