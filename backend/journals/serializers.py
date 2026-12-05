from rest_framework import serializers

from .models import JournalEntry


class JournalEntrySerializer(serializers.ModelSerializer):
    text = serializers.CharField(max_length=20_000, trim_whitespace=False)

    class Meta:
        model = JournalEntry
        fields = ("id", "text", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_text(self, value):
        if not value.strip() or chr(0) in value:
            raise serializers.ValidationError("Enter valid non-empty text.")
        return value
