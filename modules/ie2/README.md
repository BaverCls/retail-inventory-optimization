# IE-2 module

Owner: IE-2. Reserved for the LLM analyst, natural-language analytics, and possible
Text-to-SQL. No provider is selected and no provider call is implemented.

The analyst primarily explains existing structured results. Independent
forecasting, optimization, and inventory actions are outside its current role.
Lost-sales and dead-stock definitions/calculation ownership remain **TBD**.

Confirm [the IE-2 contract](../../docs/contracts/ie2-contract.md) before implementing
platform access. Keep module dependencies, tests, and documentation here; expose
a public interface for the CENG-1 adapter. Do not couple the module to FastAPI
routes or assume database tables, views, unrestricted SQL, or credentials.
