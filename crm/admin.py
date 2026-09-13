from django.contrib import admin

from crm.models import (
    Child,
    Lead,
    Parent,
    Registration,
)


admin.site.register(Lead)
admin.site.register(Parent)
admin.site.register(Child)
admin.site.register(Registration)