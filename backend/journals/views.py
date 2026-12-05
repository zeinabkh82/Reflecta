from rest_framework import viewsets
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle

from .models import JournalEntry
from .serializers import JournalEntrySerializer


class LoginView(ObtainAuthToken):
    throttle_classes = [AnonRateThrottle, UserRateThrottle]


@api_view(["GET"])
def current_user(request):
    return Response({"id": request.user.pk, "username": request.user.get_username()})


@api_view(["POST"])
def logout(request):
    request.auth.delete()
    return Response(status=204)


class JournalEntryViewSet(viewsets.ModelViewSet):
    serializer_class = JournalEntrySerializer

    def get_queryset(self):
        return JournalEntry.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
