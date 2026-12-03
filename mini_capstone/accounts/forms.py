
from django import forms
from django.contrib import messages, redirects
from .models import Department, Event, Announcement, Section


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