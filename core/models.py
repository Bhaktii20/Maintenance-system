"""
Models for Smart College Maintenance Management System
Implements normalized database with all required entities
"""
import uuid
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


# ─────────────────────────────────────────────
# Custom User Manager
# ─────────────────────────────────────────────
class UserManager(BaseUserManager):
    def create_user(self, email, name, role, password=None, **extra_fields):
        if not email:
            raise ValueError('Email is required')
        email = self.normalize_email(email)
        user = self.model(email=email, name=name, role=role, **extra_fields)
        user.set_password(password)
        # Staff accounts start inactive until admin approves
        if role == 'staff':
            user.status = 'inactive'
        else:
            user.status = 'active'
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, name, 'admin', password, status='active', **extra_fields)


# ─────────────────────────────────────────────
# User Table (Custom Auth User)
# ─────────────────────────────────────────────
class User(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('student', 'Student'),
        ('staff', 'Staff'),
    ]
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    ]

    user_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='inactive')
    department = models.CharField(max_length=100, blank=True, null=True)
    phone = models.CharField(max_length=15, blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)
    is_staff = models.BooleanField(default=False)      # Django admin access
    is_superuser = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name']

    class Meta:
        db_table = 'users'
        verbose_name = 'User'

    def __str__(self):
        return f"{self.name} ({self.role})"

    @property
    def is_active(self):
        return self.status == 'active'

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_student(self):
        return self.role == 'student'

    @property
    def is_staff_member(self):
        return self.role == 'staff'


# ─────────────────────────────────────────────
# Complaint Table
# ─────────────────────────────────────────────
class Complaint(models.Model):
    TYPE_CHOICES = [
        ('electrical', 'Electrical'),
        ('plumbing', 'Plumbing'),
        ('furniture', 'Furniture'),
        ('it', 'IT / Network'),
        ('cleaning', 'Cleaning'),
        ('civil', 'Civil / Structural'),
        ('other', 'Other'),
    ]
    PRIORITY_CHOICES = [
        ('high', 'High'),
        ('medium', 'Medium'),
        ('low', 'Low'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('delayed', 'Delayed'),
        ('rejected', 'Rejected'),
    ]

    complaint_id = models.CharField(
        max_length=20, unique=True, editable=False
    )
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='complaints'
    )
    complaint_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    description = models.TextField()
    building = models.CharField(max_length=100)
    floor = models.CharField(max_length=50)
    room = models.CharField(max_length=50)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='low')
    priority_overridden = models.BooleanField(default=False)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    image = models.ImageField(upload_to='complaints/', blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(blank=True, null=True)
    delay_threshold_hours = models.IntegerField(default=48)

    class Meta:
        db_table = 'complaints'
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.complaint_id}] {self.complaint_type} - {self.status}"

    def save(self, *args, **kwargs):
        # Auto-generate complaint ID
        if not self.complaint_id:
            prefix = f"CMP{timezone.now().strftime('%Y%m')}"
            count = Complaint.objects.filter(
                complaint_id__startswith=prefix
            ).count() + 1
            self.complaint_id = f"{prefix}{count:04d}"
        super().save(*args, **kwargs)

    @property
    def is_delayed(self):
        if self.status not in ('completed', 'rejected'):
            elapsed = timezone.now() - self.created_at
            return elapsed.total_seconds() / 3600 > self.delay_threshold_hours
        return False

    @property
    def location_display(self):
        return f"{self.building}, Floor {self.floor}, Room {self.room}"

    @property
    def current_assignment(self):
        return self.assignments.filter(is_active=True).first()


# ─────────────────────────────────────────────
# Assignment Table
# ─────────────────────────────────────────────
class Assignment(models.Model):
    assignment_id = models.AutoField(primary_key=True)
    complaint = models.ForeignKey(
        Complaint, on_delete=models.CASCADE, related_name='assignments'
    )
    staff = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True,
        related_name='assigned_tasks',
        limit_choices_to={'role': 'staff'}
    )
    assigned_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True,
        related_name='assignments_made'
    )
    assigned_at = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'assignments'
        ordering = ['-assigned_at']

    def __str__(self):
        return f"Assignment: {self.complaint} → {self.staff}"


# ─────────────────────────────────────────────
# Activity Log Table
# ─────────────────────────────────────────────
class ActivityLog(models.Model):
    ACTION_CHOICES = [
        ('created', 'Complaint Created'),
        ('assigned', 'Assigned to Staff'),
        ('status_updated', 'Status Updated'),
        ('priority_changed', 'Priority Changed'),
        ('completed', 'Marked Complete'),
        ('feedback_submitted', 'Feedback Submitted'),
        ('delayed', 'Marked Delayed'),
        ('reassigned', 'Reassigned'),
    ]

    log_id = models.AutoField(primary_key=True)
    complaint = models.ForeignKey(
        Complaint, on_delete=models.CASCADE, related_name='logs'
    )
    performed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='activity_logs'
    )
    action = models.CharField(max_length=30, choices=ACTION_CHOICES)
    description = models.TextField()
    timestamp = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'activity_logs'
        ordering = ['-timestamp']

    def __str__(self):
        return f"[{self.complaint_id}] {self.action} at {self.timestamp}"


# ─────────────────────────────────────────────
# Feedback Table
# ─────────────────────────────────────────────
class Feedback(models.Model):
    feedback_id = models.AutoField(primary_key=True)
    complaint = models.OneToOneField(
        Complaint, on_delete=models.CASCADE, related_name='feedback'
    )
    submitted_by = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='feedbacks'
    )
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField(blank=True, null=True)
    submitted_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'feedback'

    def __str__(self):
        return f"Feedback for {self.complaint} - {self.rating}/5"


# ─────────────────────────────────────────────
# Notification Table
# ─────────────────────────────────────────────
class Notification(models.Model):
    TYPE_CHOICES = [
        ('info', 'Info'),
        ('success', 'Success'),
        ('warning', 'Warning'),
        ('danger', 'Danger'),
    ]

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='notifications'
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='info')
    is_read = models.BooleanField(default=False)
    complaint = models.ForeignKey(
        Complaint, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification for {self.user}: {self.title}"
