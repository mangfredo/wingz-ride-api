from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("role", "admin")
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser):
    id_user = models.AutoField(primary_key=True)
    role = models.CharField(max_length=50, default="rider")
    first_name = models.CharField(max_length=255, blank=True)
    last_name = models.CharField(max_length=255, blank=True)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    class Meta:
        db_table = "user"

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def is_admin(self):
        return self.role == "admin"


class Ride(models.Model):
    id_ride = models.AutoField(primary_key=True)
    status = models.CharField(max_length=50)
    id_rider = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="rides_as_rider", db_column="id_rider"
    )
    id_driver = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="rides_as_driver", db_column="id_driver"
    )
    pickup_latitude = models.FloatField()
    pickup_longitude = models.FloatField()
    dropoff_latitude = models.FloatField()
    dropoff_longitude = models.FloatField()
    pickup_time = models.DateTimeField()

    class Meta:
        db_table = "ride"
        indexes = [
            models.Index(fields=["status"], name="idx_ride_status"),
            models.Index(fields=["pickup_time"], name="idx_ride_pickup_time"),
            models.Index(fields=["pickup_latitude", "pickup_longitude"], name="idx_ride_pickup_gps"),
        ]

    def __str__(self):
        return f"Ride {self.id_ride} - {self.status}"


class RideEvent(models.Model):
    id_ride_event = models.AutoField(primary_key=True)
    id_ride = models.ForeignKey(
        Ride, on_delete=models.CASCADE, related_name="ride_events", db_column="id_ride"
    )
    description = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ride_event"
        indexes = [
            models.Index(fields=["id_ride", "created_at"], name="idx_ride_event_ride_created"),
        ]

    def __str__(self):
        return f"Event {self.id_ride_event} for Ride {self.id_ride_id}"
