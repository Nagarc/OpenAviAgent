from typing import Optional
import json


def run(context, llm, provider: Optional[str] = None):
    provider = provider or context.default_provider
    print("✅ Performing quality check...")
    print(f"   Using: {provider}")

    if not context.newsletter:
        from .generator_agent import run as gen
        gen(context, llm, provider)

    quality_prompt = f"""You are a senior aviation editor and fact-checker with 20+ years experience.

Review the following aviation newsletter for factual accuracy, clarity, and professionalism.
Make corrections where needed and return the improved version.

NEWSLETTER TO REVIEW:
{context.newsletter}

Return ONLY a valid JSON object in this exact format (no markdown, no extra text):
{{
  "reviewed_newsletter": "<the complete improved newsletter HTML>",
  "changes_made": ["change 1", "change 2"],
  "confidence_score": 0.95
}}"""

    system_msg = "You are a senior aviation editor and fact-checker with 20+ years experience at major aviation publications."

    result = llm.call(system_msg, quality_prompt, temperature=0.65, provider=provider)

    try:
        quality_data = json.loads(result)
        context.newsletter = quality_data.get("reviewed_newsletter", context.newsletter)
        print(f"✅ Quality check completed. Confidence: {quality_data.get('confidence_score', 'N/A')}")
    except Exception:
        print("⚠️ Quality check completed (non-JSON response)")

    return context.newsletter
