from django.db import models
from django.http import JsonResponse
from math import radians, sin, cos, sqrt, atan2
from .models import Event, Announcement, Attendance, Department, Section, StudentProfile 
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.db.models import Q
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import ProtectedError
from django.views.decorators.http import require_POST

from .forms import (
    EventForm,
    AnnouncementForm,
    DepartmentForm,
    SectionForm,
    StudentRegistrationForm,
    StudentAccountUpdateForm,
    StudentProfileUpdateForm,
)


def get_student_visible_events(user):
    profile = StudentProfile.objects.filter(
        student=user
    ).first()

    if not profile:
        return Event.objects.none()

    return Event.objects.filter(
        Q(department__isnull=True) |
        Q(department_id=profile.department_id)
    )


def get_student_visible_announcements(user):
    profile = StudentProfile.objects.filter(
        student=user
    ).first()

    if not profile:
        return Announcement.objects.none()

    return Announcement.objects.filter(
        Q(department__isnull=True) |
        Q(department_id=profile.department_id)
    )


def login_view(request):
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect('admin_dashboard')

        try:
            profile = request.user.student_profile
            if profile.approval_status == 'Approved':
                return redirect('student_dashboard')
        except StudentProfile.DoesNotExist:
            pass

        logout(request)

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            # Admin accounts do not need student approval
            if user.is_staff:
                login(request, user)
                return redirect('admin_dashboard')

            # Check the student's registration
            try:
                profile = StudentProfile.objects.get(student=user)

            except StudentProfile.DoesNotExist:
                messages.error(
                    request,
                    'Your student registration was not found.'
                )
                return render(request, 'accounts/login.html')

            # Block pending students
            if profile.approval_status == 'Pending':
                messages.warning(
                    request,
                    'Your registration is still pending admin approval.'
                )
                return render(request, 'accounts/login.html')

            # Block rejected students
            if profile.approval_status == 'Rejected':
                messages.error(
                    request,
                    'Your registration was rejected. Please contact the administrator.'
                )
                return render(request, 'accounts/login.html')

            # Allow approved students
            if profile.approval_status == 'Approved':
                login(request, user)
                return redirect('student_dashboard')

        messages.error(
            request,
            'Invalid username or password.'
        )

    return render(request, 'accounts/login.html')



def admin_dashboard(request):
    if not request.user.is_authenticated:
        return redirect('login')

    if not request.user.is_staff:
        return redirect('student_dashboard')

    return render(request, 'accounts/admin_dashboard.html')




@login_required(login_url='login')
def student_dashboard(request):

    if request.user.is_staff:
        return redirect('admin_dashboard')

    from django.utils import timezone

    today = timezone.localdate()

    # GET EVENTS FOR THE STUDENT'S DEPARTMENT AND WHOLE SCHOOL
    all_events = get_student_visible_events(request.user)

    # AUTOMATICALLY UPDATE EVENT STATUSES
    for event in all_events:
        event.update_status()

    # GET UPCOMING EVENTS
    upcoming_events = all_events.filter(
        status__iexact='Upcoming',
        event_date__gte=today
    ).order_by('event_date', 'start_time')

    # GET ONGOING EVENTS
    ongoing_events = all_events.filter(
        status__iexact='Ongoing'
    ).order_by('event_date', 'start_time')

    # GET STUDENT'S ATTENDANCE HISTORY
    attendance_records = Attendance.objects.filter(
        student=request.user
    ).select_related('event').order_by('-check_in_time')

    # DASHBOARD DATA
    context = {
        'total_events': all_events.count(),

        'upcoming_count': upcoming_events.count(),

        'ongoing_count': ongoing_events.count(),

        'upcoming_events': upcoming_events[:5],

        'ongoing_events': ongoing_events[:5],

        'attendance_records': attendance_records,
    }

    return render(
        request,
        'accounts/student_dashboard.html',
        context
    )




@login_required
def student_attendance_view(request):
    if request.user.is_staff:
        return redirect('admin_dashboard')

    from django.utils import timezone

    today = timezone.localdate()

    # GET EVENTS FOR THE STUDENT'S DEPARTMENT AND WHOLE SCHOOL
    visible_events = get_student_visible_events(request.user)

    # AUTOMATICALLY UPDATE EVENT STATUSES
    for event in visible_events:
        event.update_status()

    # EVENTS AVAILABLE FOR ATTENDANCE
    available_events = visible_events.filter(
        status__in=['Upcoming', 'Ongoing'],
        event_date__gte=today
    ).order_by('event_date', 'start_time')

    # GET STUDENT'S ATTENDANCE FOR EACH EVENT
    for event in available_events:
        event.student_attendance = Attendance.objects.filter(
            student=request.user,
            event=event
        ).first()

    # ATTENDANCE HISTORY
    attendance_records = Attendance.objects.filter(
        student=request.user
    ).select_related('event').order_by('-check_in_time')

    context = {
        'available_events': available_events,
        'attendance_records': attendance_records,
    }

    return render(
        request,
        'accounts/student_attendance.html',
        context
    )




