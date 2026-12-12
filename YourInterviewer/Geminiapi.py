import requests
import os
from time import perf_counter, sleep


def groq_model() -> str:
    """Use Groq's supported replacement for the retired free-tier model."""
    configured = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    if configured == "llama-3.1-8b-instant":
        return "openai/gpt-oss-20b"
    return configured

# Function 1: Generate Questions
def ask_llm(domain: str, difficulty: str, *, trace=None) -> str:
    prompt = f"""Generate 15 actual interview questions for {domain} at {difficulty} level.
Output them strictly as a numbered list where each question is on a new line, like this:
1. What is...
2. Explain...
Do not include conversational filler or titles."""

    return call_llm_with_fallback(prompt, trace=trace)

# Function 2: Evaluate Answers (For the MockInterviewAgent)
def evaluate_with_gemini(prompt: str, *, trace=None) -> str:
    return call_llm_with_fallback(prompt, trace=trace)

# Core API call logic with fallbacks
def call_llm_with_fallback(prompt: str, *, trace=None) -> str:
    """Return text as before; optionally collect safe, request-local metadata."""
    errors = []
    providers = [
        ("Groq", groq_model(), call_groq),
        ("Gemini", os.getenv("GEMINI_MODEL", "gemini-1.5-flash"), call_gemini),
        ("Ollama", os.getenv("OLLAMA_MODEL", "llama3:latest"), call_ollama),
    ]
    for provider_name, model, provider_call in providers:
        enabled = provider_name != "Ollama" or os.getenv("ENABLE_OLLAMA", "true").lower() in ("true", "1", "yes")
        if not enabled:
            if trace is not None:
                trace.append({"provider": provider_name, "model": model, "status": "disabled", "seconds": 0.0})
            continue
        started = perf_counter()
        try:
            response = provider_call(prompt)
        except Exception:
            response = "❌ Error: Provider request failed. Check the connection and configuration."
        if not isinstance(response, str) or not response.strip():
            response = "❌ Error: Empty response."
        failed = response.strip().startswith("❌")
        if trace is not None:
            trace.append({"provider": provider_name, "model": model,
                          "status": "failed" if failed else "completed",
                          "seconds": round(perf_counter() - started, 3)})
        if not failed:
            return response
        # Provider helpers return safe messages, never response bodies or URLs.
        errors.append(f"{provider_name}: {response}")
    return "❌ All enabled AI providers failed.\n\n" + "\n\n".join(errors)


def call_gemini(prompt: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return "❌ Error: GEMINI_API_KEY is not set."
    model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    payload = {"contents": [{"parts": [{"text": prompt}]}]}

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30) 
        if response.status_code != 200:
            return f"❌ Error: Provider returned HTTP {response.status_code}. Check quota and model configuration."
        result = response.json()
        answer = result.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text")
        return answer if answer else "❌ Error: No response."
    except Exception:
        return "❌ Error: Request timed out or the provider could not be reached. Check configuration and try again."

def call_groq(prompt: str) -> str:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return "❌ Error: GROQ_API_KEY not set."
    
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": groq_model(),
        "messages": [{"role": "user", "content": prompt}]
    }

    try:
        retry_deadline = perf_counter() + 180
        for attempt in range(6):
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            if response.status_code != 429 or attempt == 5:
                break
            try:
                retry_after = float(response.headers.get("retry-after", "5"))
            except (TypeError, ValueError):
                retry_after = 5.0
            retry_after = max(1.0, retry_after)
            if retry_after > 120 or retry_after > retry_deadline - perf_counter():
                break
            sleep(retry_after)
        if response.status_code != 200:
            if response.status_code == 429:
                return "❌ Error: Groq rate limit reached. Please try again after the quota resets."
            return f"❌ Error: Provider returned HTTP {response.status_code}. Check quota and model configuration."
        result = response.json()
        answer = result.get("choices", [{}])[0].get("message", {}).get("content")
        return answer if answer else "❌ Error: No response from Groq."
    except Exception:
        return "❌ Error: Request timed out or the provider could not be reached. Check configuration and try again."

def call_ollama(prompt: str) -> str:
    url = "http://localhost:11434/api/generate"
    payload = {
        "model": os.getenv("OLLAMA_MODEL", "llama3:latest"),
        "prompt": prompt,
        "stream": False
    }

    if os.getenv("OLLAMA_THINK") is not None:
        payload["think"] = os.getenv("OLLAMA_THINK").lower() in ("true", "1", "yes")

    try:
        response = requests.post(url, json=payload, timeout=float(os.getenv("OLLAMA_TIMEOUT", "120")))
        if response.status_code != 200:
            return f"❌ Error: Provider returned HTTP {response.status_code}. Check quota and model configuration."
        result = response.json()
        answer = result.get("response")
        return answer if answer else "❌ Error: No response from local LLM."
    except Exception:
        return "❌ Error: Request timed out or the provider could not be reached. Check configuration and try again."
