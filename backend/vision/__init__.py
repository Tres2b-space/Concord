"""
Concord Vision System - Image Analysis
Analyze images via base64 encoding and vision-capable APIs.
Supports local files, URLs, and data URLs.
"""
import structlog
import base64
from pathlib import Path
from typing import Dict, Optional, Union
import httpx

logger = structlog.get_logger()


class ConcordVision:
    """
    Image analysis system for Concord.
    Analyzes images using vision-capable LLM APIs.
    """
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key
        self.client = httpx.AsyncClient(
            timeout=60.0,
            headers={
                "Authorization": f"Bearer {api_key}" if api_key else "",
                "Content-Type": "application/json"
            }
        )
    
    async def close(self):
        """Cleanup"""
        await self.client.aclose()
    
    async def analyze_image(
        self,
        image_url: str,
        question: str = "What is in this image?"
    ) -> Dict:
        """
        Analyze an image and return insights.
        
        Args:
            image_url: Local path, HTTP URL, or data URL
            question: Specific question about the image
            
        Returns:
            {
                "description": "...",
                "objects": [...],
                "text": "...",  # OCR if applicable
                "answer": "..."  # Answer to specific question
            }
        """
        logger.info("Analyzing image", url=image_url, question=question)
        
        try:
            # Convert image to base64
            base64_image = await self._encode_image(image_url)
            
            # Build vision API request
            # Using NVIDIA API with vision-capable model
            payload = {
                "model": "meta/llama-3.2-90b-vision-instruct",
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": question
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
                "max_tokens": 1024
            }
            
            response = await self.client.post(
                "https://integrate.api.nvidia.com/v1/chat/completions",
                json=payload
            )
            response.raise_for_status()
            
            result = response.json()
            
            # Parse response
            content = result["choices"][0]["message"]["content"]
            
            return {
                "success": True,
                "description": content,
                "answer": content,
                "model": "meta/llama-3.2-90b-vision-instruct",
                "tokens": result.get("usage", {})
            }
            
        except Exception as e:
            logger.error("Vision analysis failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "description": f"Failed to analyze image: {str(e)}"
            }
    
    async def _encode_image(self, image_source: str) -> str:
        """
        Convert image to base64 string.
        
        Supports:
        - Local file paths
        - HTTP/HTTPS URLs
        - Data URLs (already base64)
        """
        # Check if data URL
        if image_source.startswith("data:"):
            # Extract base64 part
            return image_source.split(",")[1]
        
        # Check if HTTP URL
        if image_source.startswith(("http://", "https://")):
            response = await self.client.get(image_source)
            response.raise_for_status()
            return base64.b64encode(response.content).decode("utf-8")
        
        # Assume local file path
        path = Path(image_source)
        if not path.exists():
            raise FileNotFoundError(f"Image not found: {image_source}")
        
        # Read and encode
        with open(path, "rb") as f:
            image_data = f.read()
        
        return base64.b64encode(image_data).decode("utf-8")
    
    async def extract_text(self, image_url: str) -> Dict:
        """
        Extract text from image (OCR).
        
        Args:
            image_url: Image to process
            
        Returns:
            {"text": "...", "confidence": 0.95, "language": "en"}
        """
        logger.info("Extracting text from image", url=image_url)
        
        question = "Extract all text from this image. Return only the text, nothing else."
        result = await self.analyze_image(image_url, question)
        
        if result.get("success"):
            return {
                "success": True,
                "text": result["answer"],
                "confidence": 0.9,  # Estimated
                "language": "en"  # Could detect
            }
        else:
            return result
    
    async def analyze_code_screenshot(self, image_url: str) -> Dict:
        """
        Analyze a code screenshot and return:
        - Transcribed code
        - Language detection
        - Quality assessment
        """
        logger.info("Analyzing code screenshot", url=image_url)
        
        question = """Analyze this code screenshot:
1. Transcribe the code exactly as shown
2. Identify the programming language
3. Note any issues or improvements

Format as JSON with keys: code, language, issues"""
        
        result = await self.analyze_image(image_url, question)
        
        if result.get("success"):
            return {
                "success": True,
                "analysis": result["answer"],
                "type": "code_screenshot"
            }
        else:
            return result
    
    async def analyze_chart(self, image_url: str) -> Dict:
        """
        Analyze charts, graphs, and data visualizations.
        Extract data points and trends.
        """
        logger.info("Analyzing chart", url=image_url)
        
        question = """Analyze this chart/graph:
1. What type of visualization is this?
2. What are the axes and their ranges?
3. What are the key data points?
4. What trends or patterns are visible?
5. What is the main insight?

Provide a structured analysis."""
        
        result = await self.analyze_image(image_url, question)
        
        if result.get("success"):
            return {
                "success": True,
                "analysis": result["answer"],
                "type": "chart"
            }
        else:
            return result


# Global instance
vision_system = ConcordVision()


def get_vision(api_key: str = None) -> ConcordVision:
    """Get vision system instance"""
    if api_key:
        return ConcordVision(api_key)
    return vision_system