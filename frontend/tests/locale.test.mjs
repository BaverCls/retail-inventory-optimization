import test from "node:test";
import assert from "node:assert/strict";
import { messages, translator, knownLabel } from "../src/i18n/messages.ts";
import { languageKey, loadLanguage, saveLanguage } from "../src/i18n/preference.ts";
import { makeFormatters } from "../src/utils/format.ts";
import { serializeCsv } from "../src/utils/export.ts";

test("language defaults to English, persists Turkish, and tolerates disabled storage", () => {
  const store = new Map();
  const storage = { getItem: store.get.bind(store), setItem: store.set.bind(store) };
  assert.equal(loadLanguage(storage), "en");
  saveLanguage("tr", storage);
  assert.equal(store.get(languageKey), "tr");
  assert.equal(loadLanguage(storage), "tr");
  store.set(languageKey, "unknown");
  assert.equal(loadLanguage(storage), "en");
  assert.equal(loadLanguage({ getItem() { throw new Error("blocked"); } }), "en");
  assert.doesNotThrow(() => saveLanguage("tr", { setItem() { throw new Error("blocked"); } }));
});

test("both catalogs preserve interpolation fields and localize safe analytical and error states", () => {
  const en = translator("en");
  const tr = translator("tr");
  for (const [key, [english, turkish]] of Object.entries(messages)) {
    assert.ok(english && turkish, key);
    const placeholders = (value) => value.match(/\{\w+\}/g)?.sort() ?? [];
    assert.deepEqual(placeholders(turkish), placeholders(english), key);
  }
  assert.equal(en("forecast"), "Demand Forecast");
  assert.equal(tr("forecast"), "Talep Tahmini");
  assert.match(tr("noForecastWithHistory", { count: 8 }), /8 haftalık satış kaydı var/);
  assert.equal(knownLabel(tr, "insufficient_history"), "Yetersiz geçmiş veri");
  assert.equal(knownLabel(tr, "unexpected backend detail"), "Ayrıntı bulunmuyor");
  assert.equal(tr("errorDatabase"), "Sunucu şu anda veritabanına erişemiyor.");
});

test("formatters localize precise decimals, MAPE, ratios and historical dates", () => {
  const en = makeFormatters("en");
  const tr = makeFormatters("tr");
  const objective = "551.051347";
  assert.equal(en.number(78047), "78,047");
  assert.equal(tr.number(78047), "78.047");
  assert.equal(en.decimal(objective), "551.051347");
  assert.equal(tr.decimal(objective), "551,051347");
  assert.equal(tr.decimal("1234567890123.123456"), "1.234.567.890.123,123456");
  assert.equal(tr.decimal("-0.25"), "-0,25");
  assert.equal(en.metric(35.391, true), "35.39%");
  assert.equal(tr.metric(35.391, true), "%35,39");
  assert.equal(tr.metric(0.58864), "0,589");
  assert.equal(tr.ratio(0), "%0");
  assert.equal(tr.ratio(null), "Kullanılamıyor");
  assert.equal(en.historicalDate("2009-02-20T06:41:00"), "Feb 20, 2009");
  assert.match(tr.historicalDate("2009-02-20"), /^20 Şub/);
  assert.equal(objective, "551.051347");
});

test("CSV retains Unicode and escaping, exports blank nulls, and neutralizes formula-like strings", () => {
  const csv = serializeCsv(["Product ID", "Product", "Manufacturer", "At Final Visit"], [
    [340, 'Çikolata, "Özel"\r\nBoy', null, "No"],
    [155, "  =1+1", "+2", "Yes"],
    [-3, "\n@x", "＋2", null],
  ]);
  assert.equal(csv, '\uFEFF"Product ID","Product","Manufacturer","At Final Visit"\r\n'
    + '"340","Çikolata, ""Özel""\r\nBoy","","No"\r\n'
    + '"155","\'  =1+1","\'+2","Yes"\r\n'
    + '"-3","\'\n@x","\'＋2",""');
});
