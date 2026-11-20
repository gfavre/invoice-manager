from django.contrib import admin
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _

from .models import Bank, Company, EmailTemplate


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    search_fields = ["name", "zip_code", "city"]
    list_display = ["name", "zip_code", "city", "get_users"]

    def get_queryset(self, request):
        return Company.all_objects.prefetch_related("users")

    @admin.display(description=_("Users"))
    def get_users(self, obj):
        def get_user_link(user):
            url = reverse("admin:users_user_change", args=[user.id])
            return mark_safe(f'<a href="{url}">{str(user)}</a>')

        return mark_safe(", ".join([get_user_link(user) for user in obj.users.all()]))


@admin.register(Bank)
class BankAdmin(admin.ModelAdmin):
    search_fields = ["name", "swift", "city"]
    list_display = ["name", "code", "swift", "city"]


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    search_fields = ["name", "company__name"]
    list_display = ["name", "company", "language", "is_default"]
    list_filter = ["language", "is_default"]
    raw_id_fields = ["company"]
