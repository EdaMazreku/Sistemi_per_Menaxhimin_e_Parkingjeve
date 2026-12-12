from django.db import transaction
from django.shortcuts import render
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.contrib.auth import get_user_model
from django.db.models import Count, Sum
from django.http import JsonResponse
from django.core import signing
from django.core.exceptions import ValidationError as DjangoValidationError
from django.contrib.auth.password_validation import validate_password
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_protect
from decimal import Decimal
from rest_framework import generics, viewsets
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import (
    AllowAny,
    IsAdminUser,
    IsAuthenticated,
)
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token
from rest_framework import mixins
from rest_framework.decorators import action
from collections import defaultdict
from .models import ParkingLot, ParkingSpace, Reservation, Payment, TokenActivity, Notification
from .serializers import (
    ParkingLotSerializer,
    ParkingSpaceSerializer,
    ReservationSerializer,
    PaymentSerializer,
    RegisterSerializer,
    UserProfileSerializer,
    NotificationSerializer,
)


class ParkingLotViewSet(viewsets.ModelViewSet):
    queryset = ParkingLot.objects.all()
    serializer_class = ParkingLotSerializer

    def get_permissions(self):
        if self.action in [
            "create",
            "update",
            "partial_update",
            "destroy",
        ]:
            return [IsAdminUser()]

        return [IsAuthenticated()]

    def update(self, request, *args, **kwargs):
        with transaction.atomic():
            parking_lot = self.get_object()

            ParkingLot.objects.select_for_update().get(
                pk=parking_lot.pk
            )

            return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        with transaction.atomic():
            parking_lot = self.get_object()

            ParkingLot.objects.select_for_update().get(
                pk=parking_lot.pk
            )

            return super().partial_update(request, *args, **kwargs)


