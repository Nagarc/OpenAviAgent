# Aviagent — Aviation Newsletter Generator

An open-source AI agent that automatically collects aviation industry news, analyzes it, and produces a professional newsletter — all from a single command.

Built as a hobby project. No server required. Runs locally with any major LLM provider.

## How It Works

Aviagent runs a 5-stage pipeline, each stage powered by an LLM call:

```
Collector → Analyzer → Generator → Quality Checker → Distributor
```

| Stage | What it does |
|---|---|
| **Collector** | Fetches recent articles from the RSS sources in `sources.json` |
| **Analyzer** | Identifies trends, business impact, and story importance |
| **Generator** | Writes a polished newsletter from the analysis |
| **Quality Checker** | Reviews the draft for accuracy and completeness |
| **Distributor** | Formats output as plain text, HTML, and JSON |

Output files are saved locally: `aviation_newsletter_<timestamp>.{txt,html,json}`

## Supported LLM Providers

You only need **one** provider to run the agent. Having multiple enables automatic fallback.

| Provider | Free Tier | Best For | Env Variable |
|---|---|---|---|
| **Google Gemini** | ✅ Yes | Beginners, long context | `GEMINI_API_KEY` |
| **Groq** | ✅ Yes | Fast inference | `GROQ_API_KEY` |
| **OpenAI** | ❌ Paid | Highest quality output | `OPENAI_API_KEY` |
| **Anthropic Claude** | ❌ Paid | Nuanced analysis | `ANTHROPIC_API_KEY` |
| **xAI Grok** | ❌ Paid | Real-time data | `GROK_API_KEY` |

## Quick Start

```bash
# 1. Clone and install
git clone https://github.com/Nagarc/Aviagent.git
cd Aviagent
pip install -r requirements.txt

# 2. Set at least one API key
export GEMINI_API_KEY="AIza..."   # Free: https://ai.google.dev/
# or
export GROQ_API_KEY="gsk_..."     # Free: https://console.groq.com/

# 3. Run
python main_agent.py
```

See [QUICKSTART.md](QUICKSTART.md) for detailed setup instructions.

## Usage

```bash
# Default (auto-selects best available provider)
python main_agent.py

# Use a specific provider
python main_agent.py --provider=gemini
python main_agent.py --provider=groq
python main_agent.py --provider=openai

# Distribute work across multiple providers
python main_agent.py --mixed

# Run the pipeline multiple times (e.g. for testing)
python main_agent.py --loop 3

# Two-stage quality mode (draft + editorial refinement)
python main_agent.py --staging

# Use a custom sources file
python main_agent.py --sources-file=my_sources.json
```

## Customizing News Sources

Sources are defined in `sources.json`. Add, remove, or disable entries freely:

```json
{
  "sources": [
    {
      "name": "Simple Flying",
      "url": "https://simpleflying.com/feed/",
      "enabled": true,
      "category": "Commercial Aviation"
    },
    {
      "name": "My Custom Feed",
      "url": "https://example.com/feed/",
      "enabled": false,
      "category": "Custom"
    }
  ]
}
```

Set `"enabled": false` to temporarily skip a source without removing it.

## Configuration

Copy `.env.example` to `.env` and fill in your keys:

```bash
cp .env.example .env
```

You only need to fill in the providers you want to use. All entries are optional.

## Cost Estimates (per newsletter run)

| Provider | Estimated Cost |
|---|---|
| Google Gemini | Free (within quota) |
| Groq | Free (within quota) |
| OpenAI GPT-4 | ~$0.10–0.30 |
| Anthropic Claude | ~$0.15–0.40 |

## Project Structure

```
Aviagent/
├── main_agent.py          # Entry point — orchestrates all agents
├── agents/
│   ├── shared.py          # NewsContext dataclass + LLMClient
│   ├── collector_agent.py # Stage 1: fetch articles
│   ├── analyzer_agent.py  # Stage 2: trend analysis
│   ├── generator_agent.py # Stage 3: newsletter writing
│   ├── quality_agent.py   # Stage 4: quality check
│   └── distributor_agent.py # Stage 5: format output
├── sources.json           # RSS feed sources
├── requirements.txt       # Python dependencies (just `requests`)
├── .env.example           # API key template
└── QUICKSTART.md          # Step-by-step setup guide
```

## Requirements

- Python 3.8+
- `requests` library (`pip install requests`)
- At least one LLM provider API key

## Contributing

Contributions are welcome. Open an issue to discuss larger changes before submitting a PR.

Some ideas for contribution:
- Add new RSS feed sources to `sources.json`
- Add support for new LLM providers in `agents/shared.py`
- Add email delivery integration (SMTP / SendGrid)
- Add a web UI or scheduled cron wrapper

## License

MIT License — see [LICENSE](LICENSE) for details.

