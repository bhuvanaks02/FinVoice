"""
Voice-Enhanced AI Agent for FinVoice
Complete OpenAI-powered voice and text interaction with secure credential handling
"""

import os
import json
import logging
import asyncio
import re
import base64
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import openai
from openai import OpenAI
from pydub import AudioSegment
from io import BytesIO
import tempfile
import uuid
from cryptography.fernet import Fernet

from services.enhanced_chat_agent import get_enhanced_chat_agent
from services.setl_blockchain_integration import get_setl_service
from services.multimodal_graph_rag import get_multimodal_rag
from models.database import get_db_manager

logger = logging.getLogger(__name__)

class VoiceEnhancedAgent:
    """Voice-first AI agent with OpenAI integration"""
    
    def __init__(self, openai_key: str, elevenlabs_key: str = None):
        self.openai_client = OpenAI(api_key=openai_key)
        self.elevenlabs_key = elevenlabs_key
        self.chat_agent = get_enhanced_chat_agent(openai_key)
        self.setl_service = get_setl_service()
        self.multimodal_rag = get_multimodal_rag(openai_key)
        self.db_manager = get_db_manager()
        
        # Secure credential storage (temporary, in-memory only)
        self.encryption_key = Fernet.generate_key()
        self.cipher_suite = Fernet(self.encryption_key)
        self.temp_credentials = {}  # user_id -> encrypted credentials
        
        # Voice processing settings
        self.voice_settings = {
            'input_language': 'en',
            'output_voice': 'nova',  # OpenAI TTS voice
            'response_format': 'mp3',
            'speed': 1.0
        }
        
        # Enhanced voice features
        self.conversation_contexts = {}  # user_id -> conversation context
        self.voice_preferences = {}  # user_id -> voice preferences
        
        logger.info("Advanced Voice-Enhanced AI Agent initialized with multimodal RAG")
    
    async def process_multimodal_input(self, user_id: str, input_data: Dict[str, Any], 
                                     voice_enabled: bool = True) -> Dict[str, Any]:
        """Process multimodal input (voice, text, image)"""
        try:
            # Prepare multimodal content
            multimodal_content = {}
            
            # Handle voice input
            if input_data.get('audio'):
                text = await self._speech_to_text(input_data['audio'])
                if text:
                    multimodal_content['text'] = text
                    multimodal_content['audio'] = input_data['audio']
                    logger.info(f"Voice input transcribed: {text}")
                else:
                    return {
                        'success': False,
                        'message': "Could not understand the audio. Please try again.",
                        'voice_response': None
                    }
            
            # Handle text input
            if input_data.get('text'):
                multimodal_content['text'] = input_data['text']
            
            # Handle image input
            if input_data.get('image'):
                multimodal_content['image'] = input_data['image']
            
            # Store multimodal input in RAG system
            await self.multimodal_rag.process_multimodal_input(user_id, multimodal_content)
            
            # Get enhanced response using multimodal RAG
            rag_response = await self.multimodal_rag.enhanced_multimodal_response(
                multimodal_content, user_id
            )
            
            if rag_response['success']:
                # Process with chat agent for commerce actions
                chat_response = await self.chat_agent.process_message(
                    user_id, 
                    multimodal_content.get('text', 'Multimodal input processed'),
                    context={'multimodal_context': rag_response['multimodal_context']}
                )
                
                # Combine responses
                combined_response = {
                    'success': True,
                    'message': rag_response['response'],
                    'multimodal_context': rag_response['multimodal_context'],
                    'chat_actions': chat_response.get('actions', []),
                    'transcribed_text': multimodal_content.get('text', ''),
                    'modalities_processed': list(multimodal_content.keys())
                }
                
                # Generate contextual voice response if enabled
                if voice_enabled:
                    voice_audio = await self._generate_contextual_voice_response(
                        user_id, rag_response['response'], multimodal_content
                    )
                    combined_response['voice_response'] = voice_audio
                
                return combined_response
            else:
                # Fallback to regular chat processing
                return await self._fallback_to_chat(user_id, multimodal_content, voice_enabled)
            
        except Exception as e:
            logger.error(f"Multimodal processing failed: {e}")
            return {
                'success': False,
                'message': "I encountered an error processing your input. Please try again.",
                'error': str(e)
            }
    
    async def _fallback_to_chat(self, user_id: str, content: Dict[str, Any], voice_enabled: bool) -> Dict[str, Any]:
        """Fallback to regular chat processing"""
        try:
            text_content = content.get('text', 'I sent you something but there was an issue processing it.')
            
            # Process with chat agent
            response = await self.chat_agent.process_message(user_id, text_content)
            
            # Generate voice response if enabled
            if voice_enabled and response.get('success'):
                voice_audio = await self._text_to_speech(response['message'])
                response['voice_response'] = voice_audio
                response['transcribed_text'] = text_content
            
            return response
            
        except Exception as e:
            logger.error(f"Fallback chat processing failed: {e}")
            return {
                'success': False,
                'message': "I'm having trouble processing your request. Please try again.",
                'error': str(e)
            }
    
    async def _speech_to_text(self, audio_data: bytes) -> str:
        """Convert speech to text using OpenAI Whisper"""
        try:
            # Save audio data to temporary file
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                temp_file.write(audio_data)
                temp_file_path = temp_file.name
            
            try:
                # Use OpenAI Whisper API
                with open(temp_file_path, 'rb') as audio_file:
                    transcript = self.openai_client.audio.transcriptions.create(
                        model="whisper-1",
                        file=audio_file,
                        response_format="text"
                    )
                
                return transcript.strip()
                
            finally:
                # Clean up temporary file
                os.unlink(temp_file_path)
                
        except Exception as e:
            logger.error(f"Speech-to-text failed: {e}")
            return ""
    
    async def _text_to_speech(self, text: str, preferences: Dict[str, Any] = None) -> Optional[str]:
        """Convert text to speech using OpenAI TTS"""
        try:
            # Apply user preferences
            voice = 'nova'  # Default
            speed = 1.0
            
            if preferences:
                voice = preferences.get('voice', 'nova')
                speed = preferences.get('speed', 1.0)
            
            # Use OpenAI TTS API
            response = self.openai_client.audio.speech.create(
                model="tts-1-hd",  # Higher quality model
                voice=voice,
                input=text[:1000],  # Limit to 1000 characters
                speed=speed
            )
            
            # Return base64 encoded audio
            audio_data = response.content
            return base64.b64encode(audio_data).decode('utf-8')
            
        except Exception as e:
            logger.error(f"Text-to-speech failed: {e}")
            return None
    
    def set_voice_preferences(self, user_id: str, preferences: Dict[str, Any]):
        """Set user's voice preferences"""
        valid_voices = ['alloy', 'echo', 'fable', 'onyx', 'nova', 'shimmer']
        
        # Validate and set preferences
        user_prefs = {}
        
        if preferences.get('voice') in valid_voices:
            user_prefs['voice'] = preferences['voice']
        
        if isinstance(preferences.get('speed'), (int, float)) and 0.25 <= preferences['speed'] <= 4.0:
            user_prefs['speed'] = preferences['speed']
        
        self.voice_preferences[user_id] = user_prefs
        
        # Store in database
        try:
            self.db_manager.set_user_voice_preferences(user_id, user_prefs)
        except Exception as e:
            logger.error(f"Failed to store voice preferences: {e}")
    
    def get_voice_preferences(self, user_id: str) -> Dict[str, Any]:
        """Get user's voice preferences"""
        if user_id not in self.voice_preferences:
            # Load from database
            try:
                prefs = self.db_manager.get_user_voice_preferences(user_id)
                self.voice_preferences[user_id] = prefs or {}
            except Exception as e:
                logger.error(f"Failed to load voice preferences: {e}")
                self.voice_preferences[user_id] = {}
        
        return self.voice_preferences[user_id]
    
    async def handle_credential_collection(self, user_id: str, platform: str, 
                                         message: str) -> Dict[str, Any]:
        """Securely collect and handle login credentials via chat"""
        try:
            # Check if we're in credential collection mode
            collection_state = self.db_manager.get_user_credential_state(user_id, platform)
            
            if not collection_state:
                # Start credential collection
                self.db_manager.set_user_credential_state(user_id, platform, {
                    'state': 'collecting_username',
                    'started_at': datetime.now().isoformat()
                })
                
                return {
                    'success': True,
                    'message': f"🔐 I need your {platform} login details to proceed.\n\nPlease provide your username/email:",
                    'credential_collection': True,
                    'platform': platform,
                    'step': 'username'
                }
            
            # Process credential input
            if collection_state['state'] == 'collecting_username':
                # Store encrypted username
                encrypted_username = self._encrypt_credential(message.strip())
                
                if user_id not in self.temp_credentials:
                    self.temp_credentials[user_id] = {}
                
                self.temp_credentials[user_id][f'{platform}_username'] = encrypted_username
                
                # Move to password collection
                self.db_manager.set_user_credential_state(user_id, platform, {
                    'state': 'collecting_password',
                    'started_at': collection_state['started_at']
                })
                
                return {
                    'success': True,
                    'message': f"✅ Username saved securely.\n\n🔒 Now please provide your {platform} password:\n\n⚠️ Your password is encrypted and will be deleted after login.",
                    'credential_collection': True,
                    'platform': platform,
                    'step': 'password'
                }
                
            elif collection_state['state'] == 'collecting_password':
                # Store encrypted password
                encrypted_password = self._encrypt_credential(message.strip())
                self.temp_credentials[user_id][f'{platform}_password'] = encrypted_password
                
                # Clear collection state
                self.db_manager.clear_user_credential_state(user_id, platform)
                
                # Attempt auto-login
                login_result = await self._attempt_auto_login(user_id, platform)
                
                return login_result
            
            else:
                return {
                    'success': False,
                    'message': "Invalid credential collection state. Please start over."
                }
                
        except Exception as e:
            logger.error(f"Credential collection failed: {e}")
            # Clear any stored credentials on error
            self._clear_user_credentials(user_id, platform)
            
            return {
                'success': False,
                'message': "Credential collection failed. Your data has been securely cleared.",
                'error': str(e)
            }
    
    def _encrypt_credential(self, credential: str) -> bytes:
        """Encrypt credential for temporary storage"""
        return self.cipher_suite.encrypt(credential.encode())
    
    def _decrypt_credential(self, encrypted_credential: bytes) -> str:
        """Decrypt credential for use"""
        return self.cipher_suite.decrypt(encrypted_credential).decode()
    
    def _clear_user_credentials(self, user_id: str, platform: str):
        """Clear user credentials from memory"""
        if user_id in self.temp_credentials:
            self.temp_credentials[user_id].pop(f'{platform}_username', None)
            self.temp_credentials[user_id].pop(f'{platform}_password', None)
            
            if not self.temp_credentials[user_id]:
                del self.temp_credentials[user_id]
    
    async def _attempt_auto_login(self, user_id: str, platform: str) -> Dict[str, Any]:
        """Attempt to auto-login to platform using provided credentials"""
        try:
            # Get encrypted credentials
            credentials = self.temp_credentials.get(user_id, {})
            encrypted_username = credentials.get(f'{platform}_username')
            encrypted_password = credentials.get(f'{platform}_password')
            
            if not encrypted_username or not encrypted_password:
                return {
                    'success': False,
                    'message': "Credentials not found. Please try again."
                }
            
            # Decrypt credentials
            username = self._decrypt_credential(encrypted_username)
            password = self._decrypt_credential(encrypted_password)
            
            # Use browser automation to login
            from services.browser_automation import get_commerce_engine
            commerce_engine = get_commerce_engine()
            
            browser = await commerce_engine.browser_pool.get_browser()
            try:
                # Navigate to platform login page
                login_urls = {
                    'zomato': 'https://www.zomato.com/login',
                    'swiggy': 'https://www.swiggy.com/login',
                    'uber': 'https://m.uber.com/login',
                    'ola': 'https://book.olacabs.com/login',
                    'makemytrip': 'https://www.makemytrip.com/login'
                }
                
                login_url = login_urls.get(platform.lower())
                if not login_url:
                    raise ValueError(f"Login URL not configured for {platform}")
                
                browser.get(login_url)
                await asyncio.sleep(3)
                
                # Platform-specific login logic
                login_success = await self._platform_specific_login(browser, platform, username, password)
                
                if login_success:
                    # Clear credentials immediately after successful login
                    self._clear_user_credentials(user_id, platform)
                    
                    # Store login session info (optional)
                    self.db_manager.store_platform_session(user_id, platform, {
                        'logged_in': True,
                        'login_time': datetime.now().isoformat()
                    })
                    
                    return {
                        'success': True,
                        'message': f"🎉 Successfully logged into {platform.title()}!\n\nYou can now proceed with your order.",
                        'logged_in': True,
                        'platform': platform
                    }
                else:
                    self._clear_user_credentials(user_id, platform)
                    return {
                        'success': False,
                        'message': f"❌ Login failed for {platform.title()}. Please check your credentials and try again."
                    }
                    
            finally:
                await commerce_engine.browser_pool.return_browser(browser)
                
        except Exception as e:
            logger.error(f"Auto-login failed for {platform}: {e}")
            self._clear_user_credentials(user_id, platform)
            
            return {
                'success': False,
                'message': f"Login attempt failed for {platform}. Error: {str(e)}"
            }
    
    async def _platform_specific_login(self, browser, platform: str, username: str, password: str) -> bool:
        """Handle platform-specific login procedures"""
        try:
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            
            if platform.lower() == 'zomato':
                # Zomato login
                email_field = WebDriverWait(browser, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='email'], input[placeholder*='email']"))
                )
                email_field.clear()
                email_field.send_keys(username)
                
                password_field = browser.find_element(By.CSS_SELECTOR, "input[type='password']")
                password_field.clear()
                password_field.send_keys(password)
                
                login_button = browser.find_element(By.CSS_SELECTOR, "button[type='submit'], .login-btn")
                login_button.click()
                
                await asyncio.sleep(5)
                
                # Check if login was successful (look for user menu or profile)
                try:
                    browser.find_element(By.CSS_SELECTOR, "[data-testid='user-profile'], .user-menu")
                    return True
                except:
                    return False
                    
            elif platform.lower() == 'swiggy':
                # Swiggy login (phone number based)
                phone_field = WebDriverWait(browser, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='tel'], input[placeholder*='phone']"))
                )
                phone_field.clear()
                phone_field.send_keys(username)
                
                # Swiggy uses OTP, so we'll need to handle that
                otp_button = browser.find_element(By.CSS_SELECTOR, ".otp-btn, button[type='submit']")
                otp_button.click()
                
                await asyncio.sleep(3)
                
                # For now, we'll assume OTP handling would be implemented
                # In production, you'd need to integrate SMS API or ask user for OTP
                return False  # Cannot complete without OTP integration
                
            elif platform.lower() == 'uber':
                # Uber login
                email_field = WebDriverWait(browser, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='email']"))
                )
                email_field.clear()
                email_field.send_keys(username)
                
                next_button = browser.find_element(By.CSS_SELECTOR, "button[type='submit']")
                next_button.click()
                
                await asyncio.sleep(2)
                
                password_field = WebDriverWait(browser, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='password']"))
                )
                password_field.clear()
                password_field.send_keys(password)
                
                login_button = browser.find_element(By.CSS_SELECTOR, "button[type='submit']")
                login_button.click()
                
                await asyncio.sleep(5)
                
                # Check for successful login
                try:
                    browser.find_element(By.CSS_SELECTOR, "[data-testid='user-menu'], .user-profile")
                    return True
                except:
                    return False
            
            # Add more platforms as needed
            else:
                logger.warning(f"Login procedure not implemented for {platform}")
                return False
                
        except Exception as e:
            logger.error(f"Platform login failed for {platform}: {e}")
            return False
    
    async def check_platform_login_status(self, user_id: str, platform: str) -> Dict[str, Any]:
        """Check if user is logged into a platform"""
        try:
            session_info = self.db_manager.get_platform_session(user_id, platform)
            
            if session_info and session_info.get('logged_in'):
                # Check if session is still valid (within last 24 hours)
                login_time = datetime.fromisoformat(session_info['login_time'])
                if datetime.now() - login_time < timedelta(hours=24):
                    return {
                        'logged_in': True,
                        'platform': platform,
                        'session_valid': True
                    }
                else:
                    # Session expired
                    self.db_manager.clear_platform_session(user_id, platform)
                    return {
                        'logged_in': False,
                        'platform': platform,
                        'session_expired': True
                    }
            
            return {
                'logged_in': False,
                'platform': platform
            }
            
        except Exception as e:
            logger.error(f"Login status check failed: {e}")
            return {
                'logged_in': False,
                'platform': platform,
                'error': str(e)
            }
    
    async def _generate_contextual_voice_response(self, user_id: str, response_text: str, 
                                                multimodal_content: Dict[str, Any]) -> Optional[str]:
        """Generate contextual voice response using OpenAI"""
        try:
            # Get user's voice preferences
            preferences = self.get_voice_preferences(user_id)
            
            # Create voice-optimized version of response
            system_prompt = """You are FinVoice, a friendly AI voice assistant for commerce and finance. 
            Convert the given response into natural, conversational speech that sounds great when spoken aloud.
            Keep it concise but engaging. Use natural speech patterns, contractions, and a warm tone.
            If the user sent an image, acknowledge what you see. If they sent audio, acknowledge what you heard."""
            
            context_info = []
            if 'image' in multimodal_content:
                context_info.append("User sent an image")
            if 'audio' in multimodal_content:
                context_info.append("User sent voice message")
            if 'text' in multimodal_content:
                context_info.append(f"User said: '{multimodal_content['text']}'")
            
            user_prompt = f"""
            Context: {'; '.join(context_info)}
            
            Response to convert: {response_text}
            
            Convert this into natural speech (max 150 words), acknowledging the multimodal input:
            """
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=200,
                temperature=0.7
            )
            
            voice_text = response.choices[0].message.content.strip()
            
            # Generate audio with user preferences
            voice_audio = await self._text_to_speech(voice_text, preferences)
            
            return voice_audio
            
        except Exception as e:
            logger.error(f"Contextual voice response generation failed: {e}")
            return None
    
    async def handle_voice_command(self, user_id: str, command: str) -> Dict[str, Any]:
        """Handle voice-specific commands like changing voice settings"""
        try:
            command_lower = command.lower().strip()
            
            # Voice preference commands
            if 'change voice' in command_lower or 'voice settings' in command_lower:
                return {
                    'success': True,
                    'message': """🎙️ Voice Settings Available:
                    
Available voices: Alloy, Echo, Fable, Onyx, Nova, Shimmer
Speed: 0.25x to 4.0x

Try saying:
• "Set voice to Nova"
• "Make it faster" or "Make it slower"
• "Use Onyx voice"
                    """,
                    'voice_response': await self._text_to_speech(
                        "I can help you change your voice settings! Which voice would you like to try?",
                        self.get_voice_preferences(user_id)
                    ),
                    'show_voice_settings': True
                }
            
            # Set specific voice
            voices = ['alloy', 'echo', 'fable', 'onyx', 'nova', 'shimmer']
            for voice in voices:
                if f'voice to {voice}' in command_lower or f'use {voice}' in command_lower:
                    self.set_voice_preferences(user_id, {'voice': voice})
                    return {
                        'success': True,
                        'message': f"✅ Voice changed to {voice.title()}!",
                        'voice_response': await self._text_to_speech(
                            f"Great! I've switched to the {voice.title()} voice. How do I sound now?",
                            {'voice': voice, 'speed': self.get_voice_preferences(user_id).get('speed', 1.0)}
                        )
                    }
            
            # Speed adjustments
            if 'faster' in command_lower or 'speed up' in command_lower:
                current_prefs = self.get_voice_preferences(user_id)
                current_speed = current_prefs.get('speed', 1.0)
                new_speed = min(4.0, current_speed + 0.25)
                self.set_voice_preferences(user_id, {'speed': new_speed})
                
                return {
                    'success': True,
                    'message': f"⚡ Voice speed increased to {new_speed}x",
                    'voice_response': await self._text_to_speech(
                        f"I'm now speaking at {new_speed} times speed. Is this better?",
                        {'voice': current_prefs.get('voice', 'nova'), 'speed': new_speed}
                    )
                }
            
            if 'slower' in command_lower or 'slow down' in command_lower:
                current_prefs = self.get_voice_preferences(user_id)
                current_speed = current_prefs.get('speed', 1.0)
                new_speed = max(0.25, current_speed - 0.25)
                self.set_voice_preferences(user_id, {'speed': new_speed})
                
                return {
                    'success': True,
                    'message': f"🐌 Voice speed decreased to {new_speed}x",
                    'voice_response': await self._text_to_speech(
                        f"I'm now speaking at {new_speed} times speed. How's this pace?",
                        {'voice': current_prefs.get('voice', 'nova'), 'speed': new_speed}
                    )
                }
            
            # Not a voice command
            return {
                'success': False,
                'message': "Not a recognized voice command",
                'is_voice_command': False
            }
            
        except Exception as e:
            logger.error(f"Voice command handling failed: {e}")
            return {
                'success': False,
                'message': "Failed to process voice command",
                'error': str(e)
            }
    
    async def get_voice_status(self, user_id: str) -> Dict[str, Any]:
        """Get current voice settings and status"""
        try:
            preferences = self.get_voice_preferences(user_id)
            
            return {
                'success': True,
                'current_voice': preferences.get('voice', 'nova'),
                'current_speed': preferences.get('speed', 1.0),
                'available_voices': ['alloy', 'echo', 'fable', 'onyx', 'nova', 'shimmer'],
                'speed_range': {'min': 0.25, 'max': 4.0},
                'multimodal_enabled': True,
                'conversation_context_active': user_id in self.conversation_contexts
            }
            
        except Exception as e:
            logger.error(f"Voice status retrieval failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }

# Global voice agent instance
voice_agent: Optional[VoiceEnhancedAgent] = None

def get_voice_agent(openai_key: str, elevenlabs_key: str = None) -> VoiceEnhancedAgent:
    """Get global voice agent instance"""
    global voice_agent
    if voice_agent is None:
        voice_agent = VoiceEnhancedAgent(openai_key, elevenlabs_key)
    return voice_agent