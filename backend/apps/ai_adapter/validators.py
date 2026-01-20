"""
MedHelp AI Adapter Validators
Safety checks and validation for AI operations.
"""

import re
from typing import Dict, List


# =============================================================================
# INPUT VALIDATION
# =============================================================================

def validate_question_input(question: str) -> str:
    """
    Validate and sanitize user question.
    
    Args:
        question: Raw user question
        
    Returns:
        Sanitized question
        
    Raises:
        ValueError: If question is invalid
    """
    if not question:
        raise ValueError("Question cannot be empty")
    
    question = question.strip()
    
    # Length check
    if len(question) < 5:
        raise ValueError("Question must be at least 5 characters long")
    
    if len(question) > 1000:
        raise ValueError("Question must be less than 1000 characters")
    
    # Remove potential injection attempts
    question = sanitize_input(question)
    
    return question


def sanitize_input(text: str) -> str:
    """
    Sanitize input text for safety.
    
    Args:
        text: Raw input text
        
    Returns:
        Sanitized text
    """
    # Remove control characters
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    
    # Normalize whitespace
    text = ' '.join(text.split())
    
    return text


# =============================================================================
# OUTPUT VALIDATION
# =============================================================================

def validate_analysis_output(result: Dict) -> Dict:
    """
    Validate and sanitize AI analysis output.
    
    Ensures:
    - Required fields present
    - Disclaimer recommendations included
    - No diagnosis claims
    
    Args:
        result: Raw AI analysis result
        
    Returns:
        Validated result
    """
    # Ensure required fields
    if 'summary' not in result or not result['summary']:
        result['summary'] = 'Analysis could not be completed. Please try again.'
    
    if 'findings' not in result:
        result['findings'] = []
    
    if 'concerns' not in result:
        result['concerns'] = []
    
    if 'recommendations' not in result:
        result['recommendations'] = []
    
    # Ensure recommendations list exists and is a list
    if not isinstance(result['recommendations'], list):
        result['recommendations'] = [result['recommendations']] if result['recommendations'] else []
    
    # Ensure medical consultation recommendation is included
    medical_keywords = ['doctor', 'healthcare', 'physician', 'medical professional', 'clinician']
    has_medical_rec = any(
        any(kw in rec.lower() for kw in medical_keywords)
        for rec in result['recommendations']
    )
    
    if not has_medical_rec:
        result['recommendations'].append(
            'Please consult a qualified healthcare professional for proper evaluation and guidance.'
        )
    
    # Sanitize all text fields
    result['summary'] = sanitize_output_text(result['summary'])
    result['findings'] = [sanitize_output_text(f) for f in result['findings'] if f]
    result['concerns'] = [sanitize_output_text(c) for c in result['concerns'] if c]
    result['recommendations'] = [sanitize_output_text(r) for r in result['recommendations'] if r]
    
    # Check for problematic language and soften if needed
    result = soften_diagnostic_language(result)
    
    return result


def sanitize_output_text(text: str) -> str:
    """
    Sanitize AI output text.
    
    Args:
        text: Raw AI output
        
    Returns:
        Sanitized text
    """
    if not isinstance(text, str):
        text = str(text) if text else ''
    
    # Remove potential markdown artifacts
    text = text.strip()
    
    # Remove excessive whitespace
    text = ' '.join(text.split())
    
    return text


def soften_diagnostic_language(result: Dict) -> Dict:
    """
    Replace definitive diagnostic language with cautious alternatives.
    
    Args:
        result: Analysis result
        
    Returns:
        Result with softened language
    """
    # Patterns to soften (definitive -> cautious)
    replacements = [
        (r'\bdiagnos(is|ed|es)\b', 'may suggest'),
        (r'\bconfirm(s|ed)?\b', 'may indicate'),
        (r'\bprove(s|d)?\b', 'could suggest'),
        (r'\bdefinitely\b', 'possibly'),
        (r'\bcertainly\b', 'may'),
        (r'\bclearly shows\b', 'appears to show'),
        (r'\bis ([a-zA-Z]+) (disease|condition|disorder)\b', r'may suggest \1 \2'),
        (r'\byou have\b', 'the report may suggest'),
        (r'\bthis is\b', 'this may be'),
        (r'\bconclusive evidence\b', 'observations that may suggest'),
    ]
    
    def soften_text(text: str) -> str:
        for pattern, replacement in replacements:
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        return text
    
    result['summary'] = soften_text(result['summary'])
    result['findings'] = [soften_text(f) for f in result['findings']]
    result['concerns'] = [soften_text(c) for c in result['concerns']]
    
    return result


# =============================================================================
# SAFETY CHECKS
# =============================================================================

def check_for_emergency_language(text: str) -> bool:
    """
    Check if output contains emergency-related language.
    
    Args:
        text: Text to check
        
    Returns:
        True if emergency language detected
    """
    emergency_patterns = [
        r'\b(emergency|urgent|immediate|911)\b',
        r'\b(life.?threatening|critical condition)\b',
        r'\b(call.*doctor.*now|seek.*immediate)\b',
    ]
    
    text_lower = text.lower()
    return any(re.search(p, text_lower) for p in emergency_patterns)


def ensure_disclaimer_present(result: Dict) -> Dict:
    """
    Ensure result includes appropriate disclaimers.
    
    Args:
        result: Analysis result
        
    Returns:
        Result with disclaimer ensured
    """
    # This is handled at the model level, but we double-check
    if 'disclaimer' not in result or not result['disclaimer']:
        from .prompts import get_disclaimer
        result['disclaimer'] = get_disclaimer()
    
    return result
