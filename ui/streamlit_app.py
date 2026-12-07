"""Chat UI for the SD 735 Course TA. It calls the FastAPI POST /ask endpoint.

Run:  streamlit run ui/streamlit_app.py
Point at a local API instead of Render:  API_URL=http://localhost:8000 streamlit run ui/streamlit_app.py
"""

import os

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "https://ai-eng-bootcamp-tz11.onrender.com").rstrip("/")

st.set_page_config(page_title="SD 735 Course TA", page_icon="🎓")
st.title("SD 735 Course TA")
st.caption(
    "Ask about SD 735 Agile Software Development: what's due, weekly topics, "
    "and LinkedIn Learning courses. The TA coaches you; it won't do your graded work."
)

with st.sidebar:
    st.markdown("**Connected to**")
    st.code(f"{API_URL}/ask", language=None)
    if st.button("New conversation"):
        st.session_state.history = []
        st.rerun()
    st.caption("The free server can take up to a minute to wake up on the first question.")

# Each turn: {"role": "user" | "assistant", "content": str, "details": dict | None}
if "history" not in st.session_state:
    st.session_state.history = []


def show_details(data: dict) -> None:
    """Show the structured fields /ask returned, under the answer."""
    if data.get("declined_homework"):
        st.info("Declined to do graded work; coaching instead.")
    if data.get("needs_professor"):
        st.warning("This one needs the professor. Contact them directly.")
    with st.expander("Details"):
        col1, col2, col3 = st.columns(3)
        col1.metric("Confidence", f"{data.get('confidence', 0):.2f}")
        col2.metric("Tokens", data.get("tokens_used", 0))
        col3.metric("Cost (USD)", f"${data.get('cost_usd', 0):.6f}")
        sources = data.get("sources") or []
        st.markdown("**Sources:** " + (", ".join(sources) if sources else "none"))
        st.markdown(f"**Model:** `{data.get('model', '')}`")


# Replay the conversation so far.
for turn in st.session_state.history:
    with st.chat_message(turn["role"]):
        st.markdown(turn["content"])
        if turn.get("details"):
            show_details(turn["details"])

if prompt := st.chat_input("Ask the TA a question"):
    st.session_state.history.append({"role": "user", "content": prompt, "details": None})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Send the whole conversation so the TA remembers earlier turns.
    payload = {
        "messages": [
            {"role": t["role"], "content": t["content"]} for t in st.session_state.history
        ]
    }

    with st.chat_message("assistant"):
        try:
            with st.spinner("Thinking..."):
                response = requests.post(f"{API_URL}/ask", json=payload, timeout=90)
                response.raise_for_status()
                data = response.json()
        except requests.RequestException as error:
            st.session_state.history.pop()  # let the student retry the same question
            st.error(f"Couldn't reach the TA API: {error}")
            st.stop()

        st.markdown(data["answer"])
        show_details(data)

    st.session_state.history.append(
        {"role": "assistant", "content": data["answer"], "details": data}
    )
