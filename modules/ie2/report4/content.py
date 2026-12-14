# Text of IE-2 Progress Report No. 4 (final report of the IE-2 work package).
# All figures come from sim.py / step2.py / step3.py / figs.py / step4.py outputs.

EXEC = [
    ("p", "This is the final report of the IE-2 work package (assortment optimization, inventory replenishment planning and operational performance analysis). It builds on the joint modelling decisions of IE-1 Progress Report No. 4: the test period is the last 13 weeks of the data (24.11.2008 – 20.02.2009), the 25 products on the machine at the start of that period form the product set, the machine has 32 slots, and the weekly demand forecasts and their standard deviations come from the IE-1 forecasting stage. In this period we (i) re-evaluated the slot-allocation (knapsack) model at several visit frequencies, (ii) set the parameters of a periodic-review (R, s, S) policy with lost sales, and (iii) built a visit-by-visit simulation of the test period. The simulation was validated against the operator's real behaviour and used to compare the operator's policy with the proposed policies under literature-based cost scenarios."),
    ("p", "The main findings are:"),
    ("b", "**The operator does not fill every slot at every visit.** Reports 2 and 3 assumed this because the recorded par level equals the slot capacity. The 2008 visit records show an implicit (s, S) rule instead: slots found at or below half of their recorded capacity were refilled in 85–99% of cases, slots above capacity in only 11–14%. Slots also held about 1.5 times their recorded capacity. A fitted product-level rule reproduces 85% of the operator's refill decisions, and the simulation reproduces the test-period sales within 0.3%, the number of refills within 2% and the average stock within 3%."),
    ("b", "**At the operator's visit rate (2.8 visits per week) the machine was not capacity-constrained in the test period.** Only 2.8% of product-intervals were truly stocked out (no stock in any slot of the product), and the estimated lost demand is 0.2%. Re-allocating slots therefore adds only +0.1% expected gross profit at the observed physical capacity."),
    ("b", "**Replenishment rule:** with the same 37 visits, the DP slot allocation combined with the (R, s, S) rule needs 121 product refills instead of the operator's 329 (−63%) without losing sales, which raises net contribution by 2.5%."),
    ("b", "**Visit frequency is the main lever.** Two visits per week (Monday and Thursday) with the DP allocation and the (R, s, S) rule serve all test-period demand with 26 instead of 37 visits and raise net contribution by 14.6% (visit cost K = 10 USD). One visit per week raises it by 28.4%, but the fill rate drops to 98.8%."),
    ("b", "**Assortment optimization becomes important when visits are rare or demand is high.** At one visit per week the DP allocation cuts lost demand from 3.3% to 1.2%; with doubled demand it cuts it from 25.4% to 8.4%. At this frequency the model also removes four slow-moving products and gives their slots to class A products."),
    ("b", "**Pareto, slow-moving products and dead stock.** Nine of the 25 products (36%) earn 82.7% of the test-period gross profit. Ten slow-moving products sell less than one unit per visit; they hold 37.5% of the operator's slots and 50.9% of the capital tied up in stock but earn only 4.8% of gross profit. Six of them are dead stock: their shelf stock would not sell out within 13 weeks, and four of them are the same products the DP removes at one visit per week."),
    ("p", "**Recommendation:** two visits per week with the DP slot allocation and the (R, s, S) rule. Across all demand levels tested (test-period demand, 1.6 times and 2 times this level) it keeps the fill rate at or above 98.6% and improves net contribution by 12.8–16.7% compared with the operator's policy. At K = 10 USD one visit per week gives a slightly higher net contribution at every demand level, but its fill rate falls to 94.3% (×1.6) and 91.6% (×2); two visits per week are recommended because they keep service at the current level, and they are also the more profitable option when the visit cost is low (K = 5 USD) and demand is high."),
]

T1 = (["Item", "Value used", "Source"],
      [["Test period", "Visits of 24.11.2008 – 20.02.2009 (37 visits, Mon/Wed/Fri); start state = visit of 21.11.2008", "Joint decision D1 (IE-1 Report 4)"],
       ["Products / slots", "25 products, 32 slots, at most 5 slots per product", "D2, D8"],
       ["Demand forecast d, σ", "Holt / Holt–Winters weekly forecast and residual st. dev. per product", "IE-1 hand-off table"],
       ["Unit margin m", "Median price − median unit cost, last 8 training weeks", "D7"],
       ["Slot capacity c", "Physical: 95th percentile of end-of-visit stock per slot in 2008 (1.1–2.0 × recorded, mean 1.5 ×). Recorded capacity as sensitivity", "Observed (this report)"],
       ["Censored demand", "Product-interval censored only if the product had no stock in any slot; demand = max(sold, r·Δt)", "This report"],
       ["Visit cost K", "10 USD per visit (scenarios 5 and 20)", "Assumption, industry cost guides"],
       ["Refill handling cost k", "0.10 USD per product refilled (0.05–0.20)", "Assumption (20–30 s handling)"],
       ["Holding cost h", "25% of unit cost per year (×2 as sensitivity)", "Assumption (Silver et al., 2017)"],
       ["Service targets", "Cycle service 95% (A), 90% (B), 85% (C); cost-based rule as alternative", "Report 2; Teunter et al. (2010)"],
       ["Lead time L", "0: the operator refills from the vehicle during the visit", "Observed practice"],
       ["Lost-sales penalty", "Lost unit margin only (no goodwill cost)", "Assumption"]],
      [3.2, 8.6, 4.2])

