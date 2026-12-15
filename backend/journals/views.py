from rest_framework import generics, permissions, viewsets
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle

from .models import JournalEntry
from .retrieval import retrieve_journals
from .serializers import JournalEntrySerializer, JournalSearchSerializer, RegistrationSerializer


class RegistrationView(generics.CreateAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = [AnonRateThrottle]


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

    @action(detail=False, methods=["post"], throttle_classes=[UserRateThrottle])
    def search(self, request):
        serializer = JournalSearchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        results = retrieve_journals(serializer.validated_data["query"], self.get_queryset())
        return Response({"results": results})
