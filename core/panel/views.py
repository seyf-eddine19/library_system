from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, TemplateView

from core.mixins import StaffRequiredMixin, SuccessMessageMixin
from core.models import User, Book, Device, BookLoan, DeviceLoan, Room, Reservation, MaintenanceInventory, Category
from .forms import CUserCreationForm, CUserChangeForm, BookForm, DeviceForm, BookLoanForm, DeviceLoanForm, RoomForm, ReservationForm, MaintenanceInventoryForm


# Dashboard
class DashboardView(StaffRequiredMixin, TemplateView):
    template_name = "panel/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Totals
        context["total_books"] = Book.objects.count()
        context["total_devices"] = Device.objects.count()
        context["total_users"] = User.objects.count()

        # Loans
        context["active_books_loans"] = BookLoan.objects.filter(status="active").count()
        context["active_devices_loans"] = DeviceLoan.objects.filter(status="active").count()
        context["overdue_books_loans"] = BookLoan.objects.filter(
            status="active", due_date__lt=timezone.now().date()
        ).count()
        context["overdue_devices_loans"] = DeviceLoan.objects.filter(
            status="active", due_date__lt=timezone.now().date()
        ).count()

        # Rooms & Reservations
        context["total_rooms"] = Room.objects.count()
        context["today_reservations"] = Reservation.objects.filter(
            date=timezone.now().date()
        ).count()

        # Maintenance
        context["maintenance_in_progress"] = MaintenanceInventory.objects.filter(
            status="in_progress"
        ).count()

        return context

# Users
class UserListView(StaffRequiredMixin, ListView):
    model = User
    template_name = "panel/users/list.html"
    context_object_name = "users"
    paginate_by = 25

class UserCreateView(StaffRequiredMixin, SuccessMessageMixin, CreateView):
    model = User
    form_class = CUserCreationForm
    template_name = "panel/users/form.html"
    success_url = reverse_lazy("panel:users_list")
    success_message = _("User added successfully.")
    error_message = _("Failed to add user. Please check the input.")

class UserUpdateView(StaffRequiredMixin, SuccessMessageMixin, UpdateView):
    model = User
    form_class = CUserChangeForm
    template_name = "panel/users/form.html"
    success_url = reverse_lazy("panel:users_list")
    success_message = _("User updated successfully.")
    error_message = _("Failed to update user. Please check the input.")

class UserDeleteView(StaffRequiredMixin, SuccessMessageMixin, DeleteView):
    model = User
    template_name = "panel/delete.html"
    success_url = reverse_lazy("panel:users_list")
    success_message = _("User deleted successfully.")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # رابط الرجوع عند الضغط على "Cancel"
        context['cancel_url'] = self.success_url
        return context


# Categories
@login_required
def category_manage(request):
    edit_id = request.GET.get("edit")
    delete_id = request.GET.get("delete")

    # --- Delete ---
    if delete_id:
        if not request.user.has_perm("core.delete_category") and not request.user.is_superuser:
            messages.error(request, _("You do not have permission to delete a category"))
            return redirect("panel:category_manage")

        obj = get_object_or_404(Category, pk=delete_id)
        obj.delete()
        messages.success(request, _("Category deleted successfully"))
        return redirect("panel:category_manage")

    # --- Add / Edit ---
    if request.method == "POST":
        name_ar = request.POST.get("category_ar")
        name_en = request.POST.get("category_en")

        if edit_id:  # Edit
            if not request.user.has_perm("core.change_category") and not request.user.is_superuser:
                messages.error(request, _("You do not have permission to edit a category"))
                return redirect("panel:category_manage")

            obj = get_object_or_404(Category, pk=edit_id)
            obj.category_ar = name_ar
            obj.category_en = name_en
            obj.save()
            messages.success(request, _("Category updated successfully"))

        else:  # Add
            if not request.user.has_perm("core.add_category") and not request.user.is_superuser:
                messages.error(request, _("You do not have permission to add a category"))
                return redirect("panel:category_manage")

            Category.objects.create(category_ar=name_ar, category_en=name_en)
            messages.success(request, _("Category added successfully"))

        return redirect("panel:category_manage")

    # --- Render ---
    categories = Category.objects.all()
    current_edit = None
    if edit_id:
        current_edit = get_object_or_404(Category, pk=edit_id)

    return render(request, "panel/categories/manage.html", {
        "categories": categories,
        "current_edit": current_edit,
    })


