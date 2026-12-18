"""Template context: unread notification count for the navbar bell."""


def unread_notifications(request):
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return {"unread_notifications": 0}
    return {"unread_notifications": request.user.notifications
            .filter(is_read=False).count()}
