from django.contrib import admin
from .models import *
from scheduling.models import CalendarOverride

# Register your models here.

admin.site.register(CalendarOverride)
