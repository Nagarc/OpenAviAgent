from typing import Optional
import json
from datetime import datetime, timedelta
import time
import os
import requests
from bs4 import BeautifulSoup
from dateutil import parser as date_parser
import re
from urllib.parse import urlparse
import ipaddress


def _is_safe_url(url: str) -> bool:
    """Reject URLs that target private/internal hosts (SSRF mitigation)."""
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        hostname = parsed.hostname or ""
        try:
            addr = ipaddress.ip_address(hostname)
            return addr.is_global
        except ValueError:
            # It's a domain name — block obvious local names
            blocked = ("localhost", "0.0.0.0")
            return hostname not in blocked and not hostname.endswith(".local")
    except Exception:
        return False


def fetch_article_content(url, timeout=10):
    """Fetch full article content from URL"""
    if not _is_safe_url(url):
        print(f"      ⚠ Blocked unsafe URL: {url[:80]}")
        return None
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, timeout=timeout, headers=headers)
        if response.status_code != 200:
            return None
            
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "aside"]):
            script.decompose()
            
        # Try to find main content
        content_selectors = [
            'article', '.article-content', '.post-content', '.entry-content',
            '.content', 'main', '.main-content', '.story-body'
        ]
        
        article_content = None
        for selector in content_selectors:
            article_content = soup.select_one(selector)
            if article_content:
                break
                
        if not article_content:
            article_content = soup.find('body')
            
        if article_content:
            # Extract text content
            text_content = article_content.get_text(separator=' ', strip=True)
            
            # Extract images
            images = []
            for img in article_content.find_all('img'):
                src = img.get('src') or img.get('data-src')
                if src:
                    # Make relative URLs absolute
                    if src.startswith('//'):
                        src = 'https:' + src
                    elif src.startswith('/'):
                        from urllib.parse import urljoin
                        src = urljoin(url, src)
                    
                    alt_text = img.get('alt', '')
                    images.append({'src': src, 'alt': alt_text})
            
            return {
                'content': text_content[:2000],  # Limit content length
                'images': images[:3],  # Limit to 3 images
                'word_count': len(text_content.split())
            }
            
    except Exception as e:
        print(f"      Content fetch error: {str(e)[:50]}")
        return None
    
    return None


