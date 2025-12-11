from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.urls import reverse_lazy
from django.views.generic import View, ListView, CreateView, UpdateView, DeleteView, TemplateView, RedirectView
from django.db import models

from core.mixins import StaffRequiredMixin, SuccessMessageMixin
from core.models import User, Book, Device, BookLoan, DeviceLoan, Room, Reservation, MaintenanceInventory, Category, Notification
from .forms import CUserCreationForm, CUserChangeForm, BookForm, DeviceForm, BookLoanForm, DeviceLoanForm, RoomForm, ReservationForm, MaintenanceInventoryForm


# Dashboard
class DashboardView(TemplateView):
    template_name = "panel/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.now().date()

        # --- Summary Cards ---
        context["books_summary"] = {
            "total": Book.objects.count(),
            "available": Book.objects.filter(status="available").count(),
            "borrowed": Book.objects.filter(status="borrowed").count(),
            "lost": Book.objects.filter(status="lost").count(),
        }
        context["devices_summary"] = {
            "total": Device.objects.count(),
            "available": Device.objects.filter(status="available").count(),
            "in_use": Device.objects.filter(status="borrowed").count(),
            "maintenance": MaintenanceInventory.objects.filter(status="in_progress").count(),
            "lost": Device.objects.filter(status="lost").count(),
        }
        context["users_summary"] = {
            "total": User.objects.count(),
            "students": User.objects.filter(role="student").count(),
            "teachers": User.objects.filter(role="teacher").count(),
            "staff": User.objects.filter(role="staff").count(),
        }
        context["rooms_summary"] = {
            "total": Room.objects.count(),
            "available": Room.objects.filter(status="available").count(),
            "unavailable": Room.objects.filter(status="unavailable").count(),
        }

        # --- Recent Activities ---
        context["recent_book_loans"] = BookLoan.objects.order_by('-borrow_date')[:5]
        context["recent_device_loans"] = DeviceLoan.objects.order_by('-borrow_date')[:5]
        context["recent_reservations"] = Reservation.objects.order_by('-date')[:5]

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

    def get_queryset(self):
        queryset = super().get_queryset()

        # Filters
        type_filter = self.request.GET.get("type")
        status_filter = self.request.GET.get("status")
        category_filter = self.request.GET.get("category")
        search_query = self.request.GET.get("q")

        if type_filter:
            queryset = queryset.filter(type=type_filter)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if category_filter:
            queryset = queryset.filter(category__id=category_filter)
        if search_query:
            queryset = queryset.filter(
                models.Q(title_ar__icontains=search_query) |
                models.Q(title_en__icontains=search_query) |
                models.Q(author_ar__icontains=search_query) |
                models.Q(author_en__icontains=search_query)
            )

        return queryset.order_by("-id")  # latest books first

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['book_types'] = Book.Type.choices
        context['book_statuses'] = Book.Status.choices

        context["categories"] = Category.objects.all()
        context["selected_type"] = self.request.GET.get("type")
        context["selected_status"] = self.request.GET.get("status")
        context["selected_category"] = self.request.GET.get("category")
        context["search_query"] = self.request.GET.get("q", "")
        return context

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
    
    def get_queryset(self):
        queryset = super().get_queryset()

        # Filters
        status_filter = self.request.GET.get("status")
        brand_filter = self.request.GET.get("brand")
        search_query = self.request.GET.get("q")

        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if brand_filter:
            queryset = queryset.filter(brand__icontains=brand_filter)
        if search_query:
            queryset = queryset.filter(
                Q(serial_number__icontains=search_query) |
                Q(model__icontains=search_query) |
                Q(brand__icontains=search_query)
            )

        return queryset.order_by("-id")  # latest first

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["device_statuses"] = Device.Status.choices
        context["brands"] = Device.objects.values_list("brand", flat=True).distinct()
        context["selected_status"] = self.request.GET.get("status")
        context["selected_brand"] = self.request.GET.get("brand")
        context["search_query"] = self.request.GET.get("q", "")
        return context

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

    def get_queryset(self):
        queryset = super().get_queryset().select_related("book", "user").order_by("-borrow_date")

        # Filters
        status_filter = self.request.GET.get("status")
        user_filter = self.request.GET.get("user")
        search_query = self.request.GET.get("q")

        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if user_filter:
            queryset = queryset.filter(user__id=user_filter)
        if search_query:
            queryset = queryset.filter(
                Q(book__title_ar__icontains=search_query) |
                Q(book__title_en__icontains=search_query) |
                Q(user__username__icontains=search_query)
            )

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["status_choices"] = BookLoan.Status.choices
        context["users"] = User.objects.all()
        context["selected_status"] = self.request.GET.get("status")
        context["selected_user"] = self.request.GET.get("user")
        context["search_query"] = self.request.GET.get("q", "")
        return context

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

