# Quick Start Guide

Get your aviation newsletter agent running in 5 minutes!

## Step 1: Get an API Key

Choose ONE provider to start (pick the easiest for you):

### Option A: Google Gemini (FREE - Recommended for beginners)
1. Go to https://ai.google.dev/
2. Click "Get API key in Google AI Studio"
3. Create a new API key
4. Copy the key (starts with `AIza...`)

### Option B: OpenAI (Paid but highest quality)
1. Go to https://platform.openai.com/signup
2. Add payment method
3. Go to https://platform.openai.com/api-keys
4. Create new secret key
5. Copy the key (starts with `sk-...`)

### Option C: Groq (FREE - Fast inference)
1. Go to https://console.groq.com/
2. Sign up/login
3. Go to API Keys section
4. Create new key
5. Copy the key (starts with `gsk_...`)

## Step 2: Set Up the Project

```bash
# Navigate to the project folder
cd Aviagent

# Install dependencies
pip install requests

# Set your API key (choose one based on Step 1)
# For Gemini:
export GEMINI_API_KEY="AIzaYour-key-here"

# For OpenAI:
export OPENAI_API_KEY="sk-your-key-here"

# For Groq:
export GROQ_API_KEY="gsk_your-key-here"
```

## Step 3: Run It!

```bash
python aviation_newsletter_agent.py
```

That's it! The agent will:
1. Collect recent aviation articles
2. Analyze them
3. Generate a professional newsletter
4. Save it to files

## Output Files

After running, you'll find:
- `aviation_newsletter_YYYYMMDD_HHMM.txt` - Plain text version
- `aviation_newsletter_YYYYMMDD_HHMM.html` - Email-ready HTML
- `aviation_newsletter_YYYYMMDD_HHMM.json` - Structured data

## Troubleshooting

### "No API key found!"
- Make sure you exported the environment variable in the same terminal
- Check the key starts with the correct prefix (AIza/sk-/gsk_)
- Try: `echo $GEMINI_API_KEY` to verify it's set

### "API Error 401"
- Your API key is invalid or expired
- For Gemini: Make sure you enabled the Generative Language API
- For OpenAI: Check you have billing set up

### "No articles found"
- This is expected in demo mode
- The RSS feeds might be temporarily unavailable
- The agent will use example data to complete the workflow

## Next Steps

1. **Add more providers** for reliability:
   ```bash
   export OPENAI_API_KEY="sk-..."
   export GEMINI_API_KEY="AIza..."
   ```

2. **Customize RSS sources** - Edit `self.sources` in the Python file

3. **Schedule daily runs**:
   ```bash
   # Add to crontab (adjust path to where you cloned the project)
   0 8 * * * cd /path/to/Aviagent && python main_agent.py
   ```

4. **Use different providers**:
   ```bash
   # Specify provider
   python aviation_newsletter_agent.py --provider=gemini
   
   # Use mixed providers for different agents
   python aviation_newsletter_agent.py --mixed
   ```

## Need Help?

Check the main README.md for more detailed documentation.
