"""
URL configuration for cuidarmais project.
"""
from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static

from core.views import (
    home, professionals_list, professional_detail, client_detail,
    request_create, my_requests,
    open_requests, propose_to_request,
    request_detail, accept_proposal,
    bookings_list, booking_set_status, review_create, register, complete_profile, edit_profile, history_list, save_photo, save_new_photo, delete_photo, delete_profile_picture, notifications_list, mark_notification_read, custom_login, verification_pending, register_success,
)

urlpatterns = [
    path('admin/', admin.site.urls),

    # Páginas públicas
    path('', home, name='home'),
    path('professionals/', professionals_list, name='professionals_list'),
    path('professionals/<int:pk>/', professional_detail, name='professional_detail'),
    path('clients/<int:pk>/', client_detail, name='client_detail'),

    # Cliente
    path('requests/new/', request_create, name='request_create'),
    path('requests/', my_requests, name='my_requests'),
    path('requests/<int:request_id>/', request_detail, name='request_detail'),

    # Profissional
    path('requests/open/', open_requests, name='open_requests'),
    path('requests/<int:request_id>/propose/', propose_to_request, name='propose_to_request'),

    # Propostas
    path('proposals/<int:proposal_id>/accept/', accept_proposal, name='accept_proposal'),

    # Agendamentos
    path('bookings/', bookings_list, name='bookings_list'),
    path("history/", history_list, name="history_list"),

    # Auth
    path('login/', custom_login, name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    path('register/', register, name='register'),
    path('complete-profile/', complete_profile, name='complete_profile'),
    path('profile/edit/', edit_profile, name='edit_profile'),
    path('save-photo/<int:photo_id>/', save_photo, name='save_photo'),
    path('save-new-photo/', save_new_photo, name='save_new_photo'),
    path('delete-photo/<int:photo_id>/', delete_photo, name='delete_photo'),
    path('delete-profile-picture/', delete_profile_picture, name='delete_profile_picture'),

    path('bookings/<int:booking_id>/set/<str:status>/', booking_set_status, name='booking_set_status'),

    path('bookings/<int:booking_id>/review/', review_create, name='review_create'),

    path('notifications/', notifications_list, name='notifications_list'),
    path('mark-notification-read/<int:notification_id>/', mark_notification_read, name='mark_notification_read'),

    path('verification-pending/', verification_pending, name='verification_pending'),
    path('register-success/', register_success, name='register_success'),

]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
