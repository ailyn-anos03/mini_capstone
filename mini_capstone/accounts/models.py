
from django.db import models
from django.contrib.auth.models import User


class Event(models.Model):

    # BASIC EVENT INFORMATION
    event_name = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    # EVENT SCHEDULE
    event_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()

    # EVENT LOCATION
    venue = models.CharField(max_length=255)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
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


class Announcement(models.Model):

    # ANNOUNCEMENT INFORMATION
    title = models.CharField(max_length=200)
    content = models.TextField()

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


class Attendance(models.Model):

    # ATTENDANCE STATUS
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



class Department(models.Model):

    name = models.CharField(
        max_length=150,
        unique=True
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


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


class StudentProfile(models.Model):

    APPROVAL_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    student = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='student_profile'
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name='students'
    )

    section = models.ForeignKey(
        Section,
        on_delete=models.PROTECT,
        related_name='students'
    )

    approval_status = models.CharField(
        max_length=20,
        choices=APPROVAL_CHOICES,
        default='Pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.username} - {self.approval_status}"