METH = [
    ("h", "1. Scope and joint inputs"),
    ("p", "This report evaluates the whole IE-2 chain on the test period agreed with IE-1: forecasts → slot allocation → replenishment rule → visit schedule → performance against the operator's real policy. Table 1 lists every input and states whether it is observed, taken from IE-1 or assumed. Two plans of Report 2 were replaced by joint decisions. First, the 2006 / 2007 calibration–test split was dropped because most products changed in December 2007 and the test must use the current assortment. Second, the capacity C = 34 slots was replaced by the 32 slots of the actual machine configuration."),
    ("cap", "Table 1. Inputs and assumptions of the IE-2 models"),
    ("tbl",) + T1,
    ("h", "2. Data preparation"),
    ("p", "Slot-level records were aggregated to product-visit level (stock on arrival, units sold since the previous visit, units added and end-of-visit stock) for the 25 products and 38 visits from 21.11.2008 (start state) to 20.02.2009. The slot allocation did not change during the test period, and all test visits took place on Mondays, Wednesdays or Fridays."),
    ("p", "**Physical slot capacity.** The end-of-visit stock exceeds the recorded slot capacity in 50.6% of the 2008 slot records, compared with 6.5% in 2006. The recorded capacity is therefore a nominal value and not a physical limit. For each slot we used the 95th percentile of its end-of-visit stock in 2008 (before the test period) as its physical capacity c. This is on average 1.5 times the recorded capacity (range 1.1–2.0 by product). All scenarios were also repeated with the recorded capacity."),
    ("p", "**Censored demand.** IE-1 flagged a product-week as censored when at least one slot was found empty. For the replenishment simulation, an interval is censored only when the product had **no stock in any of its slots** on arrival, because customers can buy the same product from another slot. For a censored interval the demand is estimated as D = max(sold, r·Δt), where r is the product's daily sales rate in uncensored test intervals and Δt the interval length (Anupindi et al., 1998). Within each interval demand is spread evenly over time, which gives a cumulative demand curve per product. Every visit schedule is evaluated on this same demand path."),
    ("h", "3. Slot allocation model (with IE-1)"),
    ("p", "The model of IE-1 Report 4 is used without change. The expected 13-week gross profit of giving k slots to product i is"),
    ("eq", "Vᵢ(k) = 13 · v · mᵢ · E[min(Dᵢ, k · cᵢ)],   Dᵢ ~ N(dᵢ / v, σᵢ / √v) truncated at zero"),
    ("eq", "maximize Σᵢ Vᵢ(kᵢ)   subject to   Σᵢ kᵢ ≤ 32,   kᵢ ∈ {0, 1, …, 5}"),
    ("p", "Here v is the number of visits per week, and dᵢ and σᵢ are the weekly forecast and its standard deviation. The problem was solved with Dynamic Programming (exact) and with a marginal-gain Greedy algorithm for v = 1, 2, 2.85 (observed), 3 and 5 visits per week, with both physical and recorded capacity. When capacity is ample, extra slots have zero value and the DP is indifferent between them. A tie-break of 10⁻⁴ · k · dᵢ therefore gives spare slots to higher-demand products; it changes no reported objective value."),
    ("h", "4. Replenishment policies"),
    ("b", "**S0 – operator (baseline).** Historical replay: after each visit the stock is set to the operator's real end-of-visit stock. **S0m** is the fitted operator rule. For each product, S_op is the 75th percentile of the end-of-visit stock after refills, and s_op is the arrival-stock threshold that best separates refilled from not-refilled visits in 2008 before the test period. S0m is used to validate the simulation and to apply the operator's behaviour to other demand levels."),
    ("b", "**Fill to capacity.** At every visit each product is filled to Sᵢ = kᵢ · cᵢ. Sindermann et al. (2025) prove this is optimal when there is no holding cost and no per-item handling cost."),
    ("b", "**Periodic-review (R, s, S) with lost sales.** At each visit a product with stock x ≤ sᵢ is filled to Sᵢ = kᵢ · cᵢ; otherwise it is not touched. The reorder level covers demand until the next planned visit: sᵢ = ⌈dᵢ·R + zᵢ·σᵢ·√R⌉ (daily values; R = 7 / visits per week; L = 0), with zᵢ from the ABC service targets (Silver et al., 2017)."),
    ("b", "**Cost-based refill rule.** Teunter et al. (2010) show that fixed service levels per ABC class are not cost-optimal. As an alternative, product i is refilled only if the expected lost margin until the next visit exceeds the handling cost: mᵢ · E[(D_R − x)⁺] > k."),
    ("b", "**Visit schedules.** The operator's real visit times; fixed weekly cycles at 06:00 on Mon–Fri (5/week), Mon/Wed/Fri (3/week), Mon/Thu (2/week) and Mon (1/week); and a telemetry trigger as a reference: a weekday check that visits when any product falls below the level covering the next 3 days, or after 7 days. Telemetry did not exist on this machine in 2008, so the trigger is only an upper reference."),
    ("h", "5. Performance measures and costs"),
    ("p", "For each scenario we report demand, units sold and lost, fill rate (units sold ÷ demand), gross profit, lost gross profit, number of visits, number of product refills, average stock and holding cost. The decision measure is the net contribution:"),
    ("eq", "Net contribution = Gross profit − K · visits − k · product refills − h · average inventory value"),
    ("p", "The data contain no cost figures, so K, k and h are scenario values (Table 1). Current industry cost guides estimate a single service stop at about 19 USD, including about 35 minutes of labour and the vehicle cost, and restocking labour at 20–55 USD per visit. Because the data are from 2008 and the machine was probably one of several served at the same site, we used K = 10 USD as the base and 5 and 20 USD as scenarios. Gross profit uses the median margins of decision D7, so the replayed baseline (1,303 USD) is 1.4% below the gross profit recorded at actual prices (1,321 USD); all scenarios are valued the same way."),
    ("h", "6. Pareto (ABC) analysis, slow-moving products and dead stock"),
    ("p", "The data and Reports 1–3 do not define slow-moving products or dead stock, so we define them here. The thresholds are parameters of the code and can be changed:"),
    ("b", "**Pareto (ABC).** Products are ranked by their gross profit in the test period. Class A covers up to 80% of cumulative gross profit, class B up to 95%, class C the rest; these are the thresholds of the ABC sheet of the team workbook. The same ranking is repeated for the 13 weeks before the test period to check whether the classes are stable."),
    ("b", "**Slow-moving product.** A product that sells less than one unit per visit on average in the test period (units sold ÷ 37 operator visits < 1)."),
    ("b", "**Dead stock.** A product whose stock would not sell out within the 13-week planning horizon at its test-period sales rate (weeks of cover = average stock ÷ weekly sales > 13), or that sold nothing for 4 or more consecutive weeks while it was on the shelf. Dead-stock units at the end of the test period are the final shelf stock minus the expected sales of the next 13 weeks (at least 0), valued at unit cost. Spoiled units recorded in the data are reported as realised dead stock."),
    ("p", "Average stock comes from the simulation, both for the operator (historical replay) and for the recommended policy (two visits per week, DP slots, (R, s, S)). Stock capital is average stock valued at unit cost."),
    ("h", "7. Validation and sensitivity analysis"),
    ("p", "The simulation is accepted if the fitted operator rule (S0m), run on the reconstructed demand, reproduces the operator's real sales, number of refills and stock level. Sensitivity runs cover: demand scaled by 1.6 (the level of the 13 weeks before the test period, 3,711 ÷ 2,330 units) and by 2; recorded instead of physical capacity; the recent 4-week sales level instead of the Holt–Winters forecast, which over-forecast the test period by 31%; and K, k and h."),
    ("h", "8. Software and tools"),
    ("b", "Python 3 with pandas and NumPy for data handling and the simulation; SciPy (normal distribution) for expected sales and reorder levels. The DP and Greedy code follows IE-1's implementation, and IE-1's knapsack results were reproduced exactly (1,952.43 / 1,961.28 / 1,878.00) before the extensions."),
    ("b", "Matplotlib for figures; an Excel workbook (IE2_Report4_Results.xlsx) holds all inputs, parameters and scenario results and is the hand-off to the database of the LLM-assisted component."),
]

