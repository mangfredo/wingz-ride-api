from django.utils import timezone
from django.db.models import Prefetch, F, ExpressionWrapper, FloatField
from django.db.models.functions import Power, Sqrt, Cos, Radians
from rest_framework import viewsets
from rest_framework.authentication import SessionAuthentication, BasicAuthentication

from .models import User, Ride, RideEvent
from .pagination import StandardPagination
from .permissions import IsAdminUser
from .serializers import (
    UserSerializer,
    RideSerializer,
    RideCreateUpdateSerializer,
    RideEventSerializer,
)


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]
    authentication_classes = [SessionAuthentication, BasicAuthentication]


class RideEventViewSet(viewsets.ModelViewSet):
    queryset = RideEvent.objects.all()
    serializer_class = RideEventSerializer
    permission_classes = [IsAdminUser]
    authentication_classes = [SessionAuthentication, BasicAuthentication]


class RideViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminUser]
    authentication_classes = [SessionAuthentication, BasicAuthentication]
    pagination_class = StandardPagination

    def get_serializer_class(self):
        if self.action in ("list", "retrieve"):
            return RideSerializer
        return RideCreateUpdateSerializer

    def get_queryset(self):
        now = timezone.now()
        last_24h = now - timezone.timedelta(hours=24)

        # Prefetch only today's ride events to avoid loading entire history
        todays_events_prefetch = Prefetch(
            "ride_events",
            queryset=RideEvent.objects.filter(created_at__gte=last_24h),
            to_attr="todays_ride_events",
        )

        # select_related for rider/driver (single JOIN query)
        # prefetch_related for today's events (one additional query)
        # Total: 2 queries + 1 COUNT for pagination = 3
        qs = Ride.objects.select_related("id_rider", "id_driver").prefetch_related(
            todays_events_prefetch
        )

        # Filtering by status
        status = self.request.query_params.get("status")
        if status:
            qs = qs.filter(status=status)

        # Filtering by rider email
        rider_email = self.request.query_params.get("rider_email")
        if rider_email:
            qs = qs.filter(id_rider__email=rider_email)

        # Sorting
        sort_by = self.request.query_params.get("sort_by")
        if sort_by == "pickup_time":
            order = self.request.query_params.get("order", "asc")
            qs = qs.order_by("-pickup_time" if order == "desc" else "pickup_time")

        elif sort_by == "distance":
            # Sort by approximate distance to a given GPS coordinate
            # Uses the Equirectangular approximation for speed on large tables
            lat = self.request.query_params.get("latitude")
            lng = self.request.query_params.get("longitude")
            if lat and lng:
                lat = float(lat)
                lng = float(lng)
                # Equirectangular distance approximation (efficient, DB-side calculation)
                # d = sqrt((dlat)^2 + (cos(lat_avg) * dlng)^2)
                # Earth-radius multiplier omitted since we only need relative ordering
                cos_lat = Cos(Radians((F("pickup_latitude") + lat) / 2.0))
                dlat = F("pickup_latitude") - lat
                dlng = (F("pickup_longitude") - lng) * cos_lat
                distance_expr = Sqrt(Power(dlat, 2) + Power(dlng, 2))
                qs = qs.annotate(
                    distance=ExpressionWrapper(distance_expr, output_field=FloatField())
                )
                order = self.request.query_params.get("order", "asc")
                qs = qs.order_by("-distance" if order == "desc" else "distance")
        else:
            qs = qs.order_by("id_ride")

        return qs
