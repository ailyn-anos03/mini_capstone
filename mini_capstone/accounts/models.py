
from django.db import models
from django.contrib.auth.models import User
from datetime import datetime
from django.utils import timezone


# ==========================================
# DEPARTMENT
# ==========================================

class Department(models.Model):

    name = models.CharField(
        max_length=150,
        unique=True
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


# ==========================================
# SECTION
# ==========================================

class Section(models.Model):

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name='sections'
    )

    name = models.CharField(max_length=100)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['department', 'name'],
                name='unique_section_per_department'
            )
        ]

    def __str__(self):
        return f"{self.department.name} - {self.name}"


# ==========================================
# STUDENT PROFILE
# ==========================================

class StudentProfile(models.Model):

    APPROVAL_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
        ('Prefer not to say', 'Prefer not to say'),
    ]

    YEAR_LEVEL_CHOICES = [
        ('1st Year', '1st Year'),
        ('2nd Year', '2nd Year'),
        ('3rd Year', '3rd Year'),
        ('4th Year', '4th Year'),
        ('5th Year', '5th Year'),
        ('Other', 'Other'),
    ]

    # ACCOUNT CONNECTION
    student = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='student_profile'
    )

    # PERSONAL INFORMATION
    school_id = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True
    )

    middle_name = models.CharField(
        max_length=100,
        blank=True
    )

    suffix = models.CharField(
        max_length=20,
        blank=True
    )

    date_of_birth = models.DateField(
        null=True,
        blank=True
    )

    gender = models.CharField(
        max_length=30,
        choices=GENDER_CHOICES,
        blank=True
    )

    contact_number = models.CharField(
        max_length=20,
        blank=True
    )

    address = models.TextField(blank=True)

    profile_picture = models.ImageField(
        upload_to='student_profiles/',
        null=True,
        blank=True
    )

    # ACADEMIC INFORMATION
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name='students'
    )

    course = models.CharField(
        max_length=150,
        blank=True
    )

    year_level = models.CharField(
        max_length=20,
        choices=YEAR_LEVEL_CHOICES,
        blank=True
    )

    section = models.ForeignKey(
        Section,
        on_delete=models.PROTECT,
        related_name='students'
    )

    # EMERGENCY CONTACT
    emergency_contact_name = models.CharField(
        max_length=150,
        blank=True
    )

    emergency_contact_relationship = models.CharField(
        max_length=100,
        blank=True
    )

    emergency_contact_number = models.CharField(
        max_length=20,
        blank=True
    )

    # ACCOUNT APPROVAL
    approval_status = models.CharField(
        max_length=20,
        choices=APPROVAL_CHOICES,
        default='Pending'
    )

    # RECORD INFORMATION
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.username} - {self.approval_status}"


# ==========================================
# EVENT
# ==========================================

class Event(models.Model):

    # BASIC EVENT INFORMATION
    event_name = models.CharField(max_length=200)

    description = models.TextField(blank=True)

    # EVENT AUDIENCE
    # NULL = Whole School
    # Selected Department = Department Only

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='events'
    )

    EVENT_AUDIENCE_CHOICES = [
        ('school', 'Whole School Event'),
        ('department', 'Specific Department Event'),
    ]

    event_audience = models.CharField(
        max_length=20,
        choices=EVENT_AUDIENCE_CHOICES,
        default='school'
    )

    # EVENT SCHEDULE
    event_date = models.DateField()

    start_time = models.TimeField()

    end_time = models.TimeField()

    # EVENT LOCATION
    venue = models.CharField(max_length=255)

    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6
    )

    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6
    )

    attendance_radius = models.PositiveIntegerField(default=100)

    # EVENT STATUS
    STATUS_CHOICES = [
        ('Upcoming', 'Upcoming'),
        ('Ongoing', 'Ongoing'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Upcoming'
    )

    # ADMIN WHO CREATED THE EVENT
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_events'
    )

    # RECORD INFORMATION
    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.event_name



    def update_status(self):

        if self.status == 'Cancelled':
            return self.status

        current_time = timezone.localtime()
        current_datetime = current_time.replace(microsecond=0)

        event_start = timezone.make_aware(
            datetime.combine(self.event_date, self.start_time),
            timezone.get_current_timezone()
        )

        event_end = timezone.make_aware(
            datetime.combine(self.event_date, self.end_time),
            timezone.get_current_timezone()
        )

        if current_datetime < event_start:
            new_status = 'Upcoming'

        elif current_datetime < event_end:
            new_status = 'Ongoing'

        else:
            new_status = 'Completed'

        if self.status != new_status:
            self.status = new_status
            self.save(update_fields=['status', 'updated_at'])

        return self.status


@property
def audience(self):
    if self.event_audience == 'school':
        return "Whole School"

    if self.department:
        return self.department.name

    return "No Department Selected"


# ==========================================
# ANNOUNCEMENT
# ==========================================

class Announcement(models.Model):

    # ANNOUNCEMENT INFORMATION
    title = models.CharField(max_length=200)

    content = models.TextField()

    # ANNOUNCEMENT AUDIENCE
    # NULL = Whole School
    # Selected Department = Department Only

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='announcements'
    )

    # OPTIONAL EVENT CONNECTION
    event = models.ForeignKey(
        Event,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='announcements'
    )

    # ANNOUNCEMENT DATE
    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    # ADMIN WHO CREATED THE ANNOUNCEMENT
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_announcements'
    )

    def __str__(self):
        return self.title

    @property
    def audience(self):
        if self.department is None:
            return "Whole School"

        return self.department.name


# ==========================================
# ATTENDANCE
# ==========================================

class Attendance(models.Model):

    STATUS_CHOICES = [
        ('Present', 'Present'),
        ('Absent', 'Absent'),
        ('Late', 'Late'),
    ]

    # STUDENT AND EVENT
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='attendance_records'
    )

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='attendance_records'
    )

    # ATTENDANCE INFORMATION
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Absent'
    )

    # CHECK-IN INFORMATION
    check_in_time = models.DateTimeField(
        null=True,
        blank=True
    )

    check_in_latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    check_in_longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    # CHECK-OUT INFORMATION
    check_out_time = models.DateTimeField(
        null=True,
        blank=True
    )



    check_out_latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    check_out_longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    # ==========================================
    # REAL-TIME GPS MONITORING
    # ==========================================

    # STUDENT'S LATEST LOCATION
    current_latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    current_longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    # LOCATION MONITORING
    last_location_update = models.DateTimeField(
        null=True,
        blank=True
    )

    # OUTSIDE EVENT RADIUS
    is_outside_radius = models.BooleanField(default=False)

    outside_radius_since = models.DateTimeField(
        null=True,
        blank=True
    )

    # TOTAL OUTSIDE-AREA INCIDENTS
    outside_radius_count = models.PositiveIntegerField(default=0)

    # RECORD INFORMATION
    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'event'],
                name='unique_student_event_attendance'
            )
        ]

    def __str__(self):
        return f"{self.student.username} - {self.event.event_name} - {self.status}"