def get_validated_event_location(event, student_lat, student_lon):
    """
    Calculate the distance between the student's GPS location
    and the registered event location.
    """

    if event.latitude is None or event.longitude is None:
        return None

    event_lat = radians(float(event.latitude))
    event_lon = radians(float(event.longitude))

    student_lat_rad = radians(student_lat)
    student_lon_rad = radians(student_lon)

    lat_difference = student_lat_rad - event_lat
    lon_difference = student_lon_rad - event_lon

    a = (
        sin(lat_difference / 2) ** 2
        + cos(event_lat) * cos(student_lat_rad)
        * sin(lon_difference / 2) ** 2
    )

    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    distance = 6371000 * c

    if distance > event.attendance_radius:
        return None

    return distance


def calculate_event_distance(event, student_lat, student_lon):
    """
    Calculate the distance from the event location in meters.
    Does not reject students outside the attendance radius.
    """

    if event.latitude is None or event.longitude is None:
        return None

    event_lat = radians(float(event.latitude))
    event_lon = radians(float(event.longitude))

    student_lat_rad = radians(student_lat)
    student_lon_rad = radians(student_lon)

    lat_difference = student_lat_rad - event_lat
    lon_difference = student_lon_rad - event_lon

    a = (
        sin(lat_difference / 2) ** 2
        + cos(event_lat) * cos(student_lat_rad)
        * sin(lon_difference / 2) ** 2
    )

    # Protect against small floating-point rounding errors.
    a = max(0, min(1, a))

    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return 6371000 * c


@login_required
def student_check_in_view(request):

    if request.user.is_staff:
        return JsonResponse({
            'success': False,
            'message': 'Students only.'
        }, status=403)

    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'message': 'Invalid request method.'
        }, status=405)

    from django.utils import timezone

    event_id = request.POST.get('event_id')
    student_lat = request.POST.get('latitude')
    student_lon = request.POST.get('longitude')

    if not event_id or not student_lat or not student_lon:
        return JsonResponse({
            'success': False,
            'message': 'Missing event or location information.'
        }, status=400)

    try:
        student_lat = float(student_lat)
        student_lon = float(student_lon)

        if not (
            -90 <= student_lat <= 90
            and -180 <= student_lon <= 180
        ):
            raise ValueError

    except (ValueError, TypeError):
        return JsonResponse({
            'success': False,
            'message': 'Invalid GPS coordinates.'
        }, status=400)

    event = get_object_or_404(
        get_student_visible_events(request.user),
        id=event_id
    )

    event.update_status()
    today = timezone.localdate()

    if event.status != 'Ongoing' or event.event_date != today:
        return JsonResponse({
            'success': False,
            'message': 'This event is not currently available for check-in.'
        }, status=400)

    distance = get_validated_event_location(
        event,
        student_lat,
        student_lon
    )

    if distance is None:
        return JsonResponse({
            'success': False,
            'message': 'You are outside the allowed attendance area or the event has no registered location.'
        }, status=400)

    attendance, created = Attendance.objects.get_or_create(
        student=request.user,
        event=event,
        defaults={
            'status': 'Present',
            'check_in_time': timezone.now(),
            'check_in_latitude': student_lat,
            'check_in_longitude': student_lon,
        }
    )

    if not created:

        if attendance.check_in_time is not None:
            return JsonResponse({
                'success': False,
                'message': 'You have already checked in for this event.'
            }, status=400)

        attendance.status = 'Present'
        attendance.check_in_time = timezone.now()
        attendance.check_in_latitude = student_lat
        attendance.check_in_longitude = student_lon

        attendance.save()

    return JsonResponse({
        'success': True,
        'message': 'Check-in successful! Your attendance has been recorded.',
        'distance': round(distance, 2)
    })


