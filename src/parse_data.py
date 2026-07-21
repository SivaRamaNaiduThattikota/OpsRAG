"""
OpsRAG data parser.
Reads the raw Stack Overflow CSV (from SEDE), cleans it, and produces one
clean question + best-answer record per question.
Run:  python src/parse_data.py
"""

import os
import pandas as pd
from bs4 import BeautifulSoup

# ---- config ----
RAW_PATH = "data/raw/stackoverflow_devops.csv"
OUT_PATH = "data/clean/opsrag_clean.parquet"
MAX_ANSWER_CHARS = 8000      # drop answers longer than this (hex-dump monsters)
MIN_ANSWER_CHARS = 20        # drop near-empty answers
PREFER_ACCEPTED = True       # True: accepted wins if it exists, else top score


def strip_html(raw: str) -> str:
    """Turn stored HTML body into clean readable text, keeping code content."""
    if not isinstance(raw, str):
        return ""
    text = BeautifulSoup(raw, "lxml").get_text(separator=" ")
    return " ".join(text.split())


def load_raw(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    print(f"[load] raw rows: {len(df):,}")
    print(f"[load] unique questions: {df['QuestionId'].nunique():,}")
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["q_text"] = (df["QuestionTitle"].fillna("") + " "
                    + df["QuestionBody"].map(strip_html))
    df["a_text"] = df["AnswerBody"].map(strip_html)

    before = len(df)
    df["a_len"] = df["a_text"].str.len()
    df = df[(df["a_len"] >= MIN_ANSWER_CHARS) & (df["a_len"] <= MAX_ANSWER_CHARS)]
    print(f"[clean] dropped {before - len(df):,} rows by answer length "
          f"(<{MIN_ANSWER_CHARS} or >{MAX_ANSWER_CHARS} chars)")
    return df


def dedupe(df: pd.DataFrame, prefer_accepted: bool) -> pd.DataFrame:
    """Keep one best answer per question."""
    if prefer_accepted:
        df = df.sort_values(["IsAccepted", "AnswerScore"], ascending=[False, False])
    else:
        df = df.sort_values("AnswerScore", ascending=False)
    best = df.groupby("QuestionId", as_index=False).first()
    print(f"[dedupe] one-best-answer-per-question rows: {len(best):,} "
          f"(prefer_accepted={prefer_accepted})")
    return best


def main():
    df = load_raw(RAW_PATH)
    df = clean(df)
    best = dedupe(df, PREFER_ACCEPTED)

    # comparison: how many records differ between the two rules?
    alt = dedupe(df, not PREFER_ACCEPTED)
    merged = best.merge(alt[["QuestionId", "AnswerId"]],
                        on="QuestionId", suffixes=("", "_alt"))
    diff = (merged["AnswerId"] != merged["AnswerId_alt"]).sum()
    print(f"[compare] questions where the two rules differ: {diff:,}")

    # Keep QuestionId + AnswerId so the RAG layer can cite the exact Stack Overflow
    # source: stackoverflow.com/q/{QuestionId} and stackoverflow.com/a/{AnswerId}.
    # QuestionTitle stays as its own column for clean result display.
    keep = best[["QuestionId", "AnswerId", "QuestionTitle", "q_text", "a_text", "Tags",
                 "QuestionScore", "AnswerScore", "IsAccepted", "a_len"]]
    os.makedirs("data/clean", exist_ok=True)
    keep.to_parquet(OUT_PATH, index=False)
    print(f"[save] wrote {len(keep):,} clean records -> {OUT_PATH}")


if __name__ == "__main__":
    main()