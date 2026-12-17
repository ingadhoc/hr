from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    leave_split_by_month = fields.Boolean(
        string="Split Time Off by Month",
        help="Time off requests that span several months are saved as one time off per month.",
    )