class BookLoanActivateView(StaffRequiredMixin, RedirectView):
    pattern_name = "panel:books_loans_list"

    def get_redirect_url(self, *args, **kwargs):
        loan = get_object_or_404(BookLoan, pk=kwargs["pk"])
        if loan.approve(self.request.user):
            messages.success(self.request, _("Loan activated successfully ✅"))
        else:
            messages.warning(self.request, _("Cannot activate this loan."))
        return super().get_redirect_url()

class BookLoanRejectVeiw(StaffRequiredMixin, RedirectView):
    pattern_name = "panel:books_loans_list"

    def get_redirect_url(self, *args, **kwargs):
        loan = get_object_or_404(BookLoan, pk=kwargs["pk"])
        if loan.reject(self.request.user):
            messages.success(self.request, _("Loan rejected successfully ❌"))
        else:
            messages.warning(self.request, _("Cannot reject this loan."))
        return super().get_redirect_url()

class BookLoanCompleteView(StaffRequiredMixin, RedirectView):
    pattern_name = "panel:books_loans_list"

    def get_redirect_url(self, *args, **kwargs):
        loan = get_object_or_404(BookLoan, pk=kwargs["pk"])
        if loan.return_item():
            messages.success(self.request, _("Loan marked as completed 📚"))
        else:
            messages.warning(self.request, _("Cannot complete this loan."))
        return super().get_redirect_url()


# Device Loans
class DeviceLoanListView(StaffRequiredMixin, ListView):
    model = DeviceLoan
    template_name = "panel/devices_loans/list.html"
    context_object_name = "devices_loans"
    paginate_by = 25

    def get_queryset(self):
        queryset = super().get_queryset().select_related("device", "user").order_by("-borrow_date")

        # Filters
        status_filter = self.request.GET.get("status")
        user_filter = self.request.GET.get("user")
        search_query = self.request.GET.get("q")

        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if user_filter:
            queryset = queryset.filter(user__id=user_filter)
        if search_query:
            queryset = queryset.filter(
                Q(device__serial_number__icontains=search_query) |
                Q(device__brand__icontains=search_query) |
                Q(user__username__icontains=search_query)
            )

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["status_choices"] = DeviceLoan.Status.choices
        context["users"] = User.objects.all()
        context["selected_status"] = self.request.GET.get("status")
        context["selected_user"] = self.request.GET.get("user")
        context["search_query"] = self.request.GET.get("q", "")
        return context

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

class DeviceLoanActivateView(StaffRequiredMixin, RedirectView):
    pattern_name = "panel:devices_loans_list"

    def get_redirect_url(self, *args, **kwargs):
        loan = get_object_or_404(DeviceLoan, pk=kwargs["pk"])
        if loan.approve(self.request.user):
            messages.success(self.request, _("Loan activated successfully ✅"))
        else:
            messages.warning(self.request, _("Cannot activate this loan."))
        return super().get_redirect_url()

