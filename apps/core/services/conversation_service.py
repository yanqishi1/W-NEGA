"""
Conversation Service - Orchestrates the complete voice conversation flow.

Flow:
1. Receive audio from frontend
2. STT (SenseVoice) -> text
3. AI (DeepSeek/Kimi) -> response text
4. TTS (IndexTTS2) -> response audio
5. Return both text and audio to frontend
"""
import os
import json
from django.conf import settings
from django.contrib.auth.models import User
from ..models import ConversationSession, ConversationMessage
from .stt_service import STTService
from .ai_service import AIService
from .tts_service import TTSService


# Ensure media directories exist
def ensure_media_dirs():
    audio_dirs = [
        os.path.join(settings.MEDIA_ROOT, 'audio', 'user'),
        os.path.join(settings.MEDIA_ROOT, 'audio', 'assistant'),
    ]
    for dir_path in audio_dirs:
        os.makedirs(dir_path, exist_ok=True)


ensure_media_dirs()


class ConversationService:
    """Service for handling voice conversations."""
    
    def __init__(self):
        self.stt_service = STTService()
        self.ai_service = AIService()
        self.tts_service = TTSService()
    
    def process_voice_message(self, audio_file, session_id, user=None):
        """
        Process a voice message through the complete pipeline.
        
        Args:
            audio_file: Uploaded audio file (InMemoryUploadedFile or bytes)
            session_id: Session ID for context
            user: User object (optional)
            
        Returns:
            dict: {
                'success': True/False,
                'user_message': {
                    'text': 'transcribed text',
                    'audio_url': None,
                },
                'assistant_message': {
                    'text': 'AI response',
                    'translation': 'Chinese translation',
                    'audio_url': 'URL to audio',
                    'corrections': [],
                    'slangs': [],
                },
                'error': 'error message if any'
            }
        """
        try:
            # Step 1: Speech-to-Text (SenseVoice)
            print("[1/4] Transcribing audio with SenseVoice...")
            
            if hasattr(audio_file, 'read'):
                # Django UploadedFile
                audio_bytes = audio_file.read()
                audio_file.seek(0)
                stt_result = self.stt_service.transcribe_from_bytes(
                    audio_bytes, 
                    getattr(audio_file, 'name', 'audio.wav')
                )
            else:
                # Bytes
                stt_result = self.stt_service.transcribe_from_bytes(audio_file)
            
            if not stt_result['success']:
                return {
                    'success': False,
                    'error': f"Speech recognition failed: {stt_result['error']}"
                }
            
            user_text = stt_result['text']
            print(f"    Transcribed: {user_text}")
            
            # Step 2: Get AI Response (DeepSeek/Kimi)
            print("[2/4] Getting AI response...")
            
            # Get conversation context
            context = self._get_conversation_context(session_id, user)
            
            ai_result = self.ai_service.chat(user_text, context)
            assistant_text = ai_result['response']
            print(f"    AI Response: {assistant_text[:100]}...")
            
            # Step 3: Text-to-Speech (IndexTTS2)
            print("[3/4] Synthesizing speech with IndexTTS2...")
            
            # Get user's preferred voice
            voice = self._get_user_voice(user)
            
            tts_result = self.tts_service.synthesize(
                assistant_text,
                session_id=session_id,
                voice=voice
            )
            
            if not tts_result['success']:
                print(f"    TTS warning: {tts_result['error']}")
                tts_result['audio_url'] = None
            else:
                print(f"    Audio saved: {tts_result['audio_url']}")
            
            # Step 4: Save messages to database
            print("[4/4] Saving to database...")
            self._save_messages(
                session_id=session_id,
                user_text=user_text,
                assistant_text=assistant_text,
                assistant_translation=ai_result.get('translation', ''),
                assistant_audio_path=tts_result.get('audio_path'),
                assistant_audio_url=tts_result.get('audio_url'),
                metadata={
                    'corrections': ai_result.get('corrections', []),
                    'slangs': ai_result.get('slangs', []),
                }
            )
            
            return {
                'success': True,
                'user_message': {
                    'text': user_text,
                    'audio_url': None,
                },
                'assistant_message': {
                    'text': assistant_text,
                    'translation': ai_result.get('translation', ''),
                    'audio_url': tts_result.get('audio_url'),
                    'corrections': ai_result.get('corrections', []),
                    'slangs': ai_result.get('slangs', []),
                },
                'error': None
            }
            
        except Exception as e:
            print(f"Conversation error: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'error': str(e)
            }
    
    def process_text_message(self, text, session_id, user=None):
        """
        Process a text message (for text input mode).
        
        Args:
            text: User's text message
            session_id: Session ID for context
            user: User object (optional)
            
        Returns:
            dict: Same format as process_voice_message
        """
        try:
            # Step 1: Get AI Response
            print("[1/3] Getting AI response...")
            
            context = self._get_conversation_context(session_id, user)
            ai_result = self.ai_service.chat(text, context)
            assistant_text = ai_result['response']
            
            # Step 2: Text-to-Speech
            print("[2/3] Synthesizing speech...")
            
            voice = self._get_user_voice(user)
            tts_result = self.tts_service.synthesize(
                assistant_text,
                session_id=session_id,
                voice=voice
            )
            
            # Step 3: Save messages
            print("[3/3] Saving to database...")
            self._save_messages(
                session_id=session_id,
                user_text=text,
                assistant_text=assistant_text,
                assistant_translation=ai_result.get('translation', ''),
                assistant_audio_path=tts_result.get('audio_path'),
                assistant_audio_url=tts_result.get('audio_url'),
                metadata={
                    'corrections': ai_result.get('corrections', []),
                    'slangs': ai_result.get('slangs', []),
                }
            )
            
            return {
                'success': True,
                'user_message': {
                    'text': text,
                    'audio_url': None,
                },
                'assistant_message': {
                    'text': assistant_text,
                    'translation': ai_result.get('translation', ''),
                    'audio_url': tts_result.get('audio_url'),
                    'corrections': ai_result.get('corrections', []),
                    'slangs': ai_result.get('slangs', []),
                },
                'error': None
            }
            
        except Exception as e:
            print(f"Conversation error: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def generate_greeting(self, session_id, user=None):
        """
        Generate greeting audio for new session.
        
        Returns:
            dict: {
                'text': greeting text,
                'audio_url': greeting audio URL,
                'success': True/False
            }
        """
        greeting_text = "I am W-NEGA, a West Coast Native English Grammar Assistant. Let's practice some English!"
        
        try:
            voice = self._get_user_voice(user)
            tts_result = self.tts_service.synthesize(
                greeting_text,
                session_id=session_id,
                voice=voice
            )
            
            if tts_result['success']:
                return {
                    'text': greeting_text,
                    'audio_url': tts_result['audio_url'],
                    'success': True
                }
            else:
                # Return text-only greeting if TTS fails
                return {
                    'text': greeting_text,
                    'audio_url': None,
                    'success': True
                }
                
        except Exception as e:
            print(f"Greeting generation error: {e}")
            return {
                'text': greeting_text,
                'audio_url': None,
                'success': True
            }
    
    def _get_conversation_context(self, session_id, user):
        """Get conversation context for AI."""
        context = {}
        
        # Get user profile info (handle anonymous users)
        if user and not isinstance(user, type(None)) and hasattr(user, 'profile'):
            try:
                profile = user.profile
                context['speaking_level'] = getattr(profile, 'speaking_level', 'B1')
                context['weak_points'] = getattr(profile, 'weak_points', [])
                context['known_phrases'] = getattr(profile, 'known_phrases', [])
            except:
                context['speaking_level'] = 'B1'
                context['weak_points'] = []
                context['known_phrases'] = []
        else:
            context['speaking_level'] = 'B1'
            context['weak_points'] = []
            context['known_phrases'] = []
        
        # Get recent conversation history
        try:
            session = ConversationSession.objects.get(session_id=session_id)
            recent_messages = ConversationMessage.objects.filter(
                session=session
            ).order_by('-created_at')[:10]
            
            conversation_history = []
            for msg in reversed(list(recent_messages)):
                conversation_history.append({
                    'role': msg.role,
                    'content': msg.content
                })
            
            context['conversation_history'] = conversation_history
            
        except ConversationSession.DoesNotExist:
            context['conversation_history'] = []
        
        return context
    
    def _get_user_voice(self, user):
        """Get user's preferred voice."""
        if user and hasattr(user, 'profile'):
            return getattr(user.profile, 'preferred_voice', 'west_coast_male')
        return 'west_coast_male'
    
    def _save_messages(self, session_id, user_text, assistant_text,
                       assistant_translation, assistant_audio_path,
                       assistant_audio_url, metadata):
        """Save conversation messages to database."""
        try:
            session = ConversationSession.objects.get(session_id=session_id)
            
            # Save user message
            ConversationMessage.objects.create(
                session=session,
                role='user',
                content=user_text,
                metadata={}
            )
            
            # Calculate audio duration
            audio_duration = None
            full_audio_path = os.path.join(settings.MEDIA_ROOT, assistant_audio_path) if assistant_audio_path else None
            if full_audio_path and os.path.exists(full_audio_path):
                # Estimate based on file size (rough approximation)
                file_size = os.path.getsize(full_audio_path)
                # WAV file: ~176KB per second (16kHz, 16bit, mono)
                audio_duration = round(file_size / 176000, 1)
            
            # Save assistant message
            ConversationMessage.objects.create(
                session=session,
                role='assistant',
                content=assistant_text,
                content_translated=assistant_translation,
                audio_file_path=assistant_audio_path,
                audio_duration=audio_duration,
                metadata=metadata
            )
            
        except ConversationSession.DoesNotExist:
            print(f"Warning: Session {session_id} not found, messages not saved")
        except Exception as e:
            print(f"Error saving messages: {e}")
