"""
Summary Service for generating conversation and user summaries.
"""
import json
import os
from django.conf import settings
from apps.core.models import ConversationSession, ConversationMessage
from .ai_service import AIService


class SummaryService:
    """Service for generating and managing summaries."""

    def __init__(self):
        self.ai_service = AIService()
        self.data_root = settings.DATA_ROOT

    def generate_session_summary(self, session):
        """
        Generate summary for a single session.

        Args:
            session: ConversationSession object

        Returns:
            dict with summary data ready for SessionSummary model
        """
        # Get all messages for the session
        messages = list(session.messages.all())

        if not messages:
            return self._get_empty_summary_data()

        # Generate summary using AI
        summary_data = self.ai_service.generate_session_summary(messages)

        # Save to file
        summary_file_path = self._save_session_summary_file(
            str(session.session_id),
            summary_data
        )
        summary_data['summary_file_path'] = summary_file_path

        return summary_data

    def generate_user_summary(self, user):
        """
        Generate or update user learning summary.

        Args:
            user: User object

        Returns:
            dict with summary data ready for UserSummary model
        """
        # Get user's completed sessions
        sessions = ConversationSession.objects.filter(
            user=user,
            status='completed'
        )

        if not sessions.exists():
            return self._get_default_user_summary(user)

        # Generate summary using AI
        summary_data = self.ai_service.generate_user_summary(user, sessions)

        # Save to file
        summary_file_path = self._save_user_summary_file(user.id, summary_data)

        return summary_data

    def _save_session_summary_file(self, session_id, summary_data):
        """Save session summary to JSON file."""
        os.makedirs(os.path.join(self.data_root, 'summaries', 'sessions'), exist_ok=True)

        file_path = os.path.join(
            self.data_root,
            'summaries',
            'sessions',
            f"{session_id}_summary.json"
        )

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(summary_data, f, ensure_ascii=False, indent=2)

        return file_path

    def _save_user_summary_file(self, user_id, summary_data):
        """Save user summary to JSON file."""
        os.makedirs(os.path.join(self.data_root, 'summaries', 'users'), exist_ok=True)

        file_path = os.path.join(
            self.data_root,
            'summaries',
            'users',
            f"{user_id}_summary.json"
        )

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(summary_data, f, ensure_ascii=False, indent=2)

        return file_path

    def _get_empty_summary_data(self):
        """Get default data for empty sessions."""
        return {
            'main_topics': [],
            'new_phrases': [],
            'grammar_errors': [],
            'west_coast_expressions': [],
            'suggestions': 'No messages in this session.',
            'summary_file_path': '',
        }

    def _get_default_user_summary(self, user):
        """Get default summary for new users."""
        return {
            'learning_progress': json.dumps({'level': 'B1', 'strengths': [], 'weaknesses': []}),
            'speaking_level': 'B1',
            'focus_areas': ['grammar', 'vocabulary', 'pronunciation'],
            'known_phrases': [],
            'weak_points': [],
            'total_conversations': 0,
            'total_practice_time': 0,
            'summary_file_path': f"data/memory/{user.id}_summary.json",
        }