class DeviceLoanRejectVeiw(StaffRequiredMixin, RedirectView):
    pattern_name = "panel:devices_loans_list"

    def get_redirect_url(self, *args, **kwargs):
        loan = get_object_or_404(DeviceLoan, pk=kwargs["pk"])
        if loan.reject(self.request.user):
            messages.success(self.request, _("Loan rejected successfully ❌"))
        else:
            messages.warning(self.request, _("Cannot reject this loan."))
        return super().get_redirect_url()

class DeviceLoanCompleteView(StaffRequiredMixin, RedirectView):
    pattern_name = "panel:devices_loans_list"

    def get_redirect_url(self, *args, **kwargs):
        loan = get_object_or_404(DeviceLoan, pk=kwargs["pk"])
        if loan.return_item():
            messages.success(self.request, _("Loan marked as completed 📚"))
        else:
            messages.warning(self.request, _("Cannot complete this loan."))
        return super().get_redirect_url()

# Rooms
class RoomListView(StaffRequiredMixin, ListView):
    model = Room
    template_name = "panel/rooms/list.html"
    context_object_name = "rooms"
    paginate_by = 25

    def get_queryset(self):
        queryset = super().get_queryset()

        # Filters
        status_filter = self.request.GET.get("status")
        search_query = self.request.GET.get("q")

        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if search_query:
            queryset = queryset.filter(
                Q(name_ar__icontains=search_query) |
                Q(name_en__icontains=search_query) |
                Q(location_ar__icontains=search_query) |
                Q(location_en__icontains=search_query)
            )

        return queryset.order_by("-id")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["status_choices"] = Room.Status.choices
        context["selected_status"] = self.request.GET.get("status")
        context["search_query"] = self.request.GET.get("q", "")
        return context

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

    def get_queryset(self):
        queryset = super().get_queryset().select_related("room", "user", "slot").order_by("-date", "-slot__start")

        # Filters
        status_filter = self.request.GET.get("status")
        room_filter = self.request.GET.get("room")
        user_filter = self.request.GET.get("user")
        search_query = self.request.GET.get("q")

        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if room_filter:
            queryset = queryset.filter(room__id=room_filter)
        if user_filter:
            queryset = queryset.filter(user__id=user_filter)
        if search_query:
            queryset = queryset.filter(
                Q(room__name_ar__icontains=search_query) |
                Q(room__name_en__icontains=search_query) |
                Q(user__username__icontains=search_query)
            )

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["status_choices"] = Reservation.Status.choices
        context["rooms"] = Room.objects.all()
        context["users"] = User.objects.all()
        context["selected_status"] = self.request.GET.get("status")
        context["selected_room"] = self.request.GET.get("room")
        context["selected_user"] = self.request.GET.get("user")
        context["search_query"] = self.request.GET.get("q", "")
        return context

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

    def get_queryset(self):
        queryset = super().get_queryset().order_by("-report_date")

        # Filters
        status_filter = self.request.GET.get("status")
        search_query = self.request.GET.get("q")

        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if search_query:
            queryset = queryset.filter(
                models.Q(item__serial_number__icontains=search_query) |
                models.Q(item__model__icontains=search_query) |
                models.Q(description__icontains=search_query)
            )

        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["status_choices"] = MaintenanceInventory.Status.choices
        context["selected_status"] = self.request.GET.get("status")
        context["search_query"] = self.request.GET.get("q", "")
        return context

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

# Notifications AJAX Views
class LoadNotificationsView(StaffRequiredMixin, View):
    """
    Returns latest 20 notifications for the logged-in user and unseen count
    """

    def get(self, request, *args, **kwargs):
        try:
            # Count unseen notifications first (avoid slicing issues)
            unseen_count = Notification.objects.filter(seen=False).count()

            # Get latest 20 notifications
            notifs = Notification.objects.all().order_by('-created_at')[:20]

            data = []
            for n in notifs:
                try:
                    url = n.get_related_url() if hasattr(n, "get_related_url") else "#"
                except Exception:
                    url = "#"

                data.append({
                    "id": n.id,
                    "message": n.message,
                    "url": url,
                    "type": getattr(n, "notif_type", "unknown"),
                    "seen": getattr(n, "seen", False),
                    "time": n.created_at.strftime("%Y-%m-%d %H:%M"),
                })

            return JsonResponse({"data": data, "unseen_count": unseen_count})

        except Exception as e:
            print("❌ Notification loading error:", e)
            return JsonResponse({"error": str(e)}, status=500)

