# Monday Morning PR Digest Agent

An AI agent that turns a pile of open GitHub pull requests into a short, ranked digest, so a team knows what to review first on Monday morning.

Built for **Gemini 4 Build Day** (OSCode x Quad AI), track: *Monday Morning Agent*.

**Live demo:** https://my-agent-775132731068.asia-south1.run.app/dev-ui/?app=my_agent

## What it does

Give it a public repo as `owner/name` (for example `google/adk-python`). It will:

- List open pull requests with author and link
- Check which files each important PR changes and how big it is
- Look at PR age, draft status and discussion level
- Surface open issues and stale PRs
- Report repo health (latest release and CI status)
- Write a digest: Review first, Quick wins, Stale or drafts, Issues needing attention

## Tech

- Google Agent Development Kit (ADK) and Gemini
- Tools written as plain Python functions that call the GitHub REST API
- Deployed on Google Cloud Run

## Try it

Open the live link, start a new session and ask:

> Give me a Monday digest for google/adk-python

## Run locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your Gemini API key and project ID
adk web --port 8080 agents
```

## Project layout

- `agents/my_agent/agent.py` : the agent, its instruction and tool list
- `agents/my_agent/extra_tools.py` : GitHub tools (PR details, issues, stale PRs, repo health)

## Next steps

- Post the digest to Slack or email
- Run on a schedule every Monday morning
- Support private repos with a token
