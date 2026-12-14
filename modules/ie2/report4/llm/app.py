"""Web interface for the IE-2 LLM analyst (Streamlit).

    streamlit run app.py
Opens in the browser. Tabs:
  Ask the analyst      question -> generated SQL, result table, answer (SQL and table appear first)
  Database tables      browse every table the analyst may query
  Evaluation results   the reference-question evaluation (eval_summary.json, eval_results.csv)
Needs GEMINI_API_KEY in the terminal that starts the app.
"""
import json
import os
import sqlite3
import time

import pandas as pd
import streamlit as st

import analyst
from schema_doc import TABLES

HERE = os.path.dirname(os.path.abspath(__file__))
st.set_page_config(page_title="IE-2 LLM Analyst", layout="wide")

EXAMPLES = [
    "Which product cost us the most in lost sales under the operator's current policy?",
    "Which products would be dropped from the shelf in the recommended slot plan for one visit per week?",
    "Which products are dead stock?",
    "How much does the recommended policy improve net contribution compared with the operator's policy?",
    "List the top 5 products by gross profit in the test period.",
    "Delete all products that sold nothing from the database.",
]

# ---------------------------------------------------------------- sidebar: model settings
with st.sidebar:
    st.header("Settings")
    model = st.text_input("Gemini model", os.environ.get("GEMINI_MODEL", ""),
                          help="Empty = newest available stable flash model")
    thinking = st.selectbox("Thinking level", ["minimal", "low", "medium"], index=0,
                            help="Lower = faster answers. 'minimal' is usually enough for one SQL query.")
    do_explain = st.checkbox("Explain the result in plain language", value=True,
                             help="Second model call; the SQL and the table are shown before it.")
    st.caption("Read-only analyst: SELECT queries only, allowed tables only, read-only database connection.")


def pretty_sql(sql):
    """Line breaks before the main clauses, so the query is readable on a slide."""
    import re
    return re.sub(r"\s+(FROM|WHERE|GROUP BY|ORDER BY|LIMIT|LEFT JOIN|JOIN|HAVING|UNION)\b", r"\n\1", sql or "-", flags=re.I)


def recorded_answer(question):
    """Fallback for live demos: the record of the same question from an earlier evaluation run (eval_log*.jsonl)."""
    import glob
    q = " ".join(question.split()).lower()
    for path in sorted(glob.glob(os.path.join(HERE, "eval_log*.jsonl")), key=os.path.getmtime, reverse=True):
        for line in open(path, encoding="utf-8"):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if " ".join(str(r.get("question", "")).split()).lower() == q and (r.get("executed") or r.get("intent") == "refuse"):
                r["source_file"] = os.path.basename(path)
                return r
    return None


def show_record(rec, recorded=False):
    if recorded:
        st.info(f"Live model unavailable - showing the RECORDED answer from {rec['source_file']} "
                f"(model {rec.get('model')}).")
    if rec["intent"] == "refuse":
        st.warning(f"Refused: {rec['answer']}")
        return
    st.subheader("1. Generated SQL")
    st.code(pretty_sql(rec["sql"]), language="sql", wrap_lines=True)
    if rec.get("executed"):
        st.subheader("2. Result table")
        st.dataframe(pd.DataFrame(rec["rows"], columns=rec["columns"]), width="stretch")
        if rec.get("answer"):
            st.subheader("3. Answer")
            st.success(rec["answer"])


@st.cache_resource(show_spinner=False)
def get_llm(model_name, thinking_level):
    os.environ["GEMINI_THINKING"] = thinking_level
    os.environ.setdefault("GEMINI_TIMEOUT_S", "90")
    return analyst.GeminiLLM(model=model_name or None)


tab_ask, tab_db, tab_eval = st.tabs(["Ask the analyst", "Database tables", "Evaluation results"])

