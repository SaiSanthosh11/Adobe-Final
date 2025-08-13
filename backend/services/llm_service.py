"""
LLM Service for AI-powered insights
Supports multiple providers: Gemini, OpenAI, Azure OpenAI
"""

import google.generativeai as genai
import openai
from typing import List, Dict, Any, Optional
import logging
import asyncio
from config import settings

logger = logging.getLogger(__name__)

class LLMService:
    """LLM service for generating insights and AI features"""
    
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the appropriate LLM client"""
        if self.provider == "gemini":
            if settings.GEMINI_API_KEY:
                genai.configure(api_key=settings.GEMINI_API_KEY)
                self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
            else:
                logger.warning("Gemini API key not configured")
                
        elif self.provider == "openai":
            if settings.OPENAI_API_KEY:
                openai.api_key = settings.OPENAI_API_KEY
            else:
                logger.warning("OpenAI API key not configured")
                
        elif self.provider == "azure":
            if settings.AZURE_OPENAI_KEY:
                openai.api_type = "azure"
                openai.api_key = settings.AZURE_OPENAI_KEY
                openai.api_base = settings.AZURE_OPENAI_BASE
                openai.api_version = settings.AZURE_OPENAI_VERSION
            else:
                logger.warning("Azure OpenAI credentials not configured")
    
    async def generate_insights(
        self, 
        content: str, 
        insight_types: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Generate AI insights for content"""
        if not insight_types:
            insight_types = ["key_insight", "did_you_know", "contradiction"]
        
        insights = []
        
        for insight_type in insight_types:
            try:
                insight = await self._generate_single_insight(content, insight_type)
                if insight:
                    insights.append({
                        "type": insight_type,
                        "content": insight,
                        "confidence_score": 0.8  # Placeholder
                    })
            except Exception as e:
                logger.error(f"Error generating {insight_type} insight: {e}")
        
        return insights
    
    async def _generate_single_insight(self, content: str, insight_type: str) -> Optional[str]:
        """Generate a single insight of specified type"""
        prompts = {
            "key_insight": f"What is the key insight from this text? Provide a concise, valuable takeaway:\n\n{content}",
            "did_you_know": f"Generate an interesting 'Did you know?' fact based on this content:\n\n{content}",
            "contradiction": f"Are there any contradictions or conflicting viewpoints in this text? If so, explain:\n\n{content}",
            "inspiration": f"What inspiring or motivational insight can be drawn from this content:\n\n{content}"
        }
        
        prompt = prompts.get(insight_type, prompts["key_insight"])
        
        try:
            if self.provider == "gemini":
                response = await self._call_gemini(prompt)
            elif self.provider in ["openai", "azure"]:
                response = await self._call_openai(prompt)
            else:
                return None
            
            return response.strip() if response else None
            
        except Exception as e:
            logger.error(f"Error calling LLM for {insight_type}: {e}")
            return None
    
    async def _call_gemini(self, prompt: str) -> Optional[str]:
        """Call Gemini API"""
        try:
            response = await asyncio.to_thread(
                self.model.generate_content, prompt
            )
            return response.text
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            return None
    
    async def _call_openai(self, prompt: str) -> Optional[str]:
        """Call OpenAI API"""
        try:
            response = await asyncio.to_thread(
                openai.ChatCompletion.create,
                model=settings.OPENAI_MODEL if self.provider == "openai" else settings.AZURE_DEPLOYMENT_NAME,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
                temperature=0.7
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return None
    
    async def generate_podcast_script(
        self, 
        content: str, 
        title: str = None
    ) -> Optional[str]:
        """Generate podcast script for content"""
        prompt = f"""
        Create a 2-3 minute podcast script for the following content. 
        Make it engaging, conversational, and informative.
        Title: {title or 'Document Overview'}
        
        Content:
        {content}
        
        Format the script with natural speech patterns and pauses.
        """
        
        try:
            if self.provider == "gemini":
                response = await self._call_gemini(prompt)
            elif self.provider in ["openai", "azure"]:
                response = await self._call_openai(prompt)
            else:
                return None
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating podcast script: {e}")
            return None
    
    async def answer_voice_query(
        self, 
        query: str, 
        context: str = None
    ) -> Optional[str]:
        """Answer a voice query with context"""
        prompt = f"Answer this question concisely and clearly:\n\nQuestion: {query}"
        
        if context:
            prompt += f"\n\nContext:\n{context}"
        
        try:
            if self.provider == "gemini":
                response = await self._call_gemini(prompt)
            elif self.provider in ["openai", "azure"]:
                response = await self._call_openai(prompt)
            else:
                return None
            
            return response
            
        except Exception as e:
            logger.error(f"Error answering voice query: {e}")
            return None
