from django.contrib import admin

# Register your models here.

from accounts.models import (
    User,
    AccessRequest,
    PasswordResetRequest,
)


admin.site.register(User)
admin.site.register(AccessRequest)
admin.site.register(
    PasswordResetRequest
)