@login_required
def student_location_update_view(request):

    if request.user.is_staff:
        return JsonResponse({
            'success': False,
            'message': 'Students only.'
        }, status=403)

    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'message': 'Invalid request method.'
        }, status=405)

    from django.utils import timezone
    from django.views.decorators.http import require_POST

    event_id = request.POST.get('event_id')
    student_lat = request.POST.get('latitude')
    student_lon = request.POST.get('longitude')

    if not event_id or not student_lat or not student_lon:
        return JsonResponse({
            'success': False,
            'message': 'Missing event or location information.'
        }, status=400)

    try:
        student_lat = float(student_lat)
        student_lon = float(student_lon)

        if not (
            -90 <= student_lat <= 90
            and -180 <= student_lon <= 180
        ):
            raise ValueError

    except (ValueError, TypeError):
        return JsonResponse({
            'success': False,
            'message': 'Invalid GPS coordinates.'
        }, status=400)

    event = get_object_or_404(
        get_student_visible_events(request.user),
        id=event_id
    )

    event.update_status()

    today = timezone.localdate()

    if event.status != 'Ongoing' or event.event_date != today:
        return JsonResponse({
            'success': False,
            'message': 'This event is not currently active.'
        }, status=400)

    # Only students who have checked in and not checked out
    # can continue GPS monitoring.
    attendance = get_object_or_404(
        Attendance,
        student=request.user,
        event=event
    )

    if attendance.check_in_time is None or attendance.check_out_time is not None:
        return JsonResponse({
            'success': False,
            'message': 'GPS monitoring is not active for this attendance record.'
        }, status=400)

    distance = calculate_event_distance(
        event,
        student_lat,
        student_lon
    )

    if distance is None:
        return JsonResponse({
            'success': False,
            'message': 'The event has no registered GPS location.'
        }, status=400)

    outside = distance > float(event.attendance_radius)
    now = timezone.now()

    attendance.current_latitude = student_lat
    attendance.current_longitude = student_lon
    attendance.last_location_update = now

    if outside:
        if not attendance.is_outside_radius:
            attendance.is_outside_radius = True
            attendance.outside_radius_since = now
            attendance.outside_radius_count += 1
    else:
        attendance.is_outside_radius = False
        attendance.outside_radius_since = None

    # Do not modify attendance.status.
    attendance.save(update_fields=[
        'current_latitude',
        'current_longitude',
        'last_location_update',
        'is_outside_radius',
        'outside_radius_since',
        'outside_radius_count',
    ])

    return JsonResponse({
        'success': True,
        'outside_radius': outside,
        'distance': round(distance, 2),
        'attendance_status': attendance.status,
        'message': (
            'You are outside the event area.'
            if outside else
            'Your location is within the event area.'
        )
    })



@login_required
def student_check_out_view(request):

    if request.user.is_staff:
        return JsonResponse({
            'success': False,
            'message': 'Students only.'
        }, status=403)

    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'message': 'Invalid request method.'
        }, status=405)

    from django.utils import timezone

    event_id = request.POST.get('event_id')
    student_lat = request.POST.get('latitude')
    student_lon = request.POST.get('longitude')

    if not event_id or not student_lat or not student_lon:
        return JsonResponse({
            'success': False,
            'message': 'Missing event or location information.'
        }, status=400)

    try:
        student_lat = float(student_lat)
        student_lon = float(student_lon)

        if not (
            -90 <= student_lat <= 90
            and -180 <= student_lon <= 180
        ):
            raise ValueError

    except (ValueError, TypeError):
        return JsonResponse({
            'success': False,
            'message': 'Invalid GPS coordinates.'
        }, status=400)

    event = get_object_or_404(
        get_student_visible_events(request.user),
        id=event_id
    )

    # UPDATE EVENT STATUS BEFORE CHECKING ATTENDANCE
    event.update_status()

    today = timezone.localdate()

    if event.status != 'Ongoing' or event.event_date != today:
        return JsonResponse({
            'success': False,
            'message': 'This event is not currently available for check-out.'
        }, status=400)

    distance = get_validated_event_location(
        event,
        student_lat,
        student_lon
    )

    if distance is None:
        return JsonResponse({
            'success': False,
            'message': 'You are outside the allowed attendance area or the event has no registered location.'
        }, status=400)

    try:
        attendance = Attendance.objects.get(
            student=request.user,
            event=event
        )

    except Attendance.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'You must check in before checking out.'
        }, status=400)

    if attendance.check_in_time is None:
        return JsonResponse({
            'success': False,
            'message': 'You must check in before checking out.'
        }, status=400)

    if attendance.check_out_time is not None:
        return JsonResponse({
            'success': False,
            'message': 'You have already checked out for this event.'
        }, status=400)

    attendance.check_out_time = timezone.now()
    attendance.check_out_latitude = student_lat
    attendance.check_out_longitude = student_lon

    attendance.save()

    return JsonResponse({
        'success': True,
        'message': 'Check-out successful! Your departure has been recorded.',
        'distance': round(distance, 2)
    })



