from datetime import date

from odoo.addons.hr_holidays.tests.common import TestHrHolidaysCommon
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestLeaveSplitByMonth(TestHrHolidaysCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.leave_type = cls.env["hr.leave.type"].create(
            {"name": "UX No Allocation", "requires_allocation": False, "leave_validation_type": "hr"}
        )

    def _create_leave(self, date_from, date_to):
        self.env["hr.leave"].create(
            {
                "employee_id": self.employee_emp.id,
                "holiday_status_id": self.leave_type.id,
                "request_date_from": date_from,
                "request_date_to": date_to,
            }
        )
        leaves = self.env["hr.leave"].search([("employee_id", "=", self.employee_emp.id)], order="request_date_from")
        return [(leave.request_date_from, leave.request_date_to) for leave in leaves]

    def test_split_by_month_off(self):
        self.employee_emp.company_id.leave_split_by_month = False
        self.assertEqual(
            self._create_leave(date(2027, 1, 25), date(2027, 2, 3)),
            [(date(2027, 1, 25), date(2027, 2, 3))],
        )

    def test_split_by_month_on(self):
        self.employee_emp.company_id.leave_split_by_month = True
        self.assertEqual(
            self._create_leave(date(2027, 1, 25), date(2027, 2, 3)),
            [(date(2027, 1, 25), date(2027, 1, 31)), (date(2027, 2, 1), date(2027, 2, 3))],
        )
