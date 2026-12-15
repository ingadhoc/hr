import json

from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestDuplicateApplication(HttpCase):
    def setUp(self):
        super().setUp()
        self.job = self.env["hr.job"].create({"name": "Uxtest Dup Job", "is_published": True})

    def _apply(self, email="dup.uxtest@example.com"):
        response = self.url_open(
            "/website/form/hr.applicant",
            data={
                "partner_name": "Uxtest Dup Candidate",
                "email_from": email,
                "partner_phone": "+54 341 222-2222",
                "job_id": self.job.id,
            },
        )
        return json.loads(response.content)

    def _applicants(self, email="dup.uxtest@example.com"):
        return (
            self.env["hr.applicant"]
            .with_context(active_test=False)
            .search([("job_id", "=", self.job.id), ("email_normalized", "=", email)])
        )

    def test_resend_does_not_create_a_second_application(self):
        self.assertTrue(self._apply().get("id"))
        self.assertTrue(self._apply().get("error"))
        self.assertEqual(len(self._applicants()), 1)

    def test_other_email_still_applies(self):
        self.assertTrue(self._apply().get("id"))
        self.assertTrue(self._apply("other.uxtest@example.com").get("id"))
        self.assertEqual(len(self._applicants("other.uxtest@example.com")), 1)

    def test_application_outside_the_window_is_allowed(self):
        self.assertTrue(self._apply().get("id"))
        self.env.cr.execute(
            "UPDATE hr_applicant SET create_date = create_date - interval '1 hour' WHERE id = %s",
            (self._applicants().id,),
        )
        self.env.invalidate_all()
        self.assertTrue(self._apply().get("id"))
        self.assertEqual(len(self._applicants()), 2)
