import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

try:
    import google.generativeai as genai
    print("✓ google-generativeai package installed")
except ImportError:
    print("✗ google-generativeai package NOT installed")
    sys.exit(1)

from app.config import get_settings

async def test_gemini():
    settings = get_settings()
    
    if not settings.gemini_api_key:
        print("✗ GEMINI_API_KEY not configured in .env")
        return
    
    print(f"✓ GEMINI_API_KEY loaded: {settings.gemini_api_key[:20]}...")
    print(f"✓ Model: {settings.gemini_model}")
    
    try:
        genai.configure(api_key=settings.gemini_api_key)
        model = genai.GenerativeModel(
            model_name=settings.gemini_model,
            system_instruction="You are a helpful assistant."
        )
        
        print("\nTesting API call...")
        response = await model.generate_content_async("Say hello")
        print(f"✓ API call successful!")
        print(f"Response: {response.text[:100]}")
        
    except Exception as e:
        print(f"✗ API call failed: {type(e).__name__}: {e}")

if __name__ == "__main__":
    asyncio.run(test_gemini())
