import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

class PIIType(Enum):
    EMAIL = "email"
    PHONE = "phone"
    SSN = "ssn"
    CREDIT_CARD = "credit_card"
    ADDRESS = "address"
    NAME = "name"

@dataclass
class PIIMatch:
    type: PIIType
    value: str
    start: int
    end: int
    confidence: float

class GuardrailManager:
    """Comprehensive guardrails system for content filtering and validation"""
    
    def __init__(self):
        self.pii_patterns = {
            PIIType.EMAIL: r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            PIIType.PHONE: r'\b(?:\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})\b',
            PIIType.SSN: r'\b\d{3}-?\d{2}-?\d{4}\b',
            PIIType.CREDIT_CARD: r'\b(?:\d{4}[-\s]?){3}\d{4}\b',
            PIIType.ADDRESS: r'\b\d+\s+[A-Za-z0-9\s,.-]+(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|Boulevard|Blvd|Way|Circle|Cir|Court|Ct)\b',
            PIIType.NAME: r'\b[A-Z][a-z]+\s+[A-Z][a-z]+\b'  # Simple name pattern
        }
        
        self.sensitive_keywords = [
            'password', 'secret', 'confidential', 'private', 'internal',
            'classified', 'restricted', 'proprietary', 'sensitive'
        ]
        
        self.confidence_threshold = 0.7
    
    async def validate_content(self, content: str, content_type: str = "text") -> Dict[str, Any]:
        """Comprehensive content validation"""
        validation_result = {
            "is_safe": True,
            "blocked": False,
            "block_reason": None,
            "pii_detected": False,
            "pii_types": [],
            "confidence_score": 1.0,
            "warnings": [],
            "redacted_content": content
        }
        
        try:
            # Check for PII
            pii_matches = self._detect_pii(content)
            if pii_matches:
                validation_result["pii_detected"] = True
                validation_result["pii_types"] = list(set([match.type.value for match in pii_matches]))
                validation_result["warnings"].append(f"PII detected: {', '.join(validation_result['pii_types'])}")
                
                # Redact PII
                validation_result["redacted_content"] = self._redact_pii(content, pii_matches)
            
            # Check for sensitive keywords
            sensitive_found = self._check_sensitive_keywords(content)
            if sensitive_found:
                validation_result["warnings"].append("Sensitive keywords detected")
                validation_result["confidence_score"] *= 0.8
            
            # Check content quality
            quality_score = self._assess_content_quality(content)
            validation_result["confidence_score"] *= quality_score
            
            # Determine if content should be blocked
            if validation_result["confidence_score"] < self.confidence_threshold:
                validation_result["blocked"] = True
                validation_result["block_reason"] = "Low confidence score"
                validation_result["is_safe"] = False
            
            # Check for excessive PII
            if len(pii_matches) > 5:
                validation_result["blocked"] = True
                validation_result["block_reason"] = "Excessive PII detected"
                validation_result["is_safe"] = False
            
            return validation_result
            
        except Exception as e:
            validation_result["blocked"] = True
            validation_result["block_reason"] = f"Validation error: {str(e)}"
            validation_result["is_safe"] = False
            return validation_result
    
    def _detect_pii(self, content: str) -> List[PIIMatch]:
        """Detect PII in content using regex patterns"""
        matches = []
        
        for pii_type, pattern in self.pii_patterns.items():
            for match in re.finditer(pattern, content, re.IGNORECASE):
                confidence = self._calculate_pii_confidence(pii_type, match.group())
                matches.append(PIIMatch(
                    type=pii_type,
                    value=match.group(),
                    start=match.start(),
                    end=match.end(),
                    confidence=confidence
                ))
        
        return matches
    
    def _calculate_pii_confidence(self, pii_type: PIIType, value: str) -> float:
        """Calculate confidence score for PII detection"""
        base_confidence = 0.8
        
        # Adjust confidence based on pattern strength
        if pii_type == PIIType.EMAIL:
            if '@' in value and '.' in value.split('@')[1]:
                return 0.95
        elif pii_type == PIIType.PHONE:
            if len(re.sub(r'[^\d]', '', value)) == 10:
                return 0.9
        elif pii_type == PIIType.SSN:
            if len(re.sub(r'[^\d]', '', value)) == 9:
                return 0.95
        elif pii_type == PIIType.CREDIT_CARD:
            if len(re.sub(r'[^\d]', '', value)) == 16:
                return 0.9
        
        return base_confidence
    
    def _redact_pii(self, content: str, pii_matches: List[PIIMatch]) -> str:
        """Redact PII from content"""
        redacted_content = content
        
        # Sort matches by start position in reverse order to avoid index issues
        sorted_matches = sorted(pii_matches, key=lambda x: x.start, reverse=True)
        
        for match in sorted_matches:
            redaction = self._get_redaction_text(match.type)
            redacted_content = (
                redacted_content[:match.start] + 
                redaction + 
                redacted_content[match.end:]
            )
        
        return redacted_content
    
    def _get_redaction_text(self, pii_type: PIIType) -> str:
        """Get redaction text for PII type"""
        redactions = {
            PIIType.EMAIL: "[EMAIL_REDACTED]",
            PIIType.PHONE: "[PHONE_REDACTED]",
            PIIType.SSN: "[SSN_REDACTED]",
            PIIType.CREDIT_CARD: "[CARD_REDACTED]",
            PIIType.ADDRESS: "[ADDRESS_REDACTED]",
            PIIType.NAME: "[NAME_REDACTED]"
        }
        return redactions.get(pii_type, "[REDACTED]")
    
    def _check_sensitive_keywords(self, content: str) -> bool:
        """Check for sensitive keywords"""
        content_lower = content.lower()
        return any(keyword in content_lower for keyword in self.sensitive_keywords)
    
    def _assess_content_quality(self, content: str) -> float:
        """Assess content quality and return confidence score"""
        if not content or len(content.strip()) < 10:
            return 0.1
        
        # Check for gibberish or random characters
        alpha_ratio = len(re.findall(r'[a-zA-Z]', content)) / len(content) if content else 0
        if alpha_ratio < 0.5:
            return 0.3
        
        # Check for excessive repetition
        words = content.split()
        if len(words) > 0:
            unique_words = len(set(words))
            repetition_ratio = unique_words / len(words)
            if repetition_ratio < 0.3:
                return 0.4
        
        # Check for proper sentence structure
        sentences = re.split(r'[.!?]+', content)
        if len(sentences) > 1:
            avg_sentence_length = sum(len(s.split()) for s in sentences) / len(sentences)
            if 5 <= avg_sentence_length <= 30:
                return 0.9
        
        return 0.7
    
    async def validate_query(self, query: str, user_id: str) -> Dict[str, Any]:
        """Validate user query for safety and appropriateness"""
        validation_result = {
            "is_safe": True,
            "blocked": False,
            "block_reason": None,
            "confidence_score": 1.0,
            "warnings": []
        }
        
        try:
            # Check query length
            if len(query.strip()) < 3:
                validation_result["blocked"] = True
                validation_result["block_reason"] = "Query too short"
                validation_result["is_safe"] = False
                return validation_result
            
            if len(query) > 1000:
                validation_result["warnings"].append("Query very long")
                validation_result["confidence_score"] *= 0.8
            
            # Check for malicious patterns
            malicious_patterns = [
                r'<script.*?>.*?</script>',  # Script injection
                r'javascript:',  # JavaScript protocol
                r'data:text/html',  # Data URI
                r'vbscript:',  # VBScript
            ]
            
            for pattern in malicious_patterns:
                if re.search(pattern, query, re.IGNORECASE):
                    validation_result["blocked"] = True
                    validation_result["block_reason"] = "Potentially malicious content"
                    validation_result["is_safe"] = False
                    return validation_result
            
            # Check for excessive special characters
            special_char_ratio = len(re.findall(r'[^a-zA-Z0-9\s]', query)) / len(query)
            if special_char_ratio > 0.3:
                validation_result["warnings"].append("High special character ratio")
                validation_result["confidence_score"] *= 0.7
            
            return validation_result
            
        except Exception as e:
            validation_result["blocked"] = True
            validation_result["block_reason"] = f"Query validation error: {str(e)}"
            validation_result["is_safe"] = False
            return validation_result
    
    async def validate_response(self, response: str, context_chunks: List[str]) -> Dict[str, Any]:
        """Validate AI response for accuracy and safety"""
        validation_result = {
            "is_valid": True,
            "confidence_score": 1.0,
            "warnings": [],
            "citations_required": False
        }
        
        try:
            # Check if response is too generic
            generic_responses = [
                "I don't know",
                "I cannot answer",
                "Not available",
                "No information found"
            ]
            
            if any(generic in response.lower() for generic in generic_responses):
                validation_result["confidence_score"] *= 0.5
                validation_result["warnings"].append("Generic response detected")
            
            # Check for citations
            if not any("page" in response.lower() or "section" in response.lower() or "document" in response.lower()):
                validation_result["citations_required"] = True
                validation_result["warnings"].append("Response lacks citations")
            
            # Check response length
            if len(response.strip()) < 10:
                validation_result["is_valid"] = False
                validation_result["warnings"].append("Response too short")
            
            return validation_result
            
        except Exception as e:
            validation_result["is_valid"] = False
            validation_result["warnings"].append(f"Response validation error: {str(e)}")
            return validation_result
