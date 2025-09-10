# app/api/v1/ai_status.py
import asyncio
from fastapi import APIRouter
from typing import Dict, Any
import os

from openai import AsyncOpenAI
import google.generativeai as genai
from groq import AsyncGroq
from mistralai import Mistral
import httpx
from huggingface_hub import InferenceClient

router = APIRouter()

OPENAI_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_KEY = os.getenv("GOOGLE_API_KEY")
GROQ_KEY = os.getenv("GROQ_API_KEY")
MISTRAL_KEY = os.getenv("MISTRAL_API_KEY")
CEREBRAS_KEY = os.getenv("CEREBRAS_API_KEY")
DEEPSEEK_KEY = os.getenv("DEEPSEEK_API_KEY")
HUGGINGFACE_KEY = os.getenv("HUGGINGFACEHUB_API_TOKEN")

openai_client = AsyncOpenAI(api_key=OPENAI_KEY)
groq_client = AsyncGroq(api_key=GROQ_KEY)
mistral_client = Mistral(api_key=MISTRAL_KEY)
huggingface_client = InferenceClient(api_key=HUGGINGFACE_KEY)

# Gemini setup
genai.configure(api_key=GEMINI_KEY)

async def check_openai():
    try:
        models = await openai_client.models.list()
        return {"status": "ok", "models_count": len(models.data)}
    except Exception as e:
        return {"status": "error", "error": str(e)}

async def check_gemini():
    try:
        # Simple lightweight model list
        model_list = [m.name for m in genai.list_models()]
        return {"status": "ok", "models_count": len(model_list)}
    except Exception as e:
        return {"status": "error", "error": str(e)}

async def check_groq():
    try:
        models = await groq_client.models.list()
        return {"status": "ok", "models_count": len(models.data)}
    except Exception as e:
        return {"status": "error", "error": str(e)}

async def check_cerebras():
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.get(
                "https://api.cerebras.ai/v1/models",
                headers={"Authorization": f"Bearer {CEREBRAS_KEY}"}
            )
            if r.status_code == 200:
                return {"status": "ok", "models_count": len(r.json().get("data", []))}
            else:
                return {"status": "error", "error": r.text}
    except Exception as e:
        return {"status": "error", "error": str(e)}

async def check_mistral():
    try:
        models = mistral_client.models.list()
        return {"status": "ok", "models_count": len(models.data)}
    except Exception as e:
        return {"status": "error", "error": str(e)}

async def check_deepseek():
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            # Check DeepSeek API models endpoint
            response = await client.get(
                "https://api.deepseek.com/v1/models",
                headers={"Authorization": f"Bearer {DEEPSEEK_KEY}"}
            )
            
            if response.status_code == 200:
                models_data = response.json()
                # Look for DeepSeek V3 model specifically
                models = models_data.get("data", [])
                v3_models = [m for m in models if "deepseek-chat" in m.get("id", "").lower()]
                
                if v3_models:
                    return {"status": "ok", "models_count": len(models), "v3_available": True}
                else:
                    return {"status": "ok", "models_count": len(models), "v3_available": False}
            else:
                return {"status": "error", "error": f"HTTP {response.status_code}: {response.text}"}
                
    except Exception as e:
        return {"status": "error", "error": str(e)}

async def check_huggingface():
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            # Check if the specific Mixtral model is available
            model_url = "https://api-inference.huggingface.co/models/mistralai/Mixtral-8x7B-Instruct-v0.1"
            headers = {"Authorization": f"Bearer {HUGGINGFACE_KEY}"}
            
            # Send a simple test request to check model availability
            test_payload = {
                "inputs": "Hello",
                "parameters": {"max_new_tokens": 1, "temperature": 0.1}
            }
            
            response = await client.post(
                model_url,
                json=test_payload,
                headers=headers
            )
            
            if response.status_code == 200:
                return {"status": "ok", "model": "mistralai/Mixtral-8x7B-Instruct-v0.1"}
            elif response.status_code == 503:
                # Model is loading
                return {"status": "loading", "model": "mistralai/Mixtral-8x7B-Instruct-v0.1"}
            else:
                return {"status": "error", "error": f"HTTP {response.status_code}: {response.text}"}
                
    except Exception as e:
        return {"status": "error", "error": str(e)}

@router.get("/models-status")
async def models_status() -> Dict[str, Any]:
    checks = {
        "openai": asyncio.create_task(asyncio.wait_for(check_openai(), timeout=5)),
        "gemini": asyncio.create_task(asyncio.wait_for(check_gemini(), timeout=5)),
        "groq": asyncio.create_task(asyncio.wait_for(check_groq(), timeout=5)),
        "cerebras": asyncio.create_task(asyncio.wait_for(check_cerebras(), timeout=5)),
        "mistral": asyncio.create_task(asyncio.wait_for(check_mistral(), timeout=5)),
        "huggingface": asyncio.create_task(asyncio.wait_for(check_huggingface(), timeout=10)),
        "deepseek": asyncio.create_task(asyncio.wait_for(check_deepseek(), timeout=10)),
    }

    results = {}
    for name, task in checks.items():
        try:
            results[name] = await task
        except asyncio.TimeoutError:
            results[name] = {"status": "error", "error": "timeout"}
        except Exception as e:
            results[name] = {"status": "error", "error": str(e)}

    return results

@router.get("/status")
async def status() -> Dict[str, Any]:
    """
    Check the status of all AI models.
    Returns a dictionary with model names as keys and their status.
    """
    return await models_status()