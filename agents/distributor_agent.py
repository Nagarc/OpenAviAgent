from typing import Optional
import json
from html import escape
from datetime import datetime

def run(context, llm, provider: Optional[str] = None):
    provider = provider or context.default_provider
    print("📤 Formatting for distribution...")
    print(f"   Using: {provider}")

    if not context.newsletter:
        from .generator_agent import run as gen
        gen(context, llm, provider)

    # Generate professional HTML newsletter using the improved template
    html_result = create_professional_html_newsletter(context)
    print("✅ HTML newsletter prepared")
    return {"html": html_result}


def create_professional_html_newsletter(context):
    """Create professional HTML newsletter using modern template"""
    
    # Get current date and issue number
    current_date = datetime.now()
    # Use a persistent issue counter stored alongside the outputs
    import os, json as _json
    _counter_file = "issue_counter.json"
    try:
        with open(_counter_file, "r") as _f:
            _cdata = _json.load(_f)
        issue_number = _cdata.get("last_issue", 0) + 1
    except (FileNotFoundError, ValueError):
        issue_number = 1
    with open(_counter_file, "w") as _f:
        _json.dump({"last_issue": issue_number}, _f)
    date_str = current_date.strftime("%B %d, %Y")
    
    # Parse newsletter content to extract components
    newsletter_text = context.newsletter if hasattr(context, 'newsletter') else ""
    
    # Create the professional HTML template
    html_template = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Aviation Weekly #{issue_number} - {date_str}</title>
    <meta name="description" content="Aviation Weekly Issue #{issue_number} — {date_str}: The latest aviation industry news, analysis and trends.">
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 650px;
            margin: 0 auto;
            padding: 20px;
            background-color: #ffffff;
        }}
        .header {{
            text-align: center;
            border-bottom: 3px solid #0066cc;
            padding-bottom: 20px;
            margin-bottom: 30px;
        }}
        .header h1 {{
            color: #0066cc;
            font-size: 2.5em;
            margin: 0;
            font-weight: 700;
        }}
        .header .subtitle {{
            color: #666;
            font-size: 1.1em;
            margin-top: 5px;
        }}
        .issue-info {{
            background: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 25px;
            border-left: 4px solid #0066cc;
        }}
        .section {{
            margin-bottom: 35px;
        }}
        .section h2 {{
            color: #0066cc;
            font-size: 1.4em;
            border-bottom: 2px solid #e9ecef;
            padding-bottom: 8px;
            margin-bottom: 20px;
        }}
        .article-item {{
            background: #ffffff;
            border: 1px solid #e9ecef;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        }}
        .article-item h3 {{
            color: #333;
            font-size: 1.2em;
            margin: 0 0 10px 0;
            font-weight: 600;
        }}
        .article-item .meta {{
            color: #666;
            font-size: 0.9em;
            margin-bottom: 12px;
        }}
        .article-item p {{
            margin: 0 0 15px 0;
            color: #555;
        }}
        .article-item .read-more {{
            color: #0066cc;
            text-decoration: none;
            font-weight: 500;
        }}
        .article-item .read-more:hover {{
            text-decoration: underline;
        }}
        .trends {{
            background: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            border-left: 4px solid #28a745;
        }}
        .trends h3 {{
            color: #28a745;
            margin-top: 0;
        }}
        .trend-item {{
            margin-bottom: 15px;
            padding: 10px 0;
            border-bottom: 1px solid #dee2e6;
        }}
        .trend-item:last-child {{
            border-bottom: none;
        }}
        .closing {{
            background: #e9ecef;
            padding: 20px;
            border-radius: 8px;
            margin-top: 30px;
            font-style: italic;
            color: #555;
        }}
        .article-images {{
            margin: 15px 0;
        }}
        .key-points ul {{
            background: #f8f9fa;
            padding: 15px;
            border-radius: 6px;
            margin: 10px 0;
        }}
        .business-impact {{
            background: #e8f5e8;
            border-left: 4px solid #28a745;
        }}
        .technical-details {{
            font-family: 'Courier New', monospace;
        }}    </style>
</head>
<body>
    <header class="header">
        <h1>Aviation Weekly</h1>
        <p class="subtitle">The Weekly Aviation Industry Newsletter</p>
    </header>
    
    <div class="issue-info">
        <strong>Issue #{issue_number} • {date_str}</strong><br>
        <strong>Articles:</strong> {len(context.articles) if hasattr(context, 'articles') else 'N/A'} stories this week
    </div>
    
    <section class="section">
        <h2>Executive Summary</h2>
        <p>This week's aviation industry coverage includes {len(context.articles) if hasattr(context, 'articles') else 0} comprehensive stories across commercial aviation, defense, technology, and industry trends. Each article includes detailed analysis, key business insights, technical details, and supporting visuals where available.</p>
    </section>
    
    <section class="section">
        <h2>Featured Articles</h2>
        {create_article_cards(context)}
    </section>
    
    <footer class="closing">
        <h2>Looking Ahead</h2>
        <p>The aviation industry continues its transformation through technological innovation and strategic initiatives. These developments are reshaping how we approach aviation challenges and opportunities.</p>
        <p><strong>Aviation Weekly</strong> is curated to bring you the most relevant industry insights.</p>
    </footer>
    
</body>
</html>"""
    
    return html_template


def create_article_cards(context):
    """Generate HTML cards for articles with rich content"""
    if not hasattr(context, 'articles') or not context.articles:
        return "<p>No articles available this week.</p>"
    
    cards_html = ""
    
    for i, article in enumerate(context.articles[:15], 1):  # Limit to top 15 articles
        title = escape(article.get('title', 'Untitled Article'))
        summary = escape(article.get('summary', 'No summary available.'))
        url = escape(article.get('url', '#'))
        source = escape(article.get('source', 'Unknown Source'))
        category = escape(article.get('category', 'General'))
        key_points = article.get('key_points', [])
        business_impact = escape(article.get('business_impact', ''))
        technical_details = escape(article.get('technical_details', ''))
        images = article.get('images', [])
        relevance_score = article.get('relevance_score', 'N/A')
        
        # Create image gallery HTML
        image_html = ""
        if images and len(images) > 0:
            image_html = '<div class="article-images">'
            for img in images[:2]:  # Show max 2 images per article
                alt_text = escape(img.get('alt', img.get('caption', img.get('description', 'Article image'))))
                # Try multiple possible URL field names
                img_src = escape(img.get('src', img.get('url', '')))
                # Filter out placeholder/invalid URLs
                if img_src and img_src.startswith('http'):
                    image_html += f'<img src="{img_src}" alt="{alt_text}" style="max-width: 100%; height: auto; margin: 10px 0; border-radius: 4px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">'
            image_html += '</div>'
        
        # Create key points HTML
        key_points_html = ""
        if key_points:
            key_points_html = '<div class="key-points"><strong>Key Points:</strong><ul style="margin: 10px 0; padding-left: 20px;">'
            for point in key_points[:3]:  # Limit to 3 key points
                key_points_html += f'<li style="margin: 5px 0; color: #555;">{escape(point)}</li>'
            key_points_html += '</ul></div>'
        
        # Create business impact HTML
        business_impact_html = ""
        if business_impact:
            business_impact_html = f'<div class="business-impact" style="background: #f0f8ff; padding: 12px; border-radius: 6px; margin: 10px 0; border-left: 3px solid #0066cc;"><strong>Industry Impact:</strong> {business_impact}</div>'
        
        # Create technical details HTML
        technical_html = ""
        if technical_details and technical_details != 'N/A':
            technical_html = f'<div class="technical-details" style="font-size: 0.9em; color: #666; margin: 10px 0; padding: 8px; background: #f9f9f9; border-radius: 4px;"><strong>Technical:</strong> {technical_details}</div>'
        
        cards_html += f"""
        <article class="article-item">
            <h3>{title}</h3>
            <div class="meta">{category} • {source} • Relevance: {relevance_score}/10</div>
            {image_html}
            <p style="font-weight: 500; color: #333;">{summary}</p>
            {key_points_html}
            {business_impact_html}
            {technical_html}
            <a href="{url}" class="read-more" target="_blank" rel="noopener noreferrer" aria-label="Read full article: {title}">Read full article →</a>
        </article>"""
    
    return cards_html
