"""
Serializers for API endpoints.
"""
from rest_framework import serializers
from apps.core.models import UserProfile, ConversationSession, ConversationMessage, UserSummary, SessionSummary
from django.contrib.auth.models import User


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for UserProfile."""
    class Meta:
        model = UserProfile
        fields = ['id', 'user', 'preferred_voice', 'speech_speed', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User."""
    class Meta:
        model = User
        fields = ['id', 'username', 'email']


class ConversationMessageSerializer(serializers.ModelSerializer):
    """Serializer for ConversationMessage."""
    user = UserSerializer(source='session.user', read_only=True)

    class Meta:
        model = ConversationMessage
        fields = ['message_id', 'role', 'content', 'content_translated',
                  'audio_file_path', 'audio_duration', 'created_at', 'metadata']
        read_only_fields = ['message_id', 'created_at']


class ConversationSessionSerializer(serializers.ModelSerializer):
    """Serializer for ConversationSession."""
    user = UserSerializer(read_only=True)
    messages_count = serializers.SerializerMethodField()

    class Meta:
        model = ConversationSession
        fields = ['session_id', 'user', 'status', 'started_at', 'ended_at',
                  'greeting_played', 'summary', 'summary_file_path', 'messages_count']
        read_only_fields = ['session_id', 'started_at']

    def get_messages_count(self, obj):
        return obj.messages.count()


class SessionSummarySerializer(serializers.ModelSerializer):
    """Serializer for SessionSummary."""
    class Meta:
        model = SessionSummary
        fields = ['session', 'main_topics', 'new_phrases', 'grammar_errors',
                  'west_coast_expressions', 'suggestions', 'generated_at', 'summary_file_path']
        read_only_fields = ['generated_at']


class UserSummarySerializer(serializers.ModelSerializer):
    """Serializer for UserSummary."""
    user = UserSerializer(read_only=True)

    class Meta:
        model = UserSummary
        fields = ['summary_id', 'user', 'learning_progress', 'speaking_level',
                  'focus_areas', 'known_phrases', 'weak_points',
                  'total_conversations', 'total_practice_time',
                  'created_at', 'updated_at']
        read_only_fields = ['summary_id', 'created_at', 'updated_at']