class ParkingSpaceViewSet(viewsets.ModelViewSet):
    queryset = ParkingSpace.objects.select_related(
        "parking_lot"
    ).all()

    serializer_class = ParkingSpaceSerializer

    def get_permissions(self):
        if self.action in [
            "create",
            "update",
            "partial_update",
            "destroy",
        ]:
            return [IsAdminUser()]

        return [IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        parking_lot_id = request.data.get("parking_lot")

        if parking_lot_id is None:
            return super().create(request, *args, **kwargs)

        with transaction.atomic():
            try:
                ParkingLot.objects.select_for_update().get(
                    pk=parking_lot_id
                )
            except (
                ParkingLot.DoesNotExist,
                ValueError,
                TypeError,
            ):
                pass

            return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        with transaction.atomic():
            space = self.get_object()
            parking_lot_id = request.data.get(
                "parking_lot",
                space.parking_lot_id,
            )

            try:
                ParkingLot.objects.select_for_update().get(
                    pk=parking_lot_id
                )
            except (
                ParkingLot.DoesNotExist,
                ValueError,
                TypeError,
            ):
                pass

            return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        with transaction.atomic():
            space = self.get_object()
            parking_lot_id = request.data.get(
                "parking_lot",
                space.parking_lot_id,
            )

            try:
                ParkingLot.objects.select_for_update().get(
                    pk=parking_lot_id
                )
            except (
                ParkingLot.DoesNotExist,
                ValueError,
                TypeError,
            ):
                pass

            return super().partial_update(request, *args, **kwargs)


class ReservationViewSet(viewsets.ModelViewSet):
    serializer_class = ReservationSerializer
    permission_classes = [IsAuthenticated]

    http_method_names = [
        "get",
        "post",
        "put",
        "patch",
        "head",
        "options",
    ]

    def get_queryset(self):
        queryset = Reservation.objects.select_related(
            "user",
            "parking_space",
            "parking_space__parking_lot",
        )

        if self.request.user.is_staff:
            return queryset.all()

        return queryset.filter(user=self.request.user)


    def list(self, request, *args, **kwargs):
        complete_expired_reservations()
        return super().list(request, *args, **kwargs)


    def create(self, request, *args, **kwargs):
        parking_space_id = request.data.get("parking_space")

        if parking_space_id is None:
            return super().create(request, *args, **kwargs)

        with transaction.atomic():
            try:
                ParkingSpace.objects.select_for_update().get(
                    pk=parking_space_id
                )
            except (
                ParkingSpace.DoesNotExist,
                ValueError,
                TypeError,
            ):
                pass

            return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        if self.request.user.is_staff:
            reservation = serializer.save()

            # Administratori krijon rezervim për një përdorues.
            Notification.objects.create(
                user=reservation.user,
                title="Rezervim i ri",
                message=(
                    f"Administratori ka krijuar një rezervim për ju "
                    f"në parkingun "
                    f"{reservation.parking_space.parking_lot.name}."
                ),
                notification_type=Notification.NotificationType.RESERVATION
            )

        else:
            reservation = serializer.save(user=self.request.user)

            # Njoftohen administratorët për rezervimin e ri.
            admins = get_user_model().objects.filter(
                is_staff=True,
                is_active=True
            )

            notifications = [
                Notification(
                    user=admin,
                    title="Rezervim i ri",
                    message=(
                        f"Përdoruesi {self.request.user.username} "
                        f"ka krijuar një rezervim të ri."
                    ),
                    notification_type=Notification.NotificationType.RESERVATION
                )
                for admin in admins
            ]

            Notification.objects.bulk_create(notifications)

    def update(self, request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied(
                "Vetëm administratori mund të ndryshojë rezervimet."
            )

        with transaction.atomic():
            reservation = self.get_object()

            parking_space_id = request.data.get(
                "parking_space",
                reservation.parking_space_id,
            )

            try:
                ParkingSpace.objects.select_for_update().get(
                    pk=parking_space_id
                )
            except (
                ParkingSpace.DoesNotExist,
                ValueError,
                TypeError,
            ):
                pass

            return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        with transaction.atomic():

            reservation = self.get_object()

            reservation = Reservation.objects.select_for_update().get(
                pk=reservation.pk
            )

            previous_status = reservation.status

            if set(request.data.keys()) != {"status"}:
                raise ValidationError({
                    "detail": "Lejohet vetëm ndryshimi i statusit."
                })

            new_status = request.data.get("status")

            if reservation.status in [
                Reservation.ReservationStatus.CANCELLED,
                Reservation.ReservationStatus.COMPLETED,
            ]:
                raise ValidationError({
                    "status": "Ky rezervim nuk mund të ndryshohet më."
                })

            elif new_status == Reservation.ReservationStatus.CANCELLED:

                if not request.user.is_staff and reservation.start_time <= timezone.now():
                    raise ValidationError({
                        "status": "Rezervimi nuk mund të anulohet pasi ka filluar."
                    })

                if (
                    reservation.status == Reservation.ReservationStatus.CONFIRMED
                    and reservation.start_time <= timezone.now()
                ):
                    raise ValidationError({
                        "status": "Rezervimi i konfirmuar nuk mund të anulohet pasi ka filluar."
                    })

                reservation.status = Reservation.ReservationStatus.CANCELLED

            if new_status == Reservation.ReservationStatus.CONFIRMED:

                if not request.user.is_staff:
                    raise PermissionDenied(
                        "Vetëm administratori mund të konfirmojë rezervimet."
                    )

                if reservation.status != Reservation.ReservationStatus.PENDING:
                    raise ValidationError({
                        "status": (
                            "Vetëm rezervimet në pritje mund të konfirmohen."
                        )
                    })

                parking_space = ParkingSpace.objects.select_for_update().get(
                    pk=reservation.parking_space_id
                )

                overlapping_reservations = Reservation.objects.filter(
                    parking_space=parking_space,
                    start_time__lt=reservation.end_time,
                    end_time__gt=reservation.start_time,
                ).exclude(
                    pk=reservation.pk
                ).exclude(
                    status__in=[
                        Reservation.ReservationStatus.CANCELLED,
                        Reservation.ReservationStatus.COMPLETED,
                    ]
                )

                if overlapping_reservations.exists():
                    raise ValidationError({
                        "status": (
                            "Ky vend ka një rezervim tjetër "
                            "gjatë kësaj periudhe."
                        )
                    })

                reservation.status = (
                    Reservation.ReservationStatus.CONFIRMED
                )

            elif new_status == Reservation.ReservationStatus.CANCELLED:

                reservation.status = (
                    Reservation.ReservationStatus.CANCELLED
                )

            else:
                raise ValidationError({
                    "status": (
                        "Lejohet vetëm konfirmimi ose anulimi i rezervimit."
                    )
                })

            reservation.save(update_fields=["status"])

            # Krijimi i njoftimit vetëm kur statusi ndryshon.
            if previous_status != reservation.status:

                if reservation.status == Reservation.ReservationStatus.CONFIRMED:
                    Notification.objects.create(
                        user=reservation.user,
                        title="Rezervimi u konfirmua",
                        message=(
                            f"Rezervimi juaj në parkingun "
                            f"{reservation.parking_space.parking_lot.name} "
                            f"u konfirmua nga administratori."
                        ),
                        notification_type=Notification.NotificationType.RESERVATION
                    )

                elif reservation.status == Reservation.ReservationStatus.CANCELLED:
                    Notification.objects.create(
                        user=reservation.user,
                        title="Rezervimi u anulua",
                        message=(
                            f"Rezervimi juaj në parkingun "
                            f"{reservation.parking_space.parking_lot.name} "
                            f"është anuluar."
                        ),
                        notification_type=Notification.NotificationType.RESERVATION
                    )

            return Response(self.get_serializer(reservation).data)

def complete_expired_reservations():
    with transaction.atomic():

        expired_reservations = (
            Reservation.objects
            .filter(
                status=Reservation.ReservationStatus.CONFIRMED,
                end_time__lte=timezone.now(),
            )
            .select_for_update()
            .select_related(
                "user",
                "parking_space",
                "parking_space__parking_lot",
            )
        )

        completed_count = 0

        for reservation in expired_reservations:

            reservation.status = (
                Reservation.ReservationStatus.COMPLETED
            )

            reservation.save(update_fields=["status"])

            Notification.objects.create(
                user=reservation.user,
                title="Rezervimi u përfundua",
                message=(
                    f"Rezervimi juaj në parkingun "
                    f"{reservation.parking_space.parking_lot.name} "
                    f"ka përfunduar."
                ),
                notification_type=(
                    Notification.NotificationType.RESERVATION
                )
            )

            completed_count += 1

        return completed_count


class PaymentViewSet(viewsets.ModelViewSet):
    serializer_class = PaymentSerializer

    http_method_names = [
        "get",
        "post",
        "patch",
        "head",
        "options",
    ]

    def get_queryset(self):
        queryset = Payment.objects.select_related(
            "reservation",
            "reservation__user",
            "reservation__parking_space",
            "reservation__parking_space__parking_lot",
        )

        if self.request.user.is_staff:
            return queryset.all()

        return queryset.filter(
            reservation__user=self.request.user
        )

    def get_permissions(self):
        if self.action == "partial_update":
            return [IsAdminUser()]

        return [IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        reservation_id = request.data.get("reservation")

        if reservation_id is None:
            return super().create(request, *args, **kwargs)

        with transaction.atomic():
            try:
                Reservation.objects.select_for_update().get(
                    pk=reservation_id
                )
            except (
                Reservation.DoesNotExist,
                ValueError,
                TypeError,
            ):
                pass

            return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        payment = serializer.save()

        reservation = payment.reservation

        Notification.objects.create(
            user=reservation.user,
            title="Pagesa u regjistrua",
            message=(
                f"Pagesa juaj për rezervimin në parkingun "
                f"{reservation.parking_space.parking_lot.name} "
                f"u regjistrua me sukses. "
                f"Statusi aktual i pagesës është: {payment.status}."
            ),
            notification_type=Notification.NotificationType.PAYMENT
        )

    def partial_update(self, request, *args, **kwargs):
        with transaction.atomic():
            payment = self.get_object()

            payment = Payment.objects.select_for_update().get(
                pk=payment.pk
            )

            if set(request.data.keys()) != {"status"}:
                raise ValidationError({
                    "detail": (
                        "Lejohet vetëm ndryshimi i statusit të pagesës."
                    )
                })

            new_status = request.data.get("status")

            allowed_transitions = {
                Payment.PaymentStatus.PENDING: [
                    Payment.PaymentStatus.PAID,
                    Payment.PaymentStatus.FAILED,
                    Payment.PaymentStatus.CANCELLED,
                ],
                Payment.PaymentStatus.PAID: [
                    Payment.PaymentStatus.REFUNDED,
                ],
                Payment.PaymentStatus.FAILED: [],
                Payment.PaymentStatus.REFUNDED: [],
                Payment.PaymentStatus.CANCELLED: [],
            }

            if new_status not in [
                Payment.PaymentStatus.PAID,
                Payment.PaymentStatus.FAILED,
                Payment.PaymentStatus.REFUNDED,
                Payment.PaymentStatus.CANCELLED,
            ]:
                raise ValidationError({
                    "status": "Statusi i dhënë nuk është i vlefshëm."
                })

            if new_status not in allowed_transitions.get(
                payment.status,
                [],
            ):
                raise ValidationError({
                    "status": (
                        f"Ndryshimi nga statusi '{payment.status}' "
                        f"në '{new_status}' nuk lejohet."
                    )
                })

            payment.status = new_status

            if (
                new_status == Payment.PaymentStatus.PAID
                and payment.payment_date is None
            ):
                payment.payment_date = timezone.now()

            payment.save(
                update_fields=["status", "payment_date"]
            )

            return Response(self.get_serializer(payment).data)


class LoginView(ObtainAuthToken):

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):

        response = super().post(
            request,
            *args,
            **kwargs
        )

        if response.status_code == 200:

            token = Token.objects.get(
                key=response.data["token"]
            )

            TokenActivity.objects.update_or_create(
                token=token,
                defaults={
                    "last_activity": timezone.now()
                }
            )

        return response


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

class AdminUserCountView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        User = get_user_model()

        total_users = User.objects.filter(
            is_staff=False,
            is_superuser=False
        ).count()

        return Response({
            "total_users": total_users
        })

def parking_list_page(request):
    parking_lots = ParkingLot.objects.prefetch_related(
        "spaces"
    ).filter(is_active=True)

    start_time = parse_datetime(
        request.GET.get("start_time", "")
    )

    end_time = parse_datetime(
       request.GET.get("end_time", "")
    )

    if start_time and timezone.is_naive(start_time):
        start_time = timezone.make_aware(start_time)

    if end_time and timezone.is_naive(end_time):
        end_time = timezone.make_aware(end_time)

    valid_interval = (
        start_time is not None
        and end_time is not None
        and end_time > start_time
    )

    if valid_interval:
        reserved_space_ids = set(
            Reservation.objects.filter(
                parking_space__parking_lot__in=parking_lots,
                start_time__lt=end_time,
                end_time__gt=start_time,
            ).exclude(
                status__in=[
                    Reservation.ReservationStatus.CANCELLED,
                    Reservation.ReservationStatus.COMPLETED,
                ]
            ).values_list(
                "parking_space_id",
                flat=True,
            )
        )
    else:
        reserved_space_ids = set()

    parking_lots_data = []

    for parking_lot in parking_lots:
        spaces = list(parking_lot.spaces.all())

        for space in spaces:
            if (
                space.status == ParkingSpace.SpaceStatus.AVAILABLE
                and space.id in reserved_space_ids
            ):
                space.display_status = "reserved"
            else:
                space.display_status = space.status

        middle = (len(spaces) + 1) // 2

        parking_lots_data.append({
            "parking_lot": parking_lot,
            "parking_spaces_top": spaces[:middle],
            "parking_spaces_bottom": spaces[middle:],
            "total_spaces": len(spaces),
            "available_spaces": sum(
                space.display_status == "available"
                for space in spaces
            ),
            "occupied_spaces": sum(
                space.display_status == "occupied"
                for space in spaces
            ),
            "maintenance_spaces": sum(
                space.display_status == "maintenance"
                for space in spaces
            ),
            "reserved_spaces": sum(
                space.display_status == "reserved"
                for space in spaces
            ),
        })

    context = {
        "parking_lots_data": parking_lots_data,
    }

    return render(
        request,
        "parking/parking_list.html",
        context,
    )

class AdminCheckView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        return Response({
            "is_admin": True,
            "username": request.user.username
        })

class AdminUserListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        User = get_user_model()

        users = User.objects.filter(
            is_staff=False,
            is_superuser=False
        ).order_by("username")

        data = [
            {
                "id": user.id,
                "username": user.username,
                "email": user.email,
            }
            for user in users
        ]

        return Response(data)



class AdminUserManagementListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request, pk=None):
        User = get_user_model()

        if pk is not None:
            try:
                user = User.objects.get(pk=pk)
            except User.DoesNotExist:
                return Response(
                    {"detail": "Përdoruesi nuk u gjet."},
                    status=404
                )

            if user.is_superuser and not request.user.is_superuser:
                raise PermissionDenied(
                    "Nuk keni leje për të parë këtë llogari."
                )

            return Response(self.serialize_user(user))

        users = User.objects.annotate(
            reservation_count=Count(
                "reservations",
                distinct=True
            ),
            payment_count=Count(
                "reservations__payments",
                distinct=True
            )
        ).order_by("username")

        return Response([
            self.serialize_user(user)
            for user in users
        ])

    def serialize_user(self, user):
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": (
                "admin"
                if user.is_staff or user.is_superuser
                else "user"
            ),
            "date_joined": user.date_joined,
            "reservation_count": user.reservations.count(),
            "payment_count": Payment.objects.filter(
                reservation__user=user
            ).count(),
            "status": "active" if user.is_active else "inactive",
        }

    def post(self, request):
        from .serializers import AdminUserCreateSerializer

        serializer = AdminUserCreateSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        return Response(
            self.serialize_user(user),
            status=201
        )

    def patch(self, request, pk=None):
        User = get_user_model()

        if pk is None:
            return Response(
                {"detail": "ID e përdoruesit mungon."},
                status=400
            )

        try:
            user = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response(
                {"detail": "Përdoruesi nuk u gjet."},
                status=404
            )

        if user.is_superuser:
            raise PermissionDenied(
                "Llogaria superuser nuk mund të ndryshohet këtu."
            )

        if "password" in request.data:
            return Response(
                {"detail": "Ndryshimi i fjalëkalimit nuk lejohet këtu."},
                status=400
            )

        username = request.data.get("username", user.username)
        email = request.data.get("email", user.email)
        role = request.data.get("role")
        status_value = request.data.get("status")

        if User.objects.filter(username=username).exclude(pk=pk).exists():
            return Response(
                {"username": "Ky username është në përdorim."},
                status=400
            )

        if User.objects.filter(
            email__iexact=email
        ).exclude(pk=pk).exists():
            return Response(
                {"email": "Ky email është në përdorim."},
                status=400
            )

        if role is not None and role not in ["admin", "user"]:
            return Response(
                {"role": "Roli nuk është i vlefshëm."},
                status=400
            )

        if status_value is not None and status_value not in ["active", "inactive"]:
            return Response(
                {"status": "Statusi nuk është i vlefshëm."},
                status=400
            )

        if user.pk == request.user.pk:
            if status_value == "inactive":
                return Response(
                    {"detail": "Nuk mund ta çaktivizoni llogarinë tuaj."},
                    status=400
                )

            if role == "user":
                return Response(
                    {"detail": "Nuk mund ta hiqni rolin tuaj administrativ."},
                    status=400
                )

        user.username = username
        user.email = email

        if role is not None:
            user.is_staff = (role == "admin")

        if status_value is not None:
            user.is_active = (status_value == "active")

        user.save()

        return Response(self.serialize_user(user))


