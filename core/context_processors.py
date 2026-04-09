"""Context processors — inject global variables into every template"""
from .models import User

def pending_staff_count(request):
    count = 0
    if request.user.is_authenticated and getattr(request.user, 'role', None) == 'admin':
        count = User.objects.filter(role='staff', status='inactive').count()
    return {'pending_staff_count': count}
