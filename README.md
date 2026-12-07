# SD 735 Course TA

A course teaching assistant API for **SD 735 01, Agile Software Development Practices and Management** (Dominican University, Spring 2027). Students ask questions about the course, and it answers from the syllabus with citations. It coaches students instead of doing their graded work.

This repo is my work for the TAI Labs Agentic AI Engineering Bootcamp (Maven, 2026-11-30 to 2026-12-31). Each session adds a layer to the same project. This is Session 1: Foundations, a reliable, deployed `/ask` endpoint.

- **Live URL:** https://ai-eng-bootcamp-tz11.onrender.com (try `/health` or `/docs`; the free tier may take up to a minute to wake up)
- **Stack:** Python 3.13, FastAPI, Pydantic, OpenAI API (`gpt-4o-mini`), Streamlit, Docker, Render

## Endpoints

### `GET /health`

Returns `{"status": "ok"}` when the app is running.

### `POST /ask`

Send the conversation as a list of messages. Only `user` and `assistant` roles are accepted; the server adds its own system prompt.

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "What is due this week, and what exactly do I need to do?"}]}'
```

Example response (with `COURSE_TODAY=2027-04-07`, Week 4):

```json
{
  "answer": "This week (Week 4), you need to complete the LinkedIn Learning course on Agile Planning and Estimation and post to the discussion board. Both tasks are due by Sunday, April 11, 2027, at 11:59 PM (Central Time).",
  "sources": ["Schedule and due dates", "Week 4: Agile Planning and Estimation"],
  "confidence": 1.0,
  "declined_homework": false,
  "needs_professor": false,
  "model": "gpt-4o-mini-2024-07-18",
  "tokens_used": 1388,
  "cost_usd": 0.000257
}
```

| Field | Meaning |
|---|---|
| `answer` | The reply to the student |
| `sources` | Syllabus sections the answer relies on |
| `confidence` | 0.0 to 1.0, how fully the syllabus supports the answer |
| `declined_homework` | `true` if the student asked for graded work to be done for them |
| `needs_professor` | `true` if the student should contact the professor (extensions, grades) |
| `model` | The model that answered |
| `tokens_used` | Total tokens for the call |
| `cost_usd` | Estimated cost of the call in US dollars, from input and output token prices |

Interactive docs are at `/docs` when the app is running.

## Chat UI (Streamlit)

[`ui/streamlit_app.py`](ui/streamlit_app.py) is a chat window that calls `POST /ask`, keeps the conversation history, and shows each answer's sources, confidence, flags, tokens, and cost under a **Details** section.

```bash
pip install -r ui/requirements.txt
streamlit run ui/streamlit_app.py
```

It opens at http://localhost:8501 and talks to the live Render API by default. To use a local API instead:

```bash
API_URL=http://localhost:8000 streamlit run ui/streamlit_app.py
```

## How it stays reliable

- **Structured Outputs:** the model must return the Pydantic `Answer` shape.
- **Timeout and retries:** 20 second timeout, up to 3 retries with backoff on temporary failures.
- **Safe fallback:** any failure returns the same shape with `confidence: 0.0` and "I couldn't answer that right now. Check the syllabus or ask your professor." Never a 500.
- **Logged errors:** failures are logged with the real error. Student messages and keys are not logged.
- **Dates in code:** the current course week is computed in Python and given to the model, so the model never does date math.
- **Input checks:** empty message lists and client-sent `system` messages are rejected with a 422.

## Configuration

| Variable | Required | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | Yes | OpenAI API key. Keep it in `.env` locally and in the host's settings in production. Never commit it. |
| `OPENAI_MODEL` | No | Model to use. Defaults to `gpt-4o-mini`. |
| `COURSE_TODAY` | No | Pretend today is this date (`YYYY-MM-DD`) for testing or demos. Defaults to the real date in Central Time. |

The syllabus the TA answers from lives in [`data/sd735-syllabus.md`](data/sd735-syllabus.md).

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
echo "OPENAI_API_KEY=your-key-here" > .env
uvicorn main:app --reload
```

Then open http://localhost:8000/docs, or use the `curl` example above.

## Deploy (Render)

The `Dockerfile` packages the app; `.dockerignore` keeps `.env` and `.venv` out of the image.

1. On Render, create a **Web Service** from this GitHub repo.
2. Language: **Docker**. Instance type: **Free**. Health check path: `/health`.
3. Add environment variables: `OPENAI_API_KEY` (and optionally `OPENAI_MODEL`, `COURSE_TODAY`).
4. Deploy. Render builds the image and serves it at an `onrender.com` URL.

On the free tier the service sleeps after about 15 minutes without traffic, so the first request after that can take up to a minute.

## Roadmap

| Session | What gets added |
|---|---|
| 1. Foundations | `/ask` answers from the syllabus with structured output (this version) |
| 2. RAG | Answers from readings and Canvas pages, with citations |
| 3. Agents | User story coaching, due date tools, hand-offs to the professor |
| 4. Evals + Memory | Test set of student questions; checks for citations and homework refusals |
| 5. Production | Slack bot and Demo Day |
