from django.contrib import admin
from .models import User, Complaint, Assignment, ActivityLog, Feedback, Notification

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'role', 'status', 'created_at']
    list_filter = ['role', 'status']
    search_fields = ['name', 'email']

@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ['complaint_id', 'complaint_type', 'priority', 'status', 'created_at']
    list_filter = ['priority', 'status', 'complaint_type']

admin.site.register(Assignment)
admin.site.register(ActivityLog)
admin.site.register(Feedback)
admin.site.register(Notification)
