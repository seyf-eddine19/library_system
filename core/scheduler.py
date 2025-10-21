# rooms/scheduler.py
from apscheduler.schedulers.background import BackgroundScheduler
from django.utils import timezone
from datetime import timedelta
from .models import Reservation
from django.core.mail import send_mail
from django.conf import settings

def cancel_expired_reservations():
    now = timezone.now()
    expired = Reservation.objects.filter(
        status='pending',
        created_at__lte=now - timedelta(hours=1)
    )
    for reservation in expired:
        reservation.status = 'canceled'
        reservation.save()
        send_mail(
            subject="تم إلغاء الحجز تلقائيًا",
            message=f"تم إلغاء حجزك للغرفة {reservation.room} بتاريخ {reservation.date} لأنه لم يتم تأكيده خلال ساعة.",
            from_email=settings.EMAIL_HOST_USER,  # استخدم البريد من الإعدادات
            recipient_list=[reservation.user.email],
            fail_silently=True,
        )

def start():
    scheduler = BackgroundScheduler()
    scheduler.add_job(cancel_expired_reservations, 'interval', minutes=60)  # كل ساعة
    scheduler.start()
