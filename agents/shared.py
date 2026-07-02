"""Shared components: NewsContext and LLMClient for all agents."""

from dataclasses import dataclass, field
from typing import List, Dict, Any
from datetime import datetime
import os
import time
import requests


@dataclass
class NewsContext:
    """Shared context passed between all agents."""
    api_keys: Dict[str, str]
    default_provider: str
    sources: List[Dict[str, str]] = field(default_factory=lambda: [
        {"name": "Aviation Week", "url": "https://aviationweek.com/rss", "type": "rss"},
        {"name": "FlightGlobal", "url": "https://www.flightglobal.com/rss", "type": "rss"},
        {"name": "Simple Flying", "url": "https://simpleflying.com/feed", "type": "rss"}
    ])

    articles: List[Dict[str, Any]] = field(default_factory=list)
    analysis: Dict[str, Any] = field(default_factory=dict)
    newsletter: str = ""
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())


class LLMClient:
    """Multi-provider LLM client with automatic fallback."""

    def __init__(self, api_keys: Dict[str, str], default_provider: str = "openai"):
        self.api_keys = api_keys
        self.default_provider = default_provider
        
        self.api_endpoints = {
            "openai": "https://api.openai.com/v1/chat/completions",
            "anthropic": "https://api.anthropic.com/v1/messages",
            "cohere": "https://api.cohere.ai/v1/chat",
            "gemini": "https://generativelanguage.googleapis.com/v1beta/models",
            "groq": "https://api.groq.com/openai/v1/chat/completions"
        }
        
        self.models = {
            "openai": "gpt-4-turbo-preview",
            "anthropic": "claude-3-5-sonnet-20241022",
            "cohere": "command-r-plus",
            "gemini": "gemini-1.5-pro",
            "groq": "llama-3.3-70b-versatile"
        }
    
    def _call_openai(self, system_prompt: str, user_prompt: str, temperature: float, api_key: str) -> str:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": self.models["openai"],
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": temperature
        }
        response = requests.post(self.api_endpoints["openai"], headers=headers, json=data, timeout=60)
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        else:
            raise Exception(f"OpenAI API Error {response.status_code}: {response.text}")

    def call(self, system_prompt: str, user_prompt: str, temperature: float = 0.3, provider: str = None, _retries: int = 3) -> str:
        """Call LLM with automatic fallback on error and exponential backoff on rate limits."""
        provider = provider or self.default_provider
        
        if provider not in self.api_keys:
            raise ValueError(f"Provider '{provider}' not configured. Available: {list(self.api_keys.keys())}")
        
        api_key = self.api_keys[provider]
        
        for attempt in range(_retries):
            try:
                if provider == "openai":
                    return self._call_openai(system_prompt, user_prompt, temperature, api_key)
                elif provider == "anthropic":
                    return self._call_anthropic(system_prompt, user_prompt, temperature, api_key)
                elif provider == "cohere":
                    return self._call_cohere(system_prompt, user_prompt, temperature, api_key)
                elif provider == "gemini":
                    return self._call_gemini(system_prompt, user_prompt, temperature, api_key)
                elif provider == "groq":
                    return self._call_groq(system_prompt, user_prompt, temperature, api_key)
                else:
                    raise ValueError(f"Unsupported provider: {provider}")
            except Exception as e:
                err_str = str(e)
                is_rate_limit = "429" in err_str or "503" in err_str or "rate limit" in err_str.lower()
                if is_rate_limit and attempt < _retries - 1:
                    wait = 2 ** (attempt + 1)  # 2s, 4s, 8s
                    print(f"⏳ Rate limit on {provider} (attempt {attempt+1}/{_retries}), retrying in {wait}s...")
                    time.sleep(wait)
                    continue
                print(f"⚠️ Error with {provider}: {e}")
                # Prefer Groq as immediate fallback when OpenAI fails
                if provider == "openai" and "groq" in self.api_keys:
                    print("🔄 OpenAI failed — trying groq")
                    return self.call(system_prompt, user_prompt, temperature, "groq")
                # Try fallback to another provider
                if len(self.api_keys) > 1:
                    fallback = next((p for p in self.api_keys.keys() if p != provider), None)
                    if fallback:
                        print(f"🔄 Falling back to {fallback}")
                        return self.call(system_prompt, user_prompt, temperature, fallback)
                raise
    

    def _call_anthropic(self, system_prompt: str, user_prompt: str, temperature: float, api_key: str) -> str:
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }
        data = {
            "model": self.models["anthropic"],
            "max_tokens": 4096,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
            "temperature": temperature
        }
        response = requests.post(self.api_endpoints["anthropic"], headers=headers, json=data, timeout=60)
        if response.status_code == 200:
            return response.json()["content"][0]["text"]
        else:
            raise Exception(f"Anthropic API Error {response.status_code}: {response.text}")
    
    def _call_cohere(self, system_prompt: str, user_prompt: str, temperature: float, api_key: str) -> str:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": self.models["cohere"],
            "message": user_prompt,
            "preamble": system_prompt,
            "temperature": temperature
        }
        response = requests.post(self.api_endpoints["cohere"], headers=headers, json=data, timeout=60)
        if response.status_code == 200:
            return response.json()["text"]
        else:
            raise Exception(f"Cohere API Error {response.status_code}: {response.text}")
    
    def _call_gemini(self, system_prompt: str, user_prompt: str, temperature: float, api_key: str) -> str:
        model = self.models["gemini"]
        url = f"{self.api_endpoints['gemini']}/{model}:generateContent?key={api_key}"
        headers = {"Content-Type": "application/json"}
        combined_prompt = f"{system_prompt}\n\n{user_prompt}"
        data = {
            "contents": [{"parts": [{"text": combined_prompt}]}],
            "generationConfig": {"temperature": temperature}
        }
        response = requests.post(url, headers=headers, json=data, timeout=60)
        if response.status_code == 200:
            return response.json()["candidates"][0]["content"]["parts"][0]["text"]
        else:
            raise Exception(f"Gemini API Error {response.status_code}: {response.text}")
    
    def _call_groq(self, system_prompt: str, user_prompt: str, temperature: float, api_key: str) -> str:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": self.models["groq"],
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": temperature
        }
        response = requests.post(self.api_endpoints["groq"], headers=headers, json=data, timeout=60)
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        else:
            raise Exception(f"Groq API Error {response.status_code}: {response.text}")