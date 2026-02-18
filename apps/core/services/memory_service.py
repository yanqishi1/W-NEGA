"""
Memory Service for managing short-term and long-term conversation context.
"""
from apps.core.models import UserSummary, ConversationSession, ConversationMessage


class MemoryService:
    """Service for managing conversation memory and context."""

    def build_context(self, user, current_session):
        """
        Build context for AI chat including user profile and conversation history.

        Args:
            user: User object
            current_session: Current ConversationSession

        Returns:
            dict with context information
        """
        # Get user summary if available
        user_summary = self.get_user_summary(user)

        # Get recent sessions for context
        recent_sessions = self.get_recent_sessions(user, limit=3)

        # Get current session messages
        conversation_history = self.get_conversation_history(current_session)

        context = {
            'user_summary': user_summary,
            'recent_sessions': recent_sessions,
            'conversation_history': conversation_history,
        }

        if user_summary:
            context.update({
                'speaking_level': user_summary.speaking_level,
                'focus_areas': user_summary.focus_areas,
                'known_phrases': user_summary.known_phrases[:10] if user_summary.known_phrases else [],
                'weak_points': user_summary.weak_points[:5] if user_summary.weak_points else [],
            })

        return context

    def get_user_summary(self, user):
        """
        Get user summary for context building.

        Args:
            user: User object

        Returns:
            UserSummary object or None
        """
        try:
            return UserSummary.objects.get(user=user)
        except UserSummary.DoesNotExist:
            return None

    def get_recent_sessions(self, user, limit=3):
        """
        Get recent completed sessions for context.

        Args:
            user: User object
            limit: Number of sessions to retrieve

        Returns:
            list of recent session summaries
        """
        recent_sessions = ConversationSession.objects.filter(
            user=user,
            status='completed'
        ).order_by('-started_at')[:limit]

        sessions_data = []
        for session in recent_sessions:
            sessions_data.append({
                'session_id': str(session.session_id),
                'started_at': session.started_at.isoformat(),
                'topic': self._extract_topic_from_messages(session),
            })

        return sessions_data

    def get_conversation_history(self, session, limit=10):
        """
        Get conversation history for current session.

        Args:
            session: ConversationSession object
            limit: Maximum number of messages to include

        Returns:
            list of message dictionaries
        """
        messages = ConversationMessage.objects.filter(
            session=session
        ).order_by('created_at')[:limit]

        history = []
        for msg in messages:
            history.append({
                'role': msg.role,
                'content': msg.content,
                'created_at': msg.created_at.isoformat(),
            })

        return history

    def _extract_topic_from_messages(self, session):
        """Extract a simple topic from session messages."""
        messages = list(session.messages.all()[:5])
        if not messages:
            return "New conversation"

        # Use first user message as topic hint
        for msg in messages:
            if msg.role == 'user':
                topic = msg.content[:50] + "..." if len(msg.content) > 50 else msg.content
                return topic

        return "General conversation"
