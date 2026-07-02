from typing import Optional
import json


def run(context, llm, provider: Optional[str] = None):
    """Analyzer: Deep analysis of collected articles using LLM.
    
    LLM performs:
    - Trend identification across all articles
    - Key themes and patterns
    - Most significant stories
    - Industry impact assessment
    """
    provider = provider or context.default_provider
    print(f"📊 Analyzing {len(context.articles)} aviation articles...")
    print(f"   Using: {provider}")

    if not context.articles:
        context.analysis = {"trends": [], "themes": [], "top_stories": [], "summary": "No articles to analyze"}
        return context.analysis

    # Prepare articles for analysis (limit to avoid token overflow)
    articles_for_analysis = context.articles[:20]
    articles_text = "\n\n".join([
        f"[{i+1}] {art['title']}\n"
        f"Source: {art.get('source', 'Unknown')} | Category: {art.get('category', 'general')}\n"
        f"Date: {art.get('date', 'Unknown')}\n"
        f"Summary: {art.get('summary', 'No summary')}\n"
        f"URL: {art.get('url', '')}"
        for i, art in enumerate(articles_for_analysis)
    ])

    analyzer_prompt = f"""You are an expert aviation industry analyst.

Analyze the following {len(articles_for_analysis)} aviation news articles and provide comprehensive insights.

ARTICLES:
{articles_text}

ANALYSIS TASKS:
1. Identify 3-5 major TRENDS across all articles
2. Extract 3-5 key THEMES or topics being discussed
3. Highlight the TOP 3 most significant stories and explain why they matter
4. Provide an INDUSTRY IMPACT assessment (1-2 paragraphs)

Return your analysis as valid JSON in this EXACT format:
{{
  "trends": [
    {{"trend": "Trend name", "description": "What's happening", "articles": [1, 3, 5]}}
  ],
  "themes": ["Theme 1", "Theme 2", "Theme 3"],
  "top_stories": [
    {{"article_number": 1, "title": "Article title", "significance": "Why it matters"}}
  ],
  "industry_impact": "Your 1-2 paragraph assessment of overall industry impact",
  "summary": "1-paragraph executive summary of key findings"
}}

DO NOT include markdown, code blocks, or explanatory text. ONLY return the raw JSON object."""

    system_msg = "You are a senior aviation industry analyst with deep expertise in market trends, technology, and regulations."

    try:
        result = llm.call(system_msg, analyzer_prompt, temperature=0.65, provider=provider)
        
        # Clean and parse
        result_clean = result.strip()
        if result_clean.startswith("```"):
            lines = result_clean.split("\n")
            result_clean = "\n".join([l for l in lines if not l.startswith("```")])
        
        context.analysis = json.loads(result_clean)
        print(f"✅ Analysis complete")
        
    except json.JSONDecodeError as e:
        print(f"⚠️ JSON parsing failed, using text analysis")
        context.analysis = {
            "trends": [],
            "themes": [],
            "top_stories": [],
            "industry_impact": result[:500] if 'result' in locals() else "Analysis unavailable",
            "summary": "Analysis completed but returned non-structured format"
        }
    except Exception as e:
        print(f"⚠️ Analysis error: {e}")
        context.analysis = {"error": str(e), "summary": "Analysis failed"}

    return context.analysis
