"""
Database models for W-NEGA project.
"""
import uuid
from django.db import models
from django.contrib.auth.models import User
from django.db.models import Index, JSONField, ForeignKey, OneToOneField, DateTimeField, BooleanField, TextField, CharField, IntegerField, FloatField


class UserProfile(models.Model):
    """Extended user profile for voice and learning preferences."""
    user = OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    preferred_voice = CharField(max_length=50, default='west_coast_male')
    speech_speed = CharField(max_length=20, default='normal', choices=[
        ('slow', 'Slow'),
        ('normal', 'Normal'),
        ('fast', 'Fast'),
    ])
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            Index(fields=['user']),
        ]
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'

    def __str__(self):
        return f"Profile: {self.user.username}"


class ConversationSession(models.Model):
    """Represents a single conversation session."""
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('abandoned', 'Abandoned'),
    ]

    session_id = CharField(max_length=64, unique=True, default=uuid.uuid4, editable=False)
    user = ForeignKey(User, on_delete=models.CASCADE, related_name='sessions')
    status = CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    started_at = DateTimeField(auto_now_add=True)
    ended_at = DateTimeField(null=True, blank=True)

    # Greeting mechanism
    greeting_played = BooleanField(default=False)

    # Session summary (JSON string)
    summary = TextField(null=True, blank=True)
    summary_file_path = CharField(max_length=255, null=True, blank=True)

    class Meta:
        indexes = [
            Index(fields=['user', '-started_at']),
            Index(fields=['status']),
            Index(fields=['session_id']),
        ]
        ordering = ['-started_at']
        verbose_name = 'Conversation Session'
        verbose_name_plural = 'Conversation Sessions'

    def __str__(self):
        return f"Session: {self.session_id[:8]}... ({self.status})"


class ConversationMessage(models.Model):
    """Individual messages within a conversation session."""
    ROLE_CHOICES = [
        ('user', 'User'),
        ('assistant', 'Assistant'),
        ('system', 'System'),
    ]

    message_id = CharField(max_length=64, unique=True, default=uuid.uuid4, editable=False)
    session = ForeignKey(ConversationSession, on_delete=models.CASCADE, related_name='messages')
    role = CharField(max_length=20, choices=ROLE_CHOICES)

    # Text content
    content = TextField()
    content_translated = TextField(null=True, blank=True)

    # Audio file
    audio_file_path = CharField(max_length=255, null=True, blank=True)
    audio_duration = FloatField(null=True, blank=True)

    # Timestamp
    created_at = DateTimeField(auto_now_add=True)

    # Metadata (JSON) for slang markers, grammar corrections, etc.
    metadata = JSONField(default=dict, blank=True)

    class Meta:
        indexes = [
            Index(fields=['session', 'created_at']),
            Index(fields=['message_id']),
        ]
        ordering = ['created_at']
        verbose_name = 'Conversation Message'
        verbose_name_plural = 'Conversation Messages'

    def __str__(self):
        return f"{self.role}: {self.content[:50]}..."


class UserSummary(models.Model):
    """Long-term user learning summary."""
    LEVEL_CHOICES = [
        ('A1', 'A1 - Beginner'),
        ('A2', 'A2 - Elementary'),
        ('B1', 'B1 - Intermediate'),
        ('B2', 'B2 - Upper Intermediate'),
        ('C1', 'C1 - Advanced'),
        ('C2', 'C2 - Proficiency'),
    ]

    user = ForeignKey(User, on_delete=models.CASCADE, related_name='summaries')
    summary_id = CharField(max_length=64, unique=True, default=uuid.uuid4, editable=False)

    # Summary content (JSON)
    learning_progress = TextField(default='{}')  # JSON string
    speaking_level = CharField(max_length=10, choices=LEVEL_CHOICES, default='B1')
    focus_areas = JSONField(default=list, blank=True)
    known_phrases = JSONField(default=list, blank=True)
    weak_points = JSONField(default=list, blank=True)

    # Statistics
    total_conversations = IntegerField(default=0)
    total_practice_time = IntegerField(default=0)  # in minutes

    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    # File path
    summary_file_path = CharField(max_length=255, null=True, blank=True)

    class Meta:
        indexes = [
            Index(fields=['user', '-updated_at']),
            Index(fields=['summary_id']),
        ]
        ordering = ['-updated_at']
        verbose_name = 'User Summary'
        verbose_name_plural = 'User Summaries'

    def __str__(self):
        return f"Summary: {self.user.username} ({self.speaking_level})"


class SessionSummary(models.Model):
    """Summary of a single conversation session."""
    session = OneToOneField(ConversationSession, on_delete=models.CASCADE, related_name='session_summary')

    # Summary content (JSON)
    main_topics = JSONField(default=list, blank=True)
    new_phrases = JSONField(default=list, blank=True)
    grammar_errors = JSONField(default=list, blank=True)
    west_coast_expressions = JSONField(default=list, blank=True)
    suggestions = TextField(default='', blank=True)

    generated_at = DateTimeField(auto_now_add=True)
    summary_file_path = CharField(max_length=255, null=True, blank=True)

    class Meta:
        indexes = [
            Index(fields=['session']),
            Index(fields=['generated_at']),
        ]
        ordering = ['-generated_at']
        verbose_name = 'Session Summary'
        verbose_name_plural = 'Session Summaries'

    def __str__(self):
        return f"Summary: {self.session.session_id[:8]}..."