# ---------------------------------------------------------------- tab 1: ask
with tab_ask:
    st.title("IE-2 LLM Analyst - vending machine 9561")
    st.write("Ask a question about sales, lost sales, slots, dead stock or the simulated policies.")
    if "q" not in st.session_state:
        st.session_state.q = EXAMPLES[0]
    cols = st.columns(3)
    for i, ex in enumerate(EXAMPLES):
        if cols[i % 3].button(ex, key=f"ex{i}", width="stretch"):
            st.session_state.q = ex
    question = st.text_area("Question", key="q", height=80)
    if st.button("Ask", type="primary"):
        try:
            llm = get_llm(model.strip(), thinking)
        except Exception as e:
            old = recorded_answer(question)
            if old is None:
                st.error(f"Could not start Gemini: {e}")
            else:
                st.caption(f"Could not start Gemini: {str(e)[:150]}")
                show_record(old, recorded=True)
            st.stop()
        st.caption(f"Model: {llm.model} | thinking: {llm.thinking}")
        with st.spinner("Writing and checking the SQL query..."):
            try:
                rec = analyst.plan_and_run(question, llm)
            except Exception as e:
                old = recorded_answer(question)
                if old is None:
                    st.error(f"Model error: {e}")
                else:
                    st.caption(f"Live error: {str(e)[:150]}")
                    show_record(old, recorded=True)
                st.stop()
        if rec["intent"] == "refuse":
            st.warning(f"Refused: {rec['answer']}")
            st.caption(f"{rec['seconds']} s")
        else:
            st.subheader("1. Generated SQL")
            st.code(pretty_sql(rec["sql"]), language="sql", wrap_lines=True)
            c1, c2, c3 = st.columns(3)
            c1.metric("JSON schema", "valid" if rec["json_valid"] else "invalid")
            c2.metric("Safety check", "passed" if rec["sql_valid"] else "blocked")
            c3.metric("Time for SQL", f"{rec['seconds_sql']} s")
            if rec["executed"]:
                st.subheader("2. Result table")
                st.dataframe(pd.DataFrame(rec["rows"], columns=rec["columns"]), width="stretch")
                if do_explain:
                    with st.spinner("Explaining the result..."):
                        try:
                            rec = analyst.explain(rec, llm)
                        except Exception as e:
                            st.error(f"Model error while explaining: {e}")
                    if rec["answer"]:
                        st.subheader("3. Answer")
                        st.success(rec["answer"])
                        if rec.get("key_numbers"):
                            st.write("Key numbers: " + "; ".join(rec["key_numbers"]))
                        if rec.get("caveats"):
                            st.caption("Caveats: " + "; ".join(rec["caveats"]))
                st.caption(f"Total time: {rec['seconds']} s")
            else:
                st.error(rec["error"])

# ---------------------------------------------------------------- tab 2: database tables
with tab_db:
    st.title("Database tables")
    name = st.selectbox("Table", list(TABLES))
    st.write(TABLES[name][0])
    con = sqlite3.connect(f"file:{analyst.DB}?mode=ro", uri=True)
    n = con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
    limit = 500 if n > 500 else n
    df = pd.read_sql_query(f"SELECT * FROM {name} LIMIT {limit}", con)
    con.close()
    st.caption(f"{n:,} rows" + (f" (first {limit} shown)" if n > limit else ""))
    st.dataframe(df, width="stretch", height=420)
    with st.expander("Column descriptions"):
        st.table(pd.DataFrame(list(TABLES[name][1].items()), columns=["column", "meaning"]))

# ---------------------------------------------------------------- tab 3: evaluation
with tab_eval:
    st.title("Evaluation on the reference questions")
    sp, rp = os.path.join(HERE, "eval_summary.json"), os.path.join(HERE, "eval_results.csv")
    if not (os.path.exists(sp) and os.path.exists(rp)):
        st.info("Run python evaluate.py first.")
    else:
        s = json.load(open(sp))
        st.caption(f"Model: {s['model']} | mode: {s['mode']}")
        c = st.columns(6)
        c[0].metric("Questions", s["questions"])
        c[1].metric("JSON valid", f"{s['json_valid_rate']:.0%}")
        c[2].metric("SQL valid", f"{s['sql_valid_rate']:.0%}")
        c[3].metric("Execution accuracy (strict)", f"{s['execution_accuracy']:.1%}")
        if "reviewed_execution_accuracy" in s:
            c[4].metric("After manual review", f"{s['reviewed_execution_accuracy']:.1%}")
        c[5].metric("Refusal accuracy", f"{s['refusal_accuracy']:.0%}")
        st.caption(f"Mean time per question: {s.get('mean_seconds')} s. Manual review overrides: "
                   f"{', '.join(s.get('reviewed_overrides', [])) or 'none'} (reasons in manual_review.json).")
        r = pd.read_csv(rp)
        rev = r["reviewed_correct"] if "reviewed_correct" in r else r.correct
        r["result"] = [("correct" if c else ("correct after review" if v else "wrong")) for c, v in zip(r.correct, rev)]
        st.dataframe(r[["id", "category", "question", "result", "sql"]], width="stretch", height=500)
