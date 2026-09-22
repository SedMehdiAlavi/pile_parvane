from django.contrib import admin

from crm.models import (
    Child,
    Lead,
    Parent,
    Registration,
    Attendance,
    Payment,
    FollowUp,
    LeadAction,
)


admin.site.register(Lead)
admin.site.register(Parent)
admin.site.register(Child)
admin.site.register(Registration)
admin.site.register(Payment)
admin.site.register(Attendance)
admin.site.register(FollowUp)
admin.site.register(LeadAction)
