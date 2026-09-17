from django.contrib import admin

# Register your models here.

from accounts.models import (
    AccessRequest,
    User,
)


admin.site.register(User)
admin.site.register(AccessRequest)