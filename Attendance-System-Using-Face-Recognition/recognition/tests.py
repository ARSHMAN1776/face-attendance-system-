"""
Smoke and unit tests for the recognition app.
Covers auth/access control, attendance model integrity, leave workflow,
and the attendance helper functions.
"""
import datetime

from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse

from users.models import Present, Time, AttendanceOverride, LeaveRequest
from recognition.views import (
    _is_admin,
    convert_hours_to_hours_mins,
    total_number_employees,
    employees_present_today,
)


class HelperFunctionTests(TestCase):
    def test_convert_hours_to_hours_mins(self):
        self.assertEqual(convert_hours_to_hours_mins(0), "0 hrs 0 mins")
        self.assertEqual(convert_hours_to_hours_mins(1.5), "1 hrs 30 mins")

    def test_is_admin_by_staff_flag(self):
        staff = User.objects.create_user("boss", password="x", is_staff=True)
        self.assertTrue(_is_admin(staff))

    def test_is_admin_by_username(self):
        admin = User.objects.create_user("admin", password="x")
        self.assertTrue(_is_admin(admin))

    def test_regular_user_is_not_admin(self):
        emp = User.objects.create_user("emp", password="x")
        self.assertFalse(_is_admin(emp))


class CountingTests(TestCase):
    def setUp(self):
        self.emp1 = User.objects.create_user("emp1", password="x")
        self.emp2 = User.objects.create_user("emp2", password="x")
        User.objects.create_user("staff", password="x", is_staff=True)

    def test_total_number_employees_excludes_staff(self):
        self.assertEqual(total_number_employees(), 2)

    def test_employees_present_today(self):
        Present.objects.create(user=self.emp1, date=datetime.date.today(), present=True)
        self.assertEqual(employees_present_today(), 1)


class AccessControlTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_user("admin", password="pass12345")
        self.emp = User.objects.create_user("emp", password="pass12345")

    def test_dashboard_requires_login(self):
        resp = self.client.get(reverse("dashboard"))
        self.assertEqual(resp.status_code, 302)  # redirected to login

    def test_employee_cannot_access_register(self):
        self.client.login(username="emp", password="pass12345")
        resp = self.client.get(reverse("register"))
        self.assertRedirects(resp, reverse("not-authorised"))

    def test_admin_can_access_register(self):
        self.client.login(username="admin", password="pass12345")
        resp = self.client.get(reverse("register"))
        self.assertEqual(resp.status_code, 200)

    def test_home_is_public(self):
        resp = self.client.get(reverse("home"))
        self.assertEqual(resp.status_code, 200)


class ModelIntegrityTests(TestCase):
    def setUp(self):
        self.emp = User.objects.create_user("emp", password="x")

    def test_present_unique_per_user_per_date(self):
        today = datetime.date.today()
        Present.objects.create(user=self.emp, date=today, present=True)
        from django.db import IntegrityError, transaction

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Present.objects.create(user=self.emp, date=today, present=True)

    def test_leave_request_defaults_to_pending(self):
        leave = LeaveRequest.objects.create(
            user=self.emp,
            start_date=datetime.date.today(),
            end_date=datetime.date.today(),
            reason="Sick",
        )
        self.assertEqual(leave.status, "pending")

    def test_attendance_override_defaults_unused(self):
        override = AttendanceOverride.objects.create(
            user=self.emp,
            date=datetime.date.today(),
            granted_by=self.emp,
        )
        self.assertFalse(override.used)


class LeaveWorkflowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_user("admin", password="pass12345")
        self.emp = User.objects.create_user("emp", password="pass12345")
        self.leave = LeaveRequest.objects.create(
            user=self.emp,
            start_date=datetime.date.today() + datetime.timedelta(days=1),
            end_date=datetime.date.today() + datetime.timedelta(days=2),
            reason="Vacation",
        )

    def test_admin_can_approve_leave(self):
        self.client.login(username="admin", password="pass12345")
        self.client.post(reverse("approve-leave", args=[self.leave.id]), {"comment": "ok"})
        self.leave.refresh_from_db()
        self.assertEqual(self.leave.status, "approved")

    def test_admin_can_reject_leave(self):
        self.client.login(username="admin", password="pass12345")
        self.client.post(reverse("reject-leave", args=[self.leave.id]), {"comment": "no"})
        self.leave.refresh_from_db()
        self.assertEqual(self.leave.status, "rejected")

    def test_employee_cannot_approve_leave(self):
        self.client.login(username="emp", password="pass12345")
        resp = self.client.post(reverse("approve-leave", args=[self.leave.id]))
        self.assertRedirects(resp, reverse("not-authorised"))
