#!/usr/bin/env python3
"""Regenerate HTML newsletter from existing JSON file."""

import sys
import json
from datetime import datetime
from agents.shared import NewsContext, LLMClient
from agents import distributor_agent as distributor

def regenerate_from_json(json_file):
    print(f"📂 Loading {json_file}...")
    
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Reconstruct the context with minimal requirements
    context = NewsContext(api_keys={}, default_provider="openai")
    context.generated_at = data["metadata"]["generated_at"]
    context.articles = data["articles"]
    context.analysis = data["analysis"]
    context.newsletter = data["newsletter"]
    
    # Create minimal sources list from metadata
    context.sources = [{"name": s} for s in data["metadata"].get("sources", [])]
    
    print(f"✅ Loaded {len(context.articles)} articles")
    
    # Regenerate HTML
    print("🎨 Regenerating HTML with fixed image rendering...")
    html_content = distributor.create_professional_html_newsletter(context)
    
    # Save HTML
    html_file = json_file.replace('.json', '.html')
    with open(html_file, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"✅ Regenerated: {html_file}")
    
    # Count images that will be rendered
    image_count = 0
    for article in context.articles:
        images = article.get('images', [])
        for img in images[:2]:
            img_src = img.get('src', img.get('url', ''))
            if img_src and isinstance(img_src, str) and img_src.startswith('http'):
                image_count += 1
    
    print(f"📷 Found {image_count} valid image URLs to render")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python regenerate_html.py <json_file>")
        sys.exit(1)
    
    regenerate_from_json(sys.argv[1])
