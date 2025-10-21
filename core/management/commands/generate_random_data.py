import random
from datetime import datetime, timedelta, time
from django.core.management.base import BaseCommand
from django.core.files import File
from django.conf import settings
import os

from core.models import User, Category, Book, Device, Room, TimeSlot, BookLoan, DeviceLoan, MaintenanceInventory, Reservation

class Command(BaseCommand):
    help = "Generate 1000 random data for all tables with default images"

    def handle(self, *args, **kwargs):
        
        # Delete all reservations first (due to FK constraints)
        Reservation.objects.all().delete()
        BookLoan.objects.all().delete()
        DeviceLoan.objects.all().delete()
        MaintenanceInventory.objects.all().delete()

        Book.objects.all().delete()
        Device.objects.all().delete()
        Room.objects.all().delete()
        Category.objects.all().delete()

        # For users, skip superusers if you want to keep admin
        User.objects.exclude(is_superuser=True).delete()
        TimeSlot.objects.all().delete()

        print("All data deleted successfully!")
        print("Generating random data with default images...")

        # --- Prepare default images ---
        default_book_img = os.path.join(settings.BASE_DIR, "static/img/default-book.png")
        default_device_img = os.path.join(settings.BASE_DIR, "static/img/default-device.png")
        default_room_img = os.path.join(settings.BASE_DIR, "static/img/default-room.png")

        # --- Users ---
        roles = [r[0] for r in User.Role.choices]
        users = []
        for i in range(1100, 1200):
            u = User.objects.create_user(
                username=f"user{i}",
                email=f"user{i}@example.com",
                full_name_ar=f"User AR {i}",
                full_name_en=f"User EN {i}",
                phone=f"0{random.randint(500000000, 599999999)}",
                role=random.choice(roles),
            )
            users.append(u)

        # --- Categories ---
        categories = []
        for i in range(10):
            c = Category.objects.create(
                category_ar=f"Category AR {i}",
                category_en=f"Category EN {i}"
            )
            categories.append(c)

        # --- Books ---
        types = [t[0] for t in Book.Type.choices]
        status_books = [s[0] for s in Book.Status.choices]
        books = []
        for i in range(200):
            b = Book.objects.create(
                title_ar=f"Book AR {i}",
                title_en=f"Book EN {i}",
                author_ar=f"Author AR {i}",
                author_en=f"Author EN {i}",
                category=random.choice(categories),
                type=random.choice(types),
                status=random.choice(status_books),
                location=f"Location {random.randint(1,50)}",
            )
            # Add default cover
            with open(default_book_img, "rb") as f:
                b.cover.save(f"default_book_{i}.jpg", File(f), save=True)
            books.append(b)

        # --- Devices ---
        status_devices = [s[0] for s in Device.Status.choices]
        devices = []
        for i in range(50):
            d = Device.objects.create(
                serial_number=f"SN{i:05d}",
                brand=f"Brand {i}",
                model=f"Model {i}",
                status=random.choice(status_devices),
                location=f"Location {random.randint(1,50)}",
            )
            with open(default_device_img, "rb") as f:
                d.image.save(f"default_device_{i}.jpg", File(f), save=True)
            devices.append(d)

        # --- Rooms ---
        status_rooms = [s[0] for s in Room.Status.choices]
        rooms = []
        for i in range(20):
            r = Room.objects.create(
                name_ar=f"Room AR {i}",
                name_en=f"Room EN {i}",
                capacity=random.randint(5,50),
                location_ar=f"City AR {i}",
                location_en=f"City EN {i}",
                status=random.choice(status_rooms),
            )
            with open(default_room_img, "rb") as f:
                r.image.save(f"default_room_{i}.jpg", File(f), save=True)
            rooms.append(r)

        # --- TimeSlots ---
        slots = []
        for h in range(8, 18):
            start_time = time(hour=h)
            end_time = time(hour=h+1)
            t = TimeSlot.objects.create(start=start_time, end=end_time)
            slots.append(t)

        # --- Book Loans ---
        status_loans = [s[0] for s in BookLoan.Status.choices]
        for i in range(200):
            user = random.choice(users)
            book = random.choice(books)
            borrow_date = datetime.today().date() - timedelta(days=random.randint(0,30))
            due_date = borrow_date + timedelta(days=14)
            BookLoan.objects.create(
                user=user,
                book=book,
                borrow_date=borrow_date,
                due_date=due_date,
                renewals=random.randint(0,3),
                fine=random.randint(0,50),
                status=random.choice(status_loans)
            )

        # --- Device Loans ---
        status_device_loans = [s[0] for s in DeviceLoan.Status.choices]
        for i in range(50):
            user = random.choice(users)
            device = random.choice(devices)
            borrow_date = datetime.today().date() - timedelta(days=random.randint(0,30))
            due_date = borrow_date + timedelta(days=7)
            DeviceLoan.objects.create(
                user=user,
                device=device,
                borrow_date=borrow_date,
                due_date=due_date,
                renewals=random.randint(0,3),
                fine=random.randint(0,50),
                status=random.choice(status_device_loans)
            )

        # --- Maintenance Records ---
        status_maintenance = [s[0] for s in MaintenanceInventory.Status.choices]
        for i in range(30):
            device = random.choice(devices)
            MaintenanceInventory.objects.create(
                device=device,
                issue_ar=f"Issue AR {i}",
                issue_en=f"Issue EN {i}",
                report_date=datetime.today().date() - timedelta(days=random.randint(0,20)),
                status=random.choice(status_maintenance)
            )

        # --- Reservations ---
        status_reservations = [s[0] for s in Reservation.Status.choices]
        for i in range(100):
            room = random.choice(rooms)
            user = random.choice(users)
            slot = random.choice(slots)
            date_res = datetime.today().date() + timedelta(days=random.randint(0,30))
            try:
                Reservation.objects.create(
                    room=room,
                    user=user,
                    slot=slot,
                    date=date_res,
                    status=random.choice(status_reservations)
                )
            except:
                pass  # skip duplicates

        print("Random data with default images generated successfully!")
