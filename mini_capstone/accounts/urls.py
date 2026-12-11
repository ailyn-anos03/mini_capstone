
from django.urls import path
from . import views


urlpatterns = [
    # LOGIN AND DASHBOARDS
    path('', views.login_view, name='login'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('student-dashboard/', views.student_dashboard, name='student_dashboard'),
    path('logout/', views.logout_view, name='logout'),

    # EVENTS - ADMIN
    path('events/', views.events_view, name='events'),
    path('events/<int:event_id>/edit/', views.edit_event_view, name='edit_event'),
    path('events/<int:event_id>/delete/', views.delete_event_view, name='delete_event'),
    path('add-event/', views.add_event_view, name='add_event'),

    # EVENTS - STUDENT
    path('student-events/', views.events, name='student_events'),

    # ANNOUNCEMENTS
    path('announcements/', views.announcements_view, name='announcements'),
    path('add-announcement/', views.add_announcement_view, name='add_announcement'),
    path('edit-announcement/<int:announcement_id>/', views.edit_announcement_view, name='edit_announcement'),
    path('delete-announcement/<int:announcement_id>/', views.delete_announcement_view, name='delete_announcement'),
    path('student-announcements/', views.student_announcements_view, name='student_announcements'),

    # PARTICIPANTS AND ATTENDANCE
    path('participants/', views.participants_view, name='participants'),
    path('attendance/', views.attendance_view, name='attendance'),
    path('attendance/edit/<int:attendance_id>/', views.edit_attendance_view, name='edit_attendance'),
    path('student-attendance/', views.student_attendance_view, name='student_attendance'),
    path('student-check-in/', views.student_check_in_view, name='student_check_in'),
    path('student-check-out/', views.student_check_out_view, name='student_check_out'),

    # REPORTS
    path('reports/', views.reports_view, name='reports'),

    # SETTINGS
    path('settings/', views.settings_view, name='settings'),
    path('change-password/', views.change_password_view, name='change_password'),
    path('settings/approve/<int:student_id>/', views.approve_student, name='approve_student'),
    path('settings/reject/<int:student_id>/', views.reject_student, name='reject_student'),

    # REGISTRATION
    path('register/', views.student_register, name='student_register'),
    path('load-sections/', views.load_sections, name='load_sections'),

    # DEPARTMENTS AND SECTIONS
    path('departments/', views.departments_view, name='departments'),
    path('departments/add/', views.add_department_view, name='add_department'),
    path('departments/edit/<int:department_id>/', views.edit_department_view, name='edit_department'),
    path('departments/delete/<int:department_id>/', views.delete_department_view, name='delete_department'),
    path('departments/<int:department_id>/sections/', views.manage_sections_view, name='manage_sections'),
    path('departments/<int:department_id>/sections/<int:section_id>/edit/', views.edit_section_view, name='edit_section'),

    # STUDENT PROFILE
    path('student-profile/',views.student_profile_view,name='student_profile'),

    path(
    'student/location-update/',
    views.student_location_update_view,
    name='student_location_update'),
]
