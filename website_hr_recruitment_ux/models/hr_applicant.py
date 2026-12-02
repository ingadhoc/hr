from odoo import _, fields, models
from odoo.exceptions import UserError
from odoo.tools import SQL, email_normalize

# Resends arriving within this window are treated as the same application.
DUPLICATE_WINDOW_MINUTES = 1


class HrApplicant(models.Model):
    _inherit = "hr.applicant"

    def website_form_input_filter(self, request, values):
        values = super().website_form_input_filter(request, values)
        # The core stores email_normalized with strict=False, so normalize the same way.
        email = email_normalize(values.get("email_from"), strict=False)
        job_id = values.get("job_id")
        if email and job_id:
            # Some in-app browsers resend the POST, so the copies run at the same time. The lock
            # waits for the submission in front to commit, and a new cursor is needed to see it:
            # this transaction reads from a snapshot taken before that commit.
            self.env.cr.execute(SQL("SELECT pg_advisory_xact_lock(hashtext(%s))", "%s-%s" % (job_id, email)))
            with self.pool.cursor() as cr:
                since = fields.Datetime.subtract(fields.Datetime.now(), minutes=DUPLICATE_WINDOW_MINUTES)
                applicants = self.env(cr=cr)["hr.applicant"].sudo()
                already_applied = applicants.search_count(
                    [("job_id", "=", job_id), ("email_normalized", "=", email), ("create_date", ">=", since)], limit=1
                )
            if already_applied:
                raise UserError(_("We already received your application for this job offer."))
        return values
