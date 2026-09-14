from rest_framework.routers import (
    SimpleRouter,
)

from messaging.views import (
    MessageViewSet,
)


app_name = "messaging"

router = SimpleRouter()

router.register(
    "messages",
    MessageViewSet,
    basename="message",
)

urlpatterns = router.urls