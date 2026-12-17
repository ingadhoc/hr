from datetime import datetime, time, timedelta

from odoo import fields
from odoo.addons.hr_timesheet.tests.test_timesheet import TestCommonTimesheet
from odoo.tests import Form, freeze_time, new_test_user, tagged
from odoo.tools.safe_eval import safe_eval


@tagged("post_install", "-at_install")
class TestHrTimesheetAttendanceUx(TestCommonTimesheet):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = fields.Date.today()
        # A past day, so a closed attendance never ends in the future.
        cls.day = cls.today - timedelta(days=1)

    def _new_timesheet_form(self, day):
        form = Form(
            # The suggestion cuts the day in the user's timezone: fix it.
            self.env["account.analytic.line"].with_user(self.user_employee).with_context(tz="UTC"),
            view="hr_timesheet.hr_timesheet_line_form",
        )
        form.project_id = self.project_customer
        form.date = day
        return form

    def test_suggested_hours_discount_break_and_logged_time(self):
        # The form runs in UTC, so these times stay inside the same day.
        self.env["hr.attendance"].create(
            {
                "employee_id": self.empl_employee.id,
                "check_in": datetime.combine(self.day, time(9)),
                "check_out": datetime.combine(self.day, time(17)),
                "break_duration": 0.5,
            }
        )
        self.env["account.analytic.line"].create(
            {
                "name": "Already logged",
                "project_id": self.project_customer.id,
                "employee_id": self.empl_employee.id,
                "date": self.day,
                "unit_amount": 2.0,
            }
        )
        form = self._new_timesheet_form(self.day)
        # 8 attended hours - 0.5 break - 2 already logged
        self.assertAlmostEqual(form.unit_amount, 5.5)
        line = form.save()
        self.assertEqual(line.employee_id, self.empl_employee)
        self.assertEqual(line.date, self.day)

        with self.subTest("refused attendance is left out"):
            line.unlink()
            refused = self.env["hr.attendance"].create(
                {
                    "employee_id": self.empl_employee.id,
                    "check_in": datetime.combine(self.day, time(18)),
                    "check_out": datetime.combine(self.day, time(20)),
                }
            )
            refused.action_refuse()
            self.assertEqual(refused.state, "refused")
            form = self._new_timesheet_form(self.day)
            self.assertAlmostEqual(form.unit_amount, 5.5)

        with self.subTest("undertime rule attendance is left out, overtime one counts"):
            Rule = self.env["hr.time.rule"]
            wet = self.env["hr.work.entry.type"].create({"name": "Rule output", "code": "RULEOUT"})
            rule_vals = {
                "calendar_source": "employee",
                "quantity_period": "day",
                "work_entry_type_id": wet.id,
                "condition_work_entry_type_ids": [(4, wet.id)],
            }
            undertime = Rule.create({**rule_vals, "name": "Undertime", "threshold_operator": "less_than"})
            overtime = Rule.create({**rule_vals, "name": "Overtime", "threshold_operator": "exceed"})
            Attendance = self.env["hr.attendance"].with_context(skip_time_rules=True)
            for rule, start, stop in ((undertime, 20, 22), (overtime, 22, 23)):
                Attendance.create(
                    {
                        "employee_id": self.empl_employee.id,
                        "check_in": datetime.combine(self.day, time(start)),
                        "check_out": datetime.combine(self.day, time(stop)),
                        "time_rule_id": rule.id,
                        "state": "validated",
                    }
                )
            form = self._new_timesheet_form(self.day)
            # 5.5 as before, plus 1 overtime hour; the 2 undertime hours are left out
            self.assertAlmostEqual(form.unit_amount, 6.5)

        with self.subTest("open attendance counts up to now"):
            self.env["hr.attendance"].search([("employee_id", "=", self.empl_employee.id)]).unlink()
            with freeze_time(datetime.combine(self.today, time(15))):
                self.env["hr.attendance"].create(
                    {
                        "employee_id": self.empl_employee.id,
                        "check_in": datetime.combine(self.today, time(12)),
                    }
                )
                form = self._new_timesheet_form(self.today)
                self.assertAlmostEqual(form.unit_amount, 3.0)

    def test_task_domain_hides_folded_and_template_tasks(self):
        Task = self.env["project.task"]
        open_stage = self.env["project.task.type"].create({"name": "Open", "fold": False})
        folded_stage = self.env["project.task.type"].create({"name": "Done", "fold": True})
        self.project_customer.type_ids = [(6, 0, (open_stage | folded_stage).ids)]
        open_task = Task.create(
            {"name": "Open task", "project_id": self.project_customer.id, "stage_id": open_stage.id}
        )
        folded_task = Task.create(
            {"name": "Folded task", "project_id": self.project_customer.id, "stage_id": folded_stage.id}
        )
        template_task = Task.create(
            {
                "name": "Template task",
                "project_id": self.project_customer.id,
                "stage_id": open_stage.id,
                "is_template": True,
            }
        )
        domain = self.env["account.analytic.line"]._fields["task_id"]._description_domain(self.env)
        company_id = self.project_customer.company_id.id
        available = Task.search(safe_eval(domain, {"company_id": company_id, "project_id": self.project_customer.id}))
        self.assertIn(open_task, available)
        self.assertNotIn(folded_task, available)
        self.assertNotIn(template_task, available)

        with self.subTest("task of a project without company is offered"):
            project = self.env["project.project"].create(
                {"name": "No company", "allow_timesheets": True, "company_id": False}
            )
            task = Task.create({"name": "No company task", "project_id": project.id})
            self.assertFalse(task.company_id)
            available = Task.search(safe_eval(domain, {"company_id": company_id, "project_id": project.id}))
            self.assertIn(task, available)

        with self.subTest("time off task is not offered"):
            if "is_timeoff_task" not in Task._fields:
                self.skipTest("project_timesheet_holidays is not installed")
            timeoff_task = self.env.company.leave_timesheet_task_id
            self.assertTrue(timeoff_task)
            available = Task.search(safe_eval(domain, {"company_id": company_id, "project_id": False}))
            self.assertNotIn(timeoff_task, available)
            self.assertTrue(available, "the domain still offers other tasks")

    def test_timesheet_user_reads_own_attendance_report(self):
        for employee in self.empl_employee | self.empl_employee2:
            self.env["hr.attendance"].create(
                {
                    "employee_id": employee.id,
                    "check_in": datetime.combine(self.day, time(9)),
                    "check_out": datetime.combine(self.day, time(17)),
                }
            )
        # The report is an SQL view: write the computed worked hours first.
        self.env.flush_all()
        Report = self.env["hr.timesheet.attendance.report"]
        self.assertEqual(
            Report.search([("employee_id", "in", (self.empl_employee | self.empl_employee2).ids)]).employee_id,
            self.empl_employee | self.empl_employee2,
        )
        own = Report.with_user(self.user_employee).search([])
        self.assertEqual(own.employee_id, self.empl_employee)
        self.assertAlmostEqual(sum(own.mapped("total_attendance")), 8.0)

    def test_user_without_attendance_access_gets_own_suggestion(self):
        # Like a portal backend timesheet user: reads timesheets but not attendances.
        group = self.env["res.groups"].create({"name": "Timesheets without attendances"})
        for model in ("account.analytic.line", "hr.employee.public"):
            self.env["ir.access"].create(
                {
                    "name": "Timesheets without attendances",
                    "model_id": self.env["ir.model"]._get_id(model),
                    "group_id": group.id,
                    "operation": "r",
                }
            )
        user = new_test_user(self.env, login="portal_timesheet_user", groups="base.group_portal")
        user.group_ids |= group
        employee = self.env["hr.employee"].create({"name": "Portal employee", "user_id": user.id})
        for attendee in employee | self.empl_employee:
            self.env["hr.attendance"].create(
                {
                    "employee_id": attendee.id,
                    "check_in": datetime.combine(self.day, time(9)),
                    "check_out": datetime.combine(self.day, time(17)),
                }
            )
        Line = self.env["account.analytic.line"].with_user(user).with_context(tz="UTC")
        self.assertFalse(Line.env["hr.attendance"].has_access("read"))

        line = Line.new({"date": self.day, "employee_id": employee.id})
        line.onchange_compute_hours()
        self.assertAlmostEqual(line.unit_amount, 8.0)

        with self.subTest("no suggestion from the attendances of another employee"):
            line = Line.new({"date": self.day, "employee_id": self.empl_employee.id})
            line.onchange_compute_hours()
            self.assertEqual(line.unit_amount, 0.0)