@require_POST
@csrf_protect
def check_password_reset_email(request):
    User = get_user_model()

    email = request.POST.get("email", "").strip()

    if not email:
        return JsonResponse(
            {"message": "Ju lutem shkruani email-in."},
            status=400
        )

    users = User.objects.filter(
        email__iexact=email,
        is_active=True
    )

    if not users.exists():
        return JsonResponse(
            {"message": "Nuk u gjet asnjë llogari me këtë email."},
            status=404
        )

    if users.count() > 1:
        return JsonResponse(
            {"message": "Ky email është i lidhur me më shumë se një llogari."},
            status=400
        )

    user = users.first()

    reset_token = signing.dumps(
        {
            "user_id": user.pk,
            "email": user.email,
        },
        salt="parkease-password-reset"
    )

    return JsonResponse({
        "success": True,
        "message": "Email-i u konfirmua.",
        "reset_token": reset_token,
    })


@require_POST
@csrf_protect
def change_password(request):
    User = get_user_model()

    reset_token = request.POST.get("reset_token", "")
    new_password = request.POST.get("new_password", "")
    confirm_password = request.POST.get("confirm_password", "")

    if not reset_token:
        return JsonResponse(
            {"message": "Kërkesa nuk është e vlefshme."},
            status=400
        )

    if not new_password or not confirm_password:
        return JsonResponse(
            {"message": "Plotësoni të dy fushat e fjalëkalimit."},
            status=400
        )

    if new_password != confirm_password:
        return JsonResponse(
            {"message": "Fjalëkalimet nuk përputhen."},
            status=400
        )

    try:
        token_data = signing.loads(
            reset_token,
            salt="parkease-password-reset",
            max_age=300
        )

    except signing.SignatureExpired:
        return JsonResponse(
            {"message": "Kërkesa ka skaduar. Filloni përsëri."},
            status=400
        )

    except signing.BadSignature:
        return JsonResponse(
            {"message": "Kërkesa nuk është e vlefshme."},
            status=400
        )

    try:
        user = User.objects.get(
            pk=token_data["user_id"],
            email=token_data["email"],
            is_active=True
        )

    except (User.DoesNotExist, KeyError):
        return JsonResponse(
            {"message": "Llogaria nuk u gjet."},
            status=404
        )

    try:
        validate_password(new_password, user)

    except DjangoValidationError as error:
        return JsonResponse(
            {"message": " ".join(error.messages)},
            status=400
        )

    with transaction.atomic():
        user.set_password(new_password)
        user.save(update_fields=["password"])

        # Anulimi i token-ave të vjetër të kyçjes.
        Token.objects.filter(user=user).delete()

    return JsonResponse({
        "success": True,
        "message": "Fjalëkalimi u ndryshua me sukses."
    })


