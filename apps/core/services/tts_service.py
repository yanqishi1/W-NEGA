"""
Text-to-Speech Service using IndexTTS2.
"""
import os
import uuid
import requests
from django.conf import settings


class TTSService:
    """Service for text-to-speech conversion using IndexTTS2."""
    
    # IndexTTS2 API endpoint
    INDEXTTS2_URL = "http://127.0.0.1:8002/api/tts"
    
    # Reference audio files for different voices
    VOICE_REFERENCES = {
        'west_coast_male': 'west_coast_male.wav',
        'west_coast_female': 'west_coast_female.wav',
        'california_surfer': 'california_surfer.wav',
        'la_rapper': 'la_rapper.wav',
    }
    
    def __init__(self, voice=None):
        self.voice = voice or getattr(settings, 'DEFAULT_VOICE', 'west_coast_male')
        self.media_root = getattr(settings, 'MEDIA_ROOT', 'media')
        self.reference_dir = os.path.join(settings.BASE_DIR, 'data', 'voice_references')
        
        # Ensure reference directory exists
        os.makedirs(self.reference_dir, exist_ok=True)
    
    def synthesize(self, text, session_id=None, voice=None):
        """
        Synthesize text to audio using IndexTTS2.
        
        Args:
            text: The text to convert to speech
            session_id: The session ID for file organization
            voice: Voice to use (optional, defaults to self.voice)
            
        Returns:
            dict: {
                'audio_path': 'path to saved audio file (relative to MEDIA_ROOT)',
                'audio_url': 'URL to access audio',
                'duration': estimated_duration,
                'success': True/False,
                'error': 'error message if any'
            }
        """
        if not text or not text.strip():
            return {
                'audio_path': None,
                'audio_url': None,
                'duration': 0,
                'success': False,
                'error': 'Empty text provided'
            }
        
        voice = voice or self.voice
        
        try:
            return self._synthesize_with_indextts2(text, session_id, voice)
        except Exception as e:
            print(f"IndexTTS2 synthesis error: {e}")
            import traceback
            traceback.print_exc()
            return {
                'audio_path': None,
                'audio_url': None,
                'duration': 0,
                'success': False,
                'error': str(e)
            }
    
    def _synthesize_with_indextts2(self, text, session_id, voice):
        """
        Call IndexTTS2 API for speech synthesis.
        
        API: POST http://127.0.0.1:8002/api/tts
        Form Data:
            - text: text to synthesize
            - prompt_audio: reference audio file for voice cloning
        Response: audio file (WAV)
        """
        # Get reference audio file for the voice
        ref_audio_path = self._get_reference_audio(voice)
        
        # Prepare request
        data = {
            'text': text,
        }
        
        files = {}
        if ref_audio_path and os.path.exists(ref_audio_path):
            files['prompt_audio'] = open(ref_audio_path, 'rb')
        
        try:
            response = requests.post(
                self.INDEXTTS2_URL,
                data=data,
                files=files,
                timeout=120  # TTS may take longer
            )
            response.raise_for_status()
            
            # Response is audio file content
            audio_data = response.content
            
            # Verify it's a valid audio file (WAV starts with RIFF)
            if len(audio_data) < 100 or audio_data[:4] != b'RIFF':
                return {
                    'audio_path': None,
                    'audio_url': None,
                    'duration': 0,
                    'success': False,
                    'error': 'Invalid audio response from TTS service'
                }
            
            # Save audio file
            audio_path = self._save_audio_file(audio_data, session_id, 'assistant')
            
            # Estimate duration (rough calculation: ~176KB per second for 16kHz 16bit mono WAV)
            file_size = len(audio_data)
            estimated_duration = round(file_size / 176000, 1)
            
            # Build URL
            audio_url = f"/media/{audio_path.replace(os.sep, '/')}"
            
            return {
                'audio_path': audio_path,
                'audio_url': audio_url,
                'duration': estimated_duration,
                'success': True,
                'error': None
            }
            
        finally:
            # Close file if opened
            if 'prompt_audio' in files:
                files['prompt_audio'].close()
    
    def _get_reference_audio(self, voice):
        """Get reference audio file path for a voice."""
        # Check if voice reference exists
        ref_filename = self.VOICE_REFERENCES.get(voice, 'west_coast_male.wav')
        ref_path = os.path.join(self.reference_dir, ref_filename)
        
        if os.path.exists(ref_path):
            return ref_path
        
        # If not found, check for any WAV file in the directory
        if os.path.exists(self.reference_dir):
            wav_files = [f for f in os.listdir(self.reference_dir) if f.endswith('.wav')]
            if wav_files:
                return os.path.join(self.reference_dir, wav_files[0])
        
        return None
    
    def _save_audio_file(self, audio_data, session_id, role):
        """Save audio data to file system."""
        # Build directory path
        if session_id:
            audio_dir = os.path.join(
                self.media_root,
                'audio',
                role,
                str(session_id)
            )
        else:
            audio_dir = os.path.join(
                self.media_root,
                'audio',
                role,
                'general'
            )
        
        os.makedirs(audio_dir, exist_ok=True)
        
        # Generate filename
        filename = f"{uuid.uuid4().hex[:12]}.wav"
        audio_path = os.path.join(audio_dir, filename)
        
        # Save file
        with open(audio_path, 'wb') as f:
            f.write(audio_data)
        
        # Return path relative to MEDIA_ROOT for storage in database
        relative_path = os.path.relpath(audio_path, self.media_root)
        return relative_path
    
    def get_available_voices(self):
        """Get list of available voices."""
        return {
            'west_coast_male': 'West Coast Male',
            'west_coast_female': 'West Coast Female',
            'california_surfer': 'California Surfer',
            'la_rapper': 'LA Rapper',
        }
    
    def set_voice(self, voice):
        """Set the voice for TTS."""
        if voice in self.VOICE_REFERENCES:
            self.voice = voice
            return True
        return False
    
    def upload_reference_audio(self, voice_id, audio_file):
        """
        Upload a reference audio file for a voice.
        
        Args:
            voice_id: Voice identifier (e.g., 'west_coast_male')
            audio_file: Audio file path or bytes
        
        Returns:
            bool: Success or failure
        """
        try:
            filename = self.VOICE_REFERENCES.get(voice_id, f'{voice_id}.wav')
            ref_path = os.path.join(self.reference_dir, filename)
            
            if isinstance(audio_file, bytes):
                with open(ref_path, 'wb') as f:
                    f.write(audio_file)
            else:
                # Assume it's a file path
                import shutil
                shutil.copy(audio_file, ref_path)
            
            return True
        except Exception as e:
            print(f"Failed to upload reference audio: {e}")
            return False


