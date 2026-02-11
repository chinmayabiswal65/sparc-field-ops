"""Recommendation generation with citation validation."""

import re
import logging
from typing import List, Tuple, Optional
from datetime import datetime
from openai import AzureOpenAI
import asyncio

from app.models import (
    SOPDocument,
    RecommendationBullet,
    Citation,
    RecommendationResponse
)
from app.config import get_settings

logger = logging.getLogger(__name__)


class Recommender:
    """Generate actionable recommendations from SOPs with validated citations."""
    
    def __init__(self):
        """Initialize recommender."""
        self.settings = get_settings()
        self.client = AzureOpenAI(
            api_key=self.settings.azure_openai_api_key,
            api_version=self.settings.azure_openai_api_version,
            azure_endpoint=self.settings.azure_openai_endpoint
        )
    
    def _validate_citation(
        self,
        sop_text: str,
        quoted_text: str,
        start: int,
        end: int
    ) -> bool:
        """
        Validate that citation matches exact substring in SOP text.
        
        Args:
            sop_text: Full SOP document text
            quoted_text: Text claimed to be cited
            start: Start character position
            end: End character position
        
        Returns:
            True if citation is valid, False otherwise
        """
        # Boundary check
        if start < 0 or end > len(sop_text) or start >= end:
            logger.warning(f"Invalid char range: [{start}, {end}] for text length {len(sop_text)}")
            return False
        
        # Extract actual text at position
        actual_text = sop_text[start:end]
        
        # Exact match check
        if actual_text != quoted_text:
            logger.warning(f"Citation mismatch. Expected: '{quoted_text[:50]}...', Got: '{actual_text[:50]}...'")
            return False
        
        # Length check
        if len(quoted_text) != (end - start):
            logger.warning(f"Length mismatch: quoted={len(quoted_text)}, range={end-start}")
            return False
        
        return True
    
    def _extract_fallback_recommendations(
        self,
        sop_text: str,
        num_sentences: int = 5
    ) -> List[RecommendationBullet]:
        """
        Fallback: Extract first N complete sentences from SOP text.
        
        Args:
            sop_text: Full SOP document text
            num_sentences: Number of sentences to extract
        
        Returns:
            List of recommendation bullets with validated positions
        """
        # Split into sentences
        sentences = re.split(r'(?<=[.!?])\s+', sop_text)
        
        bullets = []
        current_pos = 0
        
        for i, sentence in enumerate(sentences[:num_sentences]):
            # Find sentence in original text
            start_pos = sop_text.find(sentence, current_pos)
            
            if start_pos == -1:
                continue
            
            end_pos = start_pos + len(sentence)
            
            # Validate
            if self._validate_citation(sop_text, sentence, start_pos, end_pos):
                bullets.append(RecommendationBullet(
                    text=sentence.strip(),
                    char_start=start_pos,
                    char_end=end_pos
                ))
                current_pos = end_pos
            
            if len(bullets) >= num_sentences:
                break
        
        return bullets
    
    async def _generate_with_llm(
        self,
        observation: str,
        sop: SOPDocument,
        timeout: int
    ) -> Optional[List[dict]]:
        """
        Generate recommendations using Azure OpenAI LLM with prompt caching.
        
        Args:
            observation: Field observation text
            sop: SOP document
            timeout: Timeout in seconds
        
        Returns:
            List of dicts with 'text' and 'start'/'end' keys, or None if failed
        """
        # Split prompt into cacheable system context and dynamic user input
        # This allows the SOP text to be cached for faster subsequent requests
        system_prompt = f"""You are an agricultural field operations expert. Generate 3-5 specific, actionable recommendations.

CRITICAL REQUIREMENTS:
1. Each recommendation MUST be a direct quote from the SOP text
2. Do NOT paraphrase or rewrite
3. Only extract existing text from the SOP

SOP Title: {sop.title}
SOP Category: {sop.category}

SOP Text:
{sop.text}

Format your response as a JSON array:
[
  {{"text": "exact quote from SOP", "char_start": start_position, "char_end": end_position}},
  ...
]"""

        user_prompt = f"""Observation: {observation}

Based on the above observation and the SOP provided in the system message, extract 3-5 actionable recommendations as exact quotes. Return ONLY the JSON array."""

        try:
            # Use structured prompts for better caching behavior
            # The system message with SOP text can be cached by Azure OpenAI
            response = await asyncio.wait_for(
                asyncio.to_thread(
                    self.client.chat.completions.create,
                    model=self.settings.azure_llm_deployment,
                    messages=[
                        {
                            "role": "system", 
                            "content": system_prompt
                        },
                        {
                            "role": "user", 
                            "content": user_prompt
                        }
                    ]
                    # Note: max_completion_tokens removed - causes issues with this model
                    # Prompt caching is automatic in Azure OpenAI when using similar system messages
                ),
                timeout=timeout
            )
            
            content = response.choices[0].message.content
            
            # Log cache usage if available (helps verify caching is working)
            if hasattr(response, 'usage') and hasattr(response.usage, 'prompt_tokens_details'):
                cached_tokens = getattr(response.usage.prompt_tokens_details, 'cached_tokens', 0)
                if cached_tokens > 0:
                    logger.info(f"Prompt cache hit: {cached_tokens} tokens reused")
            
            # Log the raw response for debugging
            if content is None or content.strip() == "":
                logger.error("LLM returned empty response")
                return None
            
            content = content.strip()
            logger.debug(f"LLM raw response (first 200 chars): {content[:200]}")
            
            # Try to parse JSON response
            import json
            
            # Remove markdown code blocks if present
            if content.startswith("```"):
                content = re.sub(r'^```json?\s*\n', '', content)
                content = re.sub(r'\n```\s*$', '', content)
            
            recommendations = json.loads(content)
            
            if not isinstance(recommendations, list):
                logger.error("LLM response is not a list")
                return None
            
            return recommendations
        
        except asyncio.TimeoutError:
            logger.warning(f"LLM generation timed out after {timeout}s")
            return None
        
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            logger.debug(f"Failed response content: {content if 'content' in locals() else 'N/A'}")
            return None
    
    async def generate_recommendations(
        self,
        observation: str,
        sop: SOPDocument,
        recommendation_id: str
    ) -> RecommendationResponse:
        """
        Generate recommendations with validated citations.
        
        Args:
            observation: Field observation text
            sop: SOP document
            recommendation_id: Unique ID for this recommendation
        
        Returns:
            RecommendationResponse with validated citations
        """
        fallback_used = False
        bullets: List[RecommendationBullet] = []
        citations: List[Citation] = []
        
        # Try LLM generation
        llm_results = await self._generate_with_llm(
            observation,
            sop,
            self.settings.recommendation_timeout
        )
        
        if llm_results:
            # Validate each recommendation
            for item in llm_results:
                try:
                    text = item.get('text', '').strip()
                    start = item.get('char_start', -1)
                    end = item.get('char_end', -1)
                    
                    if not text or start < 0 or end < 0:
                        continue
                    
                    # Validate citation
                    if self._validate_citation(sop.text, text, start, end):
                        bullets.append(RecommendationBullet(
                            text=text,
                            char_start=start,
                            char_end=end
                        ))
                    else:
                        # Try to find the text in the document
                        pos = sop.text.find(text)
                        if pos != -1:
                            actual_end = pos + len(text)
                            if self._validate_citation(sop.text, text, pos, actual_end):
                                bullets.append(RecommendationBullet(
                                    text=text,
                                    char_start=pos,
                                    char_end=actual_end
                                ))
                
                except Exception as e:
                    logger.warning(f"Failed to process LLM recommendation: {e}")
                    continue
        
        # Fallback if LLM failed or produced no valid results
        if len(bullets) < 3:
            logger.info("Using fallback: extracting sentences from SOP")
            bullets = self._extract_fallback_recommendations(sop.text, num_sentences=5)
            fallback_used = True
        
        # Create citations
        for i, bullet in enumerate(bullets):
            citations.append(Citation(
                bullet_index=i,
                quoted_text=bullet.text,
                source_char_range=[bullet.char_start, bullet.char_end],
                confidence="high" if not fallback_used else "medium"
            ))
        
        return RecommendationResponse(
            recommendation_id=recommendation_id,
            doc_id=sop.id,
            bullets=bullets,
            citations=citations,
            fallback_used=fallback_used,
            generated_at=datetime.utcnow().isoformat() + "Z"
        )


# Global recommender instance
recommender = Recommender()
