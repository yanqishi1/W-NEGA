"""
URL configuration for API app.
"""
from django.urls import path
from . import views

urlpatterns = [
    # Session endpoints
    path('sessions/', views.SessionListCreateView.as_view(), name='session_list_create'),
    path('sessions/<uuid:session_id>/', views.SessionDetailView.as_view(), name='session_detail'),

    # Message endpoints
    path('sessions/<uuid:session_id>/messages/', views.MessageListView.as_view(), name='message_list'),
    path('sessions/<uuid:session_id>/messages/<uuid:message_id>/', views.MessageDetailView.as_view(), name='message_detail'),

    # Voice Chat endpoint - Complete pipeline: STT -> AI -> TTS
    path('sessions/<uuid:session_id>/voice-chat/', views.VoiceChatView.as_view(), name='voice_chat'),
    
    # Legacy audio upload endpoint (maintains backward compatibility)
    path('sessions/<uuid:session_id>/audio/', views.AudioUploadView.as_view(), name='audio_upload'),

    # Audio file serving - supports any path under media/audio/
    path('audio/<path:file_path>', views.AudioFileView.as_view(), name='audio_file'),

    # Summary endpoints
    path('sessions/<uuid:session_id>/summary/', views.SessionSummaryView.as_view(), name='session_summary'),
    path('user/summary/', views.UserSummaryView.as_view(), name='user_summary'),
    path('user/summary/refresh/', views.UserSummaryRefreshView.as_view(), name='user_summary_refresh'),
]
