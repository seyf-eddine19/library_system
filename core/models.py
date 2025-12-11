from django.db import models
from django.contrib.auth.models import AbstractUser, Group, Permission
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.urls import reverse

# جدول المستفيدين (Users)  
class User(AbstractUser):
    """Custom user model.
    - Use email as the USERNAME_FIELD to allow login by email
    - Keep username for legacy / display purposes
    - Add multilingual full name fields and role choices
    """

    class Role(models.TextChoices):
        STUDENT = "student", _("Student")
        TEACHER = "teacher", _("Teacher")
        VISITOR = "visitor", _("Visitor")
        STAFF = "staff", _("Staff")
        ADMIN = "admin", _("Admin")

    username = models.CharField(_("Username"), max_length=150, unique=True)
    email = models.EmailField("Email", unique=True)

    full_name_ar = models.CharField(_("Full Name (Arabic)"), max_length=150)
    full_name_en = models.CharField(_("Full Name (English)"), max_length=150, blank=True, null=True)

    phone = models.CharField(_("Phone"), max_length=20, blank=True, null=True)
    role = models.CharField(_("Role"), max_length=20, choices=Role.choices, default=Role.STUDENT)
    join_date = models.DateField(_("Join Date"), auto_now_add=True)

    # Keep custom related_name to avoid clashes with built-in auth if you have multiple user-like models
    groups = models.ManyToManyField(
        Group,
        verbose_name=_('Groups'),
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
        verbose_name=_('User Permissions'),
        blank=True,
        related_name="custom_user_set",
        related_query_name="custom_user",
        help_text=_('Specific permissions for this user.'),
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "full_name_ar"]

    class Meta:
        verbose_name = _("User")
        verbose_name_plural = _("Users")
        ordering = ["-join_date"]

    def __str__(self):
        return self.full_name_ar or self.username

    @property
    def display_name(self):
        """Preferred display name (Arabic fallback to English then username)."""
        return self.full_name_ar or self.full_name_en or self.username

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

# جدول إعارة الكتب
class BookLoan(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending Approval")
        ACTIVE = "active", _("Active")
        COMPLETED = "completed", _("Completed")
        OVERDUE = "overdue", _("Overdue")
        REJECTED = "rejected", _("Rejected")

    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name=_("User"))
    book = models.ForeignKey("core.Book", on_delete=models.CASCADE, verbose_name=_("Book"))
    borrow_date = models.DateField(_("Borrow Date"), auto_now_add=True)
    due_date = models.DateField(_("Due Date"))
    return_date = models.DateField(_("Return Date"), blank=True, null=True)
    renewals = models.PositiveIntegerField(_("Renewals"), default=0)
    fine = models.DecimalField(_("Fine"), max_digits=6, decimal_places=2, default=0)
    status = models.CharField(_("Status"), max_length=20, choices=Status.choices, default=Status.PENDING)
    confirmed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="bookloan_confirmed_by",
        verbose_name=_("Confirmed By")
    )

    def __str__(self):
        return f"{self.user} 📚 {self.book}"

    class Meta:
        verbose_name = _("Book Loan")
        verbose_name_plural = _("Book Loans")
        ordering = ["-borrow_date"]

    # ✅ Calculate Fine
    def calculate_fine(self):
        if self.status in [self.Status.REJECTED, self.Status.PENDING]:
            return 0
        if self.status == self.Status.COMPLETED:
            return self.fine

        today = timezone.now().date()
        overdue_days = (today - self.due_date).days
        if overdue_days > 0:
            return overdue_days * 5
        return 0

    # ✅ Status auto update
    def update_status(self):
        today = timezone.now().date()

        if self.status == self.Status.PENDING:
            return

        if self.return_date:
            self.status = self.Status.COMPLETED
        elif today > self.due_date:
            self.status = self.Status.OVERDUE
            

    # ✅ Send Notification
    def notify(self, message):
        Notification.objects.create(
            user=self.user,
            message=message,
            notif_type="book_loan",
            object_id=self.id
        )

    # ✅ Loan Approved
    def approve(self, staff_user):
        if self.status != self.Status.PENDING:
            return False
        self.status = self.Status.ACTIVE
        self.confirmed_by = staff_user
        self.book.status = self.book.Status.BORROWED
        self.book.save()
        self.save()

        self.notify(_("تمت الموافقة على إعارة الكتاب ✅"))
        return True

    # ✅ Loan rejected
    def reject(self, staff_user):
        if self.status != self.Status.PENDING:
            return False
        self.status = self.Status.REJECTED
        self.confirmed_by = staff_user
        self.book.status = self.book.Status.AVAILABLE
        self.book.save()
        self.save()

        self.notify(_("تم رفض طلب إعارة الكتاب ❌"))
        return True

    # ✅ Return Book
    def return_item(self):
        if self.status not in [self.Status.ACTIVE, self.Status.OVERDUE]:
            return False
        self.return_date = timezone.now().date()
        self.status = self.Status.COMPLETED
        self.book.status = self.book.Status.AVAILABLE
        self.book.save()
        self.save()

        self.notify(_("تم إرجاع الكتاب بنجاح 📚"))
        return True

    # ✅ override save
    def save(self, *args, **kwargs):
        creating = self.pk is None  # detect creation

        self.fine = self.calculate_fine()
        self.update_status()

        super().save(*args, **kwargs)

        # 🔔 Notification on creation (new loan request)
        if creating:
            self.notify(_("تم تقديم طلب إعارة جديد ⏳"))