def logout_view(request):
    logout(request)
    return redirect('login')


def announcements_view(request):
    return render(request, 'accounts/announcements.html')


@staff_member_required(login_url='login')
def participants_view(request):
    students = StudentProfile.objects.select_related(
        'student',
        'department',
        'section'
    ).order_by('-created_at')

    context = {
        'students': students,
    }

    return render(request, 'accounts/participants.html', context)



@staff_member_required(login_url='login')
def attendance_view(request):

    attendance_records = Attendance.objects.select_related(
        'student', 'event'
    ).all().order_by('-check_in_time')

    # SEARCH
    search_query = request.GET.get('search', '')

    if search_query:
        attendance_records = attendance_records.filter(
            Q(student__username__icontains=search_query) |
            Q(student__first_name__icontains=search_query) |
            Q(student__last_name__icontains=search_query) |
            Q(event__event_name__icontains=search_query)
        )

    # EVENT FILTER
    selected_event = request.GET.get('event', '')

    if selected_event:
        attendance_records = attendance_records.filter(
            event_id=selected_event
        )

    # STATUS FILTER
    selected_status = request.GET.get('status', '')

    if selected_status in ['Present', 'Absent', 'Late']:
        attendance_records = attendance_records.filter(
            status=selected_status
        )

    # SUMMARY COUNTS
    total_records = attendance_records.count()
    present_count = attendance_records.filter(status='Present').count()
    absent_count = attendance_records.filter(status='Absent').count()
    late_count = attendance_records.filter(status='Late').count()

    # EVENTS FOR DROPDOWN
    events = Event.objects.all().order_by('-event_date')

    context = {
        'attendance_records': attendance_records,
        'total_records': total_records,
        'present_count': present_count,
        'absent_count': absent_count,
        'late_count': late_count,
        'events': events,
        'search_query': search_query,
        'selected_event': selected_event,
        'selected_status': selected_status,
    }

    return render(
        request,
        'accounts/attendance.html',
        context
    )


    # Search by student name or username
    if search_query:
        from django.db.models import Q

        attendance_records = attendance_records.filter(
            Q(student__username__icontains=search_query) |
            Q(student__first_name__icontains=search_query) |
            Q(student__last_name__icontains=search_query) |
            Q(event__event_name__icontains=search_query)
        )

    # Filter by event
    if selected_event:
        attendance_records = attendance_records.filter(
            event_id=selected_event
        )

    # Filter by attendance status
    if selected_status:
        attendance_records = attendance_records.filter(
            status=selected_status
        )

    context = {
        'attendance_records': attendance_records,
        'events': Event.objects.all().order_by('-event_date'),
        'search_query': search_query,
        'selected_event': selected_event,
        'selected_status': selected_status,

        'total_records': attendance_records.count(),
        'present_count': attendance_records.filter(
            status='Present'
        ).count(),
        'absent_count': attendance_records.filter(
            status='Absent'
        ).count(),
        'late_count': attendance_records.filter(
            status='Late'
        ).count(),
    }

    return render(
        request,
        'accounts/attendance.html',
        context
    )

@staff_member_required(login_url='login')
def edit_attendance_view(request, attendance_id):

    attendance = get_object_or_404(
        Attendance,
        id=attendance_id
    )

    if request.method == 'POST':

        status = request.POST.get('status')
        check_in_time = request.POST.get('check_in_time')

        if status in ['Present', 'Absent', 'Late']:

            attendance.status = status

            if check_in_time:
                from django.utils.dateparse import parse_datetime
                attendance.check_in_time = parse_datetime(check_in_time)
            else:
                attendance.check_in_time = None

            attendance.save()

            messages.success(
                request,
                'Attendance successfully updated!'
            )

            return redirect('attendance')

        messages.error(request, 'Invalid attendance status.')

    context = {
        'attendance': attendance,
        'status_choices': Attendance.STATUS_CHOICES,
    }

    return render(
        request,
        'accounts/edit_attendance.html',
        context
    )