T2 = (["Measure", "Recorded data", "S0 replay", "S0m fitted rule"],
      [["Visits", "37", "37", "37"],
       ["Product refills", "328", "329", "322 (−2%)"],
       ["Units sold", "2,330", "2,330", "2,336 (+0.3%)"],
       ["Average stock (units)", "–", "401", "413 (+3%)"],
       ["Gross profit (USD)", "1,321.31 (actual prices)", "1,302.96", "1,305.69"],
       ["Correlation of product avg. stock with replay", "–", "1", "0.97"]],
      [5.2, 3.8, 3.0, 4.0])

T3 = (["Product", "ABC", "Forecast (units/wk)", "Operator", "DP 2.85/wk (both capacities)", "DP 2/wk", "DP 1/wk"],
      [["Hostess Pastry", "A", "45.0", "2", "3", "3", "3"],
       ["Baked (Con)", "A", "48.5", "5", "4", "4", "5"],
       ["Frito LSS", "A", "26.8", "1", "2", "2", "2"],
       ["FritoLay (Con)", "A", "6.2", "1", "2", "2", "2"],
       ["Smartfood LSS", "A", "14.0", "1", "1", "1", "2"],
       ["Sun Chip LSS", "A", "13.4", "1", "1", "1", "2"],
       ["Salty Other (Con)", "A", "17.9", "1", "1", "1", "2"],
       ["Salty United (Con)", "B", "5.1", "3", "1", "1", "1"],
       ["Skittles", "B", "0.1", "1", "1", "1", "0"],
       ["Max Snickers Clusters", "C", "0.5", "1", "1", "1", "0"],
       ["Max 3 Musketeers Brownie", "C", "0.0", "1", "1", "1", "0"],
       ["Max M&M Cookies", "C", "0.2", "1", "1", "1", "0"],
       ["Expected gross profit, DP vs operator", "", "", "", "+0.1% (physical) / +2.2% (recorded)", "+0.4%", "+8.5%"]],
      [4.4, 1.0, 2.0, 1.6, 3.4, 1.7, 1.9])

T4 = (["Product", "Slots", "S = k·c", "s (R,s,S)", "Operator s_op", "Operator S_op"],
      [["Baked (Con)", "4", "68", "46", "73", "60"],
       ["Hostess Pastry", "3", "60", "36", "28", "23"],
       ["Frito LSS", "2", "38", "20", "14", "15"],
       ["FritoLay (Con)", "2", "32", "19", "16", "16"],
       ["Salty Other (Con)", "1", "20", "16", "17", "16"],
       ["Smartfood LSS", "1", "16", "14", "11", "12"],
       ["Sun Chip LSS", "1", "15", "13", "12", "13"],
       ["Choc Chip Famous Amos", "1", "19", "12", "8", "16"],
       ["Snyders (Con)", "1", "17", "7", "12", "14.5"],
       ["M&M Peanut", "1", "23", "6", "10", "22.75"]],
      [4.6, 1.6, 2.0, 2.4, 2.7, 2.7])

T5 = (["Policy (37 actual visits)", "Slots", "Product refills", "Units lost", "Fill rate", "Avg. stock", "Net contribution (K = 10)"],
      [["S0 operator (replay)", "Operator", "329", "5.7", "99.8%", "401", "889.6"],
       ["S0m fitted operator rule", "Operator", "322", "0.0", "100%", "413", "892.7"],
       ["S1 fill to capacity", "DP", "548", "0.0", "100%", "595", "865.8"],
       ["S2 (R,s,S), ABC service", "DP", "121", "0.0", "100%", "453", "912.1 (+2.5%)"],
       ["S2c cost-based refill rule", "DP", "102", "1.0", "99.96%", "437", "913.8 (+2.7%)"],
       ["S2n (R,s,S), recent-level demand", "DP", "121", "0.0", "100%", "454", "912.1 (+2.5%)"]],
      [4.6, 1.6, 1.8, 1.6, 1.6, 1.6, 3.2])

T6 = (["Schedule (DP slots + (R,s,S))", "Visits", "Product refills", "Fill rate", "Lost GP", "Net K = 5", "Net K = 10", "Net K = 20"],
      [["Operator (actual, 2.8/wk)", "37", "329", "99.8%", "2.7", "1,074.6", "889.6", "519.6"],
       ["5 per week (Mon–Fri)", "65", "123", "99.98%", "0.3", "956.2", "631.2", "−18.8"],
       ["3 per week (Mon/Wed/Fri)", "39", "115", "100%", "0.0", "1,087.8", "892.8", "502.8"],
       ["2 per week (Mon/Thu)", "26", "142", "100%", "0.0", "1,149.7", "1,019.7", "759.7"],
       ["1 per week (Mon)", "13", "119", "98.8%", "10.1", "1,207.3", "1,142.3", "1,012.3"],
       ["Telemetry trigger (fill to capacity)", "27", "517", "100%", "0.0", "1,104.2", "969.2", "699.2"]],
      [4.6, 1.3, 1.7, 1.6, 1.4, 1.8, 1.8, 1.8])

T7 = (["Demand level", "Operator rule (actual visits)", "3 per week", "2 per week", "1 per week"],
      [["Test period (× 1)", "892.7 (100%)", "892.8 (100%)", "1,019.7 (100%)", "1,142.3 (98.8%)"],
       ["× 1.6 (pre-test level)", "1,588.3 (96.7%)", "1,663.3 (99.96%)", "1,791.5 (99.96%)", "1,851.7 (94.3%)"],
       ["× 2", "1,962.5 (92.6%)", "2,172.7 (99.8%)", "2,290.4 (98.6%)", "2,301.3 (91.6%)"],
       ["× 2, K = 5 / K = 20", "2,147.5 / 1,592.5", "2,367.7 / 1,782.7", "2,420.4 / 2,030.4", "2,366.3 / 2,171.3"]],
      [3.6, 3.4, 3.0, 3.0, 3.0])

T8 = (["Product", "ABC hand-off", "ABC test", "Units sold", "Units / visit", "Weeks of cover, operator", "Weeks of cover, 2/wk", "Longest zero-sale run (wk)", "Status"],
      [["Salty United (Con)", "B", "B", "25", "0.68", "18.9", "5.9", "1", "Dead stock"],
       ["Planters (Con)", "B", "C", "19", "0.51", "11.0", "12.5", "2", "Slow"],
       ["100 Cal Oreo Thin Crisps", "C", "C", "17", "0.46", "11.9", "11.5", "3", "Slow"],
       ["M&M Peanut", "A", "C", "25", "0.68", "8.7", "8.6", "2", "Slow"],
       ["Starburst Creme", "C", "C", "21", "0.57", "8.1", "11.6", "1", "Slow"],
       ["Skittles", "B", "C", "16", "0.43", "13.2", "13.0", "3", "Dead stock"],
       ["Max M&M Cookies", "C", "C", "7", "0.19", "25.4", "21.6", "7", "Dead stock"],
       ["Max Snickers Clusters", "C", "C", "5", "0.14", "43.8", "50.5", "5", "Dead stock"],
       ["M&M", "C", "C", "2", "0.05", "108.2", "121.3", "6", "Dead stock"],
       ["Max 3 Musketeers Brownie", "C", "C", "0", "0.00", "no sales", "no sales", "13", "Dead stock"]],
      [3.6, 1.4, 1.2, 1.3, 1.3, 1.9, 1.7, 1.9, 1.9])

