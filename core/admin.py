from django.contrib import admin
from .models import User, Category, Book, Device, BookLoan, DeviceLoan, Room, Reservation, MaintenanceInventory, Notification

# User Admin
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("full_name_ar", "email", "role", "phone", "join_date", "is_active")
    search_fields = ("full_name_ar", "full_name_en", "email", "username", "phone")
    list_filter = ("role", "is_active", "is_staff", "is_superuser")
    ordering = ("-join_date",)
    readonly_fields = ("join_date",)

# Category Admin
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("category_ar", "category_en")
    search_fields = ("category_ar", "category_en")

# Book Admin
@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title_ar", "author_ar", "category", "type", "status", "location")
    search_fields = ("title_ar", "title_en", "author_ar", "author_en")
    list_filter = ("type", "status", "category")
    ordering = ("title_ar",)

# Device Admin
@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ("serial_number", "brand", "status", "location")
    search_fields = ("serial_number", "brand")
    list_filter = ("status",)

# BookLoan Admin
@admin.register(BookLoan)
class BookLoanAdmin(admin.ModelAdmin):
    list_display = ("user", "book", "borrow_date", "due_date", "return_date", "status", "fine")
    search_fields = ("user__full_name_ar", "user__email", "book__title_ar")
    list_filter = ("status", "borrow_date", "due_date")
    ordering = ("-borrow_date",)
    readonly_fields = ("borrow_date",)

# DeviceLoan Admin
@admin.register(DeviceLoan)
class DeviceLoanAdmin(admin.ModelAdmin):
    list_display = ("user", "device", "borrow_date", "due_date", "return_date", "status", "fine")
    search_fields = ("user__full_name_ar", "user__email", "device__serial_number")
    list_filter = ("status", "borrow_date", "due_date")
    ordering = ("-borrow_date",)
    readonly_fields = ("borrow_date",)

# Room Admin
@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ("name_ar", "capacity", "location_ar", "status")
    search_fields = ("name_ar", "name_en", "location_ar", "location_en")
    list_filter = ("status",)

# Reservation Admin
@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ("room", "user", "date", "status")
    search_fields = ("room__name_ar", "user__full_name_ar", "user__email")
    list_filter = ("status", "date")
    ordering = ("-date",)

# MaintenanceInventory Admin
@admin.register(MaintenanceInventory)
class MaintenanceInventoryAdmin(admin.ModelAdmin):
    list_display = ("device", "issue_ar", "report_date", "status")
    search_fields = ("device__serial_number", "issue_ar", "issue_en")
    list_filter = ("status", "report_date")
    ordering = ("-report_date",)
    readonly_fields = ("report_date",)

# Notification Admin
@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "message", "created_at", "seen")
    search_fields = ("user__full_name_ar", "user__email", "message")
    list_filter = ("seen", "created_at")
    ordering = ("-created_at",)
    readonly_fields = ("created_at",)