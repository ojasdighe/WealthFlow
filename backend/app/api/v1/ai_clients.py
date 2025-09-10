# app/api/v1/ai_clients.py
import os
import json
import logging
import asyncio
import httpx
from datetime import datetime
from typing import Dict, Any, Optional
from huggingface_hub import InferenceClient
# ---- Load environment variables ----
from dotenv import load_dotenv
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

# ---- Import SDK clients ----
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("OpenAI package not available")

try:
    import google.generativeai as genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
    logger.warning("Google Generative AI package not available")

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False
    logger.warning("Anthropic package not available")

try:
    from mistralai import Mistral
    MISTRAL_AVAILABLE = True
except ImportError:
    MISTRAL_AVAILABLE = False
    logger.warning("Mistral package not available")

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    logger.warning("Groq package not available")

# API Keys
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_KEY = os.getenv("GOOGLE_API_KEY") 
CLAUDE_KEY = os.getenv("ANTHROPIC_API_KEY")
MISTRAL_KEY = os.getenv("MISTRAL_API_KEY")
DEEPSEEK_KEY = os.getenv("DEEPSEEK_API_KEY")
GROQ_KEY = os.getenv("GROQ_API_KEY")
HUGGINGFACE_KEY = os.getenv("HUGGINGFACEHUB_API_TOKEN")

# Initialize clients
openai_client = OpenAI(api_key=OPENAI_KEY) if OPENAI_AVAILABLE and OPENAI_KEY else None
if GENAI_AVAILABLE and GEMINI_KEY:
    genai.configure(api_key=GEMINI_KEY)
    gemini_model = genai.GenerativeModel("gemini-2.5-flash")
else:
    gemini_model = None

claude_client = anthropic.Anthropic(api_key=CLAUDE_KEY) if ANTHROPIC_AVAILABLE and CLAUDE_KEY else None
mistral_client = Mistral(api_key=MISTRAL_KEY) if MISTRAL_AVAILABLE and MISTRAL_KEY else None
groq_client = Groq(api_key=GROQ_KEY) if GROQ_AVAILABLE and GROQ_KEY else None
huggingface_client = InferenceClient(api_key=HUGGINGFACE_KEY) if HUGGINGFACE_KEY else None

# Base URLs for HTTP-based APIs
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
HUGGINGFACE_BASE_URL = "https://api-inference.huggingface.co/models/mistralai/Mixtral-8x7B-Instruct-v0.1"

# ---- JSON Serialization Helper ----
def json_serializer(obj):
    """JSON serializer for objects not serializable by default json code"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif hasattr(obj, 'isoformat'):
        return obj.isoformat()
    elif hasattr(obj, '__dict__'):
        return obj.__dict__
    return str(obj)

def safe_json_dumps(data: Any) -> str:
    """Safely convert data to JSON string with datetime handling."""
    try:
        return json.dumps(data, default=json_serializer, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"JSON serialization failed: {str(e)}")
        # Fallback: convert to string representation
        return str(data)

def clean_context_for_serialization(context: Dict[str, Any]) -> Dict[str, Any]:
    """Clean context dictionary to make it JSON serializable."""
    def clean_value(value):
        if isinstance(value, datetime):
            return value.isoformat()
        elif isinstance(value, dict):
            return {k: clean_value(v) for k, v in value.items()}
        elif isinstance(value, list):
            return [clean_value(item) for item in value]
        elif hasattr(value, 'isoformat'):
            return value.isoformat()
        elif hasattr(value, '__dict__'):
            return clean_value(value.__dict__)
        else:
            return value
    
    return clean_value(context)

# ---- Helper functions ----
def safe_parse_json(text: str) -> Dict[str, Any]:
    """Parse JSON safely with fallback."""
    if not isinstance(text, str):
        return {"error": "Response is not a string", "raw_response": str(text)}
    
    # Clean up common JSON formatting issues
    text = text.strip()
    if text.startswith('```json'):
        text = text[7:]
    if text.endswith('```'):
        text = text[:-3]
    text = text.strip()
    
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
        else:
            return {"error": "Parsed result is not a dictionary", "raw_response": text}
    except json.JSONDecodeError as e:
        logger.warning(f"JSON parsing failed: {str(e)}")
        
        # Try to extract JSON from text using basic heuristics
        try:
            start_idx = text.find('{')
            end_idx = text.rfind('}')
            if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                json_text = text[start_idx:end_idx+1]
                return json.loads(json_text)
        except:
            pass
        
        return {"error": f"Invalid JSON: {str(e)}", "raw_response": text}

def format_mixtral_prompt(messages: list) -> str:
    """Format messages for Mixtral instruction format."""
    formatted_parts = []
    
    for message in messages:
        role = message.get("role", "")
        content = message.get("content", "")
        
        if role == "system":
            formatted_parts.append(f"<s>[INST] {content} [/INST]")
        elif role == "user":
            if formatted_parts:
                formatted_parts.append(f"[INST] {content} [/INST]")
            else:
                formatted_parts.append(f"<s>[INST] {content} [/INST]")
        elif role == "assistant":
            formatted_parts.append(f"{content}</s>")
    
    return " ".join(formatted_parts)

def create_indian_market_prompt(context: Dict[str, Any], base_prompt: str) -> str:
    """Create a comprehensive prompt with Indian market context."""
    # Clean context to ensure JSON serialization works
    cleaned_context = clean_context_for_serialization(context)
    market_data = safe_json_dumps(cleaned_context)
    
    return f"""
{base_prompt}