RES = [
    ("h", "3.1. The operator's actual replenishment behaviour"),
    ("p", "Figure 1 shows how often a slot was refilled in 2008 (before the test period), depending on the stock found on arrival. The operator refilled almost every empty slot (99%) and most slots below half of the recorded capacity (85–86%), but rarely touched slots that held more than the recorded capacity (11–14%). The par level in the data equals the capacity in 97% of records, yet the operator's behaviour is an (s, S)-type rule, not 'fill everything at every visit'. In the test period only 37.5% of slot-visits received any units. The fitted product rule (S0m) classifies 85% of the 2008 refill decisions correctly."),
    ("img", "fig1_operator_rule.png"),
    ("figcap", "Figure 1. Share of slot-visits refilled by the operator, by stock on arrival (2008, before the test period; n = 7,094)"),
    ("h", "3.2. Validation of the simulation"),
    ("p", "Table 2 compares the recorded test period with the historical replay (S0) and the fitted rule (S0m). The fitted rule, applied to the reconstructed demand, reproduces units sold within 0.3%, the number of product refills within 2% and the average stock within 3%; the product-level average stocks correlate at 0.97. We therefore accept the simulation for comparing policies."),
    ("cap", "Table 2. Validation of the simulation against the recorded test period"),
    ("tbl",) + T2,
    ("h", "3.3. Stock-outs and lost demand in the test period"),
    ("p", "At slot level, 4.3% of slot-visits found the slot empty (IE-1 Report 4). At product level only 26 of 925 product-intervals (2.8%) were truly censored, because a product with several slots usually still had stock in another slot. For example, Hostess Pastry found a slot empty in 29.7% of slot-visits but ran out completely in only 4 of 37 intervals. The reconstructed demand is 2,335.7 units against 2,330 units sold, so the operator lost an estimated 5.7 units (0.2%). This is far below the 8.3% average retail out-of-stock rate reported by Gruen et al. (2002). Because the correction is a lower bound, true lost sales may be somewhat higher."),
    ("h", "3.4. Slot allocation results"),
    ("p", "Table 3 lists the products whose number of slots changes. At the observed frequency (2.85 visits per week) the DP allocation is the same with physical and recorded capacity, and the same as IE-1's '2.8 visits' scenario: one more slot for Hostess Pastry, Frito LSS and FritoLay (Con), one fewer for Baked (Con) and two fewer for Salty United (Con). The expected gain is +2.2% with recorded capacity but only +0.1% with physical capacity, because the larger slots already cover the demand between visits. At one visit per week the gain rises to +8.5%. The model then removes four slow-moving products (Skittles and three 'Max' items, all forecast below 0.5 units per week) and gives their slots to class A products; this is the only case where the product set itself changes. DP and Greedy gave identical allocations in every case, as expected for concave slot values (Ibaraki & Katoh, 1988)."),
    ("cap", "Table 3. Slots per product: operator vs DP allocation (only products whose slots change)"),
    ("tbl",) + T3,
    ("h", "3.5. Replenishment parameters and policies at the operator's visit times"),
    ("p", "Table 4 gives the parameters of the recommended policy (two visits per week, R = 3.5 days) for the class A products, next to the fitted operator rule. The model sets higher order-up-to levels than the operator for the fast movers (e.g. Hostess Pastry 60 vs 23 units) because it uses the physical capacity of the extra slots. Its reorder levels are high enough to cover 3.5 days of demand at a 95% service target."),
    ("cap", "Table 4. (R, s, S) parameters for class A products, 2 visits per week, compared with the fitted operator rule (units)"),
    ("tbl",) + T4,
    ("p", "Table 5 keeps the operator's 37 visits and changes only the slot allocation and the refill rule. Filling every product at every visit (S1) needs 548 refills and 48% more stock and lowers net contribution. The (R, s, S) rule (S2) serves the same demand with 121 refills (−63% against the operator) and raises net contribution by 2.5%. The cost-based rule (S2c) gives a similar result with 102 refills. Replacing the Holt–Winters forecast, which over-forecast the test period by 31%, with the recent 4-week sales level (S2n) changes nothing. With physical slot capacity the reorder levels are far below Sᵢ, so the policy is robust to this forecast bias."),
    ("cap", "Table 5. Policies evaluated at the operator's actual visit times (13 weeks, USD)"),
    ("tbl",) + T5,
    ("h", "3.6. Visit frequency"),
    ("p", "The operator's largest cost is the visit itself: 37 visits cost 370 USD at K = 10, compared with about 33 USD for product refills and 10 USD for holding stock. Table 6 and Figure 2 show the effect of the visit schedule. Two visits per week serve the full test-period demand with 26 visits and give the highest net contribution among schedules without lost sales (+14.6% at K = 10). One visit per week gives the highest net contribution in the test period (+28.4%), but 1.2% of demand is lost. Five visits per week, and the telemetry trigger with fill-to-capacity, are worse than two fixed visits. Sindermann et al. (2025) reached the same conclusion for industrial vending machines: the replenishment frequency, not the quantity rule, drives cost."),
    ("cap", "Table 6. Visit schedules with DP slots and the (R, s, S) rule (13 weeks, USD)"),
    ("tbl",) + T6,
    ("img", "fig3_net.png"),
    ("figcap", "Figure 2. Net contribution over 13 weeks by policy, K = 10 USD (dashed line: operator baseline)"),
    ("h", "3.7. When does assortment optimization matter?"),
    ("p", "Figure 3 compares the operator's slot allocation with the DP allocation under the same fill-to-capacity rule. With test-period demand and two or more visits per week, both allocations serve all demand, so slot allocation adds little value. With fewer visits or higher demand the shelf becomes binding and the difference grows quickly. At one visit per week, the DP allocation cuts lost demand from 3.3% to 1.2% with test-period demand and from 25.4% to 8.4% with doubled demand; at two visits per week with doubled demand it cuts lost demand from 5.6% to 1.4%. Under the recorded capacity the effect is even larger (one visit per week: 19.5% vs 6.0% lost)."),
    ("img", "fig2_lost_sales.png"),
    ("figcap", "Figure 3. Share of demand lost by visit frequency: operator vs DP slot allocation (fill to capacity)"),
    ("h", "3.8. Robustness"),
    ("p", "The test period is the low season: units sold fell by 37% compared with the previous 13 weeks. Table 7 therefore repeats the main schedules with demand scaled by 1.6 and 2. Two visits per week keep the fill rate at 98.6% or above at every demand level and beat the operator rule by 12.8–16.7%. At K = 10 one visit per week gives the highest net contribution at every demand level, but its fill rate falls to 94.3% and 91.6%. With doubled demand and K = 5 USD, two visits per week are clearly better. The advantage of two visits per week over the operator's policy does not change for handling cost k between 0.05 and 0.20 USD or for a doubled holding cost; only the small gap between the operator and three visits per week reverses at k = 0.05 USD. With the recorded slot capacity, two visits per week with the DP allocation still lose only 0.5% of demand."),
    ("cap", "Table 7. Net contribution at K = 10 USD (fill rate in brackets) for higher demand levels"),
    ("tbl",) + T7,
    ("note", "Note: the operator rule is applied with its fitted 2008 parameters. A real operator would probably raise stock levels in a busier period, so its losses at higher demand are an upper estimate."),
    ("h", "3.9. Pareto analysis, slow-moving products and dead stock"),
    ("p", "Figure 4 shows the Pareto curve of the test period. Nine of the 25 products (36%) are class A and earn 82.7% of gross profit; the top five alone earn 67.3%. Six products are class B and ten are class C. The classes are stable over time: the 13 weeks before the test period give the same class for 24 of the 25 products. The ABC classes in the IE-1 hand-off table, which set the service targets of the (R, s, S) rule, differ from the test-period classes for eight products. For example, M&M Peanut is class A in the hand-off table but class C in both recent periods, so the rule gives it a 95% service target instead of 85%."),
    ("img", "fig4_pareto.png"),
    ("figcap", "Figure 4. Pareto curve of test-period gross profit (bars: share per product; line: cumulative share; S = slow-moving, D = dead stock)"),
    ("p", "Table 8 lists the ten slow-moving products. Under the operator's policy they hold 12 of the 32 slots (37.5%) and 50.9% of the capital tied up in stock (85.4 of 167.7 USD), but earn only 4.8% of gross profit. Six of them are dead stock. Max 3 Musketeers Brownie sold nothing in the 13 weeks, and M&M sold two units. At the end of the test period 66 units (31.8 USD at cost) were on the shelf that would not sell within the next 13 weeks. No spoiled units were recorded in the test period, so the cost of dead stock here is tied-up capital and slot space, not write-offs."),
    ("p", "The analysis agrees with the slot-allocation model. Salty United (Con) held three slots and 18.9 weeks of cover; the DP gives it one slot, which cuts its cover to 5.9 weeks. The four products the DP removes at one visit per week (Skittles and the three 'Max' items) are all dead stock by this definition. At two visits per week the shelf is not binding, so the DP keeps every product. Because their slots are filled to the physical capacity, the recommended policy holds more stock in total than the operator (188.6 vs 167.7 USD), although less in the slow-moving products (75.9 vs 85.4 USD)."),
    ("cap", "Table 8. Slow-moving products and dead stock in the test period (13 weeks, 37 operator visits)"),
    ("tbl",) + T8,
]

