import type { Language } from "./messages.ts";

export const languageKey = "rioa.language";

export function loadLanguage(storage?: Pick<Storage, "getItem">): Language {
  try {
    return (storage ?? globalThis.localStorage).getItem(languageKey) === "tr" ? "tr" : "en";
  } catch {
    return "en";
  }
}

export function saveLanguage(language: Language, storage?: Pick<Storage, "setItem">) {
  try {
    (storage ?? globalThis.localStorage).setItem(languageKey, language);
  } catch {
    // Storage can be unavailable; the in-page selection still works.
  }
}