@staff_member_required(login_url='login')
def reports_view(request):

    from django.utils import timezone
    from django.utils.dateparse import parse_date

    # Get all attendance records
    attendance_records = Attendance.objects.select_related(
        'student',
        'event',
        'student__student_profile',
        'student__student_profile__department',
        'student__student_profile__section'
    ).all().order_by('-check_in_time')

    # FILTERS
    selected_event = request.GET.get('event', '')
    selected_department = request.GET.get('department', '')
    selected_section = request.GET.get('section', '')
    selected_status = request.GET.get('status', '')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    # Filter by event
    if selected_event:
        attendance_records = attendance_records.filter(
            event_id=selected_event
        )

    # Filter by department
    if selected_department:
        attendance_records = attendance_records.filter(
            student__student_profile__department_id=selected_department
        )

    # Filter by section
    if selected_section:
        attendance_records = attendance_records.filter(
            student__student_profile__section_id=selected_section
        )

    # Filter by attendance status
    if selected_status in ['Present', 'Absent', 'Late']:
        attendance_records = attendance_records.filter(
            status=selected_status
        )

    # Filter by event date
    parsed_start_date = parse_date(start_date) if start_date else None
    parsed_end_date = parse_date(end_date) if end_date else None

    if parsed_start_date:
        attendance_records = attendance_records.filter(
            event__event_date__gte=parsed_start_date
        )

    if parsed_end_date:
        attendance_records = attendance_records.filter(
            event__event_date__lte=parsed_end_date
        )

    # ATTENDANCE SUMMARY
    total_records = attendance_records.count()

    present_count = attendance_records.filter(
        status='Present'
    ).count()

    late_count = attendance_records.filter(
        status='Late'
    ).count()

    absent_count = attendance_records.filter(
        status='Absent'
    ).count()

    attendance_rate = (
        round(((present_count + late_count) / total_records) * 100, 2)
        if total_records > 0 else 0
    )

    # EVENT SUMMARY
    total_events = Event.objects.count()

    upcoming_events = Event.objects.filter(
        status='Upcoming'
    ).count()

    ongoing_events = Event.objects.filter(
        status='Ongoing'
    ).count()

    completed_events = Event.objects.filter(
        status='Completed'
    ).count()

    cancelled_events = Event.objects.filter(
        status='Cancelled'
    ).count()

    # STUDENT SUMMARY
    total_students = StudentProfile.objects.filter(
        approval_status='Approved'
    ).count()

    # FILTER DROPDOWNS
    events = Event.objects.all().order_by('-event_date')
    departments = Department.objects.filter(
        is_active=True
    ).order_by('name')
    sections = Section.objects.all().order_by('department__name', 'name')

    context = {
        'attendance_records': attendance_records,

        # Attendance statistics
        'total_records': total_records,
        'present_count': present_count,
        'late_count': late_count,
        'absent_count': absent_count,
        'attendance_rate': attendance_rate,

        # Event statistics
        'total_events': total_events,
        'upcoming_events': upcoming_events,
        'ongoing_events': ongoing_events,
        'completed_events': completed_events,
        'cancelled_events': cancelled_events,

        # Student statistics
        'total_students': total_students,

        # Filter dropdowns
        'events': events,
        'departments': departments,
        'sections': sections,

        # Selected filters
        'selected_event': selected_event,
        'selected_department': selected_department,
        'selected_section': selected_section,
        'selected_status': selected_status,
        'start_date': start_date,
        'end_date': end_date,
    }

    return render(
        request,
        'accounts/reports.html',
        context
    )



@staff_member_required(login_url='login')
def settings_view(request):
    pending_students = StudentProfile.objects.filter(
        approval_status='Pending'
    ).select_related(
        'student',
        'department',
        'section'
    ).order_by('-created_at')

    approved_students = StudentProfile.objects.filter(
        approval_status='Approved'
    ).select_related(
        'student',
        'department',
        'section'
    ).order_by('-created_at')

    rejected_students = StudentProfile.objects.filter(
        approval_status='Rejected'
    ).select_related(
        'student',
        'department',
        'section'
    ).order_by('-created_at')

    context = {
        'pending_students': pending_students,
        'approved_students': approved_students,
        'rejected_students': rejected_students,
    }

    return render(request, 'accounts/settings.html', context)




