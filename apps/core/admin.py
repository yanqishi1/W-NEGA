from django.contrib import admin
from .models import UserProfile, ConversationSession, ConversationMessage, UserSummary, SessionSummary


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'preferred_voice', 'created_at', 'updated_at']
    list_filter = ['preferred_voice', 'created_at']
    search_fields = ['user__username']


@admin.register(ConversationSession)
class ConversationSessionAdmin(admin.ModelAdmin):
    list_display = ['session_id', 'user', 'status', 'started_at', 'ended_at', 'greeting_played']
    list_filter = ['status', 'greeting_played', 'started_at']
    search_fields = ['session_id', 'user__username']
    readonly_fields = ['session_id', 'started_at']


@admin.register(ConversationMessage)
class ConversationMessageAdmin(admin.ModelAdmin):
    list_display = ['message_id', 'session', 'role', 'created_at', 'has_audio']
    list_filter = ['role', 'created_at']
    search_fields = ['message_id', 'content', 'session__session_id']
    readonly_fields = ['message_id', 'created_at']

    def has_audio(self, obj):
        return bool(obj.audio_file_path)
    has_audio.boolean = True
    has_audio.short_description = 'Has Audio'


@admin.register(UserSummary)
class UserSummaryAdmin(admin.ModelAdmin):
    list_display = ['user', 'summary_id', 'speaking_level', 'total_conversations', 'total_practice_time', 'updated_at']
    list_filter = ['speaking_level', 'updated_at']
    search_fields = ['summary_id', 'user__username']
    readonly_fields = ['summary_id', 'created_at', 'updated_at']


@admin.register(SessionSummary)
class SessionSummaryAdmin(admin.ModelAdmin):
    list_display = ['session', 'generated_at']
    list_filter = ['generated_at']
    search_fields = ['session__session_id']
    readonly_fields = ['generated_at']
