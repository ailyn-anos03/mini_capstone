
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm

from .models import (
    Department,
    Event,
    Announcement,
    Section,
    StudentProfile
)



class EventForm(forms.ModelForm):

    event_audience = forms.ChoiceField(
        choices=Event.EVENT_AUDIENCE_CHOICES,
        initial='school',
        widget=forms.Select(attrs={
            'id': 'event_audience'
        })
    )

    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        required=False,
        empty_label="Select Department",
        widget=forms.Select(attrs={
            'id': 'department'
        })
    )

    class Meta:
        model = Event

        fields = [
            'event_name',
            'description',
            'event_audience',
            'department',
            'event_date',
            'start_time',
            'end_time',
            'venue',
            'latitude',
            'longitude',
            'attendance_radius',
            'status',
        ]

        widgets = {
            'event_name': forms.TextInput(attrs={
                'placeholder': 'Enter event name'
            }),
            'description': forms.Textarea(attrs={
                'placeholder': 'Enter event description',
                'rows': 4
            }),
            'event_date': forms.DateInput(attrs={
                'type': 'date'
            }),
            'start_time': forms.TimeInput(attrs={
                'type': 'time'
            }),
            'end_time': forms.TimeInput(attrs={
                'type': 'time'
            }),
            'venue': forms.TextInput(attrs={
                'placeholder': 'Enter event venue'
            }),
            'latitude': forms.NumberInput(attrs={
                'placeholder': 'Example: 13.6218',
                'step': 'any'
            }),
            'longitude': forms.NumberInput(attrs={
                'placeholder': 'Example: 123.1948',
                'step': 'any'
            }),
            'attendance_radius': forms.NumberInput(attrs={
                'placeholder': 'Enter radius in meters',
                'min': '1'
            }),
            'status': forms.Select()
        }

    def clean(self):
        cleaned_data = super().clean()

        event_audience = cleaned_data.get('event_audience')
        department = cleaned_data.get('department')

        if event_audience == 'department' and not department:
            self.add_error(
                'department',
                'Please select a department for this event.'
            )

        if event_audience == 'school':
            cleaned_data['department'] = None

        return cleaned_data



class AnnouncementForm(forms.ModelForm):

    ANNOUNCEMENT_TYPES = [
        ('regular', 'Regular Announcement'),
        ('new_event', 'New Event Announcement'),
        ('existing_event', 'Announcement for Existing Event'),
    ]

    announcement_type = forms.ChoiceField(
        choices=ANNOUNCEMENT_TYPES,
        label='Announcement Type',
        widget=forms.Select(attrs={
            'class': 'form-control',
            'id': 'announcement_type'
        })
    )

    existing_event = forms.ModelChoiceField(
        queryset=Event.objects.none(),
        required=False,
        label='Select Existing Event',
        empty_label='Choose an existing event',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        required=False,
        empty_label="Whole School"
    )

    class Meta:
        model = Announcement

        fields = [
            'title',
            'content',
            'department',
            
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'Enter announcement title'
            }),
            'content': forms.Textarea(attrs={
                'placeholder': 'Write your announcement here...',
                'rows': 5
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['existing_event'].queryset = (
            Event.objects.exclude(status='Cancelled')
            .order_by('event_date')
        )

    def clean(self):
        cleaned_data = super().clean()

        announcement_type = cleaned_data.get('announcement_type')
        existing_event = cleaned_data.get('existing_event')

        if announcement_type == 'existing_event' and not existing_event:
            self.add_error(
                'existing_event',
                'Please select an existing event.'
            )

        return cleaned_data


class DepartmentForm(forms.ModelForm):

    class Meta:
        model = Department

        fields = ['name', 'is_active']

        labels = {
            'name': 'Department Name',
            'is_active': 'Department is Active'
        }

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter department name'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-checkbox'
            })
        }


class SectionForm(forms.ModelForm):

    class Meta:
        model = Section

        fields = ['name']

        labels = {
            'name': 'Section Name'
        }

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter section name'
            })
        }


