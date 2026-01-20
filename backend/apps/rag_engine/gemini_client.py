"""
MedHelp Gemini API Client
Wrapper for Google Gemini API with error handling and retry logic.

Adapted from EDTREX with medical-specific configuration.
"""

import json
import logging
import time
from typing import Any, Dict, Generator, List, Optional, Union

from django.conf import settings

logger = logging.getLogger(__name__)


class GeminiError(Exception):
    """Custom exception for Gemini API errors."""
    
    def __init__(
        self,
        message: str,
        error_code: str = None,
        retry_after: int = None
    ):
        super().__init__(message)
        self.error_code = error_code
        self.retry_after = retry_after


class GeminiClient:
    """
    Client wrapper for Google Gemini API.
    
    Features:
    - Automatic retry with exponential backoff
    - Structured content generation
    - Medical-safe safety settings
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = None,
        temperature: float = None,
        max_output_tokens: int = None,
    ):
        self.api_key = api_key or getattr(settings, 'GEMINI_API_KEY', '')
        self.model_name = model or getattr(settings, 'AI_MODEL_FAST', 'gemini-2.5-flash')
        self.temperature = temperature if temperature is not None else getattr(settings, 'AI_TEMPERATURE', 0.7)
        self.max_output_tokens = max_output_tokens or getattr(settings, 'AI_MAX_OUTPUT_TOKENS', 8192)
        
        if not self.api_key:
            raise GeminiError("API key is required for Gemini client", "MISSING_API_KEY")
        
        try:
            import google.generativeai as genai
            from google.generativeai.types import HarmCategory, HarmBlockThreshold
            
            genai.configure(api_key=self.api_key)
            
            # Medical content may discuss health topics - use appropriate settings
            self.model = genai.GenerativeModel(
                model_name=self.model_name,
                generation_config=genai.types.GenerationConfig(
                    temperature=self.temperature,
                    max_output_tokens=self.max_output_tokens,
                    candidate_count=1,
                ),
                safety_settings={
                    HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                    HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                    HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                    HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                }
            )
            
            self._genai = genai
            self._HarmCategory = HarmCategory
            self._HarmBlockThreshold = HarmBlockThreshold
            
        except ImportError as e:
            raise GeminiError(f"Google Generative AI library not installed: {e}", "IMPORT_ERROR")
        except Exception as e:
            raise GeminiError(f"Failed to initialize Gemini client: {e}", "INITIALIZATION_ERROR")
        
        logger.info(f"Initialized Gemini client with model: {self.model_name}")
    
    def generate_content(
        self,
        prompt: str,
        stream: bool = False,
        system_instruction: Optional[str] = None,
        max_retries: int = 3
    ) -> Union[str, Generator[str, None, None]]:
        """
        Generate content using Gemini API.
        
        Args:
            prompt: Input prompt
            stream: Whether to stream the response
            system_instruction: Optional system instruction
            max_retries: Maximum retry attempts
            
        Returns:
            Generated text or generator for streaming
        """
        from google.api_core import exceptions as google_exceptions
        
        for attempt in range(max_retries):
            try:
                model = self.model
                
                if system_instruction:
                    model = self._genai.GenerativeModel(
                        model_name=self.model_name,
                        generation_config=self._genai.types.GenerationConfig(
                            temperature=self.temperature,
                            max_output_tokens=self.max_output_tokens,
                            candidate_count=1,
                        ),
                        system_instruction=system_instruction,
                        safety_settings={
                            self._HarmCategory.HARM_CATEGORY_HATE_SPEECH: self._HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                            self._HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: self._HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                            self._HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: self._HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                            self._HarmCategory.HARM_CATEGORY_HARASSMENT: self._HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                        }
                    )
                
                if stream:
                    return self._generate_streaming(model, prompt)
                else:
                    return self._generate_non_streaming(model, prompt)
                    
            except google_exceptions.ResourceExhausted as e:
                logger.warning(f"Resource exhausted (attempt {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    time.sleep(60)
                    continue
                raise GeminiError("API quota exceeded. Please try again later.", "QUOTA_EXCEEDED", 60)
                
            except google_exceptions.ServiceUnavailable as e:
                logger.warning(f"Service unavailable (attempt {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    time.sleep(30)
                    continue
                raise GeminiError("Service temporarily unavailable.", "SERVICE_UNAVAILABLE", 30)
                
            except google_exceptions.InvalidArgument as e:
                raise GeminiError(f"Invalid request: {e}", "INVALID_ARGUMENT")
                
            except google_exceptions.PermissionDenied as e:
                raise GeminiError("API access denied. Check your API key.", "PERMISSION_DENIED")
                
            except Exception as e:
                logger.error(f"Unexpected error (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                raise GeminiError(f"Failed after {max_retries} attempts: {e}", "GENERATION_FAILED")
        
        raise GeminiError("Max retries exceeded", "MAX_RETRIES_EXCEEDED")
    
    def generate_vision_content(
        self,
        image_path: str,
        prompt: str,
        system_instruction: Optional[str] = None,
        max_retries: int = 3
    ) -> str:
        """
        Generate content from an image using Gemini Vision.
        
        Args:
            image_path: Path to the image file
            prompt: Text prompt describing what to analyze
            system_instruction: Optional system instruction
            max_retries: Maximum retry attempts
            
        Returns:
            Generated text analysis
        """
        import PIL.Image
        from google.api_core import exceptions as google_exceptions
        
        logger.info(f"Analyzing image: {image_path}")
        
        for attempt in range(max_retries):
            try:
                # Load image
                img = PIL.Image.open(image_path)
                
                model = self.model
                if system_instruction:
                    model = self._genai.GenerativeModel(
                        model_name=self.model_name,
                        generation_config=self._genai.types.GenerationConfig(
                            temperature=self.temperature,
                            max_output_tokens=self.max_output_tokens,
                            candidate_count=1,
                        ),
                        system_instruction=system_instruction,
                        safety_settings={
                            self._HarmCategory.HARM_CATEGORY_HATE_SPEECH: self._HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                            self._HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: self._HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                            self._HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: self._HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                            self._HarmCategory.HARM_CATEGORY_HARASSMENT: self._HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                        }
                    )
                
                # Generate with image + text
                response = model.generate_content([prompt, img])
                
                # Check for safety blocks
                if response.prompt_feedback and response.prompt_feedback.block_reason:
                    raise GeminiError(
                        f"Content blocked: {response.prompt_feedback.block_reason}",
                        "SAFETY_BLOCK"
                    )
                
                if not response.candidates:
                    raise GeminiError("No response candidates", "NO_CANDIDATES")
                
                if hasattr(response, 'text') and response.text:
                    return response.text
                
                candidate = response.candidates[0]
                if hasattr(candidate, 'content') and candidate.content:
                    parts = getattr(candidate.content, 'parts', [])
                    text_parts = [p.text for p in parts if hasattr(p, 'text') and p.text]
                    if text_parts:
                        return "".join(text_parts)
                
                raise GeminiError("No text content in response", "NO_TEXT_CONTENT")
                
            except google_exceptions.ResourceExhausted as e:
                logger.warning(f"Resource exhausted (attempt {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    time.sleep(60)
                    continue
                raise GeminiError("API quota exceeded. Please try again later.", "QUOTA_EXCEEDED", 60)
                
            except google_exceptions.ServiceUnavailable as e:
                logger.warning(f"Service unavailable (attempt {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    time.sleep(30)
                    continue
                raise GeminiError("Service temporarily unavailable.", "SERVICE_UNAVAILABLE", 30)
                
            except Exception as e:
                logger.error(f"Vision error (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                raise GeminiError(f"Vision analysis failed: {e}", "VISION_FAILED")
        
        raise GeminiError("Max retries exceeded", "MAX_RETRIES_EXCEEDED")
    
    def _generate_non_streaming(self, model, prompt: str) -> str:
        """Generate non-streaming response."""
        response = model.generate_content(prompt)
        
        # Check for safety blocks
        if response.prompt_feedback and response.prompt_feedback.block_reason:
            raise GeminiError(
                f"Content blocked: {response.prompt_feedback.block_reason}",
                "SAFETY_BLOCK"
            )
        
        if not response.candidates:
            raise GeminiError("No response candidates", "NO_CANDIDATES")
        
        candidate = response.candidates[0]
        
        # Check finish reason
        if hasattr(candidate, 'finish_reason'):
            if candidate.finish_reason in [3, 4]:  # SAFETY or RECITATION
                raise GeminiError("Content blocked by safety filters", "CONTENT_BLOCKED")
        
        # Extract text
        if hasattr(response, 'text') and response.text:
            return response.text
        
        if hasattr(candidate, 'content') and candidate.content:
            parts = getattr(candidate.content, 'parts', [])
            text_parts = [p.text for p in parts if hasattr(p, 'text') and p.text]
            if text_parts:
                return "".join(text_parts)
        
        raise GeminiError("No text content in response", "NO_TEXT_CONTENT")
    
    def _generate_streaming(self, model, prompt: str) -> Generator[str, None, None]:
        """Generate streaming response."""
        response = model.generate_content(prompt, stream=True)
        
        for chunk in response:
            if chunk.text:
                yield chunk.text
    
    def generate_structured_content(
        self,
        prompt: str,
        schema: Dict[str, Any],
        system_instruction: Optional[str] = None,
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """
        Generate structured content (JSON).
        
        Args:
            prompt: Input prompt
            schema: Expected JSON schema
            system_instruction: Optional system instruction
            max_retries: Maximum retry attempts
            
        Returns:
            Parsed JSON response
        """
        import re
        
        for attempt in range(max_retries):
            try:
                structured_prompt = f"""{prompt}

