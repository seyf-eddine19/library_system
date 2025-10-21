from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import View, TemplateView, ListView, DetailView, CreateView, UpdateView
from django.contrib.auth.views import PasswordResetView
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.translation import gettext_lazy as _
from django.utils.dateparse import parse_date
from django.urls import reverse_lazy
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q
from django.core.paginator import Paginator

from .models import Category, Book, BookLoan, Device, DeviceLoan, Reservation, Room, User, TimeSlot
from django import forms
from datetime import timedelta, date, datetime, time
from django.utils import timezone
from .emails import send_reservation_email, send_reservation_cancellation_email


def error_403(request, exception=None):
    return render(request, "errors/403.html", status=403)

def error_404(request, exception=None):
    return render(request, "errors/404.html", status=404)

def error_500(request):
    return render(request, "errors/500.html", status=500)

class CPasswordResetView(PasswordResetView):
    template_name = 'accounts/password_reset_form.html'
    html_email_template_name = 'accounts/password_reset_email.html'
    subject_template_name = 'accounts/password_reset_subject.txt'
    success_url = reverse_lazy('password_reset_done')

    def form_valid(self, form):
        email = form.cleaned_data['email']
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            messages.error(self.request, _("This email does not exist in our records."))
            return self.form_invalid(form)
        return super().form_valid(form)

    def get_email_context(self, user):
        """إضافة بيانات إضافية للقالب"""
        context = super().get_email_context(user)
        context["full_name_en"] = getattr(user, "full_name_en", "")
        context["department"] = getattr(user, "department", "")
        context["job_title"] = getattr(user, "job_title", "")
        return context


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["full_name_ar", "full_name_en", "email", "phone"]
        widgets = {
            "full_name_ar": forms.TextInput(attrs={"class": "form-control"}),
            "full_name_en": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
        }

class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = ProfileForm
    template_name = "accounts/profile_update.html"
    success_url = reverse_lazy("update_profile")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, _("Profile updated successfully."))
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Please correct the errors below.")
        return super().form_invalid(form)

# الصفحة الرئيسية 
class HomeView(TemplateView):
    template_name = "home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get("q", "").strip()
        lang = self.request.LANGUAGE_CODE

        # Books search
        books = Book.objects.filter(status=Book.Status.AVAILABLE)
        if query:
            if lang == 'ar':
                books = books.filter(Q(title_ar__icontains=query) | Q(author_ar__icontains=query))
            else:
                books = books.filter(Q(title_en__icontains=query) | Q(author_en__icontains=query))

        # Devices search
        devices = Device.objects.filter(status=Device.Status.AVAILABLE)
        if query:
            devices = devices.filter(Q(brand__icontains=query) | Q(model__icontains=query))

        # Rooms search
        rooms = Room.objects.filter(status=Room.Status.AVAILABLE)
        if query:
            if lang == 'ar':
                rooms = rooms.filter(Q(name_ar__icontains=query) | Q(location_ar__icontains=query))
            else:
                rooms = rooms.filter(Q(name_en__icontains=query) | Q(location_en__icontains=query))

        # Context
        context["books"] = books[:10]
        context["devices"] = devices[:10]
        context["rooms"] = rooms[:10]

        context["stats"] = [
            {"label": "Total Books", "value": Book.objects.count()},
            {"label": "Available Books", "value": Book.objects.filter(status=Book.Status.AVAILABLE).count()},
            {"label": "Total Devices", "value": Device.objects.count()},
            {"label": "Available Devices", "value": Device.objects.filter(status=Device.Status.AVAILABLE).count()},
            {"label": "Total Rooms", "value": Room.objects.count()},
            # {"label": "Registered Users", "value": User.objects.count()},
            {"label": "Borrowed Books", "value": BookLoan.objects.filter(status=BookLoan.Status.ACTIVE).count()},
            {"label": "Borrowed Devices", "value": DeviceLoan.objects.filter(status=DeviceLoan.Status.ACTIVE).count()},
        ]

        context["query"] = query
        return context

