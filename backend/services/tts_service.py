"""
Text-to-Speech Service
Supports Azure TTS and fallback options
"""

import azure.cognitiveservices.speech as speechsdk
from typing import Optional
import logging
import asyncio
import tempfile
from pathlib import Path
from config import settings

logger = logging.getLogger(__name__)

class TTSService:
    """Text-to-Speech service for podcast mode and voice responses"""
    
    def __init__(self):
        self.provider = settings.TTS_PROVIDER
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize TTS client"""
        if self.provider == "azure":
            if settings.AZURE_TTS_KEY and settings.AZURE_TTS_REGION:
                self.speech_config = speechsdk.SpeechConfig(
                    subscription=settings.AZURE_TTS_KEY,
                    region=settings.AZURE_TTS_REGION
                )
                # Set voice (can be made configurable)
                self.speech_config.speech_synthesis_voice_name = "en-US-JennyNeural"
            else:
                logger.warning("Azure TTS credentials not configured")
                self.speech_config = None
    
    async def text_to_speech(
        self, 
        text: str, 
        output_path: Optional[Path] = None
    ) -> Optional[Path]:
        """
        Convert text to speech audio file
        
        Args:
            text: Text to convert to speech
            output_path: Optional output file path
            
        Returns:
            Path to generated audio file or None if failed
        """
        if not output_path:
            output_path = Path(tempfile.mktemp(suffix=".wav"))
        
        try:
            if self.provider == "azure":
                return await self._azure_tts(text, output_path)
            else:
                logger.warning(f"TTS provider {self.provider} not implemented")
                return None
                
        except Exception as e:
            logger.error(f"Error in text-to-speech: {e}")
            return None
    
    async def _azure_tts(self, text: str, output_path: Path) -> Optional[Path]:
        """Generate speech using Azure TTS"""
        if not self.speech_config:
            return None
        
        try:
            # Configure audio output
            audio_config = speechsdk.audio.AudioOutputConfig(filename=str(output_path))
            
            # Create synthesizer
            synthesizer = speechsdk.SpeechSynthesizer(
                speech_config=self.speech_config,
                audio_config=audio_config
            )
            
            # Generate speech
            result = await asyncio.to_thread(synthesizer.speak_text_async(text).get)
            
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                logger.info(f"Speech synthesized successfully: {output_path}")
                return output_path
            elif result.reason == speechsdk.ResultReason.Canceled:
                cancellation_details = result.cancellation_details
                logger.error(f"Speech synthesis canceled: {cancellation_details.reason}")
                if cancellation_details.error_details:
                    logger.error(f"Error details: {cancellation_details.error_details}")
                return None
            else:
                logger.error(f"Speech synthesis failed: {result.reason}")
                return None
                
        except Exception as e:
            logger.error(f"Azure TTS error: {e}")
            return None
    
    async def generate_podcast_audio(
        self, 
        script: str, 
        title: str = "Podcast"
    ) -> Optional[Path]:
        """Generate podcast audio from script"""
        # Add intro and outro
        full_script = f"""
        Welcome to your AI-generated podcast: {title}.
        
        {script}
        
        Thank you for listening to this AI-generated summary.
        """
        
        output_path = Path(tempfile.mktemp(suffix=".wav"))
        return await self.text_to_speech(full_script, output_path)
    
    def get_available_voices(self) -> list:
        """Get list of available voices"""
        if self.provider == "azure" and self.speech_config:
            # This would require additional Azure SDK calls
            # For now, return common voices
            return [
                "en-US-JennyNeural",
                "en-US-GuyNeural", 
                "en-US-AriaNeural",
                "en-US-DavisNeural"
            ]
        return []
