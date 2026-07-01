import random
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from rides.models import User, Ride, RideEvent


class Command(BaseCommand):
    help = "Seed the database with sample data"

    def handle(self, *args, **options):
        # Create admin user
        admin_user, _ = User.objects.get_or_create(
            email="admin@wingz.com",
            defaults={
                "role": "admin",
                "first_name": "Admin",
                "last_name": "User",
                "phone_number": "1234567890",
            },
        )
        admin_user.set_password("admin123")
        admin_user.save()

        # Create riders
        riders = []
        for i in range(3):
            rider, _ = User.objects.get_or_create(
                email=f"rider{i}@wingz.com",
                defaults={
                    "role": "rider",
                    "first_name": f"Rider{i}",
                    "last_name": f"Last{i}",
                    "phone_number": f"555000{i}",
                },
            )
            riders.append(rider)

        # Create drivers
        drivers = []
        for i, (fn, ln) in enumerate([("Chris", "H"), ("Howard", "Y"), ("Randy", "W")]):
            driver, _ = User.objects.get_or_create(
                email=f"driver{i}@wingz.com",
                defaults={
                    "role": "driver",
                    "first_name": fn,
                    "last_name": ln,
                    "phone_number": f"555100{i}",
                },
            )
            drivers.append(driver)

        # Create rides with events
        statuses = ["en-route", "pickup", "dropoff"]
        now = timezone.now()

        for i in range(20):
            ride = Ride.objects.create(
                status=random.choice(statuses),
                id_rider=random.choice(riders),
                id_driver=random.choice(drivers),
                pickup_latitude=round(random.uniform(33.0, 34.5), 6),
                pickup_longitude=round(random.uniform(-118.5, -117.5), 6),
                dropoff_latitude=round(random.uniform(33.0, 34.5), 6),
                dropoff_longitude=round(random.uniform(-118.5, -117.5), 6),
                pickup_time=now - timedelta(days=random.randint(0, 30), hours=random.randint(0, 23)),
            )

            # Create ride events - some recent, some old
            for j in range(random.randint(1, 5)):
                hours_ago = random.choice([1, 2, 5, 12, 48, 72, 200])
                RideEvent.objects.create(
                    id_ride=ride,
                    description=random.choice([
                        "Status changed to pickup",
                        "Status changed to dropoff",
                        "Status changed to en-route",
                        "Driver assigned",
                        "Rider confirmed",
                    ]),
                    created_at=now - timedelta(hours=hours_ago),
                )

        self.stdout.write(self.style.SUCCESS("Sample data seeded successfully."))
