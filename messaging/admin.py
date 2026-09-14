from django.contrib import admin

# Register your models here.

from messaging.models import (
    Message,
    MessageDelivery,
)


admin.site.register(Message)
admin.site.register(MessageDelivery)