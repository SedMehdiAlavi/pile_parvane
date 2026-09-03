from django.apps import AppConfig


class OperationsConfig(AppConfig):
    name = 'operations'

    def ready(self):
        import operations.schema  # noqa: F401