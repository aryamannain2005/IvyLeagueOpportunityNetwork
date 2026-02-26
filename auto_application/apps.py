from django.apps import AppConfig


class AutoApplicationConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'auto_application'
    verbose_name = 'Auto-Application System'
