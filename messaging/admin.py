from django.contrib import admin

# Register your models here.

from messaging.models import (
    Message,
    MessageDelivery,
)

from messaging.models import (
    BaleTarget,
)

admin.site.register(Message)
admin.site.register(MessageDelivery)
admin.site.register(BaleTarget)