@staff_member_required(login_url='login')
def events_view(request):

    # AUTOMATICALLY UPDATE ALL EVENT STATUSES
    all_events = Event.objects.all()

    for event in all_events:
        event.update_status()

    # DISPLAY EVENTS
    events = Event.objects.all().order_by('-event_date', 'start_time')

    search_query = request.GET.get('search', '')
    selected_status = request.GET.get('status', '')

    if search_query:
        events = events.filter(
            Q(event_name__icontains=search_query) |
            Q(venue__icontains=search_query)
        )

    if selected_status in ['Upcoming', 'Ongoing', 'Completed', 'Cancelled']:
        events = events.filter(status=selected_status)

    context = {
        'events': events,
        'total_events': Event.objects.count(),
        'upcoming_events': Event.objects.filter(status='Upcoming').count(),
        'ongoing_events': Event.objects.filter(status='Ongoing').count(),
        'completed_events': Event.objects.filter(status='Completed').count(),
        'cancelled_events': Event.objects.filter(status='Cancelled').count(),
        'search_query': search_query,
        'selected_status': selected_status,
    }

    return render(request, 'accounts/events.html', context)




@login_required(login_url='login')
def events(request):

    if request.user.is_staff:
        return redirect('events')

    from django.utils import timezone

    today = timezone.localdate()

    # AUTOMATICALLY UPDATE VISIBLE EVENT STATUSES
    visible_events = get_student_visible_events(request.user)

    for event in visible_events:
        event.update_status()

    # GET UPCOMING AND ONGOING EVENTS
    all_events = visible_events.filter(
        Q(status='Upcoming', event_date__gte=today) |
        Q(status='Ongoing', event_date=today)
    ).order_by('event_date', 'start_time')

    return render(
        request,
        'accounts/student_events.html',
        {
            'events': all_events
        }
    )


