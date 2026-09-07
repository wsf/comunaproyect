# pyright: reportMissingImports=false
from odoo import api, fields, models, tools  # type: ignore[import-not-found]
from odoo.exceptions import UserError  # type: ignore[import-not-found]


class ComunawwRevenueReport(models.Model):
    _name = "comunaww.revenue.report"
    _description = "Comunaww Revenue Report"
    _auto = False
    _order = "invoice_month desc, journal_code, zone_code, product_default_code, service_name, payment_state"

    invoice_month = fields.Char(string="Period", readonly=True)
    invoice_year = fields.Char(string="Year", readonly=True)
    company_id = fields.Many2one("res.company", readonly=True)
    currency_id = fields.Many2one("res.currency", readonly=True)
    product_id = fields.Many2one(
        "product.product", string="Producto Odoo", readonly=True
    )
    product_default_code = fields.Char(string="Código de servicio", readonly=True)
    service_name = fields.Char(string="Servicio", readonly=True)
    zone_code = fields.Selection(
        [("1", "Urban"), ("2", "Rural")],
        string="Zona",
        readonly=True,
    )
    zone_label = fields.Char(string="Etiqueta de zona", readonly=True)
    journal_id = fields.Many2one("account.journal", string="Diario", readonly=True)
    journal_code = fields.Char(string="Código de diario", readonly=True)
    payment_state = fields.Selection(
        [
            ("not_paid", "Not Paid"),
            ("in_payment", "In Payment"),
            ("paid", "Paid"),
            ("partial", "Partially Paid"),
            ("reversed", "Reversed"),
            ("invoicing_legacy", "Invoicing App Legacy"),
        ],
        string="Estado de pago",
        readonly=True,
    )
    invoice_count = fields.Integer(string="Facturas", readonly=True)
    line_count = fields.Integer(string="Líneas", readonly=True)
    total_invoiced = fields.Monetary(string="Facturado", readonly=True)
    total_paid = fields.Monetary(string="Cobrado", readonly=True)
    total_residual = fields.Monetary(string="Saldo", readonly=True)
    collection_rate = fields.Float(
        string="% cobrado", readonly=True, group_operator="avg"
    )

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(
            """
            CREATE OR REPLACE VIEW comunaww_revenue_report AS (
                WITH line_base AS (
                    SELECT
                        aml.id AS line_id,
                        am.id AS move_id,
                        am.company_id,
                        am.currency_id,
                        am.journal_id,
                        aj.code AS journal_code,
                        am.payment_state,
                        TO_CHAR(am.invoice_date, 'YYYY-MM') AS invoice_month,
                        TO_CHAR(am.invoice_date, 'YYYY') AS invoice_year,
                        am.amount_total,
                        am.amount_residual,
                        aml.product_id,
                        COALESCE(pp.default_code, '') AS product_default_code,
                        COALESCE(NULLIF(aml.name, ''), pt.name->>'en_US', pt.name::text, 'Unspecified') AS service_name,
                        aml.price_subtotal AS line_subtotal,
                        CASE
                            WHEN COALESCE(pp.default_code, '') LIKE 'COMUNAWW-RURAL-ZONA-%' THEN '2'
                            WHEN aj.code = '0002' THEN '2'
                            ELSE '1'
                        END AS zone_code,
                        CASE
                            WHEN COALESCE(pp.default_code, '') LIKE 'COMUNAWW-RURAL-ZONA-%' OR aj.code = '0002' THEN 'rural'
                            ELSE 'urban'
                        END AS zone_label,
                        CASE
                            WHEN am.amount_total = 0 THEN 0
                            ELSE aml.price_subtotal * GREATEST(am.amount_total - am.amount_residual, 0) / am.amount_total
                        END AS line_paid,
                        CASE
                            WHEN am.amount_total = 0 THEN 0
                            ELSE aml.price_subtotal * am.amount_residual / am.amount_total
                        END AS line_residual
                    FROM account_move_line aml
                    JOIN account_move am ON am.id = aml.move_id
                    JOIN account_journal aj ON aj.id = am.journal_id
                    LEFT JOIN product_product pp ON pp.id = aml.product_id
                    LEFT JOIN product_template pt ON pt.id = pp.product_tmpl_id
                    WHERE am.move_type = 'out_invoice'
                        AND am.state = 'posted'
                        AND am.ref LIKE 'COMUNAWW-RECIBO-%'
                        AND COALESCE(aml.display_type, 'product') = 'product'
                ), grouped AS (
                    SELECT
                        MIN(line_id) AS id,
                        invoice_month,
                        invoice_year,
                        company_id,
                        currency_id,
                        product_id,
                        product_default_code,
                        service_name,
                        zone_code,
                        zone_label,
                        journal_id,
                        journal_code,
                        payment_state,
                        COUNT(DISTINCT move_id) AS invoice_count,
                        COUNT(*) AS line_count,
                        ROUND(SUM(line_subtotal)::numeric, 2) AS total_invoiced,
                        ROUND(SUM(line_paid)::numeric, 2) AS total_paid,
                        ROUND(SUM(line_residual)::numeric, 2) AS total_residual
                    FROM line_base
                    GROUP BY
                        invoice_month,
                        invoice_year,
                        company_id,
                        currency_id,
                        product_id,
                        product_default_code,
                        service_name,
                        zone_code,
                        zone_label,
                        journal_id,
                        journal_code,
                        payment_state
                )
                SELECT
                    id,
                    invoice_month,
                    invoice_year,
                    company_id,
                    currency_id,
                    product_id,
                    product_default_code,
                    service_name,
                    zone_code,
                    zone_label,
                    journal_id,
                    journal_code,
                    payment_state,
                    invoice_count,
                    line_count,
                    total_invoiced,
                    total_paid,
                    total_residual,
                    CASE
                        WHEN total_invoiced = 0 THEN 0
                        ELSE ROUND((total_paid / total_invoiced * 100)::numeric, 2)
                    END AS collection_rate
                FROM grouped
            )
            """
        )

    @api.model_create_multi
    def create(self, vals_list):
        raise UserError("Comunaww revenue report is read-only.")

    def write(self, vals):
        raise UserError("Comunaww revenue report is read-only.")

    def unlink(self):
        raise UserError("Comunaww revenue report is read-only.")
