import re
import time
import sqlite3
from pathlib import Path

import pandas as pd
import chromadb
from dotenv import load_dotenv
from google import genai
from google.genai import types

# ---------- Settings ----------
BASE = Path(__file__).resolve().parent.parent      # the project root folder
load_dotenv(BASE / ".env")

MODEL = "gemini-3.1-flash-lite"
EMBED_MODEL = "gemini-embedding-001"
DB_URI = BASE.joinpath("database", "superstore.db").as_uri() + "?mode=ro"
CHROMA_PATH = str(BASE / "chroma_db")

client = genai.Client()
collection = chromadb.PersistentClient(path=CHROMA_PATH).get_collection("knowledge_base")


# ---------- LLM helper ----------
def ask(prompt, system=None, retries=2):
    for attempt in range(retries):
        try:
            config = types.GenerateContentConfig(system_instruction=system) if system else None
            response = client.models.generate_content(model=MODEL, contents=prompt, config=config)
            return response.text
        except Exception as e:
            print("LLM error:", str(e)[:200])
            time.sleep(15)
    return None


# ---------- Database ----------
def _read_schema():
    conn = sqlite3.connect(DB_URI, uri=True)
    schema_df = pd.read_sql("PRAGMA table_info(orders);", conn)
    conn.close()
    return "Table: orders\nColumns:\n" + "\n".join(
        f"- {row['name']} ({row['type']})" for _, row in schema_df.iterrows()
    )

SQL_SYSTEM = f"""You are a SQL expert for a SQLite database.

{_read_schema()}

Notes about the data:
- Each row is an order line (one product in one order).
- order_date is text in YYYY-MM-DD format; use strftime() for years and months.
- region values: Central, East, South, West.
- category values: Furniture, Office Supplies, Technology.
- discount is a decimal (0.2 means 20%).
- profit margin = SUM(profit) * 100.0 / SUM(sales).

Rules:
1. Return ONLY one SQLite SELECT query. No explanation, no markdown fences.
2. Use only the table and columns listed above.
3. Never use INSERT, UPDATE, DELETE, DROP, ALTER, CREATE or PRAGMA.
4. If the question cannot be answered from this table, return exactly: CANNOT_ANSWER
5. If the question assumes something that may not be true (for example, that a region is losing money),
   do not assume it. Write a query that shows the actual numbers needed to check the assumption.
6. For "why" questions, write a query that breaks the metric down and compares groups. Never claim a cause.
"""

FORBIDDEN = ["insert", "update", "delete", "drop", "alter", "create", "pragma",
             "attach", "detach", "replace", "truncate", "vacuum"]

def clean_sql(text):
    text = text.strip()
    text = re.sub(r"^```(?:sql)?", "", text, flags=re.IGNORECASE).strip()
    text = re.sub(r"```$", "", text).strip()
    return text.rstrip(";").strip()

def validate_sql(sql):
    lowered = sql.lower()
    if not (lowered.startswith("select") or lowered.startswith("with")):
        return False, "The query must start with SELECT or WITH."
    if ";" in sql:
        return False, "Only one statement is allowed."
    for word in FORBIDDEN:
        if re.search(rf"\b{word}\b", lowered):
            return False, f"Forbidden keyword: {word}"
    return True, ""

def run_sql(sql):
    conn = sqlite3.connect(DB_URI, uri=True)
    try:
        return pd.read_sql(sql, conn).head(1000)
    finally:
        conn.close()

def sql_part(question):
    """Returns (sql, table, message). The message explains a failure, or is None."""
    raw = ask(question, system=SQL_SYSTEM)
    if raw is None:
        return None, None, "The AI service did not respond. This can be a free-limit pause. Try again in a minute."
    sql = clean_sql(raw)
    if sql == "CANNOT_ANSWER":
        return None, None, "This cannot be answered from the sales table."
    ok, reason = validate_sql(sql)
    if not ok:
        return sql, None, f"Blocked for safety: {reason}"
    try:
        return sql, run_sql(sql), None
    except Exception as e:
        return sql, None, f"The generated SQL failed: {e}"


# ---------- Documents (RAG) ----------
RAG_SYSTEM = """You answer questions about a company's metric definitions, sample policies and analysis guidelines.
Rules:
1. Use ONLY the context provided. Do not use outside knowledge.
2. If the context does not contain the answer, say exactly: "I could not find this in the documents."
3. Keep the answer to 2 or 3 sentences.
4. Do not invent numbers or rules."""

def get_chunks(question, n=3):
    q = client.models.embed_content(model=EMBED_MODEL, contents=[question])
    res = collection.query(query_embeddings=[q.embeddings[0].values], n_results=n)
    return [
        {"source": res["metadatas"][0][i]["source"],
         "text": res["documents"][0][i],
         "distance": res["distances"][0][i]}
        for i in range(len(res["ids"][0]))
    ]

def docs_context(chunks):
    return "\n\n".join(f"[Source: {c['source']}]\n{c['text']}" for c in chunks)


# ---------- Router ----------
ROUTER_SYSTEM = """Classify the user's question. Reply with exactly one word:
SQL   - needs numbers from the sales database (totals, rankings, trends, comparisons)
DOCS  - asks about a definition, policy or guideline
BOTH  - needs numbers AND a definition or policy
OTHER - unrelated to the sales data, definitions or policies"""

def route(question):
    reply = ask(question, system=ROUTER_SYSTEM)
    if not reply:
        return "OTHER"
    word = re.sub(r"[^A-Z]", "", reply.strip().upper().split()[0])
    return word if word in {"SQL", "DOCS", "BOTH", "OTHER"} else "OTHER"


# ---------- The assistant ----------
NO_REPLY = "The AI service did not respond. This can be a free-limit pause. Try again in a minute."

def answer_question(question):
    out = {"question": question, "route": None, "sql": None,
           "table": None, "answer": None, "sources": []}

    path = route(question)
    out["route"] = path

    if path == "OTHER":
        out["answer"] = "I can only help with the Superstore sales data and its definitions and policies."
        return out

    msg = None
    if path in ("SQL", "BOTH"):
        out["sql"], out["table"], msg = sql_part(question)

    chunks = get_chunks(question) if path in ("DOCS", "BOTH") else []
    out["sources"] = [(c["source"], round(c["distance"], 3)) for c in chunks]

    if path == "SQL":
        out["answer"] = msg or "Here is the result from the database."
    elif path == "DOCS":
        out["answer"] = ask(f"Context:\n{docs_context(chunks)}\n\nQuestion: {question}",
                            system=RAG_SYSTEM) or NO_REPLY
    else:  # BOTH
        table_text = (out["table"].head(20).to_string(index=False)
                      if out["table"] is not None else "No database result.")
        prompt = (
            f"Question: {question}\n\n"
            f"Database result:\n{table_text}\n\n"
            f"Policy and definition context:\n{docs_context(chunks)}\n\n"
            "Write 3 to 4 plain sentences for a business manager. Rules:\n"
            "- Take numbers only from the database result.\n"
            "- Take rules and definitions only from the context.\n"
            "- Say clearly which part comes from the data and which from the policy.\n"
            "- If something is missing, say so. Do not claim a cause."
        )
        out["answer"] = ask(prompt) or NO_REPLY
        if msg:
            out["answer"] += f"\n\n(Database note: {msg})"
    return out


