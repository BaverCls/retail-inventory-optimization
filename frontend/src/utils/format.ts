export const number = (value: number) => value.toLocaleString("en-US");

// Preserve the API's decimal precision without assigning a currency.
export function decimal(value: string) {
  const [whole, fraction] = value.split(".");
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  const digits = fraction?.replace(/0+$/, "");
  return digits ? grouped + "." + digits : grouped;
}

export const ratio = (value: number | null) => value === null
  ? "Unavailable"
  : value.toLocaleString("en-US", { style: "percent", maximumFractionDigits: 2 });

const dayFormat = new Intl.DateTimeFormat("en-US", {
  month: "short", day: "numeric", year: "numeric", timeZone: "UTC",
});

export function historicalDate(value: string | null) {
  return value ? dayFormat.format(new Date(value.slice(0, 10) + "T00:00:00Z")) : "Unavailable";
}
