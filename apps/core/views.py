"""
Views for core app.
"""
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json


def welcome(request):
    """Welcome/Landing screen."""
    return render(request, 'welcome.html')


def chat(request):
    """Main chat screen."""
    return render(request, 'chat/index.html')


def history(request):
    """History screen showing past conversations."""
    return render(request, 'chat/history.html')


def settings(request):
    """Settings screen for user preferences."""
    return render(request, 'chat/settings.html')


# Template views for development
def index(request):
    """Root view - redirect to welcome."""
    return render(request, 'welcome.html')


def health_check(request):
    """Health check endpoint."""
    return JsonResponse({'status': 'ok', 'message': 'W-NEGA API is running'})