class LoadNotificationsView(StaffRequiredMixin, View):
    """
    Returns latest 20 notifications for the logged-in user and unseen count
    """

    def get(self, request, *args, **kwargs):
        try:
            # Count unseen notifications for current user
            unseen_count = Notification.objects.filter(seen=False).count()

            # Latest 20 notifications for current user
            notifs = Notification.objects.all().order_by('-created_at')[:20]

            data = []
            for n in notifs:
                # Default values
                url = "#"
                message = n.message
                notif_icon = "bi bi-bell"

                # Try getting related URL if method exists
                try:
                    url = n.get_related_url() if hasattr(n, "get_related_url") else "#"
                except Exception:
                    pass

                # Add object info if available
                obj_info = None
                try:
                    if n.object_id and n.notif_type:
                        obj = None
                        if n.notif_type == "book_loan":
                            obj = BookLoan.objects.filter(pk=n.object_id).first()
                            notif_icon = "bi bi-journal-bookmark"
                            if obj:
                                # message = f"{obj.user.get_full_name()} borrowed book '{obj.book.title_ar or obj.book.title_en}'"
                                obj_info = {"name": obj.book.title_ar or obj.book.title_en, "url": url}
                        elif n.notif_type == "device_loan":
                            obj = DeviceLoan.objects.filter(pk=n.object_id).first()
                            notif_icon = "bi bi-laptop"
                            if obj:
                                # message = f"{obj.user.get_full_name()} borrowed device '{obj.device.brand} {obj.device.model or ''}'"
                                obj_info = {"name": f"{obj.device.brand} {obj.device.model or ''}", "url": url}
                        elif n.notif_type == "reservation":
                            obj = Reservation.objects.filter(pk=n.object_id).first()
                            notif_icon = "bi bi-door-closed"
                            if obj:
                                # message = f"{obj.user.get_full_name()} reserved room '{obj.room.name_ar or obj.room.name_en}' on {obj.date}"
                                obj_info = {"name": obj.room.name_ar or obj.room.name_en, "url": url}
                        elif n.notif_type == "book":
                            obj = Book.objects.filter(pk=n.object_id).first()
                            notif_icon = "bi bi-book"
                            if obj:
                                # message = f"Book '{obj.title_ar or obj.title_en}' updated"
                                obj_info = {"name": obj.title_ar or obj.title_en, "url": url}
                        elif n.notif_type == "device":
                            obj = Device.objects.filter(pk=n.object_id).first()
                            notif_icon = "bi bi-phone"
                            if obj:
                                # message = f"Device '{obj.brand} {obj.model or ''}' updated"
                                obj_info = {"name": f"{obj.brand} {obj.model or ''}", "url": url}
                        elif n.notif_type == "room":
                            obj = Room.objects.filter(pk=n.object_id).first()
                            notif_icon = "bi bi-building"
                            if obj:
                                # message = f"Room '{obj.name_ar or obj.name_en}' updated"
                                obj_info = {"name": obj.name_ar or obj.name_en, "url": url}
                except Exception:
                    pass

                # Append notification
                data.append({
                    "id": n.id,
                    "message": message,
                    "url": url,
                    "seen": n.seen,
                    "time": n.created_at.strftime("%Y-%m-%d %H:%M"),
                    "icon": notif_icon,
                    "user": {
                        "full_name": n.user.get_full_name() or n.user.username,
                        "profile_url": f"/panel/users/{n.user.id}/edit/"
                    },
                    "object": obj_info
                })

            return JsonResponse({"data": data, "unseen_count": unseen_count})

        except Exception as e:
            print("❌ Notification loading error:", e)
            return JsonResponse({"error": str(e)}, status=500)

