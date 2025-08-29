from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Booking, UserProfile, TravelOption
import json

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    
    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        if commit:
            user.save()
            UserProfile.objects.create(user=user)
        return user

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['phone_number', 'date_of_birth', 'address']
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'address': forms.Textarea(attrs={'rows': 3}),
        }

class UserUpdateForm(forms.ModelForm):
    email = forms.EmailField()
    
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']

class TravelSearchForm(forms.Form):
    TRAVEL_TYPES = [('', 'All Types')] + TravelOption.TRAVEL_TYPES
    
    travel_type = forms.ChoiceField(choices=TRAVEL_TYPES, required=False)
    source = forms.CharField(max_length=100, required=False)
    destination = forms.CharField(max_length=100, required=False)
    departure_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'})
    )

class BookingForm(forms.ModelForm):
    passenger_names = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 3,
            'placeholder': 'Enter passenger names (one per line)'
        }),
        help_text='Enter one passenger name per line'
    )
    
    class Meta:
        model = Booking
        fields = ['number_of_seats', 'passenger_names']
    
    def __init__(self, *args, **kwargs):
        self.travel_option = kwargs.pop('travel_option', None)
        super().__init__(*args, **kwargs)
        
        if self.travel_option:
            self.fields['number_of_seats'].widget.attrs.update({
                'max': self.travel_option.available_seats,
                'min': 1
            })
    
    def clean_number_of_seats(self):
        seats = self.cleaned_data['number_of_seats']
        if self.travel_option and seats > self.travel_option.available_seats:
            raise forms.ValidationError(
                f'Only {self.travel_option.available_seats} seats available'
            )
        return seats
    
    def clean_passenger_names(self):
        names = self.cleaned_data['passenger_names'].strip()
        if not names:
            raise forms.ValidationError('Please provide at least one passenger name')
        
        name_list = [name.strip() for name in names.split('\n') if name.strip()]
        seats = self.cleaned_data.get('number_of_seats', 0)
        
        if len(name_list) != seats:
            raise forms.ValidationError(
                f'Please provide exactly {seats} passenger names'
            )
        
        return name_list