@staff_member_required(login_url='login')
def event_detail_view(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    return render(request, 'accounts/event_detail.html', {
        'event': event
    })

@staff_member_required(login_url='login')
def edit_event_view(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if request.method == 'POST':
        form = EventForm(request.POST, instance=event)

        if form.is_valid():
            form.save()
            messages.success(request, 'Event successfully updated!')
            return redirect('events')

    else:
        form = EventForm(instance=event)

    return render(request, 'accounts/edit_event.html', {
        'form': form,
        'event': event
    })

@staff_member_required(login_url='login')
def add_event_view(request):

    if request.method == 'POST':
        form = EventForm(request.POST)

        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            event.status = 'Upcoming'
            event.save()

            event.update_status()

            messages.success(request, 'Event successfully created!')
            return redirect('events')

    else:
        form = EventForm()

    return render(request, 'accounts/add_event.html', {
        'form': form
    })


@staff_member_required(login_url='login')
def delete_event_view(request, event_id):

    if request.method == 'POST':
        event = get_object_or_404(Event, id=event_id)
        event.delete()

        messages.success(request, 'Event successfully deleted!')
        return redirect('events')

    return redirect('events')


@login_required(login_url='login')
def change_password_view(request):

    if request.user.is_staff:
        return redirect('admin_dashboard')

    if request.method == 'POST':
        form = PasswordChangeForm(
            user=request.user,
            data=request.POST
        )

        if form.is_valid():
            user = form.save()

            # Keep the student logged in after changing password
            update_session_auth_hash(request, user)

            messages.success(
                request,
                'Your password has been changed successfully!'
            )

            return redirect('student_dashboard')

        else:
            messages.error(
                request,
                'Please correct the errors below.'
            )

    else:
        form = PasswordChangeForm(user=request.user)

    return render(
        request,
        'accounts/change_password.html',
        {'form': form}
    )

@staff_member_required(login_url='login')
def announcements_view(request):

    announcements = Announcement.objects.all().order_by('-created_at')

    return render(request, 'accounts/announcements.html', {
        'announcements': announcements
    })


@staff_member_required(login_url='login')
def add_announcement_view(request):

    if request.method == 'POST':

        form = AnnouncementForm(request.POST)
        event_form = EventForm(request.POST)

        if form.is_valid():

            announcement_type = form.cleaned_data['announcement_type']

            # REGULAR ANNOUNCEMENT
            if announcement_type == 'regular':

                announcement = form.save(commit=False)
                announcement.created_by = request.user
                announcement.event = None
                announcement.save()

                messages.success(
                    request,
                    'Announcement successfully published!'
                )

                return redirect('announcements')

            # ANNOUNCEMENT FOR AN EXISTING EVENT
            elif announcement_type == 'existing_event':

                announcement = form.save(commit=False)
                announcement.created_by = request.user
                announcement.event = form.cleaned_data['existing_event']
                announcement.save()

                messages.success(
                    request,
                    'Announcement successfully published for the selected event!'
                )

                return redirect('announcements')

            # CREATE A NEW EVENT AND ANNOUNCEMENT
            elif announcement_type == 'new_event':

                if event_form.is_valid():

                    with transaction.atomic():

                        # Save the new event
                        event = event_form.save(commit=False)
                        event.created_by = request.user
                        event.save()

                        # Save the announcement and link it to the new event
                        announcement = form.save(commit=False)
                        announcement.created_by = request.user
                        announcement.event = event
                        announcement.save()

                    messages.success(
                        request,
                        'New event and announcement successfully created!'
                    )

                    return redirect('announcements')

    else:
        form = AnnouncementForm()
        event_form = EventForm()

    return render(request, 'accounts/add_announcement.html', {
        'form': form,
        'event_form': event_form
    })


@staff_member_required(login_url='login')
def add_announcement_view(request):


    if request.method == 'POST':
        form = AnnouncementForm(request.POST)

        if form.is_valid():
            announcement = form.save(commit=False)
            announcement.created_by = request.user
            announcement.save()

            messages.success(request, 'Announcement successfully published!')
            return redirect('announcements')

    else:
        form = AnnouncementForm()

    return render(request, 'accounts/add_announcement.html', {
        'form': form
    })

@staff_member_required(login_url='login')
def edit_announcement_view(request, announcement_id):

    announcement = get_object_or_404(
        Announcement,
        id=announcement_id
    )

    if request.method == 'POST':

        form = AnnouncementForm(
            request.POST,
            instance=announcement
        )

        # Editing an announcement must not create a new event.
        form.fields['announcement_type'].choices = [
            ('regular', 'Regular Announcement'),
            ('existing_event', 'Announcement for Existing Event'),
        ]

        if form.is_valid():

            updated_announcement = form.save(commit=False)

            announcement_type = form.cleaned_data['announcement_type']

            if announcement_type == 'regular':
                updated_announcement.event = None

            elif announcement_type == 'existing_event':
                updated_announcement.event = form.cleaned_data['existing_event']

            updated_announcement.save()

            messages.success(
                request,
                'Announcement successfully updated!'
            )

            return redirect('announcements')

    else:

        form = AnnouncementForm(instance=announcement)

        # Set the correct announcement type when opening the edit page.
        if announcement.event:
            form.fields['announcement_type'].initial = 'existing_event'
            form.fields['existing_event'].initial = announcement.event
        else:
            form.fields['announcement_type'].initial = 'regular'

        # Do not allow creating a new event while editing.
        form.fields['announcement_type'].choices = [
            ('regular', 'Regular Announcement'),
            ('existing_event', 'Announcement for Existing Event'),
        ]

    return render(request, 'accounts/edit_announcement.html', {
        'form': form,
        'announcement': announcement
    })


@staff_member_required(login_url='login')
def delete_announcement_view(request, announcement_id):


    if request.method == 'POST':

        announcement = get_object_or_404(
            Announcement,
            id=announcement_id
        )

        announcement.delete()

        messages.success(
            request,
            'Announcement successfully deleted!'
        )

    return redirect('announcements')


@staff_member_required(login_url='login')
def departments_view(request):

    departments = Department.objects.all().order_by('name')

    context = {
        'departments': departments,
    }

    return render(
        request,
        'accounts/departments.html',
        context
    )


@staff_member_required(login_url='login')
def add_department_view(request):

    if request.method == 'POST':
        form = DepartmentForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Department successfully added!'
            )

            return redirect('departments')

    else:
        form = DepartmentForm()

    context = {
        'form': form,
    }

    return render(
        request,
        'accounts/add_department.html',
        context
    )


@staff_member_required(login_url='login')
def edit_department_view(request, department_id):

    department = get_object_or_404(
        Department,
        id=department_id
    )

    if request.method == 'POST':
        form = DepartmentForm(
            request.POST,
            instance=department
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Department successfully updated!'
            )

            return redirect('departments')

    else:
        form = DepartmentForm(instance=department)

    context = {
        'form': form,
        'department': department,
    }

    return render(
        request,
        'accounts/edit_department.html',
        context
    )


@staff_member_required(login_url='login')
def delete_department_view(request, department_id):

    department = get_object_or_404(
        Department,
        id=department_id
    )

    if request.method == 'POST':

        department_name = department.name

        try:
            department.delete()

            messages.success(
                request,
                f'{department_name} successfully deleted!'
            )

        except ProtectedError:

            messages.error(
                request,
                'This department cannot be deleted because it still has sections or students assigned to it.'
            )

        return redirect('departments')

    return render(
        request,
        'accounts/delete_department.html',
        {'department': department}
    )

@staff_member_required(login_url='login')
def manage_sections_view(request, department_id):

    department = get_object_or_404(
        Department,
        id=department_id
    )

    sections = Section.objects.filter(
        department=department
    ).order_by('name')

    if request.method == 'POST':

        form = SectionForm(request.POST)

        if form.is_valid():

            section_name = form.cleaned_data['name']

            if Section.objects.filter(
                department=department,
                name__iexact=section_name
            ).exists():

                messages.error(
                    request,
                    'This section already exists in this department.'
                )

            else:

                section = form.save(commit=False)
                section.department = department
                section.save()

                messages.success(
                    request,
                    'Section successfully added!'
                )

                return redirect(
                    'manage_sections',
                    department_id=department.id
                )

    else:
        form = SectionForm()

    context = {
        'department': department,
        'sections': sections,
        'form': form,
    }

    return render(
        request,
        'accounts/manage_sections.html',
        context
    )


@staff_member_required(login_url='login')
def edit_section_view(request, department_id, section_id):

    department = get_object_or_404(
        Department,
        id=department_id
    )

    section = get_object_or_404(
        Section,
        id=section_id,
        department=department
    )

    if request.method == 'POST':

        form = SectionForm(
            request.POST,
            instance=section
        )

        if form.is_valid():

            section_name = form.cleaned_data['name']

            if Section.objects.filter(
                department=department,
                name__iexact=section_name
            ).exclude(id=section.id).exists():

                messages.error(
                    request,
                    'This section name already exists in this department.'
                )

            else:

                form.save()

                messages.success(
                    request,
                    'Section successfully updated!'
                )

                return redirect(
                    'manage_sections',
                    department_id=department.id
                )

    else:
        form = SectionForm(instance=section)

    context = {
        'department': department,
        'section': section,

        'form': form,
    }

    return render(
        request,
        'accounts/edit_section.html',
        context
    )



@staff_member_required(login_url='login')
@require_POST
def approve_student(request, student_id):

    student_profile = get_object_or_404(
        StudentProfile,
        id=student_id
    )

    student_profile.approval_status = 'Approved'
    student_profile.student.is_active = True

    student_profile.student.save()
    student_profile.save()

    messages.success(
        request,
        f'{student_profile.student.username} has been approved successfully.'
    )

    return redirect('settings')


@staff_member_required(login_url='login')
@require_POST
def reject_student(request, student_id):

    student_profile = get_object_or_404(
        StudentProfile,
        id=student_id
    )

    student_profile.approval_status = 'Rejected'
    student_profile.student.is_active = False

    student_profile.student.save()
    student_profile.save()

    messages.success(
        request,
        f'{student_profile.student.username} has been rejected.'
    )

    return redirect('settings')


def student_register(request):
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST, request.FILES)

        if form.is_valid():
            form.save()
            messages.success(
                request,
                'Registration successful! Please wait for admin approval before logging in.'
            )
            return redirect('login')
    else:
        form = StudentRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


