import { useState } from "react";
import {
  ArrowRight,
  BarChart3,
  Download,
  FileText,
  Search,
} from "lucide-react";
import { Link } from "react-router-dom";
import { InventoryBadge } from "../components/common/ProductLabel";
import {
  Notice,
  PageHeader,
  SectionCard,
  StatusBadge,
} from "../components/common/Ui";
import { getAnalystQuestions, getAnalystResult } from "../data/workspace";
import { downloadCsv } from "../utils/export";
import { normalizeQuestion } from "../utils/mockSelection";

const questions = getAnalystQuestions();
const initialQuestion = questions[3];
const tabByResult = {
  forecast: "forecast",
  assortment: "assortment",
  replenishment: "replenishment",
} as const;

export function AiAnalystPage() {
  const [question, setQuestion] = useState(initialQuestion);
  const [result, setResult] = useState(() => getAnalystResult(initialQuestion));
  const [message, setMessage] = useState("");
  const isDraft =
    result &&
    normalizeQuestion(question) !== normalizeQuestion(result.question);

  function analyze(nextQuestion: string) {
    const match = getAnalystResult(nextQuestion);
    setResult(match);
    setMessage(
      match
        ? ""
        : "Choose one of the suggested questions to view a saved analysis.",
    );
  }

  return (
    <>
      <PageHeader
        title="AI Analyst"
        description="Explore saved, read-only analyses of sales, inventory, forecasts, and planning results."
      />
      <div className="stack">
        <SectionCard className="analyst-query">
          <form
            onSubmit={(event) => {
              event.preventDefault();
              analyze(question);
            }}
          >
            <label htmlFor="analyst-question" className="panel-label">
              Analytical question
            </label>
            <div className="analyst-input">
              <div className="search-control">
                <Search size={17} aria-hidden="true" />
                <input
                  id="analyst-question"
                  className="control"
                  value={question}
                  maxLength={240}
                  required
                  placeholder="Ask a question about sales, inventory, forecasts or planning results…"
                  onChange={(event) => {
                    setQuestion(event.target.value);
                    setMessage("");
                  }}
                />
              </div>
              <button type="submit" className="btn btn-primary">
                <BarChart3 size={16} /> Analyze
              </button>
            </div>
            <div className="analyst-suggestions">
              <strong>Suggested questions</strong>
              <div>
                {questions.map((suggestion) => (
                  <button
                    type="button"
                    key={suggestion}
                    aria-pressed={
                      normalizeQuestion(question) ===
                      normalizeQuestion(suggestion)
                    }
                    onClick={() => {
                      setQuestion(suggestion);
                      analyze(suggestion);
                    }}
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          </form>
          {message && <Notice>{message}</Notice>}
        </SectionCard>
        {result && (
          <SectionCard
            className="analyst-result"
            title={
              <>
                <BarChart3 size={18} aria-hidden="true" /> Analysis Summary ·{" "}
                {result.title}
              </>
            }
            action={
              <StatusBadge tone={isDraft ? "amber" : "blue"}>
                {isDraft ? "Previous question" : "Saved mock analysis"}
              </StatusBadge>
            }
          >
            <div className="inset analysis-summary">
              <FileText size={17} aria-hidden="true" />
              <div>
                <strong>{result.question}</strong>
                <p>{result.summary}</p>
              </div>
            </div>
            <div className="table-scroll">
              <table className="data-table analyst-table">
                <thead>
                  <tr>
                    <th>Product</th>
                    {result.columns.map((column) => (
                      <th key={column}>{column}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {result.rows.map(({ product, values }) => (
                    <tr key={product.id}>
                      <td>
                        <Link to={`/products?product=${product.id}`}>
                          {product.name}
                        </Link>
                      </td>
                      {values.map((value, index) => (
                        <td key={result.columns[index]}>
                          {result.columns[index] === "Status" ? (
                            <InventoryBadge status={product.status} />
                          ) : (
                            value
                          )}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <footer className="analysis-actions">
              <button
                type="button"
                className="btn btn-ghost"
                onClick={() =>
                  downloadCsv(
                    `analysis-${result.id}.csv`,
                    ["Product", ...result.columns],
                    result.rows.map(({ product, values }) => [
                      product.name,
                      ...values,
                    ]),
                  )
                }
              >
                <Download size={14} /> Export Summary
              </button>
              {result.id !== "profit" && (
                <Link
                  className="btn btn-primary"
                  to={`/planning?tab=${tabByResult[result.id]}`}
                >
                  View in Planning <ArrowRight size={14} />
                </Link>
              )}
            </footer>
          </SectionCard>
        )}
      </div>
    </>
  );
}
