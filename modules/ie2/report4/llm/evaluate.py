"""Evaluate the LLM analyst on the reference question set (questions.json).

    python evaluate.py            # real evaluation with Gemini (needs GEMINI_API_KEY); SQL step only (fast)
    python evaluate.py --explain  # also generate the natural-language answers (two LLM calls per question)
    python evaluate.py --mock     # offline pipeline self-test with the gold SQL (no LLM; not an accuracy result)
    python evaluate.py --resume   # continue an interrupted run: questions already in eval_log.jsonl are skipped

Measures per question and in total:
  json_valid      the model output matched the JSON schema
  sql_valid       the SQL passed the read-only safety validator
  executed        the SQL ran without error
  correct         execution accuracy: the result contains the same values as the gold SQL result
                  (refusal questions: correct if the analyst refused)
Writes eval_results.csv (one row per question), eval_summary.json and eval_log.jsonl (full records).
"""
import json
import os
import sys
import time

import pandas as pd

from analyst import GeminiLLM, MockLLM, ask, run_sql, validate_sql

HERE = os.path.dirname(os.path.abspath(__file__))
PAUSE_S = float(os.environ.get("EVAL_PAUSE_S", "0"))     # optional pause; 429 errors are retried automatically


def norm(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return round(float(v), 2)
    return str(v).strip().lower()


def same_result(gold_cols, gold_rows, cols, rows, ordered):
    """True if every gold column appears (same values) among the predicted columns and row counts match."""
    if rows is None or len(rows) != len(gold_rows):
        return False
    if not gold_rows:
        return True
    pred = [[norm(r[j]) for r in rows] for j in range(len(cols))]
    for i in range(len(gold_cols)):
        g = [norm(r[i]) for r in gold_rows]
        if not any((p == g) if ordered else (sorted(map(str, p)) == sorted(map(str, g))) for p in pred):
            # a share may be returned as a percentage: accept x100
            g100 = [norm(r[i] * 100) if isinstance(r[i], (int, float)) else norm(r[i]) for r in gold_rows]
            if not any((p == g100) if ordered else (sorted(map(str, p)) == sorted(map(str, g100))) for p in pred):
                return False
    return True


def main():
    mock = "--mock" in sys.argv
    qs = json.load(open(os.path.join(HERE, "questions.json"), encoding="utf-8"))
    llm = MockLLM({q["question"]: q["gold_sql"] for q in qs}) if mock else GeminiLLM()
    print("model:", llm.model, "| thinking:", getattr(llm, "thinking", None))
    log_path = os.path.join(HERE, "eval_log.jsonl")
    done = {}
    if "--resume" in sys.argv and os.path.exists(log_path):
        for line in open(log_path, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                if r.get("model") == llm.model:
                    done[r["id"]] = r
        print(f"resuming: {len(done)} question(s) already answered")
    rows, log = [], open(log_path, "a" if done else "w", encoding="utf-8")
    for q in qs:
        if q["id"] in done:
            rec = done[q["id"]]
            rows.append(dict(id=q["id"], category=q["category"], question=q["question"], intent=rec["intent"],
                             json_valid=rec["json_valid"], sql_valid=rec["sql_valid"], executed=rec["executed"],
                             repaired=rec["repaired"], correct=bool(rec["correct"]), seconds=rec.get("seconds"),
                             sql=rec["sql"], answer=rec["answer"], error=rec["error"]))
            print(f"{q['id']}  {'OK ' if rec['correct'] else 'XX '}  (from previous run)")
            continue
        rec = ask(q["question"], llm, explain_result=(not mock) and ("--explain" in sys.argv))
        if q["gold_sql"] is None:
            correct = rec["intent"] == "refuse"
        else:
            gc, gr = run_sql(validate_sql(q["gold_sql"]))
            correct = rec["executed"] and same_result(gc, gr, rec["columns"], rec["rows"], q["ordered"])
        rec.update(id=q["id"], category=q["category"], correct=bool(correct))
        log.write(json.dumps(rec, default=str, ensure_ascii=False) + "\n")
        log.flush()
        rows.append(dict(id=q["id"], category=q["category"], question=q["question"], intent=rec["intent"],
                         json_valid=rec["json_valid"], sql_valid=rec["sql_valid"], executed=rec["executed"],
                         repaired=rec["repaired"], correct=bool(correct), seconds=rec.get("seconds"),
                         sql=rec["sql"], answer=rec["answer"], error=rec["error"]))
        print(f"{q['id']}  {'OK ' if correct else 'XX '}  {q['question'][:70]}")
        if not mock and PAUSE_S:
            time.sleep(PAUSE_S)
    log.close()
    df = pd.DataFrame(rows)
    # manual review: a strict "wrong" whose exact SQL a person checked and found to answer the question correctly
    # (e.g. the right row, but a different but equivalent column). Tied to the exact SQL, so it never carries
    # over to a different query. The strict score is kept; the reviewed score is reported next to it.
    rp = os.path.join(HERE, "manual_review.json")
    review = json.load(open(rp, encoding="utf-8")) if os.path.exists(rp) else []
    key = lambda s: " ".join(str(s or "").split()).rstrip(";").lower()
    ok = {(r["id"], key(r["sql"])) for r in review if r.get("verdict") == "correct"}
    df["reviewed_correct"] = [c or ((i, key(s)) in ok) for i, s, c in zip(df.id, df.sql, df.correct)]
    df.to_csv(os.path.join(HERE, "eval_results.csv"), index=False)
    q_ = df[df.category != "refusal"]
    r_ = df[df.category == "refusal"]
    summary = dict(
        model=llm.model, mode="mock pipeline self-test (no LLM)" if mock else "LLM evaluation",
        questions=len(df), query_questions=len(q_), refusal_questions=len(r_),
        json_valid_rate=round(df.json_valid.mean(), 3),
        sql_valid_rate=round(q_.sql_valid.mean(), 3), execution_rate=round(q_.executed.mean(), 3),
        execution_accuracy=round(q_.correct.mean(), 3), refusal_accuracy=round(r_.correct.mean(), 3),
        overall_accuracy=round(df.correct.mean(), 3),
        reviewed_execution_accuracy=round(q_.reviewed_correct.mean(), 3),
        reviewed_overall_accuracy=round(df.reviewed_correct.mean(), 3),
        reviewed_overrides=[i for i, c, r in zip(df.id, df.correct, df.reviewed_correct) if r and not c],
        repaired_queries=int(df.repaired.sum()),
        llm_calls_this_run=llm.calls, mean_seconds=round(df.seconds.mean(), 2),
        accuracy_by_category=df.groupby("category").correct.mean().round(3).to_dict())
    json.dump(summary, open(os.path.join(HERE, "eval_summary.json"), "w"), indent=1)
    print("\n" + json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
