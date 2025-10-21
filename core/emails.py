from django.template.loader import render_to_string
from django.urls import reverse_lazy
from django.core.mail import EmailMessage
from django.utils import timezone

def send_reservation_email(reservation, confirm_url):
    try:
        subject = "تأكيد حجز الغرفة"
        message = render_to_string("accounts/reservation_confirm_email.html", {
            "user": reservation.user,
            "room": reservation.room,
            "reservation": reservation,
            "confirm_url": confirm_url,
            "now": timezone.now(),
        })
        email = EmailMessage(subject, message, to=[reservation.user.email])
        email.content_subtype = "html"
        email.send(fail_silently=False)  # fail_silently=False لتظهر الأخطاء عند التجريب
        return True
    except Exception as e:
        print(f"[Email Error] {e}")
        return False


def send_reservation_cancellation_email(reservation):
    try:
        subject = "تم إلغاء حجز الغرفة"
        message = render_to_string("accounts/reservation_cancellation_email.html", {
            "user": reservation.user,
            "room": reservation.room,
            "reservation": reservation,
            "now": timezone.now(),
        })
        email = EmailMessage(subject, message, to=[reservation.user.email])
        email.content_subtype = "html"
        email.send(fail_silently=False)
        return True
    except Exception as e:
        print(f"[Email Error] {e}")
        return False

