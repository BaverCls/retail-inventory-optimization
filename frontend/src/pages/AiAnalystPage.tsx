import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ArrowRight,
  BarChart3,
  CircleCheck,
  Database,
  Download,
  FileText,
  Search,
  SlidersHorizontal,
} from "lucide-react";
import {
  ChartFrame,
  chartColors,
  chartTooltipStyle,
} from "../components/charts/ChartFrame";
import { ChartExplorer } from "../components/charts/ChartExplorer";
import {
  InventoryBadge,
  ProductLabel,
} from "../components/common/ProductLabel";
import {
  KpiCard,
  Notice,
  PageHeader,
  SectionCard,
  StatusBadge,
} from "../components/common/Ui";
import { analystResults, suggestedQuestions } from "../data/mock/aiAnalyst";
import { downloadCsv } from "../utils/export";
import { money } from "../utils/format";
import { findAnalystFixture, normalizeQuestion } from "../utils/mockSelection";
import "./aiAnalyst.css";

export function AiAnalystPage() {
  const [question, setQuestion] = useState(analystResults[0].question);
  const [result, setResult] = useState(analystResults[0]);
  const [submittedQuestion, setSubmittedQuestion] = useState(
    analystResults[0].question,
  );
  const [message, setMessage] = useState("");
  const [analysisUnavailable, setAnalysisUnavailable] = useState(false);
  const [selectedProductId, setSelectedProductId] = useState(
    analystResults[0].products[0].id,
  );

  const questionChanged =
    normalizeQuestion(question) !== normalizeQuestion(submittedQuestion);

  function analyze(nextQuestion = question) {
    const match = findAnalystFixture(analystResults, nextQuestion);
    if (!match) {
      setAnalysisUnavailable(true);
      setMessage(
        "This prototype includes four saved analyses. Select a suggested question to view its supporting data.",
      );
      return;
    }
    setResult(match);
    setSelectedProductId((current) =>
      match.products.some((product) => product.id === current)
        ? current
        : match.products[0].id,
    );
    setAnalysisUnavailable(false);
    setSubmittedQuestion(nextQuestion.trim());
    setMessage("Saved analysis loaded.");
  }

  function exportAnalysis() {
    downloadCsv(
      `analysis-${result.id}.csv`,
      [
        "Question",
        "Product",
        "Category",
        "Current Stock",
        "Days of Supply",
        "7-Day Forecast",
        "Stock Status",
        "Recommended Order",
        "Sales Contribution",
        "Potential Lost Sales",
      ],
      result.products.map((product) => [
        submittedQuestion,
        product.name,
        product.category,
        product.stock,
        product.daysSupply,
        product.demand,
        product.status,
        product.recommendedOrder,
        product.contribution,
        product.lostSales,
      ]),
    );
    setMessage("The displayed analysis was exported as CSV.");
  }

  const chartData = result.products.map((product) => ({
    label: `${product.id} · ${product.name}`,
    name: product.id,
    value: product[result.chartKey],
    product: product.name,
  }));
  const valueLabel = (value: number) =>
    result.chartUnit === "₺" ? money(value) : `${value} ${result.chartUnit}`;
  const selectedProductIndex = Math.max(
    0,
    result.products.findIndex((product) => product.id === selectedProductId),
  );
  const selectedProduct = result.products[selectedProductIndex];

  return (
    <div className="analyst-page">
      <PageHeader
        eyebrow="Analytics assistant / Query console"
        title="AI Analyst"
        description="Ask about sales, inventory risks, demand forecasts, and planning results."
        actions={<StatusBadge tone="blue">Scope: 26 products</StatusBadge>}
      />

      <SectionCard className="analyst-query-card">
        <form
          onSubmit={(event) => {
            event.preventDefault();
            analyze();
          }}
        >
          <div className="analyst-query-label">
            <label htmlFor="analyst-question">
              <Search size={15} /> Natural Language Analysis Question
            </label>
            <span className="text-muted">Press Enter or click Analyze</span>
          </div>
          <div className="analyst-query-controls">
            <input
              id="analyst-question"
              className="control"
              value={question}
              onChange={(event) => {
                setQuestion(event.target.value);
                setMessage("");
              }}
              placeholder="Ask a question about the current reporting view…"
              maxLength={240}
              required
            />
            <button type="submit" className="btn btn-primary">
              <BarChart3 size={17} /> Analyze Data
            </button>
          </div>
          <p className="analyst-suggestions-label">Suggested questions</p>
          <div className="analyst-suggestions">
            {suggestedQuestions.map((suggestion) => (
              <button
                type="button"
                key={suggestion.id}
                className={
                  normalizeQuestion(question) ===
                  normalizeQuestion(suggestion.question)
                    ? "selected"
                    : ""
                }
                aria-pressed={
                  normalizeQuestion(question) ===
                  normalizeQuestion(suggestion.question)
                }
                onClick={() => {
                  setQuestion(suggestion.question);
                  analyze(suggestion.question);
                }}
              >
                <ArrowRight size={12} />
                {suggestion.question}
              </button>
            ))}
          </div>
        </form>
        {message && <Notice>{message}</Notice>}
        {questionChanged && !analysisUnavailable && (
          <p className="info-strip analyst-draft-notice" role="status">
            Question changed. The result below still answers the previously
            analyzed question. Click Analyze Data to update it.
          </p>
        )}
      </SectionCard>

      {!analysisUnavailable && (
        <section className="analyst-result" aria-labelledby="analysis-title">
          <div className="analyst-result-heading">
            <div>
              <StatusBadge tone={questionChanged ? "amber" : "blue"}>
                <CircleCheck size={12} />{" "}
                {questionChanged ? "Previous analysis" : "Analysis available"}
              </StatusBadge>
              <h2 id="analysis-title">Analysis Result · {result.title}</h2>
              <p className="text-muted">
                <FileText size={13} /> {submittedQuestion}
              </p>
            </div>
            <StatusBadge tone="green">
              <Database size={13} /> Saved reporting view
            </StatusBadge>
          </div>
          <div className="analyst-result-body">
            <div className="analyst-summary-grid">
              <div className="analyst-summary">
                <h3>
                  <BarChart3 size={17} /> Analysis Summary
                </h3>
                <p>{result.summary}</p>
                <div className="analyst-observations">
                  <h4>Supporting observations</h4>
                  <ul>
                    {result.observations.map((observation) => (
                      <li key={observation.productId}>
                        <Link to={`/products?product=${observation.productId}`}>
                          <strong>{observation.productId}</strong>
                        </Link>
                        : {observation.text}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
              <div className="analyst-metrics">
                {result.metrics.map((metric) => (
                  <KpiCard
                    key={metric.label}
                    label={metric.label}
                    value={metric.value}
                    detail={metric.detail}
                    tone={metric.tone}
                  />
                ))}
              </div>
            </div>

            <div className="analyst-table-heading">
              <h3>{result.tableTitle}</h3>
              <span className="text-muted">
                {result.products.length} products in the selected view
              </span>
            </div>
            <div className="table-scroll">
              <table className="data-table analyst-table">
                <thead>
                  <tr>
                    <th>Product &amp; Category</th>
                    <th>Current Stock</th>
                    <th>Days of Supply</th>
                    <th>Forecast Demand (7d)</th>
                    <th>Stock Status</th>
                    <th>Recommended Order</th>
                    <th>
                      {result.id === "sales"
                        ? "Sales Contribution"
                        : "Potential Lost Sales"}
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {result.products.map((product) => (
                    <tr
                      key={product.id}
                      className={
                        product.id === selectedProduct.id ? "selected" : ""
                      }
                    >
                      <td>
                        <Link to={`/products?product=${product.id}`}>
                          <ProductLabel product={product} compact />
                        </Link>
                        <span className="analyst-category">
                          {product.category}
                        </span>
                      </td>
                      <td>
                        <strong>{product.stock} units</strong>
                      </td>
                      <td className={product.daysSupply < 2 ? "text-red" : ""}>
                        {product.daysSupply} days
                      </td>
                      <td>{product.demand} units</td>
                      <td>
                        <InventoryBadge status={product.status} />
                      </td>
                      <td
                        className={
                          product.recommendedOrder > 0 ? "text-blue" : ""
                        }
                      >
                        {product.recommendedOrder} units
                      </td>
                      <td>
                        <strong>
                          {money(
                            result.id === "sales"
                              ? product.contribution
                              : product.lostSales,
                          )}
                        </strong>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="analyst-chart">
              <div>
                <h3>{result.chartTitle}</h3>
                <p className="text-muted">{result.chartSubtitle}</p>
              </div>
              <ChartExplorer
                key={result.id}
                data={chartData}
                series={[
                  {
                    key: "value",
                    label: result.chartTitle,
                    color:
                      result.id === "lostSales"
                        ? chartColors.red
                        : chartColors.blue,
                    unit: result.chartUnit,
                  },
                ]}
                title={result.chartTitle}
                pointLabel="Product"
                selectedIndex={selectedProductIndex}
                onSelect={(index) =>
                  setSelectedProductId(result.products[index].id)
                }
                exportName={`analysis-${result.id}-chart-values.csv`}
              >
                {(inspection) => (
                  <ChartFrame
                    label={`${result.chartTitle}. ${result.products.map((product) => `${product.name}: ${valueLabel(product[result.chartKey])}`).join("; ")}`}
                    height={250}
                  >
                    <BarChart
                      data={chartData}
                      onClick={inspection.onChartClick}
                      layout="vertical"
                      margin={{ top: 12, right: 22, left: 0, bottom: 0 }}
                      barSize={19}
                    >
                      <CartesianGrid
                        horizontal={false}
                        stroke="#e1e8f5"
                        strokeDasharray="3 3"
                      />
                      <XAxis
                        type="number"
                        tickLine={false}
                        axisLine={false}
                        tick={{ fill: "#758096", fontSize: 11 }}
                        tickFormatter={(value) =>
                          result.chartUnit === "₺"
                            ? `₺${Number(value) / 1000}k`
                            : String(value)
                        }
                      />
                      <YAxis
                        type="category"
                        dataKey="name"
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: "#34435c", fontSize: 12 }}
                        width={66}
                      />
                      <Tooltip
                        contentStyle={chartTooltipStyle}
                        formatter={(value) => valueLabel(Number(value))}
                        labelFormatter={(_label, payload) =>
                          payload?.[0]?.payload?.product ?? ""
                        }
                        cursor={{ fill: "#eaf0ff" }}
                      />
                      <Bar
                        name={result.chartTitle}
                        dataKey="value"
                        fill={
                          result.id === "lostSales"
                            ? chartColors.red
                            : chartColors.blue
                        }
                        radius={[0, 4, 4, 0]}
                        isAnimationActive={false}
                      >
                        {chartData.map((point, index) => (
                          <Cell
                            key={point.name}
                            fillOpacity={
                              index === inspection.selectedIndex ? 1 : 0.55
                            }
                          />
                        ))}
                      </Bar>
                      <ReferenceLine
                        y={chartData[inspection.selectedIndex].name}
                        stroke="#a3bce9"
                        strokeDasharray="3 3"
                      />
                    </BarChart>
                  </ChartFrame>
                )}
              </ChartExplorer>
            </div>

            <details className="analyst-details">
              <summary>
                <span>
                  <SlidersHorizontal size={16} /> Analysis Details
                </span>
                <span>View reporting context</span>
              </summary>
              <dl>
                <div>
                  <dt>Data source</dt>
                  <dd>Frontend demo catalog and saved reporting views</dd>
                </div>
                <div>
                  <dt>Filters</dt>
                  <dd>All categories · selected question</dd>
                </div>
                <div>
                  <dt>Reporting period</dt>
                  <dd>Oct 1–31, 2024 · forecast Nov 1–7</dd>
                </div>
                <div>
                  <dt>Query details</dt>
                  <dd>
                    Predefined response selected from the suggested questions
                  </dd>
                </div>
              </dl>
            </details>

            <div className="analyst-result-footer">
              <span className="text-muted">
                <CircleCheck size={15} /> Selected product: {selectedProduct.id}{" "}
                · {selectedProduct.name}
              </span>
              <div>
                <Link
                  className="btn btn-secondary"
                  to={`/planning?product=${selectedProduct.id}`}
                >
                  View {selectedProduct.id} Planning
                </Link>
                <Link
                  className="btn btn-secondary"
                  to={`/products?product=${selectedProduct.id}`}
                >
                  View {selectedProduct.id} Product
                </Link>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={exportAnalysis}
                >
                  <Download size={15} />{" "}
                  {questionChanged
                    ? "Export Previous Analysis"
                    : "Export Analysis"}
                </button>
              </div>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