# Books
class BookListView(StaffRequiredMixin, ListView):
    model = Book
    template_name = "panel/books/list.html"
    context_object_name = "books"
    paginate_by = 25

class BookCreateView(StaffRequiredMixin, SuccessMessageMixin, CreateView):
    model = Book
    form_class = BookForm
    template_name = "panel/books/form.html"
    success_url = reverse_lazy("panel:books_list")
    success_message = _("Book added successfully.")
    error_message = _("Failed to add book. Please check the input.")

class BookUpdateView(StaffRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Book
    form_class = BookForm
    template_name = "panel/books/form.html"
    success_url = reverse_lazy("panel:books_list")
    success_message = _("Book updated successfully.")
    error_message = _("Failed to update book. Please check the input.")

class BookDeleteView(StaffRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Book
    template_name = "panel/delete.html"
    success_url = reverse_lazy("panel:books_list")
    success_message = _("Book deleted successfully.")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = self.success_url
        return context


# Devices
class DeviceListView(StaffRequiredMixin, ListView):
    model = Device
    template_name = "panel/devices/list.html"
    context_object_name = "devices"
    paginate_by = 25

class DeviceCreateView(StaffRequiredMixin, SuccessMessageMixin, CreateView):
    model = Device
    form_class = DeviceForm
    template_name = "panel/devices/form.html"
    success_url = reverse_lazy("panel:devices_list")
    success_message = _("Device added successfully.")
    error_message = _("Failed to add device. Please check the input.")

class DeviceUpdateView(StaffRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Device
    form_class = DeviceForm
    template_name = "panel/devices/form.html"
    success_url = reverse_lazy("panel:devices_list")
    success_message = _("Device updated successfully.")
    error_message = _("Failed to update device. Please check the input.")

class DeviceDeleteView(StaffRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Device
    template_name = "panel/delete.html"
    success_url = reverse_lazy("panel:devices_list")
    success_message = _("Device deleted successfully.")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = self.success_url
        return context


# Book Loans
class BookLoanListView(StaffRequiredMixin, ListView):
    model = BookLoan
    template_name = "panel/books_loans/list.html"
    context_object_name = "books_loans"
    paginate_by = 25

class BookLoanCreateView(StaffRequiredMixin, SuccessMessageMixin, CreateView):
    model = BookLoan
    form_class = BookLoanForm
    template_name = "panel/books_loans/form.html"
    success_url = reverse_lazy("panel:books_loans_list")
    success_message = _("Book loan added successfully.")

class BookLoanUpdateView(StaffRequiredMixin, SuccessMessageMixin, UpdateView):
    model = BookLoan
    form_class = BookLoanForm
    template_name = "panel/books_loans/form.html"
    success_url = reverse_lazy("panel:books_loans_list")
    success_message = _("Book loan updated successfully.")

class BookLoanDeleteView(StaffRequiredMixin, SuccessMessageMixin, DeleteView):
    model = BookLoan
    template_name = "panel/delete.html"
    success_url = reverse_lazy("panel:books_loans_list")
    success_message = _("Book loan deleted successfully.")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = self.success_url
        return context


# Device Loans
class DeviceLoanListView(StaffRequiredMixin, ListView):
    model = DeviceLoan
    template_name = "panel/devices_loans/list.html"
    context_object_name = "devices_loans"
    paginate_by = 25

class DeviceLoanCreateView(StaffRequiredMixin, SuccessMessageMixin, CreateView):
    model = DeviceLoan
    form_class = DeviceLoanForm
    template_name = "panel/devices_loans/form.html"
    success_url = reverse_lazy("panel:devices_loans_list")
    success_message = _("Device loan added successfully.")

class DeviceLoanUpdateView(StaffRequiredMixin, SuccessMessageMixin, UpdateView):
    model = DeviceLoan
    form_class = DeviceLoanForm
    template_name = "panel/devices_loans/form.html"
    success_url = reverse_lazy("panel:devices_loans_list")
    success_message = _("Device loan updated successfully.")

class DeviceLoanDeleteView(StaffRequiredMixin, SuccessMessageMixin, DeleteView):
    model = DeviceLoan
    template_name = "panel/delete.html"
    success_url = reverse_lazy("panel:devices_loans_list")
    success_message = _("Device loan deleted successfully.")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = self.success_url
        return context


# Rooms
class RoomListView(StaffRequiredMixin, ListView):
    model = Room
    template_name = "panel/rooms/list.html"
    context_object_name = "rooms"
    paginate_by = 25

class RoomCreateView(StaffRequiredMixin, SuccessMessageMixin, CreateView):
    model = Room
    form_class = RoomForm
    template_name = "panel/rooms/form.html"
    success_url = reverse_lazy("panel:rooms_list")
    success_message = _("Room added successfully.")
    error_message = _("Failed to add room. Please check the input.")

class RoomUpdateView(StaffRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Room
    form_class = RoomForm
    template_name = "panel/rooms/form.html"
    success_url = reverse_lazy("panel:rooms_list")
    success_message = _("Room updated successfully.")
    error_message = _("Failed to update room. Please check the input.")

class RoomDeleteView(StaffRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Room
    template_name = "panel/delete.html"
    success_url = reverse_lazy("panel:rooms_list")
    success_message = _("Room deleted successfully.")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = self.success_url
        return context


# Reservations
class ReservationListView(StaffRequiredMixin, ListView):
    model = Reservation
    template_name = "panel/reservations/list.html"
    context_object_name = "reservations"
    paginate_by = 25

class ReservationCreateView(StaffRequiredMixin, SuccessMessageMixin, CreateView):
    model = Reservation
    form_class = ReservationForm
    template_name = "panel/reservations/form.html"
    success_url = reverse_lazy("panel:reservations_list")
    success_message = _("Reservation added successfully.")
    error_message = _("Failed to add reservation. Please check the input.")

class ReservationUpdateView(StaffRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Reservation
    form_class = ReservationForm
    template_name = "panel/reservations/form.html"
    success_url = reverse_lazy("panel:reservations_list")
    success_message = _("Reservation updated successfully.")
    error_message = _("Failed to update reservation. Please check the input.")

class ReservationDeleteView(StaffRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Reservation
    template_name = "panel/delete.html"
    success_url = reverse_lazy("panel:reservations_list")
    success_message = _("Reservation deleted successfully.")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = self.success_url
        return context


# Maintenance / Inventory
class MaintenanceInventoryListView(StaffRequiredMixin, ListView):
    model = MaintenanceInventory
    template_name = "panel/maintenance/list.html"
    context_object_name = "maintenance_records"
    paginate_by = 25

class MaintenanceInventoryCreateView(StaffRequiredMixin, SuccessMessageMixin, CreateView):
    model = MaintenanceInventory
    form_class = MaintenanceInventoryForm
    template_name = "panel/maintenance/form.html"
    success_url = reverse_lazy("panel:maintenance_list")
    success_message = _("Maintenance record added successfully.")
    error_message = _("Failed to add maintenance record. Please check the input.")

class MaintenanceInventoryUpdateView(StaffRequiredMixin, SuccessMessageMixin, UpdateView):
    model = MaintenanceInventory
    form_class = MaintenanceInventoryForm
    template_name = "panel/maintenance/form.html"
    success_url = reverse_lazy("panel:maintenance_list")
    success_message = _("Maintenance record updated successfully.")
    error_message = _("Failed to update maintenance record. Please check the input.")

class MaintenanceInventoryDeleteView(StaffRequiredMixin, SuccessMessageMixin, DeleteView):
    model = MaintenanceInventory
    template_name = "panel/delete.html"
    success_url = reverse_lazy("panel:maintenance_list")
    success_message = _("Maintenance record deleted successfully.")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = self.success_url
        return context


# Reports
class ReportsView(StaffRequiredMixin, TemplateView):
    template_name = "panel/reports.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Totals
        context["total_books"] = Book.objects.count()
        context["total_devices"] = Device.objects.count()
        context["total_users"] = User.objects.count()

        # Loans
        context["total_books_loans"] = BookLoan.objects.count()
        context["total_devices_loans"] = DeviceLoan.objects.count()
        context["overdue_books_loans"] = BookLoan.objects.filter(returned=False, return_date__lt=timezone.now().date()).count()
        context["overdue_devices_loans"] = DeviceLoan.objects.filter(returned=False, return_date__lt=timezone.now().date()).count()

        # Rooms & Reservations
        context["total_rooms"] = Room.objects.count()
        context["total_reservations"] = Reservation.objects.count()

        # Maintenance
        context["maintenance_in_progress"] = MaintenanceInventory.objects.filter(status="in_progress").count()

        return context
