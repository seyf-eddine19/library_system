from django.urls import path
from . import views

app_name = "panel"

urlpatterns = [
    # لوحة الإدارة (موظفين)
    path("", views.DashboardView.as_view(), name="dashboard"),

    # إدارة المستفيدين
    path("users/", views.UserListView.as_view(), name="users_list"),
    path("users/add/", views.UserCreateView.as_view(), name="users_add"),
    path("users/<int:pk>/edit/", views.UserUpdateView.as_view(), name="users_edit"),
    path("users/<int:pk>/delete/", views.UserDeleteView.as_view(), name="users_delete"),

    # إدارة الكتب والمواد
    path("categories/", views.category_manage, name="category_manage"),
    
    # إدارة الكتب
    path("books/", views.BookListView.as_view(), name="books_list"),
    path("books/add/", views.BookCreateView.as_view(), name="books_add"),
    path("books/<int:pk>/edit/", views.BookUpdateView.as_view(), name="books_edit"),
    path("books/<int:pk>/delete/", views.BookDeleteView.as_view(), name="books_delete"),

    # إدارة الأجهزة
    path("devices/", views.DeviceListView.as_view(), name="devices_list"),
    path("devices/add/", views.DeviceCreateView.as_view(), name="devices_add"),
    path("devices/<int:pk>/edit/", views.DeviceUpdateView.as_view(), name="devices_edit"),
    path("devices/<int:pk>/delete/", views.DeviceDeleteView.as_view(), name="devices_delete"),

    # إدارة إعارات الكتب
    path("book-loans/", views.BookLoanListView.as_view(), name="books_loans_list"),
    path("book-loans/add/", views.BookLoanCreateView.as_view(), name="books_loans_add"),
    path("book-loans/<int:pk>/edit/", views.BookLoanUpdateView.as_view(), name="books_loans_edit"),
    path("book-loans/<int:pk>/delete/", views.BookLoanDeleteView.as_view(), name="books_loans_delete"),
    path("book-loans/<int:pk>/activate/", views.BookLoanActivateView.as_view(), name="books_loans_activate"),
    path("book-loans/<int:pk>/rejecte/", views.BookLoanRejectVeiw.as_view(), name="books_loans_rejecte"),
    path("book-loans/<int:pk>/complete/", views.BookLoanCompleteView.as_view(), name="books_loans_complete"),

    # إدارة إعارات الأجهزة
    path("device-loans/", views.DeviceLoanListView.as_view(), name="devices_loans_list"),
    path("device-loans/add/", views.DeviceLoanCreateView.as_view(), name="devices_loans_add"),
    path("device-loans/<int:pk>/edit/", views.DeviceLoanUpdateView.as_view(), name="devices_loans_edit"),
    path("device-loans/<int:pk>/delete/", views.DeviceLoanDeleteView.as_view(), name="devices_loans_delete"),
    path("device-loans/<int:pk>/activate/", views.DeviceLoanActivateView.as_view(), name="devices_loans_activate"),
    path("device-loans/<int:pk>/rejecte/", views.DeviceLoanRejectVeiw.as_view(), name="devices_loans_rejecte"),
    path("device-loans/<int:pk>/complete/", views.DeviceLoanCompleteView.as_view(), name="devices_loans_complete"),

    # إدارة الغرف
    path("rooms/", views.RoomListView.as_view(), name="rooms_list"),
    path("rooms/add/", views.RoomCreateView.as_view(), name="rooms_add"),
    path("rooms/<int:pk>/edit/", views.RoomUpdateView.as_view(), name="rooms_edit"),
    path("rooms/<int:pk>/delete/", views.RoomDeleteView.as_view(), name="rooms_delete"),

    # إدارة الحجوزات
    path("reservations/", views.ReservationListView.as_view(), name="reservations_list"),
    path("reservations/add/", views.ReservationCreateView.as_view(), name="reservations_add"),
    path("reservations/<int:pk>/edit/", views.ReservationUpdateView.as_view(), name="reservations_edit"),
    path("reservations/<int:pk>/delete/", views.ReservationDeleteView.as_view(), name="reservations_delete"),

    # إدارة الصيانة والجرد
    path("maintenance/", views.MaintenanceInventoryListView.as_view(), name="maintenance_list"),
    path("maintenance/add/", views.MaintenanceInventoryCreateView.as_view(), name="maintenance_add"),
    path("maintenance/<int:pk>/edit/", views.MaintenanceInventoryUpdateView.as_view(), name="maintenance_edit"),
    path("maintenance/<int:pk>/delete/", views.MaintenanceInventoryDeleteView.as_view(), name="maintenance_delete"),

    # التقارير والاحصائيات
    path("reports/", views.ReportsView.as_view(), name="reports"),
    
    # Notifications AJAX
    path("notifications/", views.NotificationListView.as_view(), name="notifications_list"),
    path("notifications/load/", views.LoadNotificationsView.as_view(), name="ajax_load_notifications"),    
    path("notifications/seen/", views.MarkNotificationSeenView.as_view(), name="mark_notification_seen"),
    path("notifications/seen/all/", views.MarkAllNotificationsSeenView.as_view(), name="mark_all_notifications_seen"),

]