class StudentRegistrationForm(UserCreationForm):

    # ACCOUNT INFORMATION
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()

    # PERSONAL INFORMATION
    school_id = forms.CharField(
        max_length=50,
        required=False,
        label='School ID'
    )

    middle_name = forms.CharField(
        max_length=100,
        required=False
    )

    suffix = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': '(Optional)'
        })
    )

    date_of_birth = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date'
        })
    )

    gender = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'Select Gender'),
            ('Male', 'Male'),
            ('Female', 'Female'),
            ('Other', 'Other'),
            ('Prefer not to say', 'Prefer not to say'),
        ]
    )

    contact_number = forms.CharField(
        max_length=20,
        required=False
    )

    address = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3
        })
    )

    profile_picture = forms.ImageField(
        required=False
    )


    year_level = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'Select Year Level'),
            ('1st Year', '1st Year'),
            ('2nd Year', '2nd Year'),
            ('3rd Year', '3rd Year'),
            ('4th Year', '4th Year'),

        ]
    )

    department = forms.ModelChoiceField(
        queryset=Department.objects.filter(is_active=True),
        empty_label='Select Department'
    )

    section = forms.ModelChoiceField(
        queryset=Section.objects.none(),
        empty_label='Select Section'
    )

    # EMERGENCY CONTACT
    emergency_contact_name = forms.CharField(
        max_length=150,
        required=False
    )

    emergency_contact_relationship = forms.CharField(
        max_length=100,
        required=False
    )

    emergency_contact_number = forms.CharField(
        max_length=20,
        required=False
    )

    class Meta:
        model = User

        fields = [
            'username',
            'first_name',
            'middle_name',
            'last_name',
            'suffix',
            'email',
            'password1',
            'password2',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['department'].queryset = (
            Department.objects.filter(is_active=True).order_by('name')
        )

        self.fields['section'].queryset = Section.objects.none()

        department_id = self.data.get('department')

        if department_id:
            self.fields['section'].queryset = Section.objects.filter(
                department_id=department_id
            ).order_by('name')

    def clean_email(self):
        email = self.cleaned_data.get('email')

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                'This email is already registered.'
            )

        return email

    def clean_school_id(self):
        school_id = self.cleaned_data.get('school_id')

        if school_id and StudentProfile.objects.filter(
            school_id__iexact=school_id
        ).exists():
            raise forms.ValidationError(
                'This School ID is already registered.'
            )

        return school_id

    def clean(self):
        cleaned_data = super().clean()

        department = cleaned_data.get('department')
        section = cleaned_data.get('section')

        if department and section:
            if section.department_id != department.id:
                raise forms.ValidationError(
                    'Please select a section belonging to your department.'
                )

        return cleaned_data

    def save(self, commit=True):

        student = super().save(commit=False)

        student.first_name = self.cleaned_data['first_name']
        student.last_name = self.cleaned_data['last_name']
        student.email = self.cleaned_data['email']

        # Student accounts require admin approval.
        student.is_active = False

        if commit:
            student.save()

            StudentProfile.objects.create(
                student=student,

                school_id=self.cleaned_data.get('school_id') or None,
                middle_name=self.cleaned_data.get('middle_name', ''),
                suffix=self.cleaned_data.get('suffix', ''),
                date_of_birth=self.cleaned_data.get('date_of_birth'),
                gender=self.cleaned_data.get('gender', ''),
                contact_number=self.cleaned_data.get('contact_number', ''),
                address=self.cleaned_data.get('address', ''),
                profile_picture=self.cleaned_data.get('profile_picture'),

               
                year_level=self.cleaned_data.get('year_level', ''),

                department=self.cleaned_data['department'],
                section=self.cleaned_data['section'],

                emergency_contact_name=self.cleaned_data.get(
                    'emergency_contact_name', ''
                ),
                emergency_contact_relationship=self.cleaned_data.get(
                    'emergency_contact_relationship', ''
                ),
                emergency_contact_number=self.cleaned_data.get(
                    'emergency_contact_number', ''
                ),

                approval_status='Pending'
            )

        return student


# ==========================================
# STUDENT PROFILE EDIT FORMS
# ==========================================

class StudentAccountUpdateForm(forms.ModelForm):

    class Meta:
        model = User

        fields = [
            'first_name',
            'last_name',
            'email',
        ]

        widgets = {
            'first_name': forms.TextInput(attrs={
                'placeholder': 'Enter first name'
            }),
            'last_name': forms.TextInput(attrs={
                'placeholder': 'Enter last name'
            }),
            'email': forms.EmailInput(attrs={
                'placeholder': 'Enter email address'
            }),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email')

        if User.objects.filter(
            email__iexact=email
        ).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(
                'This email is already being used.'
            )

        return email


class StudentProfileUpdateForm(forms.ModelForm):

    class Meta:
        model = StudentProfile

        fields = [
            'middle_name',
            'suffix',
            'date_of_birth',
            'gender',
            'contact_number',
            'address',
            'profile_picture',
            'emergency_contact_name',
            'emergency_contact_relationship',
            'emergency_contact_number',
        ]

        widgets = {
            'middle_name': forms.TextInput(attrs={
                'placeholder': 'Enter middle name'
            }),
            'suffix': forms.TextInput(attrs={
                'placeholder': 'Optional'
            }),
            'date_of_birth': forms.DateInput(attrs={
                'type': 'date'
            }),
            'gender': forms.Select(),
            'contact_number': forms.TextInput(attrs={
                'placeholder': 'Enter contact number'
            }),
            'address': forms.Textarea(attrs={
                'placeholder': 'Enter your address',
                'rows': 3
            }),
            'emergency_contact_name': forms.TextInput(attrs={
                'placeholder': 'Enter emergency contact name'
            }),
            'emergency_contact_relationship': forms.TextInput(attrs={
                'placeholder': 'Example: Mother, Father, Guardian'
            }),
            'emergency_contact_number': forms.TextInput(attrs={
                'placeholder': 'Enter emergency contact number'
            }),
        }