CURRENT INDIAN MARKET CONTEXT:
{market_data}

IMPORTANT INSTRUCTIONS:
1. Focus specifically on the Indian market (NSE, BSE, Indian sectors)
2. Consider Indian retail investor preferences and constraints
3. Include tax-efficient investment options (ELSS, PPF, NPS, etc.)
4. Consider Indian regulatory environment (SEBI regulations, FPI limits, etc.)
5. Address currency risks for international investments
6. Include SIP recommendations for mutual funds
7. Consider Indian economic indicators (inflation, repo rates, GDP growth)
8. Address sectoral opportunities specific to India (IT services, pharmaceuticals, banking, etc.)

Your response MUST be valid JSON only, no additional text.

REQUIRED JSON STRUCTURE:
{{
    "market_outlook": "string",
    "recommendations": [
        {{
            "title": "string",
            "detail": "string", 
            "impact": "high|medium|low",
            "confidence": 0-100,
            "sector": "string",
            "timeframe": "short_term|medium_term|long_term",
            "risk_level": "high|medium|low"
        }}
    ],
    "risks": [
        {{
            "title": "string",
            "reason": "string",
            "impact": "high|medium|low",
            "probability": "high|medium|low", 
            "mitigation": "string"
        }}
    ],
    "opportunities": [
        {{
            "theme": "string",
            "sentiment": "Positive|Negative|Neutral",
            "tip": "string",
            "potential_returns": "string",
            "entry_strategy": "string"
        }}
    ],
    "sector_insights": [
        {{
            "sector": "string",
            "outlook": "Positive|Negative|Neutral",
            "key_stocks": ["string"],
            "rationale": "string"
        }}
    ]
}}
"""

# ---- OpenAI Implementation ----
async def call_openai(context: Dict[str, Any], prompt: str, status_only: bool = False) -> Dict[str, Any]:
    """Call OpenAI GPT-4 for market insights."""
    if status_only:
        return {
            "model": "gpt-3.5-turbo",
            "status": "active" if (OPENAI_AVAILABLE and openai_client and OPENAI_KEY) else "inactive",
            "available": bool(OPENAI_AVAILABLE and openai_client and OPENAI_KEY),
            "api_key_present": bool(OPENAI_KEY)
        }
    
    if not (OPENAI_AVAILABLE and openai_client):
        return {"error": "OpenAI client not available or not configured"}
    
    try:
        full_prompt = create_indian_market_prompt(context, prompt)
        
        response = openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system", 
                    "content": "You are an expert Indian market strategist and financial advisor specializing in retail investor guidance. You have deep knowledge of NSE, BSE, Indian sectors, tax laws, and regulatory environment. Always provide actionable, specific advice for Indian retail investors."
                },
                {
                    "role": "user", 
                    "content": full_prompt
                }
            ],
            temperature=0.3,
            max_tokens=2000,
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        return safe_parse_json(content)
        
    except Exception as e:
        logger.error(f"OpenAI call failed: {str(e)}")
        return {"error": f"OpenAI API error: {str(e)}"}

# ---- Gemini Implementation ----
async def call_gemini(context: Dict[str, Any], prompt: str, status_only: bool = False) -> Dict[str, Any]:
    """Call Google Gemini for market insights."""
    if status_only:
        return {
            "model": "gemini-2.5-flash",
            "status": "active" if (GENAI_AVAILABLE and gemini_model and GEMINI_KEY) else "inactive",
            "available": bool(GENAI_AVAILABLE and gemini_model and GEMINI_KEY),
            "api_key_present": bool(GEMINI_KEY)
        }
    
    if not (GENAI_AVAILABLE and gemini_model):
        return {"error": "Gemini client not available or not configured"}
    
    try:
        full_prompt = create_indian_market_prompt(context, prompt)
        
        # Add JSON formatting instruction for Gemini
        full_prompt += "\n\nIMPORTANT: Return only valid JSON format. Do not include any text before or after the JSON object."
        
        response = gemini_model.generate_content(
            full_prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.3,
                max_output_tokens=2000,
            )
        )
        
        if response.text:
            return safe_parse_json(response.text)
        else:
            return {"error": "Empty response from Gemini"}
            
    except Exception as e:
        logger.error(f"Gemini call failed: {str(e)}")
        return {"error": f"Gemini API error: {str(e)}"}

# ---- Claude Implementation ----
async def call_claude(context: Dict[str, Any], prompt: str, status_only: bool = False) -> Dict[str, Any]:
    """Call Anthropic Claude for market insights."""
    if status_only:
        return {
            "model": "claude-3-5-sonnet",
            "status": "active" if (ANTHROPIC_AVAILABLE and claude_client and CLAUDE_KEY) else "inactive", 
            "available": bool(ANTHROPIC_AVAILABLE and claude_client and CLAUDE_KEY),
            "api_key_present": bool(CLAUDE_KEY)
        }
    
    if not (ANTHROPIC_AVAILABLE and claude_client):
        return {"error": "Claude client not available or not configured"}
    
    try:
        full_prompt = create_indian_market_prompt(context, prompt)
        
        response = claude_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=2000,
            temperature=0.3,
            system="You are an expert Indian market strategist. You specialize in providing actionable investment advice for Indian retail investors. Always respond with valid JSON format only.",
            messages=[
                {
                    "role": "user", 
                    "content": full_prompt
                }
            ]
        )
        
        content = response.content[0].text
        return safe_parse_json(content)
        
    except Exception as e:
        logger.error(f"Claude call failed: {str(e)}")
        return {"error": f"Claude API error: {str(e)}"}

# ---- Mistral Implementation ----
async def call_mistral(context: Dict[str, Any], prompt: str, status_only: bool = False) -> Dict[str, Any]:
    """Call Mistral AI for market insights."""
    if status_only:
        return {
            "model": "mistral-large-latest",
            "status": "active" if (MISTRAL_AVAILABLE and mistral_client and MISTRAL_KEY) else "inactive",
            "available": bool(MISTRAL_AVAILABLE and mistral_client and MISTRAL_KEY),
            "api_key_present": bool(MISTRAL_KEY)
        }
    
    if not (MISTRAL_AVAILABLE and mistral_client):
        return {"error": "Mistral client not available or not configured"}
    
    try:
        full_prompt = create_indian_market_prompt(context, prompt)
        
        response = mistral_client.chat.complete(
            model="mistral-large-latest",
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert Indian financial market analyst. Provide insights specifically for Indian retail investors. Always respond in valid JSON format only."
                },
                {
                    "role": "user",
                    "content": full_prompt
                }
            ],
            temperature=0.3,
            max_tokens=2000
        )
        
        content = response.choices[0].message.content
        return safe_parse_json(content)
        
    except Exception as e:
        logger.error(f"Mistral call failed: {str(e)}")
        return {"error": f"Mistral API error: {str(e)}"}

# ---- HuggingFace Mixtral Implementation ----
async def call_huggingface_mixtral(context: Dict[str, Any], prompt: str, status_only: bool = False) -> Dict[str, Any]:
    """Call HuggingFace Mixtral-8x7B-Instruct-v0.1 for market insights."""
    if status_only:
        return {
            "model": "mixtral-8x7b-instruct",
            "status": "active" if HUGGINGFACE_KEY else "inactive",
            "available": bool(HUGGINGFACE_KEY),
            "api_key_present": bool(HUGGINGFACE_KEY),
            "provider": "huggingface"
        }
    
    if not HUGGINGFACE_KEY:
        return {"error": "HuggingFace API key not configured"}
    
    try:
        full_prompt = create_indian_market_prompt(context, prompt)
        
        # Format messages for Mixtral instruction format
        messages = [
            {
                "role": "system",
                "content": "You are an expert Indian market strategist and financial advisor specializing in retail investor guidance. You have deep knowledge of NSE, BSE, Indian sectors, tax laws, and regulatory environment. Always provide actionable, specific advice for Indian retail investors. Respond ONLY in valid JSON format."
            },
            {
                "role": "user",
                "content": full_prompt
            }
        ]
        
        formatted_prompt = format_mixtral_prompt(messages)
        
        payload = {
            "inputs": formatted_prompt,
            "parameters": {
                "max_new_tokens": 2048,
                "temperature": 0.3,
                "top_p": 0.9,
                "do_sample": True,
                "return_full_text": False,
                "stop": ["</s>", "[/INST]"]
            },
            "options": {
                "wait_for_model": True,
                "use_cache": False
            }
        }
        
        headers = {
            "Authorization": f"Bearer {HUGGINGFACE_KEY}",
            "Content-Type": "application/json",
            "User-Agent": "AI-Market-Analysis/1.0"
        }
        
        async with httpx.AsyncClient(timeout=35.0) as client:
            response = await client.post(HUGGINGFACE_BASE_URL, json=payload, headers=headers)
            
            if response.status_code == 503:
                # Model is loading
                return {"error": "HuggingFace model is loading, please try again in a few moments"}
            elif response.status_code == 429:
                return {"error": "HuggingFace API rate limit exceeded"}
            elif response.status_code != 200:
                error_detail = f"HTTP {response.status_code}"
                try:
                    error_data = response.json()
                    if "error" in error_data:
                        error_detail += f": {error_data['error']}"
                    else:
                        error_detail += f": {error_data}"
                except:
                    error_detail += f": {response.text[:200]}"
                return {"error": f"HuggingFace API error: {error_detail}"}
            
            # Parse response
            try:
                response_data = response.json()
                
                # HuggingFace returns a list with generated text
                if isinstance(response_data, list) and len(response_data) > 0:
                    generated_text = response_data[0].get("generated_text", "")
                    if generated_text:
                        return safe_parse_json(generated_text)
                    else:
                        return {"error": "Empty generated text from HuggingFace"}
                else:
                    return {"error": f"Unexpected HuggingFace response format: {response_data}"}
                    
            except json.JSONDecodeError:
                return {"error": "Invalid JSON response from HuggingFace API"}
                
    except httpx.TimeoutException:
        return {"error": "HuggingFace API request timed out"}
    except Exception as e:
        logger.error(f"HuggingFace Mixtral call failed: {str(e)}")
        return {"error": f"HuggingFace API error: {str(e)}"}

# ---- DeepSeek Implementation ----
async def call_deepseek(context: Dict[str, Any], prompt: str, status_only: bool = False) -> Dict[str, Any]:
    """Call DeepSeek API for market insights."""
    if status_only:
        return {
            "model": "deepseek-chat",
            "status": "active" if DEEPSEEK_KEY else "inactive",
            "available": bool(DEEPSEEK_KEY),
            "api_key_present": bool(DEEPSEEK_KEY)
        }
    
    if not DEEPSEEK_KEY:
        return {"error": "DeepSeek API key not configured"}
    
    try:
        full_prompt = create_indian_market_prompt(context, prompt)
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{DEEPSEEK_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {DEEPSEEK_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "deepseek-chat",
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are an expert Indian market strategist specializing in retail investor guidance. Always respond in valid JSON format only."
                        },
                        {
                            "role": "user",
                            "content": full_prompt
                        }
                    ],
                    "temperature": 0.3,
                    "max_tokens": 2000
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                return safe_parse_json(content)
            else:
                error_detail = f"HTTP {response.status_code}"
                try:
                    error_detail += f": {response.json()}"
                except:
                    error_detail += f": {response.text}"
                return {"error": f"DeepSeek API error: {error_detail}"}
                
    except httpx.TimeoutException:
        return {"error": "DeepSeek API request timed out"}
    except Exception as e:
        logger.error(f"DeepSeek call failed: {str(e)}")
        return {"error": f"DeepSeek API error: {str(e)}"}

# ---- Groq Implementation ----
async def call_groq(context: Dict[str, Any], prompt: str, status_only: bool = False) -> Dict[str, Any]:
    """Call Groq API for market insights."""
    if status_only:
        return {
            "model": "llama3-70b-8192",
            "status": "active" if (GROQ_AVAILABLE and groq_client and GROQ_KEY) else "inactive",
            "available": bool(GROQ_AVAILABLE and groq_client and GROQ_KEY),
            "api_key_present": bool(GROQ_KEY)
        }
    
    if not (GROQ_AVAILABLE and groq_client):
        return {"error": "Groq client not available or not configured"}
    
    try:
        full_prompt = create_indian_market_prompt(context, prompt)
        
        response = groq_client.chat.completions.create(
            model="llama3-70b-8192",
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert Indian financial market analyst with deep knowledge of NSE, BSE, and Indian investment landscape. Provide specific advice for Indian retail investors. Always respond in valid JSON format only."
                },
                {
                    "role": "user",
                    "content": full_prompt
                }
            ],
            temperature=0.3,
            max_tokens=2000
        )
        
        content = response.choices[0].message.content
        return safe_parse_json(content)
        
    except Exception as e:
        logger.error(f"Groq call failed: {str(e)}")
        return {"error": f"Groq API error: {str(e)}"}

# ---- Main AI Client Router ----
async def get_ai_insights(context: Dict[str, Any], prompt: str, preferred_model: str = "claude") -> Dict[str, Any]:
    """Get AI insights from specified model with fallback."""
    model_functions = {
        "openai": call_openai,
        "claude": call_claude,
        "gemini": call_gemini,
        "mistral": call_mistral,
        "deepseek": call_deepseek,
        "groq": call_groq,
        "huggingface_mixtral": call_huggingface_mixtral,
    
    }
    
    # Try preferred model first
    if preferred_model.lower() in model_functions:
        try:
            result = await model_functions[preferred_model.lower()](context, prompt)
            if "error" not in result:
                result["model_used"] = preferred_model
                return result
            else:
                logger.warning(f"Preferred model {preferred_model} failed: {result['error']}")
        except Exception as e:
            logger.error(f"Error with preferred model {preferred_model}: {str(e)}")
    
    # Try fallback models in order of preference
    fallback_order = ["claude", "openai", "gemini", "mistral", "huggingface", "deepseek", "groq"]
    
    for model_name in fallback_order:
        if model_name == preferred_model.lower():
            continue  # Skip already tried model
        
        if model_name in model_functions:
            try:
                result = await model_functions[model_name](context, prompt)
                if "error" not in result:
                    result["model_used"] = model_name
                    result["fallback_used"] = True
                    logger.info(f"Used fallback model: {model_name}")
                    return result
                else:
                    logger.warning(f"Fallback model {model_name} failed: {result['error']}")
            except Exception as e:
                logger.error(f"Error with fallback model {model_name}: {str(e)}")
    
    # If all models fail, return fallback insights
    logger.error("All AI models failed, returning fallback insights")
    fallback_result = create_fallback_insights()
    fallback_result["model_used"] = "fallback"
    fallback_result["all_models_failed"] = True
    return fallback_result

# ---- Status Check Function ----
async def check_ai_models_status() -> Dict[str, Any]:
    """Check the status of all AI models."""
    status_results = {}
    
    model_functions = {
        "openai": call_openai,
        "claude": call_claude,
        "gemini": call_gemini,
        "mistral": call_mistral,
        "deepseek": call_deepseek,
        "groq": call_groq,
        "huggingface_mixtral": call_huggingface_mixtral
    }
    
    for model_name, func in model_functions.items():
        try:
            status_results[model_name] = await func({}, "", status_only=True)
        except Exception as e:
            status_results[model_name] = {
                "model": model_name,
                "status": "error",
                "available": False,
                "error": str(e)
            }
    
    return {
        "timestamp": datetime.now().isoformat(),
        "models": status_results,
        "total_available": sum(1 for status in status_results.values() 
                             if status.get("available", False)),
        "total_models": len(status_results)
    }

# ---- Fallback Function for Missing Models ----
def create_fallback_insights() -> Dict[str, Any]:
    """Create fallback insights when AI models are unavailable."""
    return {
        "market_outlook": "Market analysis is currently unavailable due to AI service limitations. Please check back later for updated insights.",
        "recommendations": [
            {
                "title": "Maintain Diversified Portfolio",
                "detail": "Keep a balanced mix of large-cap, mid-cap, and small-cap stocks across different sectors to reduce risk.",
                "impact": "medium",
                "confidence": 75,
                "sector": "general",
                "timeframe": "long_term",
                "risk_level": "low"
            },
            {
                "title": "Continue SIP Investments",
                "detail": "Systematic Investment Plans help average out market volatility and build wealth over time through rupee-cost averaging.",
                "impact": "high",
                "confidence": 85,
                "sector": "mutual_funds",
                "timeframe": "long_term",
                "risk_level": "low"
            },
            {
                "title": "Review Tax-Saving Options",
                "detail": "Consider ELSS mutual funds, PPF, and NPS for tax benefits under Section 80C while building long-term wealth.",
                "impact": "medium",
                "confidence": 80,
                "sector": "tax_saving",
                "timeframe": "long_term",
                "risk_level": "low"
            }
        ],
        "risks": [
            {
                "title": "Market Volatility",
                "reason": "Indian markets can experience significant short-term volatility due to global and domestic factors.",
                "impact": "high",
                "probability": "medium",
                "mitigation": "Diversify investments and maintain long-term perspective"
            },
            {
                "title": "Inflation Impact",
                "reason": "Rising inflation can erode purchasing power and affect real returns on investments.",
                "impact": "medium",
                "probability": "medium",
                "mitigation": "Invest in inflation-beating assets like equity and real estate"
            }
        ],
        "opportunities": [
            {
                "theme": "Digital India Growth",
                "sentiment": "Positive",
                "tip": "Consider investing in technology and digital services companies benefiting from India's digital transformation.",
                "potential_returns": "12-15% annually",
                "entry_strategy": "Gradual accumulation through SIP"
            },
            {
                "theme": "Healthcare Expansion",
                "sentiment": "Positive", 
                "tip": "Healthcare sector offers growth potential due to aging population and increased health awareness.",
                "potential_returns": "10-14% annually",
                "entry_strategy": "Invest through healthcare-focused mutual funds"
            }
        ],
        "sector_insights": [
            {
                "sector": "Information Technology",
                "outlook": "Positive",
                "key_stocks": ["TCS", "Infosys", "HCL Technologies"],
                "rationale": "Strong demand for digital services and cloud adoption globally"
            },
            {
                "sector": "Banking & Financial Services", 
                "outlook": "Neutral",
                "key_stocks": ["HDFC Bank", "ICICI Bank", "SBI"],
                "rationale": "Economic growth driving credit demand, but asset quality concerns remain"
            }
        ]
    }

# ---- Batch Processing Function ----
async def get_multi_model_insights(context: Dict[str, Any], prompt: str, models: list = None) -> Dict[str, Any]:
    """Get insights from multiple AI models for comparison."""
    if models is None:
        models = ["claude", "openai", "gemini", "huggingface"]
    
    model_functions = {
        "openai": call_openai,
        "claude": call_claude,
        "gemini": call_gemini,
        "mistral": call_mistral,
        "deepseek": call_deepseek,
        "groq": call_groq,
        "huggingface_mixtral": call_huggingface_mixtral,
    }
    
    results = {}
    tasks = []
    
    for model in models:
        if model.lower() in model_functions:
            task = model_functions[model.lower()](context, prompt)
            tasks.append((model, task))
    
    # Execute all tasks concurrently
    completed_tasks = await asyncio.gather(*[task for _, task in tasks], return_exceptions=True)
    
    for i, (model, _) in enumerate(tasks):
        result = completed_tasks[i]
        if isinstance(result, Exception):
            results[model] = {"error": str(result)}
        else:
            results[model] = result
    
    return {
        "timestamp": datetime.now().isoformat(),
        "models_used": models,
        "results": results,
        "successful_models": [model for model, result in results.items() if "error" not in result]
    }