class NotificationListView(StaffRequiredMixin, ListView):
    model = Notification
    template_name = "panel/notifications/list.html"
    context_object_name = "notifications"
    paginate_by = 25

    def get_queryset(self):
        # Only current user's notifications
        return Notification.objects.all().order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        notifications = context['notifications']

        notif_data = []
        for n in notifications:
            url = n.get_related_url() if hasattr(n, "get_related_url") else "#"
            message = n.message
            notif_icon = "bi bi-bell"

            # Object info (optional)
            obj_info = None
            try:
                if n.object_id and n.notif_type:
                    obj = None
                    if n.notif_type == "book_loan":
                        obj = BookLoan.objects.filter(pk=n.object_id).first()
                        notif_icon = "bi bi-journal-bookmark"
                        if obj:
                            obj_info = {
                                "name": obj.book.title_ar or obj.book.title_en,
                                "url": f"/panel/book-loans/{obj.id}/edit/"
                            }
                    elif n.notif_type == "device_loan":
                        obj = DeviceLoan.objects.filter(pk=n.object_id).first()
                        notif_icon = "bi bi-laptop"
                        if obj:
                            obj_info = {
                                "name": f"{obj.device.brand} {obj.device.model or ''}",
                                "url": f"/panel/device-loans/{obj.id}/edit/"
                            }
                    elif n.notif_type == "reservation":
                        obj = Reservation.objects.filter(pk=n.object_id).first()
                        notif_icon = "bi bi-door-closed"
                        if obj:
                            obj_info = {
                                "name": obj.room.name_ar or obj.room.name_en,
                                "url": f"/panel/reservations/{obj.id}/edit/"
                            }
                    elif n.notif_type == "book":
                        obj = Book.objects.filter(pk=n.object_id).first()
                        notif_icon = "bi bi-book"
                        if obj:
                            obj_info = {
                                "name": obj.title_ar or obj.title_en,
                                "url": f"/panel/books/{obj.id}/edit/"
                            }
                    elif n.notif_type == "device":
                        obj = Device.objects.filter(pk=n.object_id).first()
                        notif_icon = "bi bi-phone"
                        if obj:
                            obj_info = {
                                "name": f"{obj.brand} {obj.model or ''}",
                                "url": f"/panel/devices/{obj.id}/edit/"
                            }
                    elif n.notif_type == "room":
                        obj = Room.objects.filter(pk=n.object_id).first()
                        notif_icon = "bi bi-building"
                        if obj:
                            obj_info = {
                                "name": obj.name_ar or obj.name_en,
                                "url": f"/panel/rooms/{obj.id}/edit/"
                            }
            except Exception:
                pass

            notif_data.append({
                "id": n.id,
                "message": message,
                "url": url,
                "seen": n.seen,
                "created_at": n.created_at,
                "icon": notif_icon,
                "user": {
                    "full_name": n.user.get_full_name() or n.user.username,
                    "profile_url": f"/panel/users/{n.user.id}/edit/"
                },
                "object": obj_info
            })

        context['notif_data'] = notif_data
        return context

class MarkNotificationSeenView(StaffRequiredMixin, View):
    """Mark single notification as seen via AJAX"""
    def post(self, request, *args, **kwargs):
        notif_id = request.POST.get("id")
        if notif_id:
            Notification.objects.filter(id=notif_id).update(seen=True)
        unseen_count = Notification.objects.filter(seen=False).count()
        return JsonResponse({"status": "ok", "unseen_count": unseen_count})

class MarkAllNotificationsSeenView(StaffRequiredMixin, View):
    """Mark all notifications as seen via AJAX"""
    def post(self, request, *args, **kwargs):
        Notification.objects.filter(seen=False).update(seen=True)
        return JsonResponse({"status": "ok", "unseen_count": 0})
