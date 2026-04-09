"""
AI Priority Engine for Smart College Maintenance Management System
Uses keyword-based NLP to auto-classify complaint priority
"""
import re
from django.utils import timezone


# ─────────────────────────────────────────────
# Priority Keyword Rules (expandable)
# ─────────────────────────────────────────────
HIGH_PRIORITY_KEYWORDS = [
    # Fire & Safety
    r'\bfire\b', r'\bspark\b', r'\bflame\b', r'\bsmoke\b', r'\bburning\b',
    r'\bshock\b', r'\belectrocution\b', r'\bexplosion\b',
    # Water Emergency
    r'\bleak(ing|age)?\b', r'\bflooding?\b', r'\boverflow(ing)?\b', r'\bpipe\s?burst\b',
    r'\bshort\s?circuit\b', r'\bgas\s?leak\b',
    # Safety Hazard
    r'\bdangerous?\b', r'\bhazardous?\b', r'\bemergency\b', r'\burgent\b',
    r'\bcritical\b', r'\bfall(ing)?\b', r'\bcollapse[ds]?\b', r'\bbroken\s?glass\b',
]

MEDIUM_PRIORITY_KEYWORDS = [
    r'\bnot\s+working\b', r'\bdamaged?\b', r'\bbroken\b', r'\bfaulty\b',
    r'\bmalfunction(ing)?\b', r'\bfail(ing|ure)?\b', r'\bdefective\b',
    r'\bnon[- ]?functional\b', r'\bstuck\b', r'\bjammed?\b',
    r'\brepair\s?needed\b', r'\bneeds?\s+fix(ing)?\b',
    r'\bwon\'?t\s+(start|turn|work)\b', r'\bno\s+(power|water|signal|ac|heat)\b',
    r'\bpoor\s+(condition|quality|signal)\b',
]


def ai_predict_priority(description: str, complaint_type: str = '') -> dict:
    """
    Predict complaint priority using keyword analysis.
    Returns dict with priority, confidence, and matched keywords.
    """
    text = (description + ' ' + complaint_type).lower()
    matched_high = []
    matched_medium = []

    for pattern in HIGH_PRIORITY_KEYWORDS:
        if re.search(pattern, text, re.IGNORECASE):
            matched_high.append(pattern.replace(r'\b', '').replace('\\', ''))

    for pattern in MEDIUM_PRIORITY_KEYWORDS:
        if re.search(pattern, text, re.IGNORECASE):
            matched_medium.append(pattern.replace(r'\b', '').replace('\\', ''))

    if matched_high:
        confidence = min(100, 70 + len(matched_high) * 10)
        return {
            'priority': 'high',
            'confidence': confidence,
            'matched_keywords': matched_high[:3],
            'reason': f"High-risk keywords detected: {', '.join(matched_high[:3])}"
        }
    elif matched_medium:
        confidence = min(100, 55 + len(matched_medium) * 10)
        return {
            'priority': 'medium',
            'confidence': confidence,
            'matched_keywords': matched_medium[:3],
            'reason': f"Issue indicators found: {', '.join(matched_medium[:3])}"
        }
    else:
        return {
            'priority': 'low',
            'confidence': 60,
            'matched_keywords': [],
            'reason': 'No urgent keywords detected — classified as routine maintenance'
        }


def get_delay_threshold(complaint_type: str, priority: str) -> int:
    """Returns resolution threshold in hours based on type and priority"""
    thresholds = {
        ('electrical', 'high'): 4,
        ('electrical', 'medium'): 24,
        ('electrical', 'low'): 72,
        ('plumbing', 'high'): 6,
        ('plumbing', 'medium'): 24,
        ('plumbing', 'low'): 72,
        ('it', 'high'): 8,
        ('it', 'medium'): 48,
        ('it', 'low'): 96,
        ('civil', 'high'): 12,
        ('civil', 'medium'): 72,
        ('civil', 'low'): 168,
        ('furniture', 'high'): 24,
        ('furniture', 'medium'): 96,
        ('furniture', 'low'): 168,
        ('cleaning', 'high'): 4,
        ('cleaning', 'medium'): 24,
        ('cleaning', 'low'): 48,
    }
    key = (complaint_type.lower(), priority.lower())
    return thresholds.get(key, 48)


def create_notification(user, title, message, notification_type='info', complaint=None):
    """Helper to create in-app notifications"""
    from .models import Notification
    Notification.objects.create(
        user=user,
        title=title,
        message=message,
        notification_type=notification_type,
        complaint=complaint
    )


def log_activity(complaint, performed_by, action, description):
    """Helper to create activity log entries"""
    from .models import ActivityLog
    ActivityLog.objects.create(
        complaint=complaint,
        performed_by=performed_by,
        action=action,
        description=description
    )


def get_staff_stats(staff_user):
    """Calculate performance stats for a staff member"""
    from .models import Assignment, Complaint
    total_assigned = Assignment.objects.filter(staff=staff_user).count()
    completed = Complaint.objects.filter(
        assignments__staff=staff_user,
        status='completed'
    ).count()
    pending = Complaint.objects.filter(
        assignments__staff=staff_user,
        status__in=['pending', 'in_progress']
    ).count()
    completion_rate = round((completed / total_assigned * 100) if total_assigned > 0 else 0, 1)
    return {
        'total': total_assigned,
        'completed': completed,
        'pending': pending,
        'completion_rate': completion_rate,
    }


def update_delayed_complaints():
    """Utility to mark overdue complaints as delayed"""
    from .models import Complaint
    active = Complaint.objects.filter(status__in=['pending', 'in_progress'])
    count = 0
    for complaint in active:
        if complaint.is_delayed:
            complaint.status = 'delayed'
            complaint.save()
            count += 1
    return count
