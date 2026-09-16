from django.contrib import admin
from scheduling.models import (
    CalendarOverride, Disruption,
    )

# Register your models here.

admin.site.register(CalendarOverride)
admin.site.register(Disruption)