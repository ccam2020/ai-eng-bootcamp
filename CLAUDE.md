# ai-eng-bootcamp

<project>
Caralanay's working repo for the TAI Labs Agentic AI Engineering Bootcamp (Maven cohort, 2026-11-30 to 2026-12-31).
Each live session ends with working code pushed to this repo. Five mini-projects build toward one capstone (topic not chosen yet).
Course notes live one level up, in ../ (course overview and pre-course prep files).
</project>

<stack>
- Python 3.11+ with a virtual environment in .venv/
- FastAPI for the app (starting with /health, then POST /ask in Session 1)
- python-dotenv to load secrets from .env
- OpenAI API (gpt-4o-mini) for Session 1; Anthropic API added before Session 3
- Later in the course: RAG and embeddings, LangGraph, MCP, A2A, evals
- Git and GitHub for version control
</stack>

<secrets>
- API keys live only in .env (OPENAI_API_KEY, and later ANTHROPIC_API_KEY).
- Never print, echo, log, or display the contents of .env or any key value.
- Never hardcode a key in source code. Always read it from the environment.
- .env is in .gitignore. Never remove it from .gitignore and never commit it.
- Before any git commit, check that no secrets are staged.
</secrets>

<how_to_work_with_me>
- I'm learning AI engineering through this course. Explain what each step does and why, in plain language, before or as you do it.
- Show me the exact commands to run and what output to expect.
- Show me your plan before any multi-step change.
- Ask before deleting files.
- Never use em dashes in anything you write for me.
- When something breaks, help me read the error first, then fix it.
</how_to_work_with_me>

<conventions>
- Keep one live file per thing; use git history instead of copied or renamed files.
- File and folder names: lowercase kebab-case. Python modules: snake_case.
- Dates: YYYY-MM-DD.
- Write short, clear commit messages describing what changed.
</conventions>
