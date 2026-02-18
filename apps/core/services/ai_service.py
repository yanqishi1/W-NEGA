"""
AI Service for handling chat, corrections, and summaries.
"""
import json
import requests
from django.conf import settings


class AIService:
    """Service for interacting with AI APIs (DeepSeek/Kimi)."""

    def __init__(self):
        self.provider = settings.AI_PROVIDER
        self.api_key = settings.DEEPSEEK_API_KEY if self.provider == 'deepseek' else settings.KIMI_API_KEY
        self.base_url = settings.DEEPSEEK_BASE_URL if self.provider == 'deepseek' else settings.KIMI_BASE_URL
        self.model = settings.DEEPSEEK_MODEL if self.provider == 'deepseek' else settings.KIMI_MODEL

    def chat(self, user_message, context=None):
        """
        Send a chat message to AI and get response.

        Args:
            user_message: The user's message
            context: Optional context with user profile and conversation history

        Returns:
            dict with 'response', 'translation', 'corrections', 'slangs'
        """
        system_prompt = self._build_system_prompt(context)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]

        # Add conversation history if available
        if context and 'conversation_history' in context:
            for msg in context['conversation_history'][-5:]:  # Last 5 messages
                messages.insert(1, msg)

        try:
            response = self._make_request(messages)

            # Parse response
            ai_response = response.get('response', '')
            return {
                'response': ai_response,
                'translation': response.get('translation', ''),
                'corrections': response.get('corrections', []),
                'slangs': response.get('slangs', []),
            }
        except Exception as e:
            print(f"AI Service Error: {e}")
            return {
                'response': "Sorry, I'm having trouble right now. Please try again.",
                'translation': '',
                'corrections': [],
                'slangs': [],
            }

    def generate_session_summary(self, messages):
        """
        Generate a summary for a session.

        Args:
            messages: List of ConversationMessage objects

        Returns:
            dict with summary data
        """
        conversation_text = "\n".join([
            f"{msg.role}: {msg.content}" for msg in messages
        ])

        prompt = f"""
You are a language learning assistant analyzing an English conversation.

Conversation:
{conversation_text}

Analyze and provide a JSON response with:
1. main_topics: list of main topics discussed
2. new_phrases: list of new West Coast expressions learned, each with phrase, meaning, context
3. grammar_errors: list of errors found with error, correction, explanation
4. west_coast_expressions: list of West Coast slang/idioms used
5. suggestions: brief learning suggestions

Respond with only valid JSON.
"""

        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7,
                },
                timeout=30,
            )

            result = response.json()
            content = result['choices'][0]['message']['content']

            # Parse JSON from response
            import re
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                summary_data = json.loads(json_match.group())
                return {
                    'main_topics': summary_data.get('main_topics', []),
                    'new_phrases': summary_data.get('new_phrases', []),
                    'grammar_errors': summary_data.get('grammar_errors', []),
                    'west_coast_expressions': summary_data.get('west_coast_expressions', []),
                    'suggestions': summary_data.get('suggestions', ''),
                }
            return {
                'main_topics': [],
                'new_phrases': [],
                'grammar_errors': [],
                'west_coast_expressions': [],
                'suggestions': '',
            }
        except Exception as e:
            print(f"Summary Generation Error: {e}")
            return {
                'main_topics': [],
                'new_phrases': [],
                'grammar_errors': [],
                'west_coast_expressions': [],
                'suggestions': 'Summary not available',
            }

    def generate_user_summary(self, user, sessions):
        """
        Generate a comprehensive user learning summary.

        Args:
            user: User object
            sessions: List of ConversationSession objects

        Returns:
            dict with user summary data
        """
        # Gather session summaries
        session_summaries = []
        for session in sessions:
            if hasattr(session, 'session_summary') and session.session_summary:
                s = session.session_summary
                session_summaries.append({
                    'topics': s.main_topics,
                    'new_phrases': s.new_phrases,
                    'errors': s.grammar_errors,
                })

        if not session_summaries:
            return self._get_default_user_summary(user)

        prompt = f"""
You are analyzing a user's English learning progress.

User Profile:
- {user.username}
- Total sessions: {len(sessions)}

Recent Sessions Summary:
{json.dumps(session_summaries, indent=2)}

Analyze and provide a JSON response with:
1. learning_progress: dict with level (A1-C2), strengths list, weaknesses list
2. speaking_level: one of A1, A2, B1, B2, C1, C2
3. focus_areas: list of areas to focus on
4. known_phrases: list of mastered phrases
5. weak_points: list of weak areas

Respond with only valid JSON.
"""

        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.5,
                },
                timeout=30,
            )

            result = response.json()
            content = result['choices'][0]['message']['content']

            # Parse JSON
            import re
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                summary_data = json.loads(json_match.group())
                return {
                    'learning_progress': json.dumps(summary_data.get('learning_progress', {})),
                    'speaking_level': summary_data.get('speaking_level', 'B1'),
                    'focus_areas': summary_data.get('focus_areas', []),
                    'known_phrases': summary_data.get('known_phrases', []),
                    'weak_points': summary_data.get('weak_points', []),
                    'total_conversations': sessions.count(),
                    'total_practice_time': sum(
                        (s.ended_at - s.started_at).total_seconds() / 60
                        for s in sessions if s.ended_at
                    ),
                    'summary_file_path': f"data/memory/{user.id}_summary.json",
                }
            return self._get_default_user_summary(user)
        except Exception as e:
            print(f"User Summary Error: {e}")
            return self._get_default_user_summary(user)

    def _build_system_prompt(self, context):
        """Build the system prompt with user context."""
        base_prompt = """You are W-NEGA, a West Coast Native English tutor.

Your role:
1. Respond naturally in West Coast English style
2. Provide Chinese translations for your responses
3. Correct grammar mistakes if you notice any
4. Explain West Coast slang/idioms when used
5. Give pronunciation tips when relevant

Response format (JSON):
{
    "response": "Your West Coast English response",
    "translation": "Chinese translation of your response",
    "corrections": [{"error": "mistake", "correction": "correct form", "explanation": "why"}],
    "slangs": [{"phrase": "slang", "meaning": "definition", "example": "usage"}]
}"""

        if context:
            user_level = context.get('speaking_level', 'B1')
            weak_points = context.get('weak_points', [])
            known_phrases = context.get('known_phrases', [])[:10]

            context_info = f"""
User Level: {user_level}
Weak Points: {', '.join(weak_points) if weak_points else 'None identified yet'}
Known Phrases: {', '.join(known_phrases[:5]) if known_phrases else 'Starting out'}
"""
            base_prompt = f"{base_prompt}\n\nUser Context:\n{context_info}"

        return base_prompt

    def _make_request(self, messages):
        """Make the actual API request."""
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
        }
        
        # Only add response_format for providers that support it
        if self.provider in ['deepseek', 'openai']:
            payload["response_format"] = {"type": "json_object"}
        
        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=30,
        )
        response.raise_for_status()
        result = response.json()
        content = result['choices'][0]['message']['content']

        # Try to parse as JSON
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            # Return plain text wrapped in expected format
            return {
                'response': content,
                'translation': '',
                'corrections': [],
                'slangs': [],
            }

    def _get_default_user_summary(self, user):
        """Get default summary when AI generation fails."""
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
