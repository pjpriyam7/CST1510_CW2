"""
ai.py -creating an AI assistant

"""

import os

from openai import OpenAI, OpenAIError

AI_PROVIDER = "groq"            # "groq" or "openai"
AI_SETTINGS = {
    "groq":   {"base_url": "https://api.groq.com/openai/v1", "model": "openai/gpt-oss-120b"},
    "openai": {"base_url": None,                              "model": "gpt-4o-mini"},
}
# Model names change. Set the AI_MODEL environment variable to try another one without editing code.

MAX_HISTORY_MESSAGES = 10       # only the latest messages are resent, to keep each request small

SYSTEM_PROMPT = (
    "You are a careful data assistant inside a small app. You are given a summary "
    "of the app's dataset. Answer using only that summary. If the summary does not "
    "contain the answer, say so instead of guessing. Keep answers short."
)


def build_data_summary(df, sample_rows=5, top_n=3):
    """Turn a DataFrame into a short piece of text the AI can read.

    A summary is sent instead of the whole table: it is cheaper and faster,
    and the rest of the data stays private.
    """
    lines = [f"The dataset has {len(df)} rows and these columns: {', '.join(df.columns)}."]

    numbers = df.select_dtypes("number").drop(columns=["row_id"], errors="ignore")
    texts = df.select_dtypes(exclude="number")

    if not numbers.empty:
        lines.append("Numeric columns (count, mean, min, max):")
        lines.append(numbers.describe().loc[["count", "mean", "min", "max"]].round(2).to_string())

    for column in texts.columns:
        if 1 < df[column].nunique() <= 20:                       # a short list of categories
            counts = df[column].value_counts().head(10)
            lines.append(f"Rows per {column}: " + ", ".join(f"{k}: {v}" for k, v in counts.items()))

        # The highest rows for each number column, with each repository's language
    if not numbers.empty and not texts.empty:
        label = texts.columns[0]
        for column in numbers.columns:
            top = df.nlargest(top_n, column)
            lines.append(f"Highest {column}: " + ", ".join(
                f"{r[label]} ({r[column]}, language: {r.get('language', 'unknown')})"
                for _, r in top.iterrows()))

    lines.append(f"First {sample_rows} rows:")
    lines.append(df.head(sample_rows).to_string(index=False))
    return "\n".join(lines)


def make_client(api_key):
    """Create the AI client for the provider chosen above."""
    settings = AI_SETTINGS[AI_PROVIDER]
    return OpenAI(api_key=api_key, base_url=settings["base_url"])


def ask_ai(question, df, api_key=None, history=None, client=None):
    """Ask one question about the data. Returns the answer as text.

    history: the earlier chat, a list of {"role": ..., "content": ...} dictionaries.
    client:  can be passed in for testing, so no real network call is made.
    """
    if client is None:
        if not api_key:
            return "No API key found. See the Ask AI page for how to add one."
        client = make_client(api_key)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": build_data_summary(df)},
    ]
    messages += (history or [])[-MAX_HISTORY_MESSAGES:]
    messages.append({"role": "user", "content": question})

    model = os.environ.get("AI_MODEL") or AI_SETTINGS[AI_PROVIDER]["model"]
    try:
        response = client.chat.completions.create(model=model, messages=messages, temperature=0.2)
    except OpenAIError as error:
        return f"The AI service returned an error: {error}"
    return response.choices[0].message.content