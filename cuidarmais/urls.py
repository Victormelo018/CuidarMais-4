"""
URL configuration for cuidarmais project.
"""
from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views

from core.views import (
    home, professionals_list,
    request_create, my_requests,
    open_requests, propose_to_request,
    request_detail, accept_proposal,
    bookings_list, booking_set_status, review_create,
)

urlpatterns = [
    path('admin/', admin.site.urls),

    # Páginas públicas
    path('', home, name='home'),
    path('professionals/', professionals_list, name='professionals_list'),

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

    # Auth
    path('login/',  auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    path('bookings/<int:booking_id>/set/<str:status>/', booking_set_status, name='booking_set_status'),

    path('bookings/<int:booking_id>/review/', review_create, name='review_create'),


]
