"""
API Views for W-NEGA project.
"""
import uuid
import os
from django.conf import settings
from django.http import FileResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.utils import timezone
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, JSONParser, FormParser
from apps.core.models import (
    UserProfile, ConversationSession, ConversationMessage, 
    UserSummary, SessionSummary
)
from .serializers import (
    ConversationSessionSerializer,
    ConversationMessageSerializer,
    SessionSummarySerializer,
    UserSummarySerializer,
)
from apps.core.services import (
    AIService,
    TTSService,
    STTService,
    SummaryService,
    MemoryService,
)
from apps.core.services.conversation_service import ConversationService


def get_user_from_request(request):
    """Get user from request, creating anonymous user if needed."""
    if request.user.is_authenticated:
        return request.user
    
    # Create a shared anonymous user for demo
    anonymous_user, _ = User.objects.get_or_create(
        username='anonymous',
        defaults={'is_active': False}
    )
    return anonymous_user


class SessionListCreateView(APIView):
    """API to list and create conversation sessions."""

    parser_classes = [JSONParser]

    def get(self, request):
        """Get all sessions for the current user."""
        user = get_user_from_request(request)
        sessions = ConversationSession.objects.filter(
            user=user
        ).exclude(status='abandoned').order_by('-started_at')[:20]
        serializer = ConversationSessionSerializer(sessions, many=True)
        return Response(serializer.data)

    def post(self, request):
        """Create a new session with greeting."""
        user = get_user_from_request(request)
        
        # Create new session
        session = ConversationSession.objects.create(
            user=user,
            status='active',
        )

        # Generate greeting audio using ConversationService
        conv_service = ConversationService()
        greeting = conv_service.generate_greeting(
            session_id=session.session_id,
            user=user
        )

        if greeting['success'] and greeting['audio_url']:
            # Save greeting as system message
            ConversationMessage.objects.create(
                session=session,
                role='assistant',
                content=greeting['text'],
                audio_file_path=greeting['audio_url'].replace('/media/', ''),
            )
            session.greeting_played = True
            session.save()

        serializer = ConversationSessionSerializer(session)
        return Response({
            'session': serializer.data,
            'greeting': greeting,
        }, status=status.HTTP_201_CREATED)


