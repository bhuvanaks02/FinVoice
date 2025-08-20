"""
Enhanced Voice Processing Service with OpenAI Whisper Integration
Real-time speech-to-text and text-to-speech for FinVoice
"""

import os
import io
import logging
import tempfile
import asyncio
from typing import Dict, Optional, Any, List
import openai
from openai import OpenAI
import aiohttp
import aiofiles
from datetime import datetime
import json
import uuid

# Set up logging
logger = logging.getLogger(__name__)

class WhisperVoiceProcessor:
    """Enhanced voice processing with OpenAI Whisper and TTS"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        if not self.api_key:
            logger.warning("OpenAI API key not configured - voice features will be limited")
            self.client = None
        else:
            self.client = OpenAI(api_key=self.api_key)
        
        # Voice processing settings
        self.supported_formats = ['wav', 'mp3', 'mp4', 'mpeg', 'mpga', 'm4a', 'ogg', 'webm']
        self.max_file_size = 25 * 1024 * 1024  # 25MB limit for Whisper
        
        # TTS voice options
        self.tts_voices = {
            'alloy': 'balanced, friendly',
            'echo': 'warm, natural',
            'fable': 'clear, expressive',
            'onyx': 'deep, authoritative',
            'nova': 'bright, engaging',
            'shimmer': 'soft, pleasant'
        }
        
    async def speech_to_text(self, audio_file, language: str = None, prompt: str = None) -> Dict[str, Any]:
        """
        Convert speech to text using OpenAI Whisper
        
        Args:
            audio_file: Audio file (file-like object or path)
            language: Language code (e.g., 'en', 'hi', 'ta')
            prompt: Optional prompt to guide transcription
            
        Returns:
            Dict with transcription results and metadata
        """
        try:
            if not self.client:
                return {
                    'success': False,
                    'error': 'OpenAI API not configured',
                    'transcript': '',
                    'fallback': True
                }
            
            # Prepare audio file for Whisper
            audio_data = await self._prepare_audio_file(audio_file)
            
            if not audio_data['success']:
                return audio_data
            
            # Transcribe using Whisper
            with open(audio_data['temp_file'], 'rb') as f:
                transcription_params = {
                    'file': f,
                    'model': 'whisper-1',
                    'response_format': 'verbose_json',
                    'timestamp_granularities': ['word', 'segment']
                }
                
                # Add optional parameters
                if language:
                    transcription_params['language'] = language
                if prompt:
                    transcription_params['prompt'] = prompt
                
                response = self.client.audio.transcriptions.create(**transcription_params)
            
            # Clean up temporary file
            if os.path.exists(audio_data['temp_file']):
                os.unlink(audio_data['temp_file'])
            
            # Process response
            transcript = response.text
            confidence = getattr(response, 'confidence', 0.9)  # Whisper doesn't return confidence
            
            # Extract additional metadata
            words = getattr(response, 'words', [])
            segments = getattr(response, 'segments', [])
            detected_language = getattr(response, 'language', language or 'en')
            
            logger.info(f"Whisper transcription successful: '{transcript[:50]}...' (language: {detected_language})")
            
            return {
                'success': True,
                'transcript': transcript,
                'confidence': confidence,
                'language': detected_language,
                'duration': audio_data.get('duration', 0),
                'words': words,
                'segments': segments,
                'processing_time': audio_data.get('processing_time', 0),
                'model': 'whisper-1'
            }
            
        except Exception as e:
            logger.error(f"Whisper transcription error: {e}")
            # Fallback to basic transcription
            return await self._fallback_transcription(audio_file, str(e))
    
    async def text_to_speech(self, text: str, voice: str = 'alloy', speed: float = 1.0, 
                           format: str = 'mp3') -> Dict[str, Any]:
        """
        Convert text to speech using OpenAI TTS
        
        Args:
            text: Text to convert to speech
            voice: Voice model to use
            speed: Speech speed (0.25 to 4.0)
            format: Audio format (mp3, opus, aac, flac)
            
        Returns:
            Dict with audio data and metadata
        """
        try:
            if not self.client:
                return {
                    'success': False,
                    'error': 'OpenAI API not configured',
                    'audio_url': None
                }
            
            # Validate inputs
            if voice not in self.tts_voices:
                voice = 'alloy'
            
            speed = max(0.25, min(4.0, speed))
            
            if format not in ['mp3', 'opus', 'aac', 'flac']:
                format = 'mp3'
            
            # Generate speech
            start_time = datetime.now()
            
            response = self.client.audio.speech.create(
                model="tts-1-hd",  # High quality model
                voice=voice,
                input=text,
                speed=speed,
                response_format=format
            )
            
            # Save to temporary file
            temp_file = f"temp/tts_{uuid.uuid4().hex}.{format}"
            os.makedirs(os.path.dirname(temp_file), exist_ok=True)
            
            with open(temp_file, 'wb') as f:
                for chunk in response.iter_bytes():
                    f.write(chunk)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Generate public URL (in production, upload to CDN)
            audio_url = f"/static/audio/{os.path.basename(temp_file)}"
            
            logger.info(f"TTS generation successful: {len(text)} chars -> {voice} voice ({processing_time:.2f}s)")
            
            return {
                'success': True,
                'audio_url': audio_url,
                'voice': voice,
                'speed': speed,
                'format': format,
                'text_length': len(text),
                'processing_time': processing_time,
                'file_path': temp_file,
                'model': 'tts-1-hd'
            }
            
        except Exception as e:
            logger.error(f"TTS generation error: {e}")
            return {
                'success': False,
                'error': str(e),
                'audio_url': None
            }
    
    async def process_voice_command(self, audio_file, user_context: Dict = None) -> Dict[str, Any]:
        """
        Process complete voice command: transcribe, analyze intent, generate response
        
        Args:
            audio_file: Input audio file
            user_context: User context for better transcription and response
            
        Returns:
            Dict with full processing results
        """
        try:
            start_time = datetime.now()
            
            # Step 1: Transcribe audio
            transcription = await self.speech_to_text(
                audio_file,
                language=user_context.get('preferred_language', 'en'),
                prompt=self._generate_transcription_prompt(user_context)
            )
            
            if not transcription['success']:
                return transcription
            
            transcript = transcription['transcript']
            
            # Step 2: Analyze intent and context
            intent_analysis = await self._analyze_voice_intent(transcript, user_context)
            
            # Step 3: Generate contextual response
            response_text = await self._generate_contextual_response(
                transcript, intent_analysis, user_context
            )
            
            # Step 4: Convert response to speech
            tts_result = await self.text_to_speech(
                response_text,
                voice=user_context.get('preferred_voice', 'alloy'),
                speed=user_context.get('speech_speed', 1.0)
            )
            
            total_processing_time = (datetime.now() - start_time).total_seconds()
            
            return {
                'success': True,
                'transcript': transcript,
                'response_text': response_text,
                'audio_url': tts_result.get('audio_url'),
                'intent': intent_analysis,
                'transcription_meta': transcription,
                'tts_meta': tts_result,
                'total_processing_time': total_processing_time,
                'language': transcription.get('language', 'en')
            }
            
        except Exception as e:
            logger.error(f"Voice command processing error: {e}")
            return {
                'success': False,
                'error': str(e),
                'transcript': '',
                'response_text': 'Sorry, I couldn\'t process your voice command.',
                'audio_url': None
            }
    
    async def _prepare_audio_file(self, audio_file) -> Dict[str, Any]:
        """Prepare audio file for Whisper processing"""
        try:
            start_time = datetime.now()
            
            # Create temporary file
            temp_file = f"temp/audio_{uuid.uuid4().hex}.wav"
            os.makedirs(os.path.dirname(temp_file), exist_ok=True)
            
            # Handle different input types
            if hasattr(audio_file, 'read'):
                # File-like object
                audio_data = audio_file.read()
            elif isinstance(audio_file, (bytes, bytearray)):
                # Raw audio data
                audio_data = audio_file
            elif isinstance(audio_file, str) and os.path.exists(audio_file):
                # File path
                async with aiofiles.open(audio_file, 'rb') as f:
                    audio_data = await f.read()
            else:
                # Flask file object
                if hasattr(audio_file, 'stream'):
                    audio_data = audio_file.stream.read()
                else:
                    audio_data = audio_file.read()
            
            # Check file size
            if len(audio_data) > self.max_file_size:
                return {
                    'success': False,
                    'error': f'Audio file too large ({len(audio_data)} bytes > {self.max_file_size} bytes)'
                }
            
            # Write to temporary file
            async with aiofiles.open(temp_file, 'wb') as f:
                await f.write(audio_data)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return {
                'success': True,
                'temp_file': temp_file,
                'size': len(audio_data),
                'processing_time': processing_time
            }
            
        except Exception as e:
            logger.error(f"Audio file preparation error: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _generate_transcription_prompt(self, user_context: Dict = None) -> str:
        """Generate context-aware prompt for better transcription"""
        if not user_context:
            return None
        
        prompts = []
        
        # Add location context
        if user_context.get('location'):
            prompts.append(f"User is in {user_context['location']}")
        
        # Add recent context
        if user_context.get('recent_topics'):
            topics = ', '.join(user_context['recent_topics'][-3:])
            prompts.append(f"Recent topics: {topics}")
        
        # Add app-specific terms
        prompts.append("Common terms: FinVoice, Splitwise, SETL tokens, UPI payment, group expenses")
        
        return ". ".join(prompts) if prompts else None
    
    async def _analyze_voice_intent(self, transcript: str, user_context: Dict = None) -> Dict[str, Any]:
        """Analyze intent from voice transcript"""
        try:
            # Simple intent analysis (can be enhanced with ML models)
            transcript_lower = transcript.lower()
            
            intent_keywords = {
                'food_order': ['order', 'food', 'restaurant', 'hungry', 'eat', 'delivery'],
                'cab_booking': ['cab', 'taxi', 'uber', 'ola', 'book', 'ride', 'travel'],
                'expense_split': ['split', 'expense', 'divide', 'share', 'group', 'owe'],
                'balance_check': ['balance', 'money', 'account', 'setl', 'tokens'],
                'payment': ['pay', 'payment', 'upi', 'razorpay', 'settle'],
                'voice_settings': ['voice', 'speed', 'language', 'settings']
            }
            
            detected_intents = []
            confidence_scores = {}
            
            for intent, keywords in intent_keywords.items():
                score = sum(1 for keyword in keywords if keyword in transcript_lower)
                if score > 0:
                    confidence_scores[intent] = score / len(keywords)
                    detected_intents.append(intent)
            
            # Sort by confidence
            detected_intents.sort(key=lambda x: confidence_scores[x], reverse=True)
            
            primary_intent = detected_intents[0] if detected_intents else 'general_query'
            
            return {
                'primary_intent': primary_intent,
                'all_intents': detected_intents,
                'confidence_scores': confidence_scores,
                'entities': self._extract_entities(transcript),
                'sentiment': self._analyze_sentiment(transcript)
            }
            
        except Exception as e:
            logger.error(f"Intent analysis error: {e}")
            return {
                'primary_intent': 'general_query',
                'all_intents': [],
                'confidence_scores': {},
                'entities': {},
                'sentiment': 'neutral'
            }
    
    def _extract_entities(self, transcript: str) -> Dict[str, List[str]]:
        """Extract entities from transcript (simple rule-based)"""
        entities = {
            'amounts': [],
            'locations': [],
            'food_items': [],
            'names': []
        }
        
        # Extract amounts (₹100, 100 rupees, etc.)
        import re
        amount_patterns = [
            r'₹\s*(\d+(?:,\d+)*(?:\.\d+)?)',
            r'(\d+(?:,\d+)*(?:\.\d+)?)\s*rupees?',
            r'(\d+(?:,\d+)*(?:\.\d+)?)\s*rs\.?'
        ]
        
        for pattern in amount_patterns:
            matches = re.findall(pattern, transcript, re.IGNORECASE)
            entities['amounts'].extend(matches)
        
        # Extract common food items
        food_keywords = ['pizza', 'burger', 'biryani', 'dosa', 'curry', 'rice', 'naan', 'chicken', 'paneer']
        entities['food_items'] = [item for item in food_keywords if item in transcript.lower()]
        
        return entities
    
    def _analyze_sentiment(self, transcript: str) -> str:
        """Simple sentiment analysis"""
        positive_words = ['good', 'great', 'excellent', 'love', 'like', 'happy', 'pleased']
        negative_words = ['bad', 'terrible', 'hate', 'dislike', 'angry', 'frustrated', 'problem']
        
        transcript_lower = transcript.lower()
        positive_count = sum(1 for word in positive_words if word in transcript_lower)
        negative_count = sum(1 for word in negative_words if word in transcript_lower)
        
        if positive_count > negative_count:
            return 'positive'
        elif negative_count > positive_count:
            return 'negative'
        else:
            return 'neutral'
    
    async def _generate_contextual_response(self, transcript: str, intent_analysis: Dict, 
                                          user_context: Dict = None) -> str:
        """Generate contextual response based on intent and user context"""
        intent = intent_analysis.get('primary_intent', 'general_query')
        
        # Template responses based on intent
        responses = {
            'food_order': "I can help you order food! Let me find restaurants near you.",
            'cab_booking': "I'll help you book a cab. Where would you like to go?",
            'expense_split': "I can help split expenses with your group. How much needs to be split?",
            'balance_check': "Let me check your balance and SETL token information.",
            'payment': "I'll help you with the payment. Which payment method would you prefer?",
            'voice_settings': "I can adjust voice settings for you. What would you like to change?",
            'general_query': "I'm here to help with your financial tasks. What can I do for you?"
        }
        
        base_response = responses.get(intent, responses['general_query'])
        
        # Add contextual information
        if user_context:
            if user_context.get('name'):
                base_response = f"Hi {user_context['name']}! {base_response}"
            
            if intent == 'food_order' and user_context.get('location'):
                base_response += f" I see you're in {user_context['location']}."
        
        return base_response
    
    async def _fallback_transcription(self, audio_file, error_msg: str) -> Dict[str, Any]:
        """Fallback transcription when Whisper fails"""
        logger.warning(f"Using fallback transcription due to: {error_msg}")
        
        return {
            'success': True,
            'transcript': "I couldn't fully process your audio, but I'm here to help. Please type your request or try speaking again.",
            'confidence': 0.5,
            'language': 'en',
            'fallback': True,
            'error': error_msg
        }

# Factory function
def create_voice_processor(api_key: str = None) -> WhisperVoiceProcessor:
    """Create voice processor instance"""
    return WhisperVoiceProcessor(api_key)

# Global instance
voice_processor = None

def initialize_voice_processor():
    """Initialize global voice processor"""
    global voice_processor
    if not voice_processor:
        voice_processor = create_voice_processor()
    return voice_processor