def admin_statistics_page(request):
    if not request.user.is_authenticated or not request.user.is_staff:
        return JsonResponse(
            {"detail": "Nuk keni leje për të hyrë."},
            status=403
        )

    return render(
        request,
        "parking/admin/statistics.html"
    )


class AdminStatisticsDataView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        User = get_user_model()

        # REZERVIMET
        reservations = Reservation.objects.all()

        total_reservations = reservations.count()

        pending_reservations = reservations.filter(
            status=Reservation.ReservationStatus.PENDING
        ).count()

        confirmed_reservations = reservations.filter(
            status=Reservation.ReservationStatus.CONFIRMED
        ).count()

        completed_reservations = reservations.filter(
            status=Reservation.ReservationStatus.COMPLETED
        ).count()

        cancelled_reservations = reservations.filter(
            status=Reservation.ReservationStatus.CANCELLED
        ).count()

        # PAGESAT
        payments = Payment.objects.all()

        total_revenue = payments.filter(
            status=Payment.PaymentStatus.PAID
        ).aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")

        # PARKINGJET DHE VENDPARKIMET
        total_parking_lots = ParkingLot.objects.count()
        total_spaces = ParkingSpace.objects.count()

        available_spaces = ParkingSpace.objects.filter(
            status=ParkingSpace.SpaceStatus.AVAILABLE
        ).count()

        occupied_spaces = ParkingSpace.objects.filter(
            status=ParkingSpace.SpaceStatus.OCCUPIED
        ).count()

        maintenance_spaces = ParkingSpace.objects.filter(
            status=ParkingSpace.SpaceStatus.MAINTENANCE
        ).count()

        # PERDORUESIT
        total_users = User.objects.filter(
            is_staff=False,
            is_superuser=False
        ).count()

        # REZERVIMET SIPAS MUAJVE
        monthly_reservation_totals = defaultdict(int)

        reservation_dates = reservations.values_list(
            "created_at",
            flat=True
        )

        for created_at in reservation_dates:
            if created_at:
                month = created_at.strftime("%Y-%m")
                monthly_reservation_totals[month] += 1

        reservations_chart = [
            {
                "month": month,
                "total": total
            }
            for month, total in sorted(monthly_reservation_totals.items())
        ]

        # TE ARDHURAT SIPAS MUAJVE
        monthly_revenue_totals = defaultdict(
            lambda: Decimal("0.00")
        )

        paid_payments = payments.filter(
            status=Payment.PaymentStatus.PAID,
            payment_date__isnull=False
        ).values_list(
            "payment_date",
            "amount"
        )

        for payment_date, amount in paid_payments:
            month = payment_date.strftime("%Y-%m")

            monthly_revenue_totals[month] += amount or Decimal("0.00")

        revenue_chart = [
            {
                "month": month,
                "total": float(total)
            }
            for month, total in sorted(monthly_revenue_totals.items())
        ]

        # REZERVIMET SIPAS PARKINGJEVE
        parking_usage = (
            ParkingLot.objects
            .annotate(
                total_reservations=Count("spaces__reservations")
            )
            .values("name", "total_reservations")
            .order_by("-total_reservations")
        )

        parking_chart = list(parking_usage)

        # REZERVIMET SIPAS STATUSIT
        reservation_status_chart = [
            {
                "status": "Në pritje",
                "total": pending_reservations
            },
            {
                "status": "Të konfirmuara",
                "total": confirmed_reservations
            },
            {
                "status": "Të përfunduara",
                "total": completed_reservations
            },
            {
                "status": "Të anuluara",
                "total": cancelled_reservations
            }
        ]

        return Response({
            "summary": {
                "total_reservations": total_reservations,
                "pending_reservations": pending_reservations,
                "confirmed_reservations": confirmed_reservations,
                "completed_reservations": completed_reservations,
                "cancelled_reservations": cancelled_reservations,
                "total_revenue": float(total_revenue),
                "total_parking_lots": total_parking_lots,
                "total_spaces": total_spaces,
                "available_spaces": available_spaces,
                "occupied_spaces": occupied_spaces,
                "maintenance_spaces": maintenance_spaces,
                "total_users": total_users,
            },
            "reservations_chart": reservations_chart,
            "revenue_chart": revenue_chart,
            "parking_chart": parking_chart,
            "reservation_status_chart": reservation_status_chart,
        })


