from django.core.mail import send_mail
from django.conf import settings

def send_email_notification(subject, message, recipient_list):
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, recipient_list)
