from django.contrib import admin

from .models import JournalEntry


@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    fields = ("text", "created_at", "updated_at")
    readonly_fields = ("created_at", "updated_at")
    list_display = ("preview", "created_at", "updated_at")

    def get_queryset(self, request):
        return super().get_queryset(request).filter(owner=request.user)

    def save_model(self, request, obj, form, change):
        if not change:
            obj.owner = request.user
        super().save_model(request, obj, form, change)

    @admin.display(description="Journal")
    def preview(self, obj):
        return obj.text[:80]
