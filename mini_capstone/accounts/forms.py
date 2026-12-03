
from django import forms
from django.contrib import messages, redirects
from .models import Department, Event, Announcement, Section, StudentProfile
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm




class EventForm(forms.ModelForm):

    class Meta:
        model = Event

        fields = [
            'event_name',
            'description',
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

    class Meta:
        model = Announcement

        fields = [
            'title',
            'content',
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

        self.fields['existing_event'].queryset = Event.objects.exclude(
            status='Cancelled'
        ).order_by('event_date')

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
        first_name = forms.CharField(max_length=150)
        last_name = forms.CharField(max_length=150)
        email = forms.EmailField()

        department = forms.ModelChoiceField(
            queryset=Department.objects.filter(is_active=True),
            empty_label="Select Department"
        )

        section = forms.ModelChoiceField(
            queryset=Section.objects.none(),
            empty_label="Select Section"
        )

        class Meta:
            model = User
            fields = [
                'username',
                'first_name',
                'last_name',
                'email',
                'department',
                'section',
                'password1',
                'password2'
            ]

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)

            self.fields['department'].queryset = Department.objects.filter(
                is_active=True
            ).order_by('name')

            self.fields['section'].queryset = Section.objects.none()

            department_id = self.data.get('department')

            if department_id:
                self.fields['section'].queryset = Section.objects.filter(
                    department_id=department_id
                ).order_by('name')


        def clean_email(self):
            email = self.cleaned_data.get('email')

            if User.objects.filter(email__iexact=email).exists():
                raise forms.ValidationError("This email is already registered.")

            return email

        def clean(self):
            cleaned_data = super().clean()

            department = cleaned_data.get('department')
            section = cleaned_data.get('section')

            if department and section and section.department_id != department.id:
                raise forms.ValidationError(
                    "Please select a section belonging to your department."
                )

            return cleaned_data

        def save(self, commit=True):
            student = super().save(commit=False)

            student.first_name = self.cleaned_data['first_name']
            student.last_name = self.cleaned_data['last_name']
            student.email = self.cleaned_data['email']
            student.is_active = False

            if commit:
                student.save()

                StudentProfile.objects.create(
                    student=student,
                    department=self.cleaned_data['department'],
                    section=self.cleaned_data['section'],
                    approval_status='Pending'
                )

            return student