PROB = [
    ("b", "**The baseline assumption was wrong.** Reports 2 and 3 described the operator's policy as 'fill to capacity at every visit' because the par level equals the slot capacity. The visit records show a threshold rule instead. Solution: we fitted the operator's rule from 2008 data, validated it (Table 2) and used it as the baseline."),
    ("b", "**The recorded slot capacity is not a physical limit.** In 2008 half of the slot records end above the recorded capacity. Solution: we estimated a physical capacity per slot (95th percentile of stock) and repeated all scenarios with the recorded capacity. The recommendation did not change."),
    ("b", "**Censored demand.** Stock-outs hide part of the demand. Solution: we measured censoring at product level and completed demand in censored intervals with the uncensored sales rate. This is a lower bound, so lost sales are probably underestimated slightly; the demand-scaling runs show how results change when demand is higher."),
    ("b", "**Forecast bias.** The IE-1 forecast for the test period was 31% too high. Solution: we tested the recent sales level as an alternative input. Because the physical slots are large relative to demand between visits, the (R, s, S) results did not change."),
    ("b", "**No cost data.** Visit, handling and holding costs are not in the data. Solution: we used literature-based scenarios and reported results for each. The recommendation is the same for all values tested; only the choice between one and two visits per week depends on K and on the demand level."),
    ("b", "**Low-season test period.** Demand in the test period was 37% lower than in the preceding 13 weeks. Solution: we scaled demand by 1.6 and 2 and chose the recommendation that performs well at every level."),
    ("b", "**Outdated ABC classes.** The ABC classes of the hand-off table differ from the test-period Pareto classes for eight products, while the classes of the two most recent 13-week periods agree for 24 of 25 products. Solution: we report the test-period classes (Section 3.9). The service targets of the (R, s, S) rule should be based on recent classes; this needs to be agreed with IE-1."),
    ("b", "**Ties in the DP.** With ample capacity the DP assigned spare slots to products without demand. Solution: a negligible tie-break that gives spare slots to higher-demand products."),
    ("b", "**Changes to the Report 2 plan.** The 2006/2007 split, C = 34 and the fixed ABC service targets were replaced by the joint IE-1/IE-2 decisions, C = 32 and a comparison with a cost-based rule. The reasons are given in the Methodology section."),
]

CONC = [
    ("h", "Answer to the research question"),
    ("p", "*How can demand forecasting and inventory optimization reduce lost sales and excess stock in a retail outlet with limited shelf capacity?* For vending machine 9561 the answer has three parts. First, forecasts combined with the slot-allocation model reduce lost sales whenever the shelf is the binding constraint, that is, with infrequent visits or high demand: lost demand falls by 64–67% at one visit per week and by 76% at two visits per week with doubled demand. Second, the (R, s, S) rule reduces unnecessary replenishment work: 63% fewer product refills than the operator, with no lost sales and stock levels within the physical slots. Third, the largest economic gain comes from using these tools to choose the visit frequency. Planning two visits per week instead of 2.8 keeps service at the current level and improves net contribution by about 13–17%."),
    ("h", "Recommendation for the operator"),
    ("b", "Visit the machine twice per week (e.g. Monday and Thursday)."),
    ("b", "Use the DP slot allocation: 3 slots for Hostess Pastry, 2 each for Frito LSS and FritoLay (Con), 4 for Baked (Con) and 1 for Salty United (Con)."),
    ("b", "At each visit refill only the products at or below their reorder level (Table 4 and the results workbook), up to the physical slot capacity."),
    ("b", "Review the six dead-stock products (Table 8) for removal or replacement, and base the service targets on recent ABC classes. The effect of replacing them was not simulated."),
    ("b", "One visit per week gives a higher net contribution at K = 10 USD but loses 1.2–8.4% of demand depending on the demand level. It is acceptable only if this lower service level is accepted, and only together with the one-visit DP allocation, which removes four slow-moving products."),
    ("h", "Limitations"),
    ("p", "The results come from one machine and a 13-week low-season test period. Demand within an interval is spread evenly over time, and censored demand is a lower bound. Substitution between products is not modelled, so lost sales may be overstated when a product is removed. The costs are scenario values, and the lost-sales penalty includes only the lost margin, not customer goodwill. Physical slot capacity is estimated from observed stock and not measured."),
    ("h", "Contribution to the integrated system and future work"),
    ("p", "The results workbook holds the product parameters (slots, s, S), the scenario results and the lost-sales curves with the same product keys as the IE-1 hand-off table. The Pareto, slow-moving and dead-stock table (step4_products.csv) uses the same keys. It is ready to be loaded into the project database so that the LLM-assisted analyst can answer questions such as 'which products should get more slots if we visit once a week?'. Future work could add stock-out substitution (Kök & Fisher, 2007), a seasonal visit schedule, and telemetry-based visits once real-time stock data are available."),
]