# الكتب
class BookListView(ListView):
    model = Book
    template_name = "books/list.html"
    context_object_name = "books"
    paginate_by = 20

    def get_queryset(self):
        lang = self.request.LANGUAGE_CODE
        queryset = Book.objects.all()
        category = self.request.GET.get("category")
        status = self.request.GET.get("status")
        type_ = self.request.GET.get("type")
        author = self.request.GET.get("author")
        q = self.request.GET.get("q")

        if category:
            queryset = queryset.filter(category_id=category)
        if status:
            queryset = queryset.filter(status=status)
        if type_:
            queryset = queryset.filter(type=type_)
        if author:
            queryset = queryset.filter(
                Q(author_ar__icontains=author) |
                Q(author_en__icontains=author)
            )
        if q:
            queryset = queryset.filter(
                Q(title_ar__icontains=q) |
                Q(title_en__icontains=q) |
                Q(author_ar__icontains=q) |
                Q(author_en__icontains=q)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Category.objects.all()
        context["filters"] = self.request.GET
        return context

class BookDetailView(DetailView):
    model = Book
    template_name = "books/detail.html"
    context_object_name = "book"

class BorrowBookView(LoginRequiredMixin, CreateView):
    model = BookLoan
    fields = []
    template_name = "books/borrow.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["book"] = get_object_or_404(Book, pk=self.kwargs["pk"])
        return context

    def form_valid(self, form):
        book = get_object_or_404(Book, pk=self.kwargs["pk"])

        # Check availability
        if book.status != Book.Status.AVAILABLE:
            messages.error(self.request, _("This book is not available for borrowing."))
            return redirect("book_detail", pk=book.pk)

        loan_period_days = 30
        due_date = date.today() + timedelta(days=loan_period_days)

        BookLoan.objects.create(
            user=self.request.user,
            book=book,
            status=BookLoan.Status.ACTIVE,
            due_date=due_date,
        )

        # Update book status
        book.status = Book.Status.BORROWED
        book.save()

        messages.success(
            self.request,
            _("Book borrowed successfully: %(title)s. Due on %(due)s") % {
                "title": book,
                "due": due_date.strftime("%Y-%m-%d")
            }
        )
        return redirect("user_loans")


# الأجهزة
class DeviceListView(ListView):
    model = Device
    template_name = "devices/list.html"
    context_object_name = "devices"
    paginate_by = 20

    def get_queryset(self):
        queryset = Device.objects.all()
        status = self.request.GET.get("status")
        brand = self.request.GET.get("brand")
        model_ = self.request.GET.get("model")
        q = self.request.GET.get("q")

        if status:
            queryset = queryset.filter(status=status)
        if brand:
            queryset = queryset.filter(brand__icontains=brand)
        if model_:
            queryset = queryset.filter(model__icontains=model_)
        if q:
            queryset = queryset.filter(
                Q(brand__icontains=q) |
                Q(model__icontains=q) |
                Q(serial_number__icontains=q)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filters"] = self.request.GET
        return context

class DeviceDetailView(DetailView):
    model = Device
    template_name = "devices/detail.html"
    context_object_name = "device"

class BorrowDeviceView(LoginRequiredMixin, CreateView):
    model = DeviceLoan
    fields = []
    template_name = "devices/borrow.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["device"] = get_object_or_404(Device, pk=self.kwargs["pk"])
        return context

    def form_valid(self, form):
        device = get_object_or_404(Device, pk=self.kwargs["pk"])

        # Check availability
        if device.status != Device.Status.AVAILABLE:
            messages.error(self.request, _("This device is not available for borrowing."))
            return redirect("device_detail", pk=device.pk)
        
        loan_period_days = 30
        due_date = date.today() + timedelta(days=loan_period_days)
        # Create loan
        DeviceLoan.objects.create(
            user=self.request.user,
            device=device,
            status=DeviceLoan.Status.ACTIVE,
            due_date=due_date,
        )

        # Update device status
        device.status = Device.Status.BORROWED
        device.save()

        messages.success(
            self.request,
            _("Device borrowed successfully: %(device)s") % {"device": device}
        )
        return redirect("user_loans")


# الغرف
class RoomListView(ListView):
    model = Room
    template_name = "rooms/list.html"
    context_object_name = "rooms"
    paginate_by = 20

    def get_queryset(self):
        lang = self.request.LANGUAGE_CODE
        queryset = Room.objects.all()

        # Basic filters from GET
        status = self.request.GET.get("status")
        name = self.request.GET.get("name")
        location = self.request.GET.get("location")
        capacity = self.request.GET.get("capacity")
        start_date_str = self.request.GET.get("start_date")
        end_date_str = self.request.GET.get("end_date")
        q = self.request.GET.get("q")

        if status:
            queryset = queryset.filter(status=status)

        if name:
            if lang == "ar":
                queryset = queryset.filter(name_ar__icontains=name)
            else:
                queryset = queryset.filter(name_en__icontains=name)

        if location:
            if lang == "ar":
                queryset = queryset.filter(location_ar__icontains=location)
            else:
                queryset = queryset.filter(location_en__icontains=location)

        if capacity:
            try:
                queryset = queryset.filter(capacity__gte=int(capacity))
            except ValueError:
                pass

        if q:
            queryset = queryset.filter(
                Q(name_ar__icontains=q) |
                Q(name_en__icontains=q) |
                Q(location_ar__icontains=q) |
                Q(location_en__icontains=q)
            )

        # Filter by reservation dates
        start_date = parse_date(start_date_str) if start_date_str else None
        end_date = parse_date(end_date_str) if end_date_str else None
        if start_date and end_date:
            reserved_rooms = Reservation.objects.filter(
                date__range=[start_date, end_date]
            ).values_list("room_id", flat=True)
            queryset = queryset.exclude(id__in=reserved_rooms)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filters"] = self.request.GET
        return context

class RoomDetailView(LoginRequiredMixin, View):
    template_name = "rooms/detail.html"

    def get(self, request, pk):
        room = get_object_or_404(Room, pk=pk)
        return render(request, self.template_name, {"room": room})

    def post(self, request, pk):
        room = get_object_or_404(Room, pk=pk)
        date_str = request.POST.get("date")
        slot_hour = request.POST.get("slot")

        if not date_str or not slot_hour:
            return render(request, self.template_name, {"room": room, "error": _("Please select a date and a time slot.")})

        date = datetime.strptime(date_str, "%Y-%m-%d").date()
        slot_hour = int(slot_hour)

        # إنشاء فترة زمنية مؤقتة أو استرجاعها
        slot = TimeSlot.objects.filter(start__hour=slot_hour).first()
        if not slot:
            slot = TimeSlot.objects.create(
                start=time(hour=slot_hour),
                end=time(hour=slot_hour + 1)
            )

        # التحقق من التكرار
        if Reservation.objects.filter(room=room, date=date, slot=slot).exists():
            return render(request, self.template_name, {"room": room, "error": _("This time slot is already reserved.")})

        # إنشاء الحجز
        reservation = Reservation.objects.create(
            room=room,
            user=request.user,
            date=date,
            slot=slot,
            status=Reservation.Status.PENDING
        )

        # Send confirmation email
        try:
            confirm_url = request.build_absolute_uri(
                reverse_lazy('confirm_reservation', kwargs={'pk': reservation.pk})
            )
            send_reservation_email(reservation, confirm_url)
            messages.success(request, _("Reservation created. A confirmation email has been sent within an hour."))
        except Exception as e:
            messages.warning(request, _("Reservation created, but an error occurred sending the email: ") + str(e))

        return redirect("room_detail", pk=room.id)

class ConfirmReservationView(LoginRequiredMixin, View):
    def post(self, request, pk):
        reservation = get_object_or_404(Reservation, pk=pk, user=request.user)

        if reservation.status != Reservation.Status.PENDING:
            messages.info(request, _("This reservation has already been processed."))
            return redirect("user_reservations")

        now = timezone.now()
        if now - reservation.created_at > timedelta(hours=1):
            reservation.status = Reservation.Status.CANCELED
            reservation.save()
            try:
                send_reservation_cancellation_email(reservation)
                messages.error(request, _("The confirmation period has expired. The reservation was canceled and an email has been sent."))
            except Exception as e:
                messages.error(request, _("The confirmation period expired and was canceled, but an error occurred sending the email: ") + str(e))
        else:
            reservation.status = Reservation.Status.CONFIRMED
            reservation.confirmed_at = now
            reservation.save()
            messages.success(request, _("Reservation confirmed successfully."))

        return redirect("user_reservations")

# Available slots API إحضار الفترات المتاحة
class AvailableSlotsView(View):
    def get(self, request):
        room_id = request.GET.get("room_id")
        date_str = request.GET.get("date")

        if not (room_id and date_str):
            return JsonResponse({"error": "Missing parameters"}, status=400)

        room = get_object_or_404(Room, pk=room_id)
        date = datetime.strptime(date_str, "%Y-%m-%d").date()

        # إعداد جميع الساعات من 8 إلى 19
        slots = []
        for hour in range(8, 20):
            slot_label = f"{hour:02d}:00 - {hour+1:02d}:00"
            slots.append({
                "id": hour,
                "label": slot_label,
                "reserved": False,
                "reservation_status": None
            })

        # جلب الحجزات الحالية بما فيها الملغاة
        reservations = Reservation.objects.filter(room=room, date=date)
        
        # طباعة الحجزات في الـ console
        print(f"Reservations for Room {room} on {date}:")
        for res in reservations:
            print(f"  - User: {res.user}, Slot: {res.slot.start if res.slot else 'N/A'}, Status: {res.status}")

        # تحديث الساعات
        for res in reservations:
            if res.slot:
                for slot in slots:
                    if slot["id"] == res.slot.start.hour:
                        # علامة محجوزة فقط إذا ليست ملغاة
                        if res.status != Reservation.Status.CANCELED:
                            slot["reserved"] = True
                        slot["reservation_status"] = res.status

        return JsonResponse({"room": str(room), "date": str(date), "slots": slots})

# لوحة المستفيد
class UserDashboardView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["active_books_loans"] = BookLoan.objects.filter(
            user=self.request.user, return_date__isnull=True
        )
        context["active_devices_loans"] = DeviceLoan.objects.filter(
            user=self.request.user, return_date__isnull=True
        )
        context["reservations"] = Reservation.objects.filter(user=self.request.user)
        return context

class UserLoansView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/loans.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["books_loans"] = BookLoan.objects.filter(user=self.request.user)
        context["devices_loans"] = DeviceLoan.objects.filter(user=self.request.user)
        return context

class RenewBookView(View):
    def get(self, request, pk):
        loan = get_object_or_404(BookLoan, pk=pk, user=request.user)

        if loan.status != BookLoan.Status.ACTIVE:
            messages.warning(request, _("You cannot renew this loan."))
            return redirect("user_loans")

        # Add 7 days (or customize) to due_date
        loan.due_date += timedelta(days=7)
        loan.renewals += 1
        loan.save()

        messages.success(request, _("Book loan renewed successfully."))
        return redirect("user_loans")

class ReturnBookView(View):
    def post(self, request, pk):
        loan = get_object_or_404(BookLoan, pk=pk, user=request.user)
        if loan.status == 'active':
            loan.return_loan()
            messages.success(request, _("Book returned successfully."))
        return redirect('user_loans')


class RenewDeviceView(View):
    def get(self, request, pk):
        loan = get_object_or_404(DeviceLoan, pk=pk, user=request.user)

        if loan.status != DeviceLoan.Status.ACTIVE:
            messages.warning(request, _("You cannot renew this device loan."))
            return redirect("user_loans")

        # Add 7 days (or customize) to due_date
        loan.due_date += timedelta(days=7)
        loan.renewals += 1
        loan.save()

        messages.success(request, _("Device loan renewed successfully."))
        return redirect("user_loans")

class ReturnDeviceView(View):
    def post(self, request, pk):
        loan = get_object_or_404(DeviceLoan, pk=pk, user=request.user)
        if loan.status == 'active':
            loan.return_loan()
            messages.success(request, _("Device returned successfully."))
        return redirect('user_loans')


class UserReservationsView(LoginRequiredMixin, ListView):
    model = Reservation
    template_name = "dashboard/reservations.html"
    context_object_name = "reservations"

    def get_queryset(self):
        return Reservation.objects.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['today'] = timezone.now().date()  # Pass current date
        return context
    from django.views import View

class CancelReservationView(View):
    def post(self, request, pk):
        reservation = get_object_or_404(Reservation, pk=pk, user=request.user)
        today = timezone.now().date()

        # --- Check eligibility ---
        if reservation.date < today:
            messages.error(request, _("You cannot cancel a past reservation."))
            return redirect("user_reservations")

        if reservation.status not in [Reservation.Status.PENDING, Reservation.Status.CONFIRMED]:
            messages.warning(request, _("You cannot cancel this reservation."))
            return redirect("user_reservations")

        # --- Delete reservation ---
        reservation.delete()
        messages.success(request, _("Reservation deleted successfully. The slot is now available for others."))

        return redirect("user_reservations")
