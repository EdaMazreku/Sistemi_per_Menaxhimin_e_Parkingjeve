from datetime import timedelta

from django.utils import timezone

from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .models import TokenActivity


class InactivityTokenAuthentication(TokenAuthentication):

    def authenticate_credentials(self, key):

        user, token = super().authenticate_credentials(key)

        now = timezone.now()

        activity, created = TokenActivity.objects.get_or_create(
            token=token,
            defaults={
                "last_activity": now
            }
        )

        if now - activity.last_activity >= timedelta(minutes=20):

            token.delete()

            raise AuthenticationFailed(
                "Sesioni juaj ka skaduar për shkak të pasivitetit. "
                "Ju lutem kyçuni përsëri."
            )

        activity.last_activity = now

        activity.save(
            update_fields=["last_activity"]
        )

        return user, token