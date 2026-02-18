"""
URL configuration for core app.
"""
from django.urls import path
from django.views.generic import TemplateView
from . import views

urlpatterns = [
    # Welcome screen
    path('', views.welcome, name='welcome'),
    path('welcome/', views.welcome, name='welcome_page'),
    # Chat screen
    path('chat/', TemplateView.as_view(template_name='chat/index.html'), name='chat'),
    # History screen
    path('history/', views.history, name='history'),
    # Settings screen
    path('settings/', views.settings, name='settings'),
]
