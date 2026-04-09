from django.urls import path
from . import views

urlpatterns = [
    # Public
    path('', views.landing, name='landing'),
    path('register/', views.register_choice, name='register_choice'),
    path('register/student/', views.register_student, name='register_student'),
    path('register/staff/', views.register_staff, name='register_staff'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),

    # Complaints
    path('complaints/', views.complaint_list, name='complaint_list'),
    path('complaints/raise/', views.raise_complaint, name='raise_complaint'),
    path('complaints/<int:pk>/', views.complaint_detail, name='complaint_detail'),

    # Admin
    path('admin/complaints/<int:pk>/assign/', views.admin_assign_complaint, name='admin_assign_complaint'),
    path('admin/complaints/<int:pk>/update/', views.admin_update_complaint, name='admin_update_complaint'),
    path('admin/users/', views.admin_users, name='admin_users'),
    path('admin/users/<int:pk>/approve/', views.admin_approve_staff, name='admin_approve_staff'),
    path('admin/users/<int:pk>/toggle/', views.admin_toggle_user, name='admin_toggle_user'),
    path('admin/analytics/', views.admin_analytics, name='admin_analytics'),
    path('admin/export/csv/', views.export_csv, name='export_csv'),

    # Notifications
    path('notifications/', views.notifications, name='notifications'),
    path('notifications/<int:pk>/read/', views.mark_notification_read, name='mark_notification_read'),

    # API
    path('api/ai-priority/', views.api_ai_priority, name='api_ai_priority'),
    path('api/unread-count/', views.api_unread_count, name='api_unread_count'),
]
