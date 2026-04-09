"""
Views for Smart College Maintenance Management System
Implements role-based access control for Admin, Student, and Staff
"""
import json
from datetime import timedelta, datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Avg, Q, F
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
import csv

from .models import User, Complaint, Assignment, ActivityLog, Feedback, Notification
from .forms import (
    StudentRegisterForm, StaffRegisterForm, LoginForm,
    ComplaintForm, AdminComplaintUpdateForm, StaffUpdateForm,
    AssignmentForm, FeedbackForm, UserEditForm
)
from .utils import (
    ai_predict_priority, get_delay_threshold,
    create_notification, log_activity, get_staff_stats, update_delayed_complaints
)


# ─────────────────────────────────────────────
# Access Control Decorators
# ─────────────────────────────────────────────
def admin_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or request.user.role != 'admin':
            messages.error(request, 'Access denied. Admin privileges required.')
            return redirect('login')
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper


def student_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or request.user.role != 'student':
            messages.error(request, 'Access denied.')
            return redirect('login')
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper


def staff_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or request.user.role != 'staff':
            messages.error(request, 'Access denied.')
            return redirect('login')
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper


# ─────────────────────────────────────────────
# Public Pages
# ─────────────────────────────────────────────
def landing(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    stats = {
        'total_complaints': Complaint.objects.count(),
        'resolved': Complaint.objects.filter(status='completed').count(),
        'active_staff': User.objects.filter(role='staff', status='active').count(),
    }
    return render(request, 'core/landing.html', {'stats': stats})


def register_choice(request):
    return render(request, 'core/register_choice.html')


def register_student(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = StudentRegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f'Welcome, {user.name}! Your account is ready.')
        return redirect('dashboard')
    return render(request, 'core/register.html', {'form': form, 'role': 'Student'})


def register_staff(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = StaffRegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.info(request, 'Registration submitted! Your account is pending admin approval.')
        return redirect('login')
    return render(request, 'core/register.html', {'form': form, 'role': 'Staff'})


def user_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            user = form.get_user()
            if user.status == 'inactive':
                messages.error(request, 'Your account is pending admin approval. Please wait.')
                return redirect('login')
            login(request, user)
            messages.success(request, f'Welcome back, {user.name}!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid credentials. Please try again.')
    return render(request, 'core/login.html', {'form': form})


def user_logout(request):
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('landing')


# ─────────────────────────────────────────────
# Dashboard (role-based routing)
# ─────────────────────────────────────────────
@login_required
def dashboard(request):
    update_delayed_complaints()  # Auto-check delays on every dashboard load
    role = request.user.role
    if role == 'admin':
        return admin_dashboard(request)
    elif role == 'staff':
        return staff_dashboard(request)
    else:
        return student_dashboard(request)


def admin_dashboard(request):
    complaints = Complaint.objects.all()
    total = complaints.count()
    pending = complaints.filter(status='pending').count()
    in_progress = complaints.filter(status='in_progress').count()
    completed = complaints.filter(status='completed').count()
    delayed = complaints.filter(status='delayed').count()
    high_priority = complaints.filter(priority='high', status__in=['pending', 'in_progress', 'delayed']).count()

    # Complaints per day (last 7 days)
    daily_data = []
    for i in range(6, -1, -1):
        day = timezone.now().date() - timedelta(days=i)
        count = complaints.filter(created_at__date=day).count()
        daily_data.append({'date': day.strftime('%b %d'), 'count': count})

    # Priority distribution
    priority_data = {
        'high': complaints.filter(priority='high').count(),
        'medium': complaints.filter(priority='medium').count(),
        'low': complaints.filter(priority='low').count(),
    }

    # Complaint type distribution
    type_data = list(complaints.values('complaint_type').annotate(count=Count('id')).order_by('-count'))

    # Staff performance
    staff_list = User.objects.filter(role='staff', status='active')
    staff_stats = []
    for s in staff_list:
        stats = get_staff_stats(s)
        staff_stats.append({'staff': s, **stats})
    staff_stats.sort(key=lambda x: x['completion_rate'], reverse=True)

    # Recent complaints
    recent_complaints = complaints.order_by('-created_at')[:8]

    # Pending approval staff
    pending_staff = User.objects.filter(role='staff', status='inactive').count()

    context = {
        'total': total, 'pending': pending, 'in_progress': in_progress,
        'completed': completed, 'delayed': delayed, 'high_priority': high_priority,
        'daily_data': json.dumps(daily_data),
        'priority_data': json.dumps(priority_data),
        'type_data': json.dumps(type_data),
        'staff_stats': staff_stats[:5],
        'recent_complaints': recent_complaints,
        'pending_staff': pending_staff,
    }
    return render(request, 'core/dashboard_admin.html', context)


def student_dashboard(request):
    my_complaints = Complaint.objects.filter(user=request.user)
    stats = {
        'total': my_complaints.count(),
        'pending': my_complaints.filter(status__in=['pending', 'delayed']).count(),
        'in_progress': my_complaints.filter(status='in_progress').count(),
        'completed': my_complaints.filter(status='completed').count(),
    }
    recent = my_complaints[:5]
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
    return render(request, 'core/dashboard_student.html', {
        'stats': stats, 'recent_complaints': recent, 'unread_count': unread_count
    })


def staff_dashboard(request):
    assigned = Complaint.objects.filter(
        assignments__staff=request.user,
        assignments__is_active=True
    ).distinct()
    stats = {
        'total': assigned.count(),
        'pending': assigned.filter(status='pending').count(),
        'in_progress': assigned.filter(status='in_progress').count(),
        'completed': assigned.filter(status='completed').count(),
    }
    high_priority_tasks = assigned.filter(priority='high').exclude(status='completed')
    perf = get_staff_stats(request.user)
    return render(request, 'core/dashboard_staff.html', {
        'stats': stats,
        'assigned_complaints': assigned.exclude(status='completed')[:10],
        'high_priority_tasks': high_priority_tasks,
        'performance': perf,
    })


# ─────────────────────────────────────────────
# Complaint Management
# ─────────────────────────────────────────────
@login_required
def raise_complaint(request):
    if request.user.role not in ('student', 'admin'):
        messages.error(request, 'Only students can raise complaints.')
        return redirect('dashboard')

    form = ComplaintForm(request.POST or None, request.FILES or None)
    ai_result = None

    if request.method == 'POST':
        # AJAX priority preview
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            desc = request.POST.get('description', '')
            ctype = request.POST.get('complaint_type', '')
            result = ai_predict_priority(desc, ctype)
            return JsonResponse(result)

        if form.is_valid():
            complaint = form.save(commit=False)
            complaint.user = request.user
            # AI priority assignment
            ai_result = ai_predict_priority(
                complaint.description, complaint.complaint_type
            )
            complaint.priority = ai_result['priority']
            complaint.delay_threshold_hours = get_delay_threshold(
                complaint.complaint_type, complaint.priority
            )
            complaint.save()

            # Log activity
            log_activity(complaint, request.user, 'created',
                        f'Complaint raised by {request.user.name} with AI-assigned {ai_result["priority"]} priority')

            # Notify admins
            admins = User.objects.filter(role='admin', status='active')
            for admin in admins:
                create_notification(
                    admin,
                    f'New {complaint.priority.upper()} Priority Complaint',
                    f'{request.user.name} raised a {complaint.complaint_type} complaint at {complaint.location_display}',
                    'danger' if complaint.priority == 'high' else 'warning',
                    complaint
                )

            messages.success(request, f'Complaint {complaint.complaint_id} submitted! AI assigned it {complaint.priority.upper()} priority.')
            return redirect('complaint_detail', pk=complaint.pk)

    return render(request, 'core/raise_complaint.html', {'form': form, 'ai_result': ai_result})


@login_required
def complaint_list(request):
    user = request.user
    if user.role == 'admin':
        complaints = Complaint.objects.all()
    elif user.role == 'staff':
        complaints = Complaint.objects.filter(
            assignments__staff=user,
            assignments__is_active=True
        ).distinct()
    else:
        complaints = Complaint.objects.filter(user=user)

    # Filters
    status_filter = request.GET.get('status', '')
    priority_filter = request.GET.get('priority', '')
    type_filter = request.GET.get('type', '')
    search = request.GET.get('q', '')

    if status_filter:
        complaints = complaints.filter(status=status_filter)
    if priority_filter:
        complaints = complaints.filter(priority=priority_filter)
    if type_filter:
        complaints = complaints.filter(complaint_type=type_filter)
    if search:
        complaints = complaints.filter(
            Q(complaint_id__icontains=search) |
            Q(description__icontains=search) |
            Q(building__icontains=search)
        )

    return render(request, 'core/complaint_list.html', {
        'complaints': complaints,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
        'type_filter': type_filter,
        'search': search,
    })


@login_required
def complaint_detail(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)
    user = request.user

    # Access control
    if user.role == 'student' and complaint.user != user:
        messages.error(request, 'Access denied.')
        return redirect('complaint_list')
    if user.role == 'staff':
        has_assignment = complaint.assignments.filter(staff=user, is_active=True).exists()
        if not has_assignment:
            messages.error(request, 'This complaint is not assigned to you.')
            return redirect('complaint_list')

    logs = complaint.logs.all()
    assignment = complaint.current_assignment
    can_feedback = (
        complaint.status == 'completed' and
        user == complaint.user and
        not hasattr(complaint, 'feedback')
    )

    # Staff status update
    staff_form = None
    if user.role == 'staff' and assignment and assignment.staff == user:
        staff_form = StaffUpdateForm(request.POST or None, instance=complaint)
        if request.method == 'POST' and staff_form.is_valid():
            old_status = complaint.status
            updated = staff_form.save(commit=False)
            remarks = request.POST.get('remarks', '')
            if updated.status == 'completed':
                updated.resolved_at = timezone.now()
            updated.save()
            log_activity(complaint, user, 'status_updated',
                        f'Status changed from {old_status} to {updated.status}. Remarks: {remarks}')
            # Notify student
            create_notification(
                complaint.user,
                f'Complaint {complaint.complaint_id} Updated',
                f'Your complaint status changed to {updated.status.replace("_", " ").title()}',
                'success' if updated.status == 'completed' else 'info',
                complaint
            )
            messages.success(request, 'Status updated successfully.')
            return redirect('complaint_detail', pk=pk)

    # Feedback form
    feedback_form = None
    try:
        existing_feedback = complaint.feedback
    except Exception:
        existing_feedback = None

    if can_feedback and not existing_feedback:
        feedback_form = FeedbackForm(request.POST or None)
        if request.method == 'POST' and 'rating' in request.POST and feedback_form.is_valid():
            fb = feedback_form.save(commit=False)
            fb.complaint = complaint
            fb.submitted_by = user
            fb.save()
            log_activity(complaint, user, 'feedback_submitted', f'Rating: {fb.rating}/5')
            messages.success(request, 'Thank you for your feedback!')
            return redirect('complaint_detail', pk=pk)

    return render(request, 'core/complaint_detail.html', {
        'complaint': complaint,
        'logs': logs,
        'assignment': assignment,
        'staff_form': staff_form,
        'feedback_form': feedback_form,
        'existing_feedback': existing_feedback,
    })


# ─────────────────────────────────────────────
# Admin Views
# ─────────────────────────────────────────────
@admin_required
def admin_assign_complaint(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)
    # Deactivate previous assignment
    Assignment.objects.filter(complaint=complaint, is_active=True).update(is_active=False)

    form = AssignmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        assignment = form.save(commit=False)
        assignment.complaint = complaint
        assignment.assigned_by = request.user
        assignment.save()
        complaint.status = 'in_progress'
        complaint.save()

        log_activity(complaint, request.user, 'assigned',
                    f'Assigned to {assignment.staff.name} by {request.user.name}')
        # Notify staff
        create_notification(
            assignment.staff,
            f'New Task Assigned: {complaint.complaint_id}',
            f'You have been assigned a {complaint.priority.upper()} priority {complaint.complaint_type} complaint at {complaint.location_display}',
            'warning' if complaint.priority == 'high' else 'info',
            complaint
        )
        # Notify student
        create_notification(
            complaint.user,
            f'Complaint {complaint.complaint_id} Assigned',
            f'Your complaint has been assigned to {assignment.staff.name}.',
            'info',
            complaint
        )
        messages.success(request, f'Complaint assigned to {assignment.staff.name}.')
        return redirect('complaint_detail', pk=pk)

    return render(request, 'core/assign_complaint.html', {'form': form, 'complaint': complaint})


@admin_required
def admin_update_complaint(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)
    if request.method == 'POST':
        new_priority = request.POST.get('priority')
        new_status = request.POST.get('status')
        old_priority = complaint.priority
        if new_priority and new_priority != old_priority:
            complaint.priority = new_priority
            complaint.priority_overridden = True
            log_activity(complaint, request.user, 'priority_changed',
                        f'Priority overridden from {old_priority} to {new_priority} by admin')
        if new_status:
            complaint.status = new_status
            if new_status == 'completed':
                complaint.resolved_at = timezone.now()
        complaint.save()
        messages.success(request, 'Complaint updated.')
        return redirect('complaint_detail', pk=pk)
    return redirect('complaint_detail', pk=pk)


@admin_required
def admin_users(request):
    role_filter = request.GET.get('role', '')
    status_filter = request.GET.get('status', '')
    users = User.objects.all().order_by('role', 'name')
    if role_filter:
        users = users.filter(role=role_filter)
    if status_filter:
        users = users.filter(status=status_filter)
    return render(request, 'core/admin_users.html', {
        'users': users, 'role_filter': role_filter, 'status_filter': status_filter
    })


@admin_required
def admin_approve_staff(request, pk):
    user = get_object_or_404(User, pk=pk, role='staff')
    user.status = 'active'
    user.save()
    create_notification(
        user, 'Account Approved!',
        'Your staff account has been approved by the admin. You can now log in.',
        'success'
    )
    messages.success(request, f'{user.name}\'s account has been approved.')
    return redirect('admin_users')


@admin_required
def admin_toggle_user(request, pk):
    user = get_object_or_404(User, pk=pk)
    if user.role == 'admin':
        messages.error(request, 'Cannot deactivate admin accounts.')
        return redirect('admin_users')
    user.status = 'inactive' if user.status == 'active' else 'active'
    user.save()
    messages.success(request, f'{user.name} has been {"activated" if user.status == "active" else "deactivated"}.')
    return redirect('admin_users')


@admin_required
def admin_analytics(request):
    complaints = Complaint.objects.all()

    # Resolution time analysis
    completed = complaints.filter(status='completed', resolved_at__isnull=False)
    if completed.exists():
        total_hours = sum(
            (c.resolved_at - c.created_at).total_seconds() / 3600
            for c in completed
        )
        avg_resolution = round(total_hours / completed.count(), 1)
    else:
        avg_resolution = 0

    # Staff efficiency
    staff_list = User.objects.filter(role='staff', status='active')
    staff_efficiency = []
    for s in staff_list:
        stats = get_staff_stats(s)
        staff_efficiency.append({'staff': s, **stats})
    staff_efficiency.sort(key=lambda x: x['completion_rate'], reverse=True)

    # Monthly trend (last 6 months)
    monthly_data = []
    for i in range(5, -1, -1):
        month_start = (timezone.now().replace(day=1) - timedelta(days=30 * i)).replace(day=1)
        count = complaints.filter(
            created_at__year=month_start.year,
            created_at__month=month_start.month
        ).count()
        monthly_data.append({'month': month_start.strftime('%b %Y'), 'count': count})

    # Type frequency
    type_freq = list(complaints.values('complaint_type').annotate(
        count=Count('id')
    ).order_by('-count'))

    context = {
        'avg_resolution': avg_resolution,
        'total_complaints': complaints.count(),
        'completion_rate': round(completed.count() / max(complaints.count(), 1) * 100, 1),
        'staff_efficiency': staff_efficiency,
        'monthly_data': json.dumps(monthly_data),
        'type_freq': json.dumps(type_freq),
        'high_count': complaints.filter(priority='high').count(),
        'medium_count': complaints.filter(priority='medium').count(),
        'low_count': complaints.filter(priority='low').count(),
    }
    return render(request, 'core/analytics.html', context)


# ─────────────────────────────────────────────
# Notifications
# ─────────────────────────────────────────────
@login_required
def notifications(request):
    notifs = Notification.objects.filter(user=request.user)
    notifs.filter(is_read=False).update(is_read=True)
    return render(request, 'core/notifications.html', {'notifications': notifs})


@login_required
def mark_notification_read(request, pk):
    notif = get_object_or_404(Notification, pk=pk, user=request.user)
    notif.is_read = True
    notif.save()
    if notif.complaint:
        return redirect('complaint_detail', pk=notif.complaint.pk)
    return redirect('notifications')


# ─────────────────────────────────────────────
# Export / Reports
# ─────────────────────────────────────────────
@admin_required
def export_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="complaints_report.csv"'
    writer = csv.writer(response)
    writer.writerow([
        'Complaint ID', 'Type', 'Priority', 'Status', 'Building',
        'Floor', 'Room', 'Raised By', 'Assigned To', 'Created At', 'Resolved At'
    ])
    for c in Complaint.objects.all().select_related('user'):
        assignment = c.current_assignment
        writer.writerow([
            c.complaint_id, c.complaint_type, c.priority, c.status,
            c.building, c.floor, c.room,
            c.user.name,
            assignment.staff.name if assignment else 'Unassigned',
            c.created_at.strftime('%Y-%m-%d %H:%M'),
            c.resolved_at.strftime('%Y-%m-%d %H:%M') if c.resolved_at else 'N/A'
        ])
    return response


# ─────────────────────────────────────────────
# API Endpoints (AJAX)
# ─────────────────────────────────────────────
@login_required
def api_ai_priority(request):
    """AJAX endpoint to get AI priority prediction"""
    description = request.GET.get('description', '')
    complaint_type = request.GET.get('type', '')
    result = ai_predict_priority(description, complaint_type)
    return JsonResponse(result)


@login_required
def api_unread_count(request):
    count = Notification.objects.filter(user=request.user, is_read=False).count()
    return JsonResponse({'count': count})