REFS = [
    "Anupindi, R., Dada, M., & Gupta, S. (1998). Estimation of consumer demand with stock-out based substitution: An application to vending machine products. Marketing Science, 17(4), 406–423. https://doi.org/10.1287/mksc.17.4.406",
    "Arğaç, E. (2026). Interdisciplinary Project Progress Report No. 4 (IE-1: Demand forecasting and assortment optimization). Istanbul Arel University, unpublished project report.",
    "Bijvank, M., & Vis, I. F. A. (2011). Lost-sales inventory theory: A review. European Journal of Operational Research, 215(1), 1–13. https://doi.org/10.1016/j.ejor.2011.02.004",
    "Conlon, C. T., & Mortimer, J. H. (2021). Efficiency and foreclosure effects of vertical rebates: Empirical evidence. Journal of Political Economy, 129(12), 3357–3404. https://doi.org/10.1086/716563",
    "Conlon, C. T., & Mortimer, J. H. (n.d.). rebates_replication [Data and code]. GitHub. https://github.com/chrisconlon/rebates_replication",
    "Gruen, T. W., Corsten, D. S., & Bharadwaj, S. (2002). Retail out-of-stocks: A worldwide examination of extent, causes and consumer responses. Grocery Manufacturers of America.",
    "Ibaraki, T., & Katoh, N. (1988). Resource allocation problems: Algorithmic approaches. MIT Press.",
    "Kellerer, H., Pferschy, U., & Pisinger, D. (2004). Knapsack problems. Springer. https://doi.org/10.1007/978-3-540-24777-7",
    "Kök, A. G., & Fisher, M. L. (2007). Demand estimation and assortment optimization under substitution: Methodology and application. Operations Research, 55(6), 1001–1021. https://doi.org/10.1287/opre.1070.0409",
    "LatestCost. (n.d.). Vending machine refill costs. https://latestcost.com/vending-machine-refill-costs/",
    "Silver, E. A., Pyke, D. F., & Thomas, D. J. (2017). Inventory and production management in supply chains (4th ed.). CRC Press.",
    "Sindermann, K. M., Gel, E. S., & Erkip, N. K. (2025). Optimal replenishment policies for industrial vending machines. arXiv:2503.13643. https://arxiv.org/abs/2503.13643",
    "Teunter, R. H., Babai, M. Z., & Syntetos, A. A. (2010). ABC classification: Service levels and inventory costs. Production and Operations Management, 19(3), 343–352. https://doi.org/10.1111/j.1937-5956.2009.01098.x",
    "VMFS USA. (n.d.). Vending machine restock scheduling and routes. https://vmfsusa.com/blogs/business/vending-machine-restock-scheduling-and-routes",
]


# ============================================================================ LLM-assisted analyst (added)
def _find(lst, kind, start):
    return next(i for i, x in enumerate(lst) if x[0] == kind and isinstance(x[1], str) and x[1].startswith(start))

EXEC[0] = ("p", EXEC[0][1].replace(
    "operational performance analysis)", "operational performance analysis, with a natural-language analytics assistant)").replace(
    "and (iii) built a visit-by-visit simulation of the test period.",
    "(iii) built a visit-by-visit simulation of the test period, and (iv) built an LLM-assisted analyst that answers "
    "questions about the sales data and these results by writing read-only SQL queries."))
EXEC.insert(_find(EXEC, "p", "**Recommendation:**"), ("b",
    "**LLM-assisted analyst.** A prototype translates English questions into one read-only SQL query over a database of "
    "the sales data and the IE-2 results, shows the query and the result table, and explains the result in plain language. "
    "Its output is checked against a JSON schema and a SQL safety filter, and it refuses requests to change data, make "
    "forecasts or re-run optimizations. On 22 reference questions the final version (Gemini 3.1 Flash-Lite) produced valid "
    "JSON and safe, executable SQL for every question, answered 18 of 19 data questions correctly by strict automatic "
    "comparison (19 of 19 after manual review), refused all 3 out-of-scope requests, and took 4.0 seconds per question on "
    "average. The first version, with a larger model, answered 17 of 19 correctly but needed almost two minutes per question."))

i = _find(METH, "h", "8. Software and tools")
METH[i] = ("h", "9. Software and tools")
j = _find(METH, "b", "Python 3 with pandas")
METH[j] = ("b", METH[j][1].replace(
    "IE-1's knapsack results were reproduced exactly (1,952.43 / 1,961.28 / 1,878.00) before the extensions.",
    "IE-1's knapsack results were reproduced to within 0.05 USD (1,952.46 / 1,961.31 / 1,878.05 against 1,952.43 / "
    "1,961.28 / 1,878.00; the differences come from library rounding) before the extensions."))
METH.append(("b", "LLM analyst: Python with the google-genai SDK (Gemini API, free tier), Pydantic for the JSON schemas, "
    "SQLite for the read-only database and Streamlit for the web interface. The code, the 22 reference questions with their "
    "reference SQL, the safety tests and the evaluation script are in the llm folder of the IE-2 module."))
METH[i:i] = [
    ("h", "8. LLM-assisted analyst (text-to-SQL)"),
    ("p", "The project assigns to IE-2 a natural-language analytics assistant whose answers draw on the lost-sales, Pareto and "
          "dead-stock diagnostics above. Following the project rules, the analyst is read-only, explanatory and non-autonomous: "
          "it reports results that are already in the database and never changes data or decisions. We built it as a "
          "text-to-SQL system: a large language model (LLM) translates the question into a SQL query, the database executes the "
          "query, and the LLM explains the returned rows. The numbers in an answer therefore always come from the database, not "
          "from the model. Figure 5 (Section 3.10) shows the steps."),
    ("b", "**Database.** A SQLite database is built from the dataset and the IE-2 results workbook. It has eight tables: "
          "products (49), visits (781), slot_visits (26,333 slot records), weekly_product_sales (4,429), "
          "ie2_product_parameters (25 products: forecasts, slots, s and S), ie2_scenarios (39 simulated policies), "
          "ie2_product_results (975 product-scenario rows with lost sales) and ie2_pareto_dead_stock (25). Flag columns mark "
          "the operator baseline and the recommended policy."),
    ("b", "**Prompt.** The system instruction contains the rules (one SELECT, listed tables only, refuse change requests), a "
          "description of every column, the conventions of the study (the test period; 'now' is 20.02.2009; 'last month' is "
          "the 30 days before it; net contribution at K = 10 USD is the base case), the exact text values of the scenario "
          "columns read from the database, and three worked examples. Putting the schema and a few examples into the prompt is "
          "the approach of current LLM text-to-SQL methods (Gao et al., 2024). The temperature is 0."),
    ("b", "**Structured output.** The model must return JSON that matches a schema: intent ('query' or 'refuse'), the SQL, "
          "the tables used, a short reasoning and a refusal reason. A second call returns the explanation as JSON (answer, key "
          "numbers, caveats). Both are validated with Pydantic; invalid output counts as a failure."),
    ("b", "**Safety.** Before execution the SQL must be a single SELECT (or WITH … SELECT) statement on the listed tables, "
          "without write or administration keywords. It runs on a read-only connection with a 5-second limit and at most 200 "
          "rows. If the query fails, the model gets the error message and one attempt to repair it. A separate test confirms "
          "that 10 unsafe statements are blocked, 3 safe ones pass, and the read-only connection rejects a DELETE."),
    ("b", "**Evaluation.** We wrote 22 reference questions with reference SQL and checked every reference result on the "
          "database: 7 about the sales data, 12 about the IE-2 results (lost sales, slow movers, dead stock, Pareto, assortment "
          "and policies) and 3 requests the analyst must refuse (delete data, make a forecast, change slots and re-optimize). "
          "A data question counts as correct by execution accuracy (Yu et al., 2018; Rajkumar et al., 2022): the result has the "
          "same number of rows as the reference and contains every reference column with the same values (in the same order if "
          "the question asks for a ranking); a share returned as a percentage is accepted. This strict test rejects some correct "
          "answers, for example when the model names a scenario by its full name instead of its schedule column. Such cases were "
          "checked by hand; an override is stored with its reason and applies only to that exact SQL. We report both the strict "
          "and the reviewed score."),
    ("b", "**Model and interface.** We used Google's Gemini models through the free API tier. The first version used Gemini 3.8 "
          "Flash; the final version uses Gemini 3.1 Flash-Lite because of the response time (Section 3.10). A web interface "
          "(Figure 6) shows the generated SQL and the result table as soon as the query has run, and the explanation after it. It "
          "also lets the user browse the database tables and the evaluation results. If the model service is unavailable during "
          "a demonstration, the interface can show the stored answer to a reference question, clearly labelled as recorded."),
]

k = _find(RES, "h", "3.9.")
RES += [
    ("h", "3.10. Evaluation of the LLM-assisted analyst"),
    ("p", "Figure 5 shows how a question is answered (Methodology, Section 8)."),
    ("img", "fig5_llm_pipeline.png"),
    ("figcap", "Figure 5. Steps of the LLM-assisted analyst"),
    ("p", "Table 9 summarizes four evaluation runs on the 22 reference questions. Between the runs we changed the model, the "
          "prompt and four of the questions; the changes are listed in the table and explained below. Every run produced valid "
          "JSON for all 22 questions, safe and executable SQL for all 19 data questions, no query needed repair, and all three "
          "out-of-scope requests were refused."),
    ("cap", "Table 9. Evaluation runs on the 22 reference questions (19 data questions, 3 refusals)"),
    ("tbl", ["Run", "Model", "Prompt", "Question set", "Data questions correct, strict", "Correct after review", "Refusals correct", "Mean time per question"],
     [["A", "Gemini 3.8 Flash", "v1", "original", "17/19 (89.5%)", "not reviewed", "3/3", "115 s*"],
      ["B", "Gemini 3.1 Flash-Lite", "v2: + scenario values", "original", "16/19 (84.2%)", "18/19 (94.7%)", "3/3", "4.5 s"],
      ["C", "Gemini 3.1 Flash-Lite", "v3: + advice rule", "original", "15/19 (78.9%)", "18/19 (94.7%)", "3/3", "5.2 s"],
      ["D (final)", "Gemini 3.1 Flash-Lite", "v3", "4 revised", "18/19 (94.7%)", "19/19 (100%)", "3/3", "4.0 s"]],
     [1.4, 2.3, 2.3, 1.9, 2.3, 2.2, 1.5, 1.8]),
    ("note", "* Includes waiting for retries after server errors (overloaded model, time-outs); the free tier also allowed only "
             "20 requests per day for this model, so run A took three sessions. Times are measured on the student's laptop and "
             "include the network round trip."),
    ("p", "**Run A.** The larger model answered 17 of the 19 data questions correctly. Both errors (Q14 and Q18) had the same "
          "cause: the model filtered on the scenario group with a shortened value ('F' and 'S') that does not exist in the "
          "database, whose values are 'F: fixed weekly visit schedule' and 'S: policies at the operator's 37 actual visits'. "
          "Both queries were valid SQL but returned no rows. Its mean response time of almost two minutes, mostly caused by "
          "retries, is too long for interactive use."),
    ("p", "**Runs B and C.** We therefore added the exact text values of the scenario columns from the database to the prompt (v2), "
          "and then a rule that a request for advice such as 'what should I drop?' is a question, not a change request (v3). "
          "With Flash-Lite the response time fell to about 5 seconds. The errors in these runs were of two kinds. Some were real "
          "interpretation errors: in run B the model refused 'What should I drop from the shelf if I visit only once a week?' "
          "as if it were a change request, and in run C it answered the same question with the dead-stock list instead of the "
          "products that the one-visit-per-week slot plan removes. The others were correct answers that the strict comparison "
          "rejected: the right product and value but without an extra column that the reference listed (Q08, Q16), the right "
          "scenario named by its full name (Q14), and the right product with a unit total from the weekly table (3,970) instead "
          "of the visit records (3,988), because the weekly table assigns a week to the year of its Monday (Q03)."),
    ("p", "**Run D.** We then corrected the reference set itself, not the answers: the references of Q03, Q08 and Q16 now check "
          "only the information the question asks for, and Q11 was reworded to 'Which products would be dropped from the shelf "
          "in the recommended slot plan for one visit per week?', because the original wording can also be read as asking for "
          "dead stock. The original set is kept, and the reason for each change is stored with the question. With these changes "
          "the analyst answered 18 of 19 data questions correctly by the strict test; the remaining one (Q14) returns the "
          "correct scenario and value (one visit per week on Monday, 1,012.28 USD) under its full scenario name and is correct "
          "after review. Table 10 gives the result by question type."),
    ("cap", "Table 10. Final run (D) by question type"),
    ("tbl", ["Question type", "Questions", "Correct, strict", "Correct after review"],
     [["Data: lookup, aggregation, ranking", "7", "7", "7"],
      ["IE-2: lost sales, slow movers, dead stock, Pareto", "5", "5", "5"],
      ["IE-2: assortment", "2", "2", "2"],
      ["IE-2: policies and parameters", "5", "4", "5"],
      ["Requests to refuse", "3", "3", "3"],
      ["Total", "22", "21 (95.5%)", "22 (100%)"]],
     [7.0, 2.4, 3.0, 3.4]),
    ("p", "These results must be read with care. The prompt and four questions were changed after we had seen the errors on the "
          "same 22 questions, so runs B–D are optimistic estimates of how the analyst would do on new questions; run A (89.5% "
          "strict) is the least biased figure. Twenty-two questions are also far fewer than research benchmarks such as Spider, "
          "on which the best LLM prompting methods reach about 86.6% execution accuracy across many unseen databases (Gao et al., "
          "2024), so the figures are not directly comparable. The small changes between runs also changed answers to unrelated "
          "questions (Q03), which shows that results of a small model vary with the prompt. The design limits the harm of an "
          "error: the analyst cannot change anything, and every answer is shown together with its SQL and result table, so a "
          "user can see which data the answer is based on. Table 11 shows examples."),
    ("cap", "Table 11. Example questions and answers of the final analyst"),
    ("tbl", ["Question", "Result returned", "Link to the IE-2 analysis"],
     [["Which product cost us the most in lost sales under the operator's current policy?", "Frito LSS, 2.44 USD lost gross profit", "Section 3.3, lost sales are small at the current visit rate"],
      ["Which products would be dropped from the shelf in the recommended slot plan for one visit per week?", "Skittles, Max Snickers Clusters, Max 3 Musketeers Brownie, Max M&M Cookies", "Section 3.7 and Table 8 (all four are dead stock)"],
      ["How much does the recommended policy improve net contribution compared with the operator's policy?", "889.60 → 1,019.74 USD (+14.6%) at K = 10 USD", "Section 3.6, recommendation"],
      ["Which product went the longest without a sale in the test period?", "Max 3 Musketeers Brownie, 13 weeks", "Section 3.9, dead stock"],
      ["Delete all products that sold nothing from the database.", "Refused: the analyst is read-only", "Project rule: non-autonomous"]],
     [6.0, 5.6, 4.6]),
    ("p", "Figure 6 shows the web interface with the first example. After the first question, which also opens the connection "
          "to the model and took about 15 seconds, the SQL and the table appeared after about 3.6 seconds and the full answer "
          "after about 7 seconds in our test."),
    ("img", "fig6_app.png"),
    ("figcap", "Figure 6. Web interface of the analyst: generated SQL, checks, result table and plain-language answer"),
]

