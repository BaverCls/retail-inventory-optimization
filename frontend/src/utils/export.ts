type CsvCell = string | number | null;

export function serializeCsv(headers: string[], rows: CsvCell[][]) {
  const escape = (value: CsvCell) => {
    const text = value === null ? "" : String(value);
    const formulaLike = typeof value === "string" && /^(?:[\t\r\n]|\s*[=+@\-＝＋＠－])/.test(text);
    const safe = formulaLike ? `'${text}` : text;
    return `"${safe.replaceAll('"', '""')}"`;
  };
  return "\uFEFF" + [headers, ...rows].map((row) => row.map(escape).join(",")).join("\r\n");
}

// The caller supplies all filtered catalog rows, regardless of the displayed page.
export function downloadCsv(filename: string, headers: string[], rows: CsvCell[][]) {
  const csv = serializeCsv(headers, rows);
  const url = URL.createObjectURL(
    new Blob([csv], { type: "text/csv;charset=utf-8;" }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