def run(context, llm, provider: Optional[str] = None, force_llm: bool = True):
    """Collector: Use requests + BeautifulSoup to fetch RSS, process one-by-one with LLM.
    
    Process:
    1. Fetch RSS with requests + BeautifulSoup
    2. Send articles ONE BY ONE to LLM (alternating OpenAI/Groq)
    3. 10 second delay between each call
    """
    provider = provider or context.default_provider
    print(f"🔍 Collecting aviation articles (requests + BeautifulSoup)...")

    # Load seen URLs to avoid duplicates
    seen_urls_file = "seen_urls.json"
    try:
        with open(seen_urls_file, "r", encoding="utf-8") as f:
            raw = json.load(f)
        # Support both legacy list format and new dict {url: timestamp} format
        seen_urls = set(raw) if isinstance(raw, list) else set(raw.keys())
    except (FileNotFoundError, ValueError):
        seen_urls = set()
    print(f"   Loaded {len(seen_urls)} previously seen URLs")

    # Calculate time window — look back 8 days so a Monday run always
    # captures the full previous week regardless of run time.
    now = datetime.utcnow()
    lookback_start = now - timedelta(days=8)
    
    print(f"   Time range: {lookback_start.strftime('%Y-%m-%d %H:%M UTC')} to now")

    # Step 1: Fetch and parse RSS feeds
    raw_articles = []
    
    for idx, source in enumerate(context.sources, 1):
        if not source.get("enabled", True):
            continue
        
        source_name = source["name"]
        source_url = source["url"]
        category = source.get("category", "general")
        
        print(f"   [{idx}/{len(context.sources)}] Fetching {source_name}...")
        
        try:
            response = requests.get(source_url, timeout=10, headers={
                'User-Agent': 'Mozilla/5.0 (Aviation Newsletter Bot)'
            })
            
            if response.status_code != 200:
                print(f"      ✗ HTTP {response.status_code}")
                continue
            
            soup = BeautifulSoup(response.content, 'xml')
            items = soup.find_all('item')
            
            if not items:
                soup = BeautifulSoup(response.content, 'html.parser')
                items = soup.find_all('item')
            
            print(f"      ✓ Found {len(items)} items")
            
            for item in items[:15]:
                title = item.find('title')
                link = item.find('link')
                pub_date = item.find('pubDate')
                description = item.find('description')
                
                if title and link:
                    url = link.text.strip() if link else link.get('href', '')
                    if url in seen_urls:
                        continue  # Skip already seen articles
                    
                    article_date = now.isoformat() + "Z"
                    if pub_date and pub_date.text:
                        try:
                            parsed_date = date_parser.parse(pub_date.text)
                            # Strip timezone info for comparison
                            parsed_naive = parsed_date.replace(tzinfo=None)
                            if parsed_naive >= lookback_start:
                                article_date = parsed_date.isoformat() + "Z"
                            else:
                                continue  # Article is older than our lookback window
                        except (ValueError, OverflowError):
                            pass
                    
                    raw_articles.append({
                        "title": title.text.strip() if title else "No title",
                        "url": url,
                        "date": article_date,
                        "source": source_name,
                        "category": category,
                        "description": description.text.strip()[:500] if description else ""
                    })
        
        except Exception as e:
            print(f"      ✗ Error: {str(e)[:100]}")
            continue
    
    if not raw_articles:
        print("\n⚠️ No articles fetched")
        context.articles = []
        return []
    
    print(f"\n✅ Fetched {len(raw_articles)} raw articles")
    
    # Step 2: Process articles ONE BY ONE alternating providers
    raw_articles_sorted = sorted(raw_articles, key=lambda x: x.get('date', ''), reverse=True)[:15]  # Process 15 articles
    
    providers = []
    if "openai" in context.api_keys:
        providers.append("openai")
    if "groq" in context.api_keys:
        providers.append("groq")
    
    if not providers:
        providers = [provider]
    
    print(f"📝 Processing {len(raw_articles_sorted)} articles ONE-BY-ONE...")
    print(f"   Providers: {', '.join(providers)}")
    print(f"   10 second delay between each\n")
    
    processed_articles = []
    
    for idx, article in enumerate(raw_articles_sorted):
        # Alternate providers
        current_provider = providers[idx % len(providers)]
        
        print(f"   [{idx+1}/{len(raw_articles_sorted)}] Processing with {current_provider}...")
        print(f"      Title: {article['title'][:60]}...")
        
        # Fetch full article content
        print(f"      Fetching full content...")
        full_content = fetch_article_content(article['url'])
        if full_content:
            article['full_content'] = full_content
            print(f"      ✓ Content: {full_content['word_count']} words, {len(full_content['images'])} images")
        else:
            print(f"      ⚠ Content fetch failed, using RSS description only")
        
        single_prompt = f"""Analyze this aviation news article and create rich, detailed content:

ARTICLE DATA:
Title: {article['title']}
Source: {article['source']} ({article['category']})
Date: {article['date']}
URL: {article['url']}
RSS Description: {article['description']}
{f"Full Content Preview: {article.get('full_content', {}).get('content', 'N/A')[:500]}..." if article.get('full_content') else ""}
{f"Images Found: {json.dumps(article.get('full_content', {}).get('images', []))}" if article.get('full_content') and article.get('full_content', {}).get('images') else "Images Found: []"}

YOUR TASK:
Create a comprehensive JSON object with:
- title: keep original
- url: keep original  
- date: keep original
- source: keep original
- category: keep original
- summary: Write a detailed 4-5 sentence analysis with key insights
- key_points: Array of 3-4 important takeaways/bullet points
- business_impact: How this affects the aviation industry
- relevance_score: Rate 0-10 (10 = breaking news, major incidents)
- images: ONLY include if "Images Found" above has actual URLs. Copy the EXACT image objects with "src" and "alt" fields. Do NOT make up or invent image data. If no images found, use empty array []
- technical_details: Any technical specifications or data mentioned

Return ONLY valid JSON:
{{"title": "...", "url": "...", "date": "...", "source": "...", "category": "...", "summary": "...", "key_points": ["...", "..."], "business_impact": "...", "relevance_score": 8, "images": [], "technical_details": "..."}}"""

        system_msg = "You are an expert aviation industry analyst. Create comprehensive, detailed analysis with business insights and technical understanding."
        
        try:
            result = llm.call(system_msg, single_prompt, temperature=0.65, provider=current_provider)
            
            result_clean = result.strip()
            if result_clean.startswith("```"):
                lines = result_clean.split("\n")
                result_clean = "\n".join([l for l in lines if not l.strip().startswith("```")])
            if result_clean.startswith("json"):
                result_clean = result_clean[4:].strip()
            
            processed = json.loads(result_clean)
            processed_articles.append(processed)
            print(f"      ✓ Score: {processed.get('relevance_score', 'N/A')}")
            
        except Exception as e:
            print(f"      ✗ Error: {str(e)[:50]}")
            # Use raw article as fallback
            processed_articles.append({
                **article,
                "summary": article.get("description", "")[:200],
                "relevance_score": 5
            })
        
        # 10 second delay between calls
        if idx < len(raw_articles_sorted) - 1:
            time.sleep(10)
    
    context.articles = processed_articles
    print(f"\n✅ Processed {len(processed_articles)} articles")
    
    # Update seen URLs — store as {url: iso_timestamp} and prune entries older than 60 days
    cutoff = (now - timedelta(days=60)).isoformat()
    seen_urls_data: dict
    try:
        with open(seen_urls_file, "r", encoding="utf-8") as f:
            raw = json.load(f)
        # Migrate legacy plain list format to dict
        if isinstance(raw, list):
            seen_urls_data = {u: now.isoformat() for u in raw}
        else:
            seen_urls_data = {u: ts for u, ts in raw.items() if ts >= cutoff}
    except (FileNotFoundError, ValueError):
        seen_urls_data = {}

    for article in processed_articles:
        seen_urls_data[article["url"]] = now.isoformat()

    with open(seen_urls_file, "w", encoding="utf-8") as f:
        json.dump(seen_urls_data, f, indent=2)
    print(f"💾 Updated seen URLs: {len(seen_urls_data)} total (pruned entries older than 60 days)")
    
    # Log results
    os.makedirs("last_prompts", exist_ok=True)
    timestamp = now.strftime("%Y%m%d_%H%M%S")
    
    with open(f"last_prompts/collector_result_{timestamp}.json", "w", encoding="utf-8") as f:
        json.dump({"total_articles": len(context.articles), "articles": context.articles}, f, indent=2)
    
    print(f"💾 Logged to last_prompts/collector_result_{timestamp}.json\n")
    
    return context.articles