class SessionDetailView(APIView):
    """API to get, update, or delete a specific session."""

    def get(self, request, session_id):
        """Get session details."""
        try:
            user = get_user_from_request(request)
            session = ConversationSession.objects.get(
                session_id=session_id, 
                user=user
            )
            serializer = ConversationSessionSerializer(session)
            return Response(serializer.data)
        except ConversationSession.DoesNotExist:
            return Response(
                {'error': 'Session not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )

    def delete(self, request, session_id):
        """End/Delete a session."""
        try:
            user = get_user_from_request(request)
            session = ConversationSession.objects.get(
                session_id=session_id, 
                user=user
            )
            session.status = 'completed'
            session.save()

            # Generate session summary
            try:
                from apps.core.services.summary_service import SummaryService
                summary_service = SummaryService()
                summary_data = summary_service.generate_session_summary(session)
                # Save summary
                SessionSummary.objects.create(
                    session=session,
                    **summary_data
                )
            except Exception as e:
                print(f"Summary generation error: {e}")

            serializer = ConversationSessionSerializer(session)
            return Response(serializer.data)
        except ConversationSession.DoesNotExist:
            return Response(
                {'error': 'Session not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )


class MessageListView(APIView):
    """API to list messages in a session."""

    def get(self, request, session_id):
        """Get all messages for a session."""
        try:
            user = get_user_from_request(request)
            session = ConversationSession.objects.get(
                session_id=session_id, 
                user=user
            )
            messages = ConversationMessage.objects.filter(
                session=session
            ).order_by('created_at')
            serializer = ConversationMessageSerializer(messages, many=True)
            return Response(serializer.data)
        except ConversationSession.DoesNotExist:
            return Response(
                {'error': 'Session not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )


class MessageDetailView(APIView):
    """API to get a specific message."""

    def get(self, request, session_id, message_id):
        """Get a specific message."""
        try:
            user = get_user_from_request(request)
            session = ConversationSession.objects.get(
                session_id=session_id, 
                user=user
            )
            message = ConversationMessage.objects.get(
                message_id=message_id, 
                session=session
            )
            serializer = ConversationMessageSerializer(message)
            return Response(serializer.data)
        except (ConversationSession.DoesNotExist, ConversationMessage.DoesNotExist):
            return Response(
                {'error': 'Message not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )


class VoiceChatView(APIView):
    """
    API to handle voice chat - Complete pipeline:
    Audio Upload -> STT (SenseVoice) -> AI (DeepSeek/Kimi) -> TTS (IndexTTS2) -> Audio Response
    """

    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request, session_id):
        """
        Process voice or text message and return AI response with audio.
        
        Form Data:
            - audio: Audio file (optional)
            - text: Text message (optional, if no audio)
        
        Returns:
            {
                'success': True/False,
                'user_message': {
                    'text': 'user transcribed text',
                    'audio_url': null,
                },
                'assistant_message': {
                    'text': 'AI response',
                    'translation': 'Chinese translation',
                    'audio_url': '/media/audio/assistant/...',
                    'corrections': [...],
                    'slangs': [...],
                }
            }
        """
        try:
            user = get_user_from_request(request)
            session = ConversationSession.objects.get(
                session_id=session_id, 
                user=user
            )

            # Get audio file or text
            audio_file = request.FILES.get('audio')
            text = request.data.get('text', '')

            if not audio_file and not text:
                return Response(
                    {'error': 'No audio or text provided'}, 
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Use ConversationService for complete pipeline
            conv_service = ConversationService()

            if audio_file:
                # Process voice message
                print(f"[VoiceChat] Processing voice message for session {session_id}")
                result = conv_service.process_voice_message(
                    audio_file=audio_file,
                    session_id=session_id,
                    user=user
                )
            else:
                # Process text message
                print(f"[VoiceChat] Processing text message for session {session_id}")
                result = conv_service.process_text_message(
                    text=text,
                    session_id=session_id,
                    user=user
                )

            if not result['success']:
                return Response(
                    {'error': result.get('error', 'Processing failed')},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

            return Response(result, status=status.HTTP_200_OK)

        except ConversationSession.DoesNotExist:
            return Response(
                {'error': 'Session not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            print(f"Voice chat error: {e}")
            import traceback
            traceback.print_exc()
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AudioFileView(APIView):
    """API to serve audio files."""

    def get(self, request, file_path):
        """
        Serve an audio file.
        URL pattern: /api/audio/<path:file_path>
        """
        try:
            # Security: Ensure the path is within media directory
            full_path = os.path.join(settings.MEDIA_ROOT, file_path)
            
            # Verify path is within MEDIA_ROOT
            real_path = os.path.realpath(full_path)
            real_media_root = os.path.realpath(settings.MEDIA_ROOT)
            
            if not real_path.startswith(real_media_root):
                return Response(
                    {'error': 'Invalid path'}, 
                    status=status.HTTP_403_FORBIDDEN
                )
            
            if os.path.exists(real_path):
                return FileResponse(
                    open(real_path, 'rb'), 
                    content_type='audio/wav'
                )
            else:
                return Response(
                    {'error': 'Audio file not found'}, 
                    status=status.HTTP_404_NOT_FOUND
                )
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AudioUploadView(APIView):
    """Legacy API for audio upload - redirects to VoiceChatView."""
    
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, session_id):
        """Redirect to VoiceChatView for backward compatibility."""
        view = VoiceChatView()
        view.request = request
        return view.post(request, session_id)


class SessionSummaryView(APIView):
    """API to get session summary."""

    def get(self, request, session_id):
        """Get session summary."""
        try:
            user = get_user_from_request(request)
            session = ConversationSession.objects.get(
                session_id=session_id, 
                user=user
            )
            summary = SessionSummary.objects.filter(session=session).first()

            if summary:
                serializer = SessionSummarySerializer(summary)
                return Response(serializer.data)
            else:
                return Response(
                    {'error': 'Summary not generated yet'}, 
                    status=status.HTTP_404_NOT_FOUND
                )
        except ConversationSession.DoesNotExist:
            return Response(
                {'error': 'Session not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )


class UserSummaryView(APIView):
    """API to get user summary."""

    def get(self, request):
        """Get user summary."""
        user = get_user_from_request(request)
        summary = UserSummary.objects.filter(user=user).first()

        if summary:
            serializer = UserSummarySerializer(summary)
            return Response(serializer.data)
        else:
            return Response(
                {'error': 'Summary not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )


class UserSummaryRefreshView(APIView):
    """API to refresh/regenerate user summary."""

    def post(self, request):
        """Regenerate user summary."""
        try:
            user = get_user_from_request(request)
            from apps.core.services.summary_service import SummaryService
            summary_service = SummaryService()
            summary_data = summary_service.generate_user_summary(user)

            # Update or create summary
            summary, created = UserSummary.objects.update_or_create(
                user=user,
                defaults=summary_data
            )

            if not created:
                for key, value in summary_data.items():
                    setattr(summary, key, value)
                summary.save()

            serializer = UserSummarySerializer(summary)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
