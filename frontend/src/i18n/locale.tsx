import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { makeFormatters } from "../utils/format";
import { translator, type Language, type Translate } from "./messages";
import { loadLanguage, saveLanguage } from "./preference";

interface Locale extends ReturnType<typeof makeFormatters> {
  t: Translate;
  language: Language;
  setLanguage: (value: Language) => void;
}

const LocaleContext = createContext<Locale | null>(null);

export function LocaleProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState<Language>(() => loadLanguage());
  const t = translator(language);

  useEffect(() => {
    document.documentElement.lang = language;
    document.title = translator(language)("documentTitle");
    saveLanguage(language);
  }, [language]);

  return <LocaleContext.Provider value={{ language, setLanguage, t, ...makeFormatters(language) }}>
    {children}
  </LocaleContext.Provider>;
}

export function useLocale() {
  const value = useContext(LocaleContext);
  if (!value) throw new Error("LocaleProvider is missing");
  return value;
}