class UserProfileView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserProfileSerializer(
            request.user
        )

        return Response(serializer.data)

    def patch(self, request):
        serializer = UserProfileSerializer(
            request.user,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)

class NotificationViewSet(
    mixins.ListModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet
):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(
            user=self.request.user
        ).order_by("-created_at")

    def partial_update(self, request, *args, **kwargs):
        notification = self.get_object()

        if set(request.data.keys()) != {"is_read"}:
            raise ValidationError(
                "Lejohet vetëm ndryshimi i statusit të leximit."
            )

        if not isinstance(request.data["is_read"], bool):
            raise ValidationError(
                "is_read duhet të jetë true ose false."
            )

        notification.is_read = request.data["is_read"]
        notification.save(update_fields=["is_read"])

        return Response(self.get_serializer(notification).data)

    @action(detail=False, methods=["post"], url_path="mark-all-read")
    def mark_all_read(self, request):
        updated = self.get_queryset().filter(
            is_read=False
        ).update(is_read=True)

        return Response({
            "message": "Të gjitha njoftimet u shënuan si të lexuara.",
            "updated": updated
        })

    @action(detail=False, methods=["get"], url_path="unread-count")
    def unread_count(self, request):
        count = self.get_queryset().filter(
            is_read=False
        ).count()

        return Response({
            "unread_count": count
        })