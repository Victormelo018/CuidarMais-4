def notifications_context(request):
    if request.user.is_authenticated:
        from core.models import Notification
        unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
        return {'unread_notifications': unread_count}
    return {}