IMPORTANT: Respond with ONLY valid JSON matching this schema:
{json.dumps(schema, indent=2)}

Return ONLY the JSON object, no additional text."""
                
                response = self.generate_content(
                    structured_prompt,
                    stream=False,
                    system_instruction=system_instruction
                )
                
                # Try to parse JSON
                try:
                    return json.loads(response)
                except json.JSONDecodeError:
                    # Try to extract JSON from response
                    patterns = [
                        r'\{[\s\S]*\}',
                        r'```json\s*(\{[\s\S]*?\})\s*```',
                        r'```\s*(\{[\s\S]*?\})\s*```',
                    ]
                    
                    for pattern in patterns:
                        match = re.search(pattern, response, re.DOTALL)
                        if match:
                            try:
                                json_str = match.group(1) if match.groups() else match.group()
                                return json.loads(json_str)
                            except (json.JSONDecodeError, IndexError):
                                continue
                    
                    if attempt < max_retries - 1:
                        continue
                    raise GeminiError("Could not parse JSON from response", "JSON_PARSE_ERROR")
                    
            except GeminiError as e:
                if e.error_code in ["QUOTA_EXCEEDED", "SERVICE_UNAVAILABLE"]:
                    raise
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                raise
        
        raise GeminiError("Structured generation failed", "STRUCTURED_GENERATION_FAILED")
    
    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text.
        
        Args:
            text: Text to count tokens for
            
        Returns:
            Token count
        """
        try:
            model = self._genai.GenerativeModel(model_name=self.model_name)
            response = model.count_tokens(text)
            return response.total_tokens
        except Exception as e:
            logger.warning(f"Token counting failed, using estimation: {e}")
            return len(text) // 4  # Rough approximation
