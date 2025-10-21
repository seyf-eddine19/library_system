from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.utils.translation import gettext_lazy as _
from core.models import User, Book, Device, BookLoan, DeviceLoan, Room, Reservation, MaintenanceInventory


class CUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ["email", "username", "full_name_ar", "full_name_en", "phone", "role", "is_active", "is_staff"]

class CUserChangeForm(UserChangeForm):
    password = None  # hide password field if used in profile edit
    class Meta:
        model = User
        fields = [ "email", "username", "full_name_ar", "full_name_en", "phone", "role" ]


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ["title_ar", "title_en", "author_ar", "author_en", "category", "type", "status", "location", "cover"]
        widgets = {
            "title_ar": forms.TextInput(attrs={"class": "form-control"}),
            "title_en": forms.TextInput(attrs={"class": "form-control"}),
            "author_ar": forms.TextInput(attrs={"class": "form-control"}),
            "author_en": forms.TextInput(attrs={"class": "form-control"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "copies": forms.NumberInput(attrs={"class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "location": forms.TextInput(attrs={"class": "form-control"}),
        }


class DeviceForm(forms.ModelForm):
    class Meta:
        model = Device
        fields = ["serial_number", "brand", "model", "status", "location", "image"]
        widgets = {
            "serial_number": forms.TextInput(attrs={"class": "form-control"}),
            "brand": forms.TextInput(attrs={"class": "form-control"}),
            "model": forms.TextInput(attrs={"class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "location": forms.TextInput(attrs={"class": "form-control"}),
        }


class BookLoanForm(forms.ModelForm):
    class Meta:
        model = BookLoan
        fields = ["user", "book", "due_date", "return_date", "renewals", "fine", "status"]
        # widgets = {
        #     "due_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        #     "return_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        #     "status": forms.Select(attrs={"class": "form-select"}),
        #     "renewals": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
        #     "fine": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
        #     "user": forms.Select(attrs={"class": "form-select"}),
        #     "book": forms.Select(attrs={"class": "form-select"}),
        # }


class DeviceLoanForm(forms.ModelForm):
    class Meta:
        model = DeviceLoan
        fields = ["user", "device", "due_date", "return_date", "renewals", "fine", "status"]


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = "__all__"


class ReservationForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = "__all__"


class MaintenanceInventoryForm(forms.ModelForm):
    class Meta:
        model = MaintenanceInventory
        fields = "__all__"