def load_sections(request):
    department_id = request.GET.get('department_id')

    if not department_id:
        return JsonResponse({'sections': []})

    sections = Section.objects.filter(
        department_id=department_id
    ).order_by('name')

    data = [
        {'id': section.id, 'name': section.name}
        for section in sections
    ]

    return JsonResponse({'sections': data})

@login_required(login_url='login')
def student_announcements_view(request):

    if request.user.is_staff:
        return redirect('announcements')

    announcements = get_student_visible_announcements(
        request.user
    ).order_by('-created_at')

    return render(
        request,
        'accounts/student_announcements.html',
        {'announcements': announcements}
    )


@login_required(login_url='login')
def student_profile_view(request):

    # Prevent admin accounts from accessing the student profile.
    if request.user.is_staff:
        return redirect('admin_dashboard')

    # Get the profile belonging to the currently logged-in student.
    profile = StudentProfile.objects.filter(
        student=request.user
    ).select_related(
        'student',
        'department',
        'section'
    ).first()

    if not profile:
        return redirect('student_dashboard')

    # Forms for account and personal information.
    account_form = StudentAccountUpdateForm(
        request.POST or None,
        instance=request.user
    )

    profile_form = StudentProfileUpdateForm(
        request.POST or None,
        request.FILES or None,
        instance=profile
    )

    if request.method == 'POST':

        if account_form.is_valid() and profile_form.is_valid():

            account_form.save()
            profile_form.save()

            return redirect('student_profile')

    context = {
        'profile': profile,
        'account_form': account_form,
        'profile_form': profile_form,
    }

    return render(
        request,
        'accounts/student_profile.html',
        context
    )
