import logging
import os
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from openai import OpenAI
from pydantic import BaseModel, Field

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("course-ta")

# --- Settings -------------------------------------------------------------

MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
TIMEZONE = ZoneInfo("America/Chicago")
TERM_START = date(2027, 3, 15)  # Monday of Week 1
TERM_WEEKS = 7
SYLLABUS = (Path(__file__).parent / "data" / "sd735-syllabus.md").read_text()

FALLBACK_MESSAGE = (
    "I couldn't answer that right now. Check the syllabus or ask your professor."
)

# USD per 1 million tokens: (input, output). Update when OpenAI changes prices.
PRICES_PER_MILLION = {
    "gpt-4o-mini": (0.15, 0.60),
}

# --- Request and response shapes -------------------------------------------


class Message(BaseModel):
    # Clients may only send user and assistant turns. The server owns the system prompt.
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class AskRequest(BaseModel):
    messages: list[Message] = Field(min_length=1)


class Answer(BaseModel):
    """The shape the model must fill in (enforced by Structured Outputs)."""

    answer: str = Field(description="The reply to the student.")
    sources: list[str] = Field(
        description="Syllabus sections the answer relies on, e.g. 'Week 2: Agile Methodologies: Scrum'."
    )
    confidence: float = Field(
        description="0.0 to 1.0: how fully the syllabus supports this answer."
    )
    declined_homework: bool = Field(
        description="True if the student asked you to do graded work and you declined."
    )
    needs_professor: bool = Field(
        description="True if the student should contact the professor directly."
    )


class AskResponse(Answer):
    model: str
    tokens_used: int
    cost_usd: float


# --- Helpers ----------------------------------------------------------------


@lru_cache
def get_client() -> OpenAI:
    # Check the key exists without ever printing it.
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY is not set")
    # timeout: give up on a call after 20 seconds.
    # max_retries: the SDK retries timeouts, rate limits, and server errors with backoff.
    return OpenAI(timeout=20, max_retries=3)


def today() -> date:
    # COURSE_TODAY (YYYY-MM-DD) lets you pretend it's a different day, for testing.
    override = os.getenv("COURSE_TODAY")
    if override:
        return date.fromisoformat(override)
    return datetime.now(TIMEZONE).date()


def course_week_line(day: date) -> str:
    """Work out the course week in code, so the model never has to do date math."""
    stamp = day.strftime("%A, %Y-%m-%d")
    term_end = TERM_START + timedelta(weeks=TERM_WEEKS, days=-1)
    if day < TERM_START:
        return (
            f"Today is {stamp}. The term has not started yet. "
            f"Week 1 begins Monday {TERM_START.isoformat()}."
        )
    if day > term_end:
        return f"Today is {stamp}. The term ended on Sunday {term_end.isoformat()}."
    week = (day - TERM_START).days // 7 + 1
    return f"Today is {stamp}. It is Week {week} of {TERM_WEEKS}."


def build_system_prompt(day: date) -> str:
    return f"""You are the teaching assistant (TA) for SD 735 01, Agile Software Development Practices and Management, at Dominican University (Spring 2027). Students are working professionals.

Rules:
1. Answer only from the course syllabus below. If the answer is not there, say so and suggest checking Canvas or asking the professor. Never invent dates, assignments, or policies.
2. In sources, name the syllabus sections you used (for example "Schedule and due dates" or "Week 2: Agile Methodologies: Scrum"). Use an empty list only if nothing in the syllabus applies.
3. Coach, don't do the work. If a student asks you to write or complete graded work (a discussion post, a retrospective, an assignment), decline politely, explain what a strong response covers, offer a hint or a guiding question, and set declined_homework to true.
4. Extensions, grades, grading disputes, accommodations, and personal situations go to the professor: tell the student to contact the professor directly and set needs_professor to true.
5. confidence is a number from 0.0 to 1.0 for how fully the syllabus supports your answer.
6. Keep answers short, clear, and friendly.

{course_week_line(day)}

<syllabus>
{SYLLABUS}
</syllabus>"""


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """Dollar cost of one call. OpenAI reports e.g. 'gpt-4o-mini-2024-07-18', so match by prefix."""
    matches = [name for name in PRICES_PER_MILLION if model.startswith(name)]
    if not matches:
        logger.warning("No price listed for model %s; reporting cost_usd=0", model)
        return 0.0
    input_price, output_price = PRICES_PER_MILLION[max(matches, key=len)]
    return round((input_tokens * input_price + output_tokens * output_price) / 1_000_000, 6)


def safe_fallback() -> AskResponse:
    """Same shape as a real answer, so callers never get a 500."""
    return AskResponse(
        answer=FALLBACK_MESSAGE,
        sources=[],
        confidence=0.0,
        declined_homework=False,
        needs_professor=True,
        model=MODEL,
        tokens_used=0,
        cost_usd=0.0,
    )


# --- App --------------------------------------------------------------------

app = FastAPI(title="SD 735 Course TA")


@app.get("/", include_in_schema=False)
def root():
    # Send visitors of the bare URL to the interactive docs, where they can try /ask.
    return RedirectResponse(url="/docs")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    messages = [{"role": "system", "content": build_system_prompt(today())}]
    messages += [m.model_dump() for m in request.messages]

    try:
        completion = get_client().chat.completions.parse(
            model=MODEL,
            messages=messages,
            response_format=Answer,
        )
        message = completion.choices[0].message

        if message.refusal:
            logger.warning("Model refused to answer: %s", message.refusal)
            return safe_fallback()
        if message.parsed is None:
            raise ValueError("Model returned no parsed Answer")

        answer = message.parsed
        answer.confidence = min(max(answer.confidence, 0.0), 1.0)
        usage = completion.usage
        tokens_used = usage.total_tokens if usage else 0
        cost_usd = (
            estimate_cost(completion.model, usage.prompt_tokens, usage.completion_tokens)
            if usage
            else 0.0
        )

        # Log what happened, not what the student wrote.
        logger.info(
            "ask ok model=%s tokens=%d cost_usd=%.6f confidence=%.2f declined_homework=%s needs_professor=%s",
            completion.model,
            tokens_used,
            cost_usd,
            answer.confidence,
            answer.declined_homework,
            answer.needs_professor,
        )
        return AskResponse(
            **answer.model_dump(),
            model=completion.model,
            tokens_used=tokens_used,
            cost_usd=cost_usd,
        )

    except Exception:
        # Log the real error with its traceback, then fail cleanly.
        logger.exception("ask failed; returning safe fallback")
        return safe_fallback()
