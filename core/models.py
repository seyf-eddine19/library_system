from django.db import models
from django.contrib.auth.models import AbstractUser, Group, Permission
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from datetime import timedelta

# جدول المستفيدين (Users)
class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "student", _("Student")
        TEACHER = "teacher", _("Teacher")
        VISITOR = "visitor", _("Visitor")
        STAFF = "staff", _("Staff")
        ADMIN = "admin", _("Admin")

    username = models.CharField(_("Username"), max_length=150, unique=True)
    email = models.EmailField(_("Email"), unique=True)

    full_name_ar = models.CharField(_("Full Name (Arabic)"), max_length=150)
    full_name_en = models.CharField(_("Full Name (English)"), max_length=150, blank=True, null=True)

    phone = models.CharField(_("Phone"), max_length=20, blank=True, null=True)
    role = models.CharField(_("Role"), max_length=20, choices=Role.choices, default=Role.STUDENT)
    join_date = models.DateField(_("Join Date"), auto_now_add=True)

    groups = models.ManyToManyField(
        Group,
        verbose_name=_('groups'),
        blank=True,
        related_name="custom_user_set",
        related_query_name="custom_user",
        help_text=_(
            'The groups this user belongs to. A user will get all permissions '
            'granted to each of their groups.'
        ),
    )

    user_permissions = models.ManyToManyField(
        Permission,
        verbose_name=_('user permissions'),
        blank=True,
        related_name="custom_user_set",
        related_query_name="custom_user",
        help_text=_('Specific permissions for this user.'),
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "full_name_ar"]

    def __str__(self):
        return self.full_name_ar or self.username

    class Meta:
        verbose_name = _("User")
        verbose_name_plural = _("Users")
    
# جدول الفئات
class Category(models.Model):
    category_ar = models.CharField(_("Category (Arabic)"), max_length=100, blank=True, null=True)
    category_en = models.CharField(_("Category (English)"), max_length=100, blank=True, null=True)

    class Meta:
        verbose_name = _("Category")
        verbose_name_plural = _("Categories")

    def __str__(self):
        return f"{self.category_ar} / {self.category_en}"

# جدول الكتب
class Book(models.Model):
    class Type(models.TextChoices):
        BOOK = "book", _("Book")
        MAGAZINE = "magazine", _("Magazine")
        MEDIA = "media", _("Media")

    class Status(models.TextChoices):
        AVAILABLE = "available", _("Available")
        BORROWED = "borrowed", _("Borrowed")
        LOST = "lost", _("Lost")
        DAMAGED = "damaged", _("Damaged")

    title_ar = models.CharField(_("Title (Arabic)"), max_length=200)
    title_en = models.CharField(_("Title (English)"), max_length=200, blank=True, null=True)

    author_ar = models.CharField(_("Author (Arabic)"), max_length=150, blank=True, null=True)
    author_en = models.CharField(_("Author (English)"), max_length=150, blank=True, null=True)

    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Category"))
    type = models.CharField(_("Type"), max_length=20, choices=Type.choices, default=Type.BOOK)
    status = models.CharField(_("Status"), max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    location = models.CharField(_("Location"), max_length=100, blank=True, null=True)
    cover = models.ImageField(_("Cover Image"), upload_to="books/covers/", blank=True, null=True)

    def __str__(self):
        return self.title_ar or self.title_en

    class Meta:
        verbose_name = _("Book")
        verbose_name_plural = _("Books")

# جدول الأجهزة
class Device(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", _("Available")
        BORROWED = "borrowed", _("Borrowed")
        LOST = "lost", _("Lost")
        DAMAGED = "damaged", _("Damaged")

    serial_number = models.CharField(_("Serial Number / Barcode"), max_length=100, unique=True)
    brand = models.CharField(_("Brand"), max_length=100)
    model = models.CharField(_("Model"), max_length=100, blank=True, null=True)
    image = models.ImageField(_("Device Image"), upload_to="devices/images/", blank=True, null=True)
    status = models.CharField(_("Status"), max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    location = models.CharField(_("Location"), max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.brand} {self.model or ''} ({self.serial_number})"

    class Meta:
        verbose_name = _("Device")
        verbose_name_plural = _("Devices")

# جدول الإعارات
class BookLoan(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        COMPLETED = "completed", _("Completed")
        OVERDUE = "overdue", _("Overdue")

    user = models.ForeignKey("core.User", on_delete=models.CASCADE, verbose_name=_("User"))
    book = models.ForeignKey("core.Book", on_delete=models.CASCADE, verbose_name=_("Book"))
    borrow_date = models.DateField(_("Borrow Date"), auto_now_add=True)
    due_date = models.DateField(_("Due Date"))
    return_date = models.DateField(_("Return Date"), blank=True, null=True)
    renewals = models.PositiveIntegerField(_("Renewals"), default=0)
    fine = models.DecimalField(_("Fine"), max_digits=6, decimal_places=2, default=0)
    status = models.CharField(_("Status"), max_length=20, choices=Status.choices, default=Status.ACTIVE)
    returned = models.BooleanField(_("Returned"), default=False)

    def __str__(self):
        return f"{self.user} → {self.book}"

    class Meta:
        verbose_name = _("Book Loan")
        verbose_name_plural = _("Book Loans")

    # Calculate fine dynamically
    def calculate_fine(self):
        if self.returned:
            return 0
        today = timezone.now().date()
        overdue_days = (today - self.due_date).days
        return max(0, overdue_days * 5)  # 5 units per day for books

    # Return loan if active
    def return_loan(self):
        if self.status != self.Status.ACTIVE:
            return False  # Can't return non-active loan
        self.status = self.Status.COMPLETED
        self.returned = True
        self.return_date = timezone.now().date()
        self.book.status = self.book.Status.AVAILABLE
        self.book.save()
        self.save()
        return True

    def save(self, *args, **kwargs):
        self.fine = self.calculate_fine()
        if self.returned:
            self.status = self.Status.COMPLETED
            self.return_date = self.return_date or timezone.now().date()
        elif timezone.now().date() > self.due_date:
            self.status = self.Status.OVERDUE
        else:
            self.status = self.Status.ACTIVE
        super().save(*args, **kwargs)

# جدول إعارة الأجهزة
class DeviceLoan(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        COMPLETED = "completed", _("Completed")
        OVERDUE = "overdue", _("Overdue")

    user = models.ForeignKey("core.User", on_delete=models.CASCADE, verbose_name=_("User"))
    device = models.ForeignKey("core.Device", on_delete=models.CASCADE, verbose_name=_("Device"))
    borrow_date = models.DateField(_("Borrow Date"), auto_now_add=True)
    due_date = models.DateField(_("Due Date"))
    return_date = models.DateField(_("Return Date"), blank=True, null=True)
    renewals = models.PositiveIntegerField(_("Renewals"), default=0)
    fine = models.DecimalField(_("Fine"), max_digits=6, decimal_places=2, default=0)
    status = models.CharField(_("Status"), max_length=20, choices=Status.choices, default=Status.ACTIVE)
    returned = models.BooleanField(_("Returned"), default=False)

    def __str__(self):
        return f"{self.user} → {self.device}"

    class Meta:
        verbose_name = _("Device Loan")
        verbose_name_plural = _("Device Loans")

    def calculate_fine(self):
        if self.returned:
            return 0
        today = timezone.now().date()
        overdue_days = (today - self.due_date).days
        return max(0, overdue_days * 10)  # 10 units per day for devices

    def return_loan(self):
        if self.status != self.Status.ACTIVE:
            return False
        self.status = self.Status.COMPLETED
        self.returned = True
        self.return_date = timezone.now().date()
        self.device.status = self.device.Status.AVAILABLE
        self.device.save()
        self.save()
        return True

    def save(self, *args, **kwargs):
        self.fine = self.calculate_fine()
        if self.returned:
            self.status = self.Status.COMPLETED
            self.return_date = self.return_date or timezone.now().date()
        elif timezone.now().date() > self.due_date:
            self.status = self.Status.OVERDUE
        else:
            self.status = self.Status.ACTIVE
        super().save(*args, **kwargs)

# جدول الصيانة والجرد
class MaintenanceInventory(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", _("In Progress")
        FIXED = "fixed", _("Fixed")
        UNREPAIRABLE = "unrepairable", _("Unrepairable")

    device = models.ForeignKey(Device, on_delete=models.CASCADE, verbose_name=_("device"))
    issue_ar = models.TextField(_("Issue (Arabic)"))
    issue_en = models.TextField(_("Issue (English)"), blank=True, null=True)
    report_date = models.DateField(_("Report Date"), auto_now_add=True)
    status = models.CharField(_("Status"), max_length=30, choices=Status.choices, default=Status.IN_PROGRESS)

    def __str__(self):
        return f"{self.device} - {self.get_status_display()}"

    class Meta:
        verbose_name = _("Maintenance Record")
        verbose_name_plural = _("Maintenance Records")

# جدول الغرف
class Room(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", _("Available")
        UNAVAILABLE = "unavailable", _("Unavailable")

    name_ar = models.CharField(_("Name (Arabic)"), max_length=100)
    name_en = models.CharField(_("Name (English)"), max_length=100, blank=True, null=True)
    capacity = models.PositiveIntegerField(_("Capacity"))
    location_ar = models.CharField(_("Location (Arabic)"), max_length=100)
    location_en = models.CharField(_("Location (English)"), max_length=100, blank=True, null=True)
    image = models.ImageField(_("Room Image"), upload_to="rooms/images/", blank=True, null=True)
    status = models.CharField(_("Status"), max_length=20, choices=Status.choices, default=Status.AVAILABLE)

    class Meta:
        verbose_name = _("Room")
        verbose_name_plural = _("Rooms")
        ordering = ["-id"]

    def __str__(self):
        return self.name_ar or self.name_en

# جدول الفترات الزمنية
class TimeSlot(models.Model):
    start = models.TimeField(_("Start Time"))
    end = models.TimeField(_("End Time"))

    class Meta:
        verbose_name = _("Time Slot")
        verbose_name_plural = _("Time Slots")
        ordering = ["start"]

    def __str__(self):
        return f"{self.start.strftime('%H:%M')} - {self.end.strftime('%H:%M')}"

# جدول الحجوزات
class Reservation(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending") 
        CONFIRMED = "confirmed", _("Confirmed")
        CANCELED = "canceled", _("Canceled")
        COMPLETED = "completed", _("Completed")

    room = models.ForeignKey(Room, on_delete=models.CASCADE, verbose_name=_("Room"))
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name=_("User"))
    date = models.DateField(_("Date"))
    # start_time = models.DateTimeField(_("Start Time"))
    # end_time = models.DateTimeField(_("End Time"))
    slot = models.ForeignKey(TimeSlot, on_delete=models.CASCADE, verbose_name=_("Time Slot"))
    status = models.CharField(_("Status"), max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(blank=True, null=True)
    

    class Meta:
        verbose_name = _("Reservation")
        verbose_name_plural = _("Reservations")
        unique_together = ("room", "date", "slot")

    @classmethod
    def available_slots(cls, room, date):
        reserved = cls.objects.filter(
            room=room,
            date=date,
            # status__in=[cls.Status.PENDING, cls.Status.CONFIRMED] 
        ).values_list("slot_id", flat=True)
    
        return TimeSlot.objects.exclude(id__in=reserved)

    def __str__(self):
        return f"{self.room} | {self.date} | {self.slot}"