class MockTTSService(TTSService):
    """Mock TTS for testing without actual TTS engine."""
    
    def synthesize(self, text, session_id=None, voice=None):
        """Return a mock response for testing."""
        import time
        timestamp = int(time.time())
        
        # Create a dummy file
        audio_dir = os.path.join(
            getattr(settings, 'MEDIA_ROOT', 'media'),
            'audio',
            'assistant',
            str(session_id) if session_id else 'general'
        )
        os.makedirs(audio_dir, exist_ok=True)
        
        filename = f"mock_{timestamp}.wav"
        audio_path = os.path.join(audio_dir, filename)
        
        # Create a minimal valid WAV file (44 bytes header + silence)
        with open(audio_path, 'wb') as f:
            # WAV header
            f.write(b'RIFF')
            f.write((36).to_bytes(4, 'little'))  # File size - 8
            f.write(b'WAVE')
            f.write(b'fmt ')
            f.write((16).to_bytes(4, 'little'))  # Subchunk size
            f.write((1).to_bytes(2, 'little'))   # Audio format (PCM)
            f.write((1).to_bytes(2, 'little'))   # Num channels
            f.write((16000).to_bytes(4, 'little'))  # Sample rate
            f.write((32000).to_bytes(4, 'little'))  # Byte rate
            f.write((2).to_bytes(2, 'little'))   # Block align
            f.write((16).to_bytes(2, 'little'))  # Bits per sample
            f.write(b'data')
            f.write((0).to_bytes(4, 'little'))   # Data size
        
        relative_path = os.path.relpath(audio_path, getattr(settings, 'MEDIA_ROOT', 'media'))
        
        return {
            'audio_path': relative_path,
            'audio_url': f"/media/{relative_path.replace(os.sep, '/')}",
            'duration': len(text.split()) / 150 * 60,
            'success': True,
            'error': None
        }
