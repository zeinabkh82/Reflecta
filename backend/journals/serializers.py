from dataclasses import asdict

from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from rest_framework import serializers

from nlp import analyze_journal

from .models import JournalEntry


class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)

    class Meta:
        model = get_user_model()
        fields = ("id", "username", "password")
        read_only_fields = ("id",)

    def validate(self, attrs):
        user = self.Meta.model(username=attrs["username"])
        try:
            password_validation.validate_password(attrs["password"], user)
        except ValidationError as error:
            raise serializers.ValidationError({"password": error.messages}) from error
        return attrs

    def create(self, validated_data):
        users = self.Meta.model.objects
        username = users.model.normalize_username(validated_data["username"])
        try:
            with transaction.atomic():
                return users.create_user(**validated_data)
        except IntegrityError as error:
            if users.filter(username=username).exists():
                raise serializers.ValidationError(
                    {"username": ["This username is already in use."]}
                ) from error
            raise


class JournalSearchSerializer(serializers.Serializer):
    query = serializers.CharField(max_length=500)


class JournalEntrySerializer(serializers.ModelSerializer):
    analysis = serializers.SerializerMethodField()
    text = serializers.CharField(max_length=20_000, trim_whitespace=False)

    class Meta:
        model = JournalEntry
        fields = ("id", "text", "created_at", "updated_at", "analysis")
        read_only_fields = ("id", "created_at", "updated_at")

    def get_analysis(self, entry):
        return asdict(analyze_journal(entry.text))

    def validate_text(self, value):
        if not value.strip() or chr(0) in value:
            raise serializers.ValidationError("Enter valid non-empty text.")
        return value

