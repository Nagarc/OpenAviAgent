"""Main orchestrator that runs subagents sequentially (or in a loop).

Usage:
    python main_agent.py            # run once
    python main_agent.py --loop 3   # run full workflow 3 times
    python main_agent.py --mixed    # use mixed providers (same behavior as original)
    python main_agent.py --provider=openai
"""

import sys
import time
import os
import json
from typing import Dict, Optional

# Ensure .env is loaded for API keys
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("⚠️ python-dotenv not installed. Install with: pip install python-dotenv")

from agents.shared import NewsContext, LLMClient
from agents import (
    collector_agent as collector,
    analyzer_agent as analyzer,
    generator_agent as generator,
    quality_agent as quality_checker,
    distributor_agent as distributor,
)


def load_api_keys() -> Dict[str, str]:
    providers = ["openai", "gemini", "grok", "anthropic", "cohere", "groq"]
    api_keys = {}
    for p in providers:
        k = os.getenv(f"{p.upper()}_API_KEY")
        if k:
            api_keys[p] = k
    return api_keys


def run_workflow(context: NewsContext, llm: LLMClient, provider_config: Optional[Dict[str, str]] = None, llm_collector: bool = True):
    # Alternate providers for each agent to avoid timeouts
    available_providers = list(context.api_keys.keys())
    
    if not provider_config:
        provider_config = {}
        if "openai" in available_providers:
            provider_config["collector"] = "openai"
        if "groq" in available_providers:
            provider_config["analyzer"] = "groq"
            provider_config["generator"] = "groq"
        elif "openai" in available_providers:
            provider_config["analyzer"] = "openai"
            provider_config["generator"] = "openai"
        
        if "openai" in available_providers:
            provider_config["quality_checker"] = "openai"
            provider_config["distributor"] = "openai"
        
        print(f"\n📋 Agent Provider Assignment:")
        for agent, prov in provider_config.items():
            print(f"   {agent}: {prov}")
        print()

    # Run collector with LLM-only collector if requested
    collector.run(context, llm, provider_config.get("collector"), force_llm=llm_collector)
    analyzer.run(context, llm, provider_config.get("analyzer"))
    generator.run(context, llm, provider_config.get("generator"))
    quality_checker.run(context, llm, provider_config.get("quality_checker"))
    formats = distributor.run(context, llm, provider_config.get("distributor"))

    # Save outputs to files (similar to original behavior)
    date_str = context.generated_at.replace(":", "-").replace(".", "-")[:15]
    with open(f"aviation_newsletter_{date_str}.txt", "w", encoding="utf-8") as f:
        f.write(context.newsletter)
    if "html" in formats:
        with open(f"aviation_newsletter_{date_str}.html", "w", encoding="utf-8") as f:
            f.write(formats["html"])
    output_data = {
        "metadata": {"generated_at": context.generated_at, "articles_count": len(context.articles), "sources": [s["name"] for s in context.sources]},
        "articles": context.articles,
        "analysis": context.analysis,
        "newsletter": context.newsletter,
        "formats_available": list(formats.keys()),
    }
    with open(f"aviation_newsletter_{date_str}.json", "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2)


def main(argv):
    api_keys = load_api_keys()

    if not api_keys:
        print("❌ ERROR: No API keys found. Set at least one provider API key.")
        sys.exit(1)

    default_provider = list(api_keys.keys())[0]

    provider_config = None
    loop_count = 1

    sources_file = "sources.json"  # Default to sources.json
    # Default: LLM-only collector (you requested LLM-driven collection)
    llm_collector_flag = True

    # Parse all arguments
    for i, arg in enumerate(argv[1:], 1):
        if arg == "--mixed" and len(api_keys) > 1:
            available = list(api_keys.keys())
            provider_config = {
                "collector": available[0],
                "analyzer": available[1 % len(available)],
                "generator": available[0],
                "quality_checker": available[1 % len(available)],
                "distributor": available[0],
            }
            print(f"🎭 Mixed provider mode: {provider_config}")
        elif arg.startswith("--provider="):
            p = arg.split("=", 1)[1]
            if p in api_keys:
                default_provider = p
            else:
                print(f"⚠️ Provider '{p}' not available, using {default_provider}")
        elif arg == "--loop" and i < len(argv) - 1:
            try:
                loop_count = int(argv[i + 1])
            except ValueError:
                print("--loop requires an integer count")
        elif arg.startswith("--sources-file="):
            sources_file = arg.split("=", 1)[1]
        elif arg == "--llm-collector":
            llm_collector_flag = True

    # Auto-assign providers if provider_config not set by --mixed flag
    if provider_config is None:
        # Only use openai and groq, ignore gemini and others
        available = [k for k in api_keys.keys() if k in ("openai", "groq")]
        if len(available) == 2:
            provider_config = {
                "collector": "openai",
                "analyzer": "groq",
                "generator": "groq",
                "quality_checker": "groq",
                "distributor": "groq",
            }
        elif len(available) == 1:
            provider_config = {
                "collector": available[0],
                "analyzer": available[0],
                "generator": available[0],
                "quality_checker": available[0],
                "distributor": available[0],
            }
        else:
            print("❌ ERROR: No valid OpenAI or Groq API keys found.")
            sys.exit(1)
    
    # Initialize modular components
    context = NewsContext(api_keys=api_keys, default_provider=default_provider)
    llm = LLMClient(api_keys=api_keys, default_provider=default_provider)
    
    # Load sources from JSON file (defaults to sources.json if it exists)
    if sources_file:
        try:
            if os.path.exists(sources_file):
                with open(sources_file, "r", encoding="utf-8") as _f:
                    data = json.load(_f)
                    context.sources = data.get("sources", context.sources)
                    print(f"✅ Loaded {len(context.sources)} sources from {sources_file}")
            else:
                print(f"⚠️ Sources file {sources_file} not found, using default sources")
        except Exception as e:
            print(f"⚠️ Failed to load sources file {sources_file}: {e}")

    for i in range(loop_count):
        print(f"\n=== Run {i+1}/{loop_count} ===")
        run_workflow(context, llm, provider_config, llm_collector=llm_collector_flag)
        if i < loop_count - 1:
            time.sleep(1)


if __name__ == "__main__":
    main(sys.argv)
