import os
import sqlite3
from typing import List, Dict, Any, Tuple

from dotenv import load_dotenv

load_dotenv()

# LangChain + OpenAI
from langchain_openai import OpenAI, OpenAIEmbeddings
from qdrant_client import QdrantClient

# Config
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "db", "entities.db")
SCHEMA_FILE = os.path.join(os.path.dirname(__file__), "..", "ner", "schemas.txt")
QDRANT_URL = os.environ.get("QDRANT_URL", "http://localhost:6333")
QDRANT_COLLECTION = os.environ.get("QDRANT_COLLECTION", "C4S")


def load_schema_text(path: str = SCHEMA_FILE) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def generate_sql_from_query(user_query: str, schema_text: str) -> str:
    """
    Ask the LLM to produce a single SQL statement that answers the user query.
    The model is instructed to return only the SQL query (no commentary).
    """
    prompt = (
        "You are given an SQLite database schema and must produce a single valid SQL query (no explanations)\n"
        "Schema:\n" + schema_text + "\n"
        "User question: " + user_query + "\n"
        "Return only the SQL statement that will retrieve rows useful to answer the question. Use joins if needed.\n"
        "If no rows are relevant return a query that selects no rows (e.g. SELECT * FROM table WHERE 0).\n"
    )

    llm = OpenAI(model="gpt-4o-mini", temperature=0)
    resp = llm(prompt)

    # Try to extract SQL from response (strip markdown fences)
    sql = resp.strip()
    if sql.startswith("```"):
        # remove fences
        sql = "\n".join(sql.splitlines()[1:-1])
    return sql


def execute_sql(sql: str, db_path: str = DB_PATH) -> Tuple[List[str], List[Tuple[Any, ...]]]:
    """Execute SQL against the sqlite database and return column names and rows."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(sql)
    rows = cur.fetchall()
    columns = rows[0].keys() if rows else []
    # convert rows to plain tuples/dicts downstream
    result_rows = [tuple(r) for r in rows]
    conn.close()
    return list(columns), result_rows


def vector_search(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """Search Qdrant vector store and return hits with payload and score."""
    embeddings = OpenAIEmbeddings(model="text-embedding-3-large")
    qdrant = QdrantClient(url=QDRANT_URL)

    qvec = embeddings.embed_query(query)

    # qdrant_client.search returns hits with .payload and .score
    hits = qdrant.search(collection_name=QDRANT_COLLECTION, query_vector=qvec, limit=top_k, with_payload=True)

    results = []
    for h in hits:
        results.append({
            "id": getattr(h, "id", None) or h.get("id"),
            "payload": getattr(h, "payload", None) or h.get("payload"),
            "score": getattr(h, "score", None) or h.get("score"),
        })
    return results


def combine_and_generate_answer(user_query: str, sql: str, sql_columns: List[str], sql_rows: List[Tuple[Any, ...]],
                                vector_hits: List[Dict[str, Any]]) -> Tuple[str, Dict[str, Any]]:
    """Combine SQL rows and vector hits into a single prompt and ask the LLM to generate the final answer.
    Returns (answer_text, metadata) where metadata contains used sources and a confidence score.
    """
    # Format SQL results
    sql_text = "No rows returned from SQL." if not sql_rows else (
        "\n".join([", ".join(map(str, row)) for row in sql_rows[:20]])
    )

    # Format vector hits (show text snippets + metadata when available)
    vec_text_items = []
    for h in vector_hits:
        payload = h.get("payload") or {}
        snippet = payload.get("page_content") or payload.get("text") or payload.get("content") or str(payload)
        source = payload.get("source") or payload.get("url") or payload.get("file_path") or payload.get("id")
        vec_text_items.append(f"SOURCE: {source} | SCORE: {h.get('score')} | SNIPPET: {snippet}")

    vec_text = "\n".join(vec_text_items) or "No vector matches."

    prompt = (
        "You are an assistant that must answer the user question using the supporting information below.\n\n"
        f"User question: {user_query}\n\n"
        "SQL that was executed:\n"
        f"{sql}\n\n"
        "SQL results (first rows):\n"
        f"{sql_text}\n\n"
        "Top vector semantic matches (source | score | snippet):\n"
        f"{vec_text}\n\n"
        "Instructions: Produce a concise answer that cites the sources used (by source id / url / file_path).\n"
        "After the answer, produce a JSON object on a new line only with keys: sources (list), confidence (0-1 number).\n"
    )

    llm = OpenAI(model="gpt-4o-mini", temperature=0)
    resp = llm(prompt)

    # Expecting the assistant answer plus a JSON on a new line — try to split
    text = resp.strip()

    # Attempt to extract trailing JSON
    last_brace = text.rfind("{")
    metadata = {}
    if last_brace != -1:
        maybe_json = text[last_brace:]
        try:
            import json
            metadata = json.loads(maybe_json)
            answer_text = text[:last_brace].strip()
        except Exception:
            answer_text = text
    else:
        answer_text = text

    # If model didn't return structured confidence, compute a simple heuristic
    if "confidence" not in metadata:
        # Heuristic: both SQL and vectors contribute
        sql_score = min(1.0, 0.3 + 0.1 * min(len(sql_rows), 7))
        vec_score = min(1.0, 0.3 + 0.1 * min(len(vector_hits), 7))
        overlap_bonus = 0.1 if any(
            (h.get("payload") and any(str(v) in str(h.get("payload")) for v in (row for row in sql_rows[:5]))
            for h in vector_hits)
        ) else 0.0
        confidence = min(1.0, sql_score + vec_score + overlap_bonus)
        metadata["confidence"] = round(confidence, 3)

    if "sources" not in metadata:
        # collect simple sources from SQL rows (if any) and vector payloads
        sources = set()
        for h in vector_hits:
            payload = h.get("payload") or {}
            s = payload.get("source") or payload.get("url") or payload.get("file_path") or payload.get("id")
            if s:
                sources.add(str(s))
        # try to find source-like columns in sql_columns
        for col_i, col in enumerate(sql_columns):
            if "source" in col or "url" in col or "file" in col or "id" in col:
                for row in sql_rows:
                    sources.add(str(row[col_i]))

        metadata["sources"] = list(sources)

    return answer_text, metadata


def run_query(user_query: str) -> Dict[str, Any]:
    """Top-level function: generate SQL, run it, do vector search, combine and return final answer and metadata."""
    schema = load_schema_text()
    sql = generate_sql_from_query(user_query, schema)

    columns, rows = execute_sql(sql)
    vector_hits = vector_search(user_query, top_k=5)

    answer, metadata = combine_and_generate_answer(user_query, sql, columns, rows, vector_hits)

    return {
        "query": user_query,
        "sql": sql,
        "sql_columns": columns,
        "sql_rows": rows,
        "vector_hits": vector_hits,
        "answer": answer,
        "metadata": metadata,
    }


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("query", nargs="*", help="User question to answer (quoted)")
    args = p.parse_args()

    if args.query:
        q = " ".join(args.query)
    else:
        # Interactive prompt when no args provided
        try:
            q = input("Enter your question: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("No query provided. Exiting.")
            raise SystemExit(1)

    out = run_query(q)
    import json
    print(json.dumps(out, indent=2, ensure_ascii=False))
