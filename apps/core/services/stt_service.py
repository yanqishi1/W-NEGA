"""
Speech-to-Text Service using SenseVoice API.
"""
import os
import requests
from django.conf import settings


class STTService:
    """Service for speech-to-text conversion using SenseVoice."""
    
    # SenseVoice API endpoint
    SENSEVOICE_URL = "http://127.0.0.1:8001/api/sense_voice_to_text"
    
    def __init__(self):
        self.sample_rate = getattr(settings, 'AUDIO_SAMPLE_RATE', 16000)
    
    def transcribe(self, audio_path):
        """
        Transcribe audio file to text using SenseVoice.
        
        Args:
            audio_path: Path to the audio file
            
        Returns:
            dict: {
                'text': 'transcribed text',
                'success': True/False,
                'error': 'error message if any'
            }
        """
        if not os.path.exists(audio_path):
            return {
                'text': '',
                'success': False,
                'error': f'Audio file not found: {audio_path}'
            }
        
        try:
            return self._transcribe_with_sensevoice(audio_path)
        except Exception as e:
            print(f"SenseVoice transcription error: {e}")
            return {
                'text': '',
                'success': False,
                'error': str(e)
            }
    
    def _transcribe_with_sensevoice(self, audio_path):
        """
        Call SenseVoice API for transcription.
        
        API endpoint: POST http://127.0.0.1:8001/api/sense_voice_to_text
        Form Data: audio_file=<audio_file>
        Response: {"text": "transcribed text"}
        """
        with open(audio_path, 'rb') as audio_file:
            files = {
                'audio_file': audio_file,
            }
            
            response = requests.post(
                self.SENSEVOICE_URL,
                files=files,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            
            # SenseVoice returns: {"text": "transcribed text"}
            if 'text' in result:
                return {
                    'text': result['text'].strip(),
                    'success': True,
                    'error': None
                }
            else:
                return {
                    'text': '',
                    'success': False,
                    'error': 'Invalid response from SenseVoice: missing text field'
                }
    
    def transcribe_from_bytes(self, audio_bytes, filename='audio.wav'):
        """
        Transcribe audio from bytes (for uploaded files).
        
        Args:
            audio_bytes: Audio file bytes
            filename: Original filename
            
        Returns:
            dict: transcription result
        """
        try:
            files = {
                'audio_file': (filename, audio_bytes, 'audio/wav'),
            }
            
            response = requests.post(
                self.SENSEVOICE_URL,
                files=files,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            
            if 'text' in result:
                return {
                    'text': result['text'].strip(),
                    'success': True,
                    'error': None
                }
            else:
                return {
                    'text': '',
                    'success': False,
                    'error': 'Invalid response from SenseVoice: missing text field'
                }
                
        except requests.exceptions.RequestException as e:
            print(f"SenseVoice API request error: {e}")
            return {
                'text': '',
                'success': False,
                'error': f'API request failed: {str(e)}'
            }
        except Exception as e:
            print(f"SenseVoice transcription error: {e}")
            return {
                'text': '',
                'success': False,
                'error': str(e)
            }
