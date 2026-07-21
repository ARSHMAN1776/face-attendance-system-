import datetime

from django.contrib.auth.models import User
from django.db import models

# Create your models here.


class Present(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField(default=datetime.date.today)
    present = models.BooleanField(default=False)

    class Meta:
        unique_together = [("user", "date")]


class Time(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField(default=datetime.date.today)
    time = models.DateTimeField(null=True, blank=True)
    out = models.BooleanField(default=False)


class AttendanceOverride(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendance_overrides')
    date = models.DateField()
    granted_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='granted_overrides')
    granted_at = models.DateTimeField(auto_now_add=True)
    used = models.BooleanField(default=False)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = [("user", "date")]

    def __str__(self):
        status = "used" if self.used else "active"
        return f"Override for {self.user.username} on {self.date} [{status}]"


class LeaveRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='leave_requests')
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    applied_on = models.DateTimeField(auto_now_add=True)
    actioned_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='actioned_leaves')
    actioned_on = models.DateTimeField(null=True, blank=True)
    comment = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Leave for {self.user.username} ({self.start_date} to {self.end_date}) - {self.status}"

