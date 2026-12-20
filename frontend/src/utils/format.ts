import { translator, type Language } from "../i18n/messages.ts";

export function makeFormatters(language: Language) {
  const locale = language === "tr" ? "tr-TR" : "en-US";
  const unavailable = translator(language)("unavailable");
  const integers = new Intl.NumberFormat(locale);
  const fractional = new Intl.NumberFormat(locale, { maximumFractionDigits: 3 });
  const percent = new Intl.NumberFormat(locale, { style: "percent", maximumFractionDigits: 2 });
  const day = new Intl.DateTimeFormat(locale, { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
  const short = new Intl.DateTimeFormat(locale, { month: "short", day: "numeric", timeZone: "UTC" });
  const shares = new Intl.NumberFormat(locale, { style: "percent", minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const fixed = [0, 1, 2].map((digits) =>
    new Intl.NumberFormat(locale, { minimumFractionDigits: digits, maximumFractionDigits: digits }));
  const separator = fractional.formatToParts(1.1).find(({ type }) => type === "decimal")!.value;

  return {
    /** Display rounding for headings, charts and lists. */
    rounded: (value: number, digits: 0 | 1 | 2 = 0) => fixed[digits].format(value),
    share: (value: number | null) => value === null ? unavailable : shares.format(value),
    shortDate: (value: string) => short.format(new Date(value.slice(0, 10) + "T00:00:00Z")),
    number: (value: number) => integers.format(value),
    decimal(value: string) {
      // The API sends exact decimal strings. Group the integer digits without Number conversion.
      const [whole, fraction] = value.split(".");
      const digits = fraction?.replace(/0+$/, "");
      const grouped = integers.format(BigInt(whole));
      const signed = whole === "-0" && digits ? "-" + grouped : grouped;
      return digits ? signed + separator + digits : signed;
    },
    ratio: (value: number | null) => value === null ? unavailable : percent.format(value),
    metric: (value: number | null | undefined, isMape = false) => value == null
      ? unavailable : isMape ? percent.format(value / 100) : fractional.format(value),
    historicalDate: (value: string | null) => value
      ? day.format(new Date(value.slice(0, 10) + "T00:00:00Z")) : unavailable,
  };
}
