from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    verbose_name = "Accounts and roles"

    def ready(self):
        # Import signal receivers so groups are ensured after every migrate
        # and superusers always belong to the Administrators group.
        from . import signals  # noqa: F401
