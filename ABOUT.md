# About Aviagent

## What Is It?

**Aviagent** is an open-source Python tool that automatically reads 25 aviation news feeds, analyzes the week's trends with an LLM, writes a professional newsletter, fact-checks its own output, and saves it as HTML, TXT, and JSON — all from a single command.

No server. No subscription. Runs entirely on your machine.

---

## Why I Built It

I'm an aviation enthusiast who was manually reading a dozen sites every week just to stay current. The reading wasn't the problem — the *aggregation* was. Too many tabs, too much repetition, too easy to miss something important.

I wanted something that would:
- Pull from many sources, not just one or two
- Surface *trends* across articles, not just a list of headlines
- Write something actually readable — not a raw feed dump
- Be free (or near-free) to run as a hobby tool

The answer was a multi-agent AI pipeline. Each stage does one job well, passes its output to the next, and the whole thing runs in a few minutes.

---

## How It Works

Aviagent runs five LLM-powered agents in sequence:

```
Collector → Analyzer → Generator → Quality Checker → Distributor
```

### 1. Collector
Fetches real articles from 25 aviation RSS feeds — Simple Flying, Aviation Week, The Aviationist, General Aviation News, and more. Each article is scored for relevance by the LLM before being passed forward. Includes SSRF protection to block requests to private/internal hosts.

### 2. Analyzer
Reads up to 20 articles and identifies 3–5 major industry trends, ranks the top stories by importance, and produces a structured business impact assessment.

### 3. Generator
Writes a professional ~1,500–2,500 word newsletter with an executive summary, trend deep-dives, and highlighted article summaries. Only the top 15 articles by relevance score are included.

### 4. Quality Checker
A second LLM pass reviews the draft independently — checking for inaccuracies, weak structure, and unclear writing. Returns an improved version alongside a confidence score.

### 5. Distributor
Wraps the final newsletter in a styled HTML email template with a persistent issue number, then saves output as `.txt`, `.html`, and `.json`.

---

## Technical Highlights

**Multi-provider LLM support**
Works with OpenAI (GPT-4), Google Gemini, Groq (Llama 3.3), Anthropic Claude, and Cohere. Free tiers on Gemini and Groq make this zero-cost for hobby use. You only need one provider configured to run.

**Automatic fallback with backoff**
If a provider hits a rate limit (429/503), the client retries with exponential backoff (2s → 4s → 8s) then cascades to the next available provider. Groq is preferred as the immediate fallback if configured.

**Provider routing per agent**
When using `--mixed` mode, different agents use different providers — for example, the writer uses your best model while the analyzer uses a faster/cheaper one. This cuts cost without sacrificing output quality.

**Self-reviewing output**
The quality checker agent is independent of the generator — it doesn't share context, so it reviews the newsletter the same way a human editor would, catching things the generator assumed were fine.

**Configurable sources, no code changes**
All 25 RSS sources live in `sources.json`. Add a new feed, disable one temporarily, or swap the whole list — without touching any Python.

---

## Supported Providers

| Provider | Free Tier | Env Variable |
|---|---|---|
| Google Gemini | ✅ Yes | `GEMINI_API_KEY` |
| Groq (Llama 3.3) | ✅ Yes | `GROQ_API_KEY` |
| OpenAI GPT-4 | ❌ Paid | `OPENAI_API_KEY` |
| Anthropic Claude | ❌ Paid | `ANTHROPIC_API_KEY` |
| Cohere Command R+ | Limited free | `COHERE_API_KEY` |

---

## Get Started

```bash
git clone https://github.com/Nagarc/Aviagent.git
cd Aviagent
pip install -r requirements.txt
export GEMINI_API_KEY="AIzaSy..."   # Free at https://ai.google.dev/
python main_agent.py
```

Full setup guide: [QUICKSTART.md](QUICKSTART.md)

---

## License

MIT — free to use, modify, and build on.
