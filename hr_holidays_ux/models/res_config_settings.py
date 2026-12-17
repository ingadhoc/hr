from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    leave_split_by_month = fields.Boolean(related="company_id.leave_split_by_month", readonly=False)
