from celery import shared_task
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.utils import timezone
from datetime import timedelta
from .models import Reservation


@shared_task
def send_reservation_email(confirm_url, reservation_id):
    reservation = Reservation.objects.get(pk=reservation_id)
    subject = "تأكيد حجز الغرفة"
    message = render_to_string("accounts/reservation_email.html", {
        "user": reservation.user,
        "room": reservation.room,
        "reservation": reservation,
        "confirm_url": confirm_url,
        "now": timezone.now(),
    })
    email = EmailMessage(subject, message, to=[reservation.user.email])
    email.content_subtype = "html"
    email.send(fail_silently=True)


@shared_task
def send_reservation_cancellation_email(reservation_id):
    reservation = Reservation.objects.get(pk=reservation_id)
    subject = "تم إلغاء حجز الغرفة"
    message = render_to_string("accounts/reservation_cancellation_email.html", {
        "user": reservation.user,
        "room": reservation.room,
        "reservation": reservation,
        "now": timezone.now(),
    })
    email = EmailMessage(subject, message, to=[reservation.user.email])
    email.content_subtype = "html"
    email.send(fail_silently=True)


@shared_task
def cancel_expired_reservations():
    """إلغاء كل الحجوزات غير المؤكدة بعد ساعة"""
    now = timezone.now()
    expired = Reservation.objects.filter(
        status=Reservation.Status.PENDING,
        created_at__lte=now - timedelta(hours=1)
    )
    for reservation in expired:
        reservation.status = Reservation.Status.CANCELED
        reservation.save()
        send_reservation_cancellation_email.delay(reservation.pk)
