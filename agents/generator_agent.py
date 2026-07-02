from typing import Optional


def run(context, llm, provider: Optional[str] = None):
    """Generator: Creates engaging newsletter from analysis using LLM.
    
    LLM generates:
    - Professional newsletter with sections
    - Executive summary
    - Detailed article summaries
    - Trend analysis
    - Call to action
    """
    provider = provider or context.default_provider
    print(f"✍️ Generating newsletter from {len(context.articles)} articles...")
    print(f"   Using: {provider}")

    if not context.articles:
        context.newsletter = "No articles available for newsletter generation."
        return

    # Prepare top articles (limit to top 15 by relevance, minimum score of 5)
    top_articles = sorted(
        [a for a in context.articles if a.get('relevance_score', 0) >= 5],
        key=lambda x: x.get('relevance_score', 0),
        reverse=True
    )[:15]

    articles_summary = "\n\n".join([
        f"{i+1}. <b>{art['title']}</b><br>"
        f"Source: {art.get('source')} | {art.get('date', 'Recent')}<br>"
        f"{art.get('summary', 'No summary')}<br>"
        f"<a href='{art.get('url', '')}'>Read more & analysis</a>"
        for i, art in enumerate(top_articles)
    ])

    analysis_summary = context.analysis.get('summary', 'Industry analysis not available')
    trends_text = "\n".join([
        f"- **{t.get('trend', 'Unknown')}**: {t.get('description', '')}"
        for t in context.analysis.get('trends', [])[:3]
    ])

    generator_prompt = f"""You are a professional aviation newsletter writer.\n\nCreate an engaging, professional newsletter for aviation industry professionals.\n\nANALYSIS INSIGHTS:\n{analysis_summary}\n\nKEY TRENDS:\n{trends_text}\n\nTOP ARTICLES ({len(top_articles)}):\n{articles_summary}\n\nNEWSLETTER STRUCTURE (STRICT):\n1. <b>Subject Line</b> - Compelling, clickable subject (max 60 chars)\n2. <b>Executive Summary</b> - 2-3 sentences highlighting key takeaways\n3. <b>Industry Trends</b> - Discuss the major trends identified\n4. <b>Featured Stories</b> - For EACH of the 15 articles, write a deep, analytical, and expert-level summary. Go beyond the news: provide context, implications, unique insights, and actionable takeaways for aviation professionals. Avoid repetition and ensure each summary is unique and valuable. End each with a 'Read more' link to the original blog.\n5. <b>Closing</b> - Brief conclusion with forward-looking statement\n\nSTRICT REQUIREMENTS:\n- Do NOT use a 'Quick Reads' section at all.\n- Do NOT include any images or <img> tags anywhere in the output.\n- For each article, include a 'Read more' link to the original website.\n- Use HTML formatting for readability (headings, links).\n- Professional tone suitable for industry executives.\n- Make it engaging, insightful, and actionable.\n- Length: 1500-2500 words.\n\nWrite the complete HTML newsletter now.\nIf you include any images or a Quick Reads section, you will be penalized. Only follow the structure above."""

    system_msg = "You are an expert aviation industry newsletter editor with 15 years of experience. Write clear, engaging, professional content if possible with little graphs or diagrams."

    try:
        context.newsletter = llm.call(system_msg, generator_prompt, temperature=0.65, provider=provider)
        print("✅ Newsletter generated")
    except Exception as e:
        print(f"⚠️ Generation error: {e}")
        context.newsletter = f"# Aviation Newsletter\n\nError generating newsletter: {e}"

    return context.newsletter
