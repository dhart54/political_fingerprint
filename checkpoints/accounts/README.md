# FY 2026 H.R. 4553 amendment context

Scope is fixed to September 3, 2025 House Rolls 231–234 from
[the eight-question evidence](../eight/actions.ndjson). The Committee of
the Whole rejected all four on recorded votes. The table describes proposals.
It supplies no member positions, attribution, enacted amounts or savings.

| Roll | Amendment in 119-232 | Report target matched to reported bill heading | Reduction page / line in offer | Proposed reduction and equal SRA increase |
|---|---|---|---|---:|
|231|27|Title 17 Innovative Technology Loan Guarantee Program|33 / 24|$35,000,000|
|232|28|Northern Border Regional Commission|62 / 20|$13,319,727|
|233|29|Southwest Border Regional Commission|63 / 9|$2,063,381|
|234|30|Southeast Crescent Regional Commission|63 / 4|$16,003,526|

All four increase instructions cite page 74, line 5. The Rules summaries
describe transfers to the SRA. The reported bill ends with a spending
reduction account at section 512 ($0). [H. Res. 5 §3(b)(5)](https://www.govinfo.gov/content/pkg/BILLS-119hres5eh/html/BILLS-119hres5eh.htm)
defines this entry as the gap between the applicable allocation and proposed
new budget authority, or zero without an allocation. The paired instructions
record a reduction. They establish no additional program appropriation,
cash transfer, final account balance or scored outlay effect.

## Evidence boundary

* The [House floor schedule](https://docs.house.gov/floor/Default.aspx?date=2025-09-01)
  links the reported text and H. Res. 672. The [floor rule text](https://docs.house.gov/billsthisweek/20250901/BILLS-119hres_HJRES104-105-106HR4553_xml.pdf)
  at pp. 2–3 provides for consideration of the bill and amendments printed
  in the Rules report. The [reported print](https://www.govinfo.gov/content/pkg/BILLS-119hr4553rh/html/BILLS-119hr4553rh.htm)
  identifies report 119-213 and the fiscal year ending September 30, 2026.
* [House Rules report packet](https://docs.house.gov/billsthisweek/20250901/RulesReport09022025.pdf)
  PDF sheets 8–9 give the named targets. Sheets 36–39 give the paired
  instructions. Sheet 40 supplies the adjacent negative only. No. 31
  targets Great Lakes Authority at 63 / 14 with the same $2,063,381
  reduction as No. 29. Both reported clauses contain $4,063,381.
* [Passages](passages.json) are bounded, whitespace-collapsed extracts.
  The summary entries omit debate time. Clause extracts are partial.
  Title 17's administrative appropriation and later fee language repeat
  $35 million. The summary alone cannot show which occurrence receives the insertion
  or establish elimination of the entire program. Reported clause amounts
  identify passages only. No subtraction or accumulation across rolls.
* **4/4** instructions agree with the frozen report and offer hashes.
  **4/4** summary targets have corresponding RH headings. **0/4**
  have independently certified operative bill lines. The HTML omits
  pagination. Only the amendment instructions establish those locators.
  Keep all new context off cards. Formal identity and existing text holds
  stand. To close this gap, use an authorized numbered BILLS-119hr4553rh
  original, verify the cover and pp. 33, 62, 63, 74 against the headings
  and exact dollar tokens, and check any intervening adopted changes
  before stating an operative balance. An engrossed print cannot fill it.

## Offline replay from repository root

    sh checkpoints/eight/replay.sh
    cd checkpoints/accounts
    python -B -m unittest test_accounts
    python -B audit.py | cmp - audit.json

The replay pins extracts and prior evidence. It does not fetch or
authenticate fresh originals. The tests reject different bills, versions,
years, results, account substitutions, wrong direction, amount and lines.
