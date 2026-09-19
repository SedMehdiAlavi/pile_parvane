from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = 'accounts'

    def ready(self):
        import accounts.schema  # noqa: F401
        from . import signals  # noqa: F401