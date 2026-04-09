"""
Management command to seed the database with realistic dummy data
Run: python manage.py seed_data
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
import random
from core.models import User, Complaint, Assignment, ActivityLog, Notification
from core.utils import ai_predict_priority, get_delay_threshold, log_activity


COMPLAINT_SAMPLES = [
    ('electrical', 'The ceiling fan in the classroom is sparking and making noise. It needs immediate inspection.', 'Main Block', '1st', 'Room 101'),
    ('plumbing', 'There is a major water leak in the washroom. The pipe burst and water is flooding the floor.', 'Science Block', 'Ground', 'Washroom A'),
    ('it', 'The projector in the seminar hall is not working. The display turns on but no image appears.', 'Admin Block', '2nd', 'Seminar Hall'),
    ('furniture', 'Multiple chairs and desks in the lab are damaged with broken legs. Students are unable to sit safely.', 'Computer Lab', '1st', 'Lab 204'),
    ('cleaning', 'The corridor near the canteen has not been cleaned for 3 days. There is garbage piling up.', 'Canteen Block', 'Ground', 'Corridor B'),
    ('electrical', 'Short circuit detected in the electrical panel. There was smoke visible from the board.', 'Hostel A', '3rd', 'Room 312'),
    ('plumbing', 'Water tap in the lab sink not working. The tap handle is broken and cannot be turned off.', 'Chemistry Lab', '2nd', 'Lab 302'),
    ('it', 'WiFi router in the library is not working. Students are unable to access the internet for research.', 'Library', '1st', 'Reading Hall'),
    ('civil', 'Large crack in the wall near the staircase. Could be a structural issue that needs urgent attention.', 'Old Block', '2nd', 'Staircase C'),
    ('cleaning', 'The restroom near the sports complex has a very bad odor and needs immediate cleaning.', 'Sports Complex', 'Ground', 'Restroom 1'),
    ('electrical', 'Lights in the corridor are not working for past 5 days. The area is very dark at night.', 'Hostel B', '2nd', 'Corridor 2B'),
    ('furniture', 'The whiteboard in the classroom is damaged and the surface is peeling off.', 'Main Block', '3rd', 'Room 301'),
    ('it', 'The printer in the administrative office is jammed and not printing documents.', 'Admin Block', '1st', 'Office 105'),
    ('plumbing', 'Drainage in the parking area is blocked causing water stagnation during rain.', 'Parking Area', 'Ground', 'Gate 1'),
    ('electrical', 'Power socket in the lab is not working. Students cannot charge their laptops.', 'Computer Lab', '2nd', 'Lab 210'),
]


class Command(BaseCommand):
    help = 'Seeds the database with dummy data for demonstration'

    def handle(self, *args, **kwargs):
        self.stdout.write('🌱 Seeding database...')
        self._create_admin()
        students = self._create_students()
        staff_members = self._create_staff()
        complaints = self._create_complaints(students)
        self._create_assignments(complaints, staff_members)
        self._create_notifications(complaints, students, staff_members)
        self.stdout.write(self.style.SUCCESS('✅ Database seeded successfully!'))
        self.stdout.write('\n📋 Login Credentials:')
        self.stdout.write('  Admin:   admin@college.edu / Admin@1234')
        self.stdout.write('  Student: student1@college.edu / Student@1234')
        self.stdout.write('  Staff:   staff1@college.edu / Staff@1234')

    def _create_admin(self):
        if not User.objects.filter(email='admin@college.edu').exists():
            User.objects.create_superuser(
                email='admin@college.edu',
                name='Dr. Rajesh Kumar',
                password='Admin@1234'
            )
            self.stdout.write('  ✓ Admin created')

    def _create_students(self):
        students_data = [
            ('Ananya Sharma', 'student1@college.edu', 'Computer Science', '9876543210'),
            ('Rohan Mehta', 'student2@college.edu', 'Mechanical Engineering', '9876543211'),
            ('Priya Patel', 'student3@college.edu', 'Civil Engineering', '9876543212'),
            ('Vikram Singh', 'student4@college.edu', 'Electrical Engineering', '9876543213'),
            ('Sneha Reddy', 'student5@college.edu', 'Information Technology', '9876543214'),
        ]
        students = []
        for name, email, dept, phone in students_data:
            if not User.objects.filter(email=email).exists():
                s = User.objects.create_user(
                    email=email, name=name, role='student',
                    password='Student@1234', department=dept, phone=phone, status='active'
                )
                students.append(s)
            else:
                students.append(User.objects.get(email=email))
        self.stdout.write(f'  ✓ {len(students)} students created')
        return students

    def _create_staff(self):
        staff_data = [
            ('Ramesh Electrician', 'staff1@college.edu', 'Electrical Maintenance', '9123456781'),
            ('Suresh Plumber', 'staff2@college.edu', 'Plumbing & Civil', '9123456782'),
            ('Mohan IT Tech', 'staff3@college.edu', 'IT Support', '9123456783'),
            ('Ganesh Helper', 'staff4@college.edu', 'General Maintenance', '9123456784'),
        ]
        staff = []
        for name, email, dept, phone in staff_data:
            if not User.objects.filter(email=email).exists():
                s = User.objects.create_user(
                    email=email, name=name, role='staff',
                    password='Staff@1234', department=dept, phone=phone, status='active'
                )
                staff.append(s)
            else:
                staff.append(User.objects.get(email=email))
        # One pending staff
        if not User.objects.filter(email='staff_pending@college.edu').exists():
            User.objects.create_user(
                email='staff_pending@college.edu',
                name='Raju New Staff', role='staff',
                password='Staff@1234', status='inactive'
            )
        self.stdout.write(f'  ✓ {len(staff)} staff created (+ 1 pending)')
        return staff

    def _create_complaints(self, students):
        complaints = []
        statuses = ['pending', 'in_progress', 'completed', 'pending', 'in_progress', 'delayed']
        for i, (ctype, desc, building, floor, room) in enumerate(COMPLAINT_SAMPLES):
            user = students[i % len(students)]
            ai = ai_predict_priority(desc, ctype)
            status = statuses[i % len(statuses)]
            days_ago = random.randint(1, 30)
            created = timezone.now() - timedelta(days=days_ago)
            resolved = None
            if status == 'completed':
                resolved = created + timedelta(hours=random.randint(4, 72))

            c = Complaint(
                user=user, complaint_type=ctype, description=desc,
                building=building, floor=floor, room=room,
                priority=ai['priority'], status=status,
                created_at=created, resolved_at=resolved,
                delay_threshold_hours=get_delay_threshold(ctype, ai['priority'])
            )
            c.save()
            ActivityLog.objects.create(
                complaint=c, performed_by=user, action='created',
                description=f'Complaint raised. AI Priority: {ai["priority"]}',
                timestamp=created
            )
            complaints.append(c)
        self.stdout.write(f'  ✓ {len(complaints)} complaints created')
        return complaints

    def _create_assignments(self, complaints, staff_members):
        type_staff_map = {
            'electrical': staff_members[0],
            'plumbing': staff_members[1],
            'civil': staff_members[1],
            'it': staff_members[2],
            'furniture': staff_members[3],
            'cleaning': staff_members[3],
            'other': staff_members[3],
        }
        admin = User.objects.filter(role='admin').first()
        count = 0
        for c in complaints:
            if c.status in ('in_progress', 'completed', 'delayed'):
                staff = type_staff_map.get(c.complaint_type, staff_members[0])
                Assignment.objects.create(
                    complaint=c, staff=staff, assigned_by=admin,
                    assigned_at=c.created_at + timedelta(hours=2)
                )
                count += 1
        self.stdout.write(f'  ✓ {count} assignments created')

    def _create_notifications(self, complaints, students, staff_members):
        count = 0
        for c in complaints[:5]:
            Notification.objects.create(
                user=c.user,
                title=f'Your complaint {c.complaint_id} has been received',
                message=f'We have received your {c.complaint_type} complaint. Priority: {c.priority.upper()}',
                notification_type='info',
                complaint=c
            )
            count += 1
        self.stdout.write(f'  ✓ {count} notifications created')
