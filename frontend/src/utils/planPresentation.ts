/** The schedule recommended by IE-2 in modules/ie2/report4. */
export const RECOMMENDED_VISITS = 2;

/** "Monday, Thursday" or "Monday–Friday". Day 0 is Monday, as in the saved plan. */
export function weekdayNames(days: readonly number[], language: "en" | "tr") {
  const format = new Intl.DateTimeFormat(language === "tr" ? "tr-TR" : "en-US", { weekday: "long", timeZone: "UTC" });
  const names = days.map((day) => format.format(new Date(Date.UTC(2024, 0, 1 + day))));
  const consecutive = days.length > 3 && days.every((day, index) => index === 0 || day === days[index - 1] + 1);
  return consecutive ? names[0] + "–" + names[names.length - 1] : names.join(", ");
}
