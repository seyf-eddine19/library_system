from django.urls import path, include
from django.contrib.auth import views as auth_views
from . import views


urlpatterns = [
    # Authentication
    path("accounts/login/", auth_views.LoginView.as_view(template_name="accounts/login.html"), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("accounts/password_change/", auth_views.PasswordChangeView.as_view(template_name="accounts/password_change.html"), name="password_change"),
    path("accounts/password_change/done/", auth_views.PasswordChangeDoneView.as_view(template_name="accounts/password_change_done.html"), name="password_change_done"),

    # Password reset views
    path('password_reset/', views.CPasswordResetView.as_view(), name='password_reset'),
    path('password_reset/done/', auth_views.PasswordResetDoneView.as_view(template_name='accounts/password_reset_done.html'), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='accounts/password_reset_confirm.html', success_url='/reset/done/'), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(template_name='accounts/password_reset_complete.html'), name='password_reset_complete'),

    # User profile
    path("update-profile/", views.ProfileUpdateView.as_view(), name="update_profile"),

    # -------------------- المستفيد (لوحة المستخدم) --------------------*
    # صفحات عامة
    path("", views.HomeView.as_view(), name="home"),

    # الكتب
    path("books/", views.BookListView.as_view(), name="book_list"),
    path("books/<int:pk>/", views.BookDetailView.as_view(), name="book_detail"),
    path("books/<int:pk>/borrow/", views.BorrowBookView.as_view(), name="borrow_book"),

    # الأجهزة
    path("devices/", views.DeviceListView.as_view(), name="device_list"),
    path("devices/<int:pk>/", views.DeviceDetailView.as_view(), name="device_detail"),
    path("devices/<int:pk>/borrow/", views.BorrowDeviceView.as_view(), name="borrow_device"),

    # الغرف
    path("rooms/", views.RoomListView.as_view(), name="room_list"),
    path("rooms/<int:pk>/", views.RoomDetailView.as_view(), name="room_detail"),
    path("rooms/available-slots/", views.AvailableSlotsView.as_view(), name="available_slots"),

    # path("dashboard/", views.UserDashboardView.as_view(), name="user_dashboard"),
    path("loans/", views.UserLoansView.as_view(), name="user_loans"),
    path("loans/books/<int:pk>/renew/", views.RenewBookView.as_view(), name="renew_book"),
    path("loans/books/<int:pk>/return/", views.ReturnBookView.as_view(), name="return_book"),
    path("loans/devices/<int:pk>/renew/", views.RenewDeviceView.as_view(), name="renew_device"),
    path("loans/devices/<int:pk>/return/", views.ReturnDeviceView.as_view(), name="return_device"),

    path("reservations/", views.UserReservationsView.as_view(), name="user_reservations"),# Loans
    path("reservations/<int:pk>/confirm/", views.ConfirmReservationView.as_view(), name="confirm_reservation"),
    path("reservations/<int:pk>/cancel/", views.CancelReservationView.as_view(), name="cancel_reservation"),

    # -------------------- لوحة الإدارة (موظفين) --------------------
    path("panel/", include("core.panel.urls", namespace="panel")),  
]