# جدول إعارة الأجهزة
class DeviceLoan(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending Approval")
        ACTIVE = "active", _("Active")
        COMPLETED = "completed", _("Completed")
        OVERDUE = "overdue", _("Overdue")
        REJECTED = "rejected", _("Rejected")

    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name=_("User"))
    device = models.ForeignKey(Device, on_delete=models.CASCADE, verbose_name=_("Device"))
    borrow_date = models.DateField(_("Borrow Date"), auto_now_add=True)
    due_date = models.DateField(_("Due Date"))
    return_date = models.DateField(_("Return Date"), blank=True, null=True)
    renewals = models.PositiveIntegerField(_("Renewals"), default=0)
    fine = models.DecimalField(_("Fine"), max_digits=6, decimal_places=2, default=0)
    status = models.CharField(_("Status"), max_length=20, choices=Status.choices, default=Status.PENDING)
    returned = models.BooleanField(_("Returned"), default=False)
    confirmed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="deviceloan_confirmed_by",
        verbose_name=_("Confirmed By")
    )

    class Meta:
        verbose_name = _("Device Loan")
        verbose_name_plural = _("Device Loans")
        ordering = ["-borrow_date"]

    def __str__(self):
        return f"{self.user} → {self.device}"

    # حساب الغرامة
    def calculate_fine(self):
        if self.status in [self.Status.REJECTED, self.Status.PENDING]:
            return 0
        if self.status == self.Status.COMPLETED:
            return self.fine
        today = timezone.now().date()
        overdue_days = (today - self.due_date).days
        return max(0, overdue_days * 10)  # 10 وحدة لكل يوم للأجهزة

    # تحديث الحالة تلقائيًا
    def update_status(self):
        today = timezone.now().date()
        if self.status == self.Status.PENDING:
            return
        if self.return_date:
            self.status = self.Status.COMPLETED
        elif today > self.due_date:
            self.status = self.Status.OVERDUE
        else:
            self.status = self.Status.ACTIVE

    # إرسال إشعار
    def notify(self, message):
        Notification.objects.create(
            user=self.user,
            message=message,
            notif_type="device_loan",
            object_id=self.id
        )

    # الموافقة على الإعارة
    def approve(self, staff_user):
        if self.status != self.Status.PENDING:
            return False
        self.status = self.Status.ACTIVE
        self.confirmed_by = staff_user
        self.device.status = self.device.Status.BORROWED
        self.device.save()
        self.save()
        self.notify(_("تمت الموافقة على إعارة الجهاز ✅"))
        return True

    # رفض الإعارة
    def reject(self, staff_user):
        if self.status != self.Status.PENDING:
            return False
        self.status = self.Status.REJECTED
        self.confirmed_by = staff_user
        self.device.status = self.device.Status.AVAILABLE
        self.device.save()
        self.save()
        self.notify(_("تم رفض طلب إعارة الجهاز ❌"))
        return True

    # إعادة الجهاز
    def return_item(self):
        if self.status not in [self.Status.ACTIVE, self.Status.OVERDUE]:
            return False
        self.return_date = timezone.now().date()
        self.status = self.Status.COMPLETED
        self.returned = True
        self.device.status = self.device.Status.AVAILABLE
        self.device.save()
        self.save()
        self.notify(_("تم إرجاع الجهاز بنجاح 📱"))
        return True

    # حفظ مع تحديث الغرامة والحالة
    def save(self, *args, **kwargs):
        creating = self.pk is None  # اكتشاف الإضافة الجديدة
        self.fine = self.calculate_fine()
        self.update_status()
        super().save(*args, **kwargs)
        # إشعار عند إنشاء طلب جديد
        if creating:
            self.notify(_("تم تقديم طلب إعارة جديد ⏳"))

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

    def save(self, *args, **kwargs):
        # تحديث حالة الجهاز بناءً على حالة الصيانة
        if self.status == self.Status.FIXED:
            self.device.status = Device.Status.AVAILABLE
        elif self.status == self.Status.UNREPAIRABLE or self.status == self.Status.IN_PROGRESS:
            self.device.status = Device.Status.DAMAGED
        self.device.save()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        # قبل الحذف، إعادة تعيين حالة الجهاز إلى متاح
        self.device.status = Device.Status.AVAILABLE
        self.device.save()
        super().delete(*args, **kwargs)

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

# جدول الإشعارات
class Notification(models.Model):
    TYPE_CHOICES = [
        ('book', "Book"),
        ('device', "Device"),
        ('room', "Room"),
        ('book_loan', "Book Loan"),
        ('device_loan', "Device Loan"),
        ('reservation', "Reservation"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.CharField(max_length=255)
    notif_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    seen = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.message

    def get_related_url(self):
        mapping = {
            'book': 'panel:books_list',
            'device': 'panel:devices_list',
            'room': 'panel:rooms_list',
            'book_loan': 'panel:books_loans_list',
            'device_loan': 'panel:devices_loans_list',
            'reservation': 'panel:reservations_list',
        }
        url_name = mapping.get(self.notif_type)
        try:
            # return reverse(url_name) + f"?id={self.object_id}" if url_name else "#"
            return reverse(url_name) + f"{self.object_id}/edit/" if url_name else "#"
        except Exception:
            return "#"

    def save(self, *args, **kwargs):
        # Only add details if this is a new notification
        if not self.pk and self.object_id:
            try:
                if self.notif_type == "book_loan":
                    obj = BookLoan.objects.filter(pk=self.object_id).first()
                    if obj:
                        self.message += f" — {obj.user.full_name_ar()} | '{obj.book.title_ar or obj.book.title_en}'"

                elif self.notif_type == "device_loan":
                    obj = DeviceLoan.objects.filter(pk=self.object_id).first()
                    if obj:
                        self.message += f" — {obj.user.full_name_ar()} | '{obj.device.brand} {obj.device.model or ''}'"

                elif self.notif_type == "reservation":
                    obj = Reservation.objects.filter(pk=self.object_id).first()
                    if obj:
                        self.message += f" — {obj.user.full_name_ar()} | '{obj.room.name_ar or obj.room.name_en}' on {obj.date}"

                elif self.notif_type == "book":
                    obj = Book.objects.filter(pk=self.object_id).first()
                    if obj:
                        self.message += f" — '{obj.title_ar or obj.title_en}'"

                elif self.notif_type == "device":
                    obj = Device.objects.filter(pk=self.object_id).first()
                    if obj:
                        self.message += f" — '{obj.brand} {obj.model or ''}'"

                elif self.notif_type == "room":
                    obj = Room.objects.filter(pk=self.object_id).first()
                    if obj:
                        self.message += f" — '{obj.name_ar or obj.name_en}'"

            except Exception:
                pass

        super().save(*args, **kwargs)
