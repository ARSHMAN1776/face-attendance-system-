from django.contrib import admin

from .models import Present, Time, AttendanceOverride, LeaveRequest


@admin.register(Present)
class PresentAdmin(admin.ModelAdmin):
    list_display = ("user", "date", "present")
    list_filter = ("present", "date")
    search_fields = ("user__username",)
    date_hierarchy = "date"


@admin.register(Time)
class TimeAdmin(admin.ModelAdmin):
    list_display = ("user", "date", "time", "out")
    list_filter = ("out", "date")
    search_fields = ("user__username",)
    date_hierarchy = "date"


@admin.register(AttendanceOverride)
class AttendanceOverrideAdmin(admin.ModelAdmin):
    list_display = ("user", "date", "granted_by", "granted_at", "used", "used_at")
    list_filter = ("used", "date")
    search_fields = ("user__username", "granted_by__username")
    date_hierarchy = "date"


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ("user", "start_date", "end_date", "status", "applied_on", "actioned_by")
    list_filter = ("status", "start_date")
    search_fields = ("user__username", "reason")
    date_hierarchy = "start_date"