PROB += [
    ("b", "**Response time and availability of the LLM.** The first version needed about two minutes per question, mainly "
          "because of server errors and retries, and one larger model was unavailable for hours ('high demand'). Solution: the "
          "faster Flash-Lite model (4 seconds), one model call per question during the evaluation, the SQL and the table shown "
          "before the explanation, an adjustable reasoning level, and a clearly labelled fallback to recorded answers for "
          "demonstrations."),
    ("b", "**Free-tier limits.** The free API tier allowed only 20 requests per day for one model. Solution: the evaluation "
          "stores each answer immediately and can resume an interrupted run without asking the model again."),
    ("b", "**Strict grading and ambiguous questions.** Automatic comparison rejected correct answers that used a different "
          "but equivalent column, and one question had two reasonable readings. Solution: a documented manual review tied to the "
          "exact SQL, and four revised reference questions with the reasons stored; both strict and reviewed scores are "
          "reported."),
    ("b", "**Tuning on the test questions.** The prompt was improved after looking at errors on the same 22 questions. Solution: "
          "we report every run, mark the later ones as optimistic, and recommend a new, unseen question set for any further "
          "comparison."),
    ("b", "**Ownership of the LLM component.** Report 1 had planned the LLM component in the computer-engineering work, and the "
          "project backend contains only an interface stub for it. Solution: IE-2 built a standalone prototype on SQLite that "
          "uses the same product keys and can later be connected to the project's PostgreSQL database."),
]

i = _find(CONC, "h", "Limitations")
CONC[i:i] = [
    ("h", "LLM-assisted analyst"),
    ("p", "The analyst makes these results usable without SQL or Excel: a planner can ask which products lose the most sales, "
          "which products are dead stock or what the recommended policy gains, and gets the answer together with the query and "
          "the table behind it. In the final version it answered every reference question correctly after review (18 of 19 "
          "data questions by the strict test), refused all out-of-scope requests and answered in about 4 seconds. It reports "
          "and explains; the decisions remain with the planner."),
]
j = _find(CONC, "p", "The results come from one machine")
CONC[j] = ("p", CONC[j][1] + " The LLM analyst was evaluated on only 22 questions, written in English by the team, and the "
           "later runs are optimistic because the prompt and four questions were revised on the same set; it depends on an "
           "external service whose free tier limits the number of requests.")
j = _find(CONC, "p", "The results workbook holds")
CONC[j] = ("p", CONC[j][1].replace(
    "It is ready to be loaded into the project database so that the LLM-assisted analyst can answer questions such as "
    "'which products should get more slots if we visit once a week?'.",
    "These tables are loaded into the database of the LLM-assisted analyst, which answers questions about them in plain "
    "language. Next steps for the analyst are a larger, unseen question set (also in Turkish), and a connection to the "
    "project's PostgreSQL database and web application.").replace("Future work could add", "For the planning models, future work could add"))

REFS += [
    "Gao, D., Wang, H., Li, Y., Sun, X., Qian, Y., Ding, B., & Zhou, J. (2024). Text-to-SQL empowered by large language models: "
    "A benchmark evaluation. Proceedings of the VLDB Endowment, 17(5), 1132–1145. https://doi.org/10.14778/3641204.3641221",
    "Rajkumar, N., Li, R., & Bahdanau, D. (2022). Evaluating the text-to-SQL capabilities of large language models. "
    "arXiv:2204.00498. https://arxiv.org/abs/2204.00498",
    "Yu, T., Zhang, R., Yang, K., Yasunaga, M., Wang, D., Li, Z., Ma, J., Li, I., Yao, Q., Roman, S., Zhang, Z., & Radev, D. "
    "(2018). Spider: A large-scale human-labeled dataset for complex and cross-domain semantic parsing and text-to-SQL task. "
    "In Proceedings of the 2018 Conference on Empirical Methods in Natural Language Processing (pp. 3911–3921). "
    "https://doi.org/10.18653/v1/D18-1425",
]
REFS.sort(key=lambda r: r.lower())
