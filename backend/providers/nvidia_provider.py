"""
NVIDIA Model Provider - HTTP API Client with Connection Pooling
"""
import httpx
import structlog
from typing import Optional, Dict, Any, AsyncGenerator
from backend.config import settings, AgentModelConfig
import time

logger = structlog.get_logger()


class NVIDIAProvider:
    """
    NVIDIA API Provider with connection pooling, caching, and warm-up
    """
    
    BASE_URL = "https://integrate.api.nvidia.com/v1"
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or settings.NVIDIA_API_KEY
        if not self.api_key:
            raise ValueError("NVIDIA API key not configured")
        
        # Connection pooling - single reused client for ALL requests
        limits = httpx.Limits(
            max_connections=100,
            max_keepalive_connections=20,
            keepalive_expiry=300
        )
        
        self.client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            },
            timeout=settings.REQUEST_TIMEOUT,
            limits=limits
        )
        
        # Request cache
        self._cache: Dict[str, Any] = {}
        
        # Warm-up state (preload connections)
        self._warmed_up: set = set()
    
    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()
    
    async def warmup_model(self, model: str) -> bool:
        """
        Pre-warm a model connection with a minimal request.
        Call this at startup for all models you'll use.
        Returns True if successful.
        """
        if model in self._warmed_up:
            return True
        
        try:
            # Send tiny request to establish connection
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": "."}],
                "max_tokens": 1
            }
            
            response = await self.client.post(
                "/chat/completions",
                json=payload,
                timeout=10  # Short timeout for warmup
            )
            
            if response.status_code == 200:
                self._warmed_up.add(model)
                logger.info("Model warmed up", model=model)
                return True
            else:
                logger.warning("Model warmup failed", model=model, status=response.status_code)
                return False
                
        except Exception as e:
            logger.warning("Model warmup error", model=model, error=str(e))
            return False
    
    async def warmup_all_models(self, models: list) -> dict:
        """
        Warm up multiple models in parallel.
        Returns dict of {model: success_bool}
        """
        import asyncio
        results = {}
        
        tasks = [self.warmup_model(model) for model in models]
        success_list = await asyncio.gather(*tasks, return_exceptions=True)
        
        for model, result in zip(models, success_list):
            if isinstance(result, Exception):
                results[model] = False
            else:
                results[model] = result
        
        logger.info("Model warmup complete", results=results)
        return results
    
    def _get_cache_key(self, model: str, prompt: str, temperature: float) -> str:
        """Generate cache key for request"""
        return f"{model}:{hash(prompt)}:{temperature}"
    
    async def complete(
        self,
        model: str,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """
        Send completion request to NVIDIA API
        
        Args:
            model: Model name
            prompt: Input prompt
            temperature: Sampling temperature
            max_tokens: Max tokens to generate
            stream: Enable streaming
            use_cache: Use response caching
            
        Returns:
            Response dict with content, tokens, latency
        """
        start_time = time.time()
        cache_key = self._get_cache_key(model, prompt, temperature)
        
        # Check cache
        if use_cache and cache_key in self._cache:
            logger.debug("Cache hit", model=model)
            cached = self._cache[cache_key]
            cached["cached"] = True
            return cached
        
        payload = {
            "model": model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": temperature,
            "stream": stream
        }
        
        if max_tokens:
            payload["max_tokens"] = max_tokens
        
        try:
            response = await self.client.post(
                "/chat/completions",
                json=payload
            )
            response.raise_for_status()
            data = response.json()
            
            latency = time.time() - start_time
            
            result = {
                "content": data["choices"][0]["message"]["content"],
                "tokens": {
                    "prompt": data["usage"]["prompt_tokens"],
                    "completion": data["usage"]["completion_tokens"],
                    "total": data["usage"]["total_tokens"]
                },
                "latency_ms": round(latency * 1000, 2),
                "model": model,
                "cached": False
            }
            
            # Cache result
            if use_cache:
                self._cache[cache_key] = result
            
            logger.info(
                "Completion",
                model=model,
                latency_ms=result["latency_ms"],
                tokens=result["tokens"]["total"]
            )
            
            return result
            
        except httpx.HTTPError as e:
            logger.error("NVIDIA API error", error=str(e), status=getattr(e, 'response', None) and getattr(e.response, 'status_code', None))
            raise
        except Exception as e:
            logger.error("Unexpected error in completion", error=str(e))
            raise
    
    async def stream_complete(
        self,
        model: str,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None
    ) -> AsyncGenerator[str, None]:
        """
        Streaming completion - yields tokens as they arrive
        
        Args:
            model: Model name
            prompt: Input prompt
            temperature: Sampling temperature
            max_tokens: Max tokens to generate
            
        Yields:
            Content chunks
        """
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True
        }
        
        async with self.client.stream(
            "POST",
            "/chat/completions",
            json=payload
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    if data.strip():
                        import json
                        try:
                            chunk = json.loads(data)
                            content = chunk["choices"][0]["delta"].get("content", "")
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            continue


# Provider registry
PROVIDERS = {
    "nvidia": NVIDIAProvider
}


def get_provider(provider_name: str) -> NVIDIAProvider:
    """Get provider instance"""
    if provider_name != "nvidia":
        raise ValueError(f"Unsupported provider: {provider_name}")
    return NVIDIAProvider()