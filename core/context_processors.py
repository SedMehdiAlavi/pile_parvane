def seo(request):
    return {
        "canonical_url": request.build_absolute_uri(
            request.path
        ),
    }

def panel_message_access(request):
    from messaging.access import can_view_messages

    return {
        "can_access_messages": can_view_messages(request.user),
    }
