# Marketing Dashboard Data Validation Report

**Author:** Rahima Baig  
**Data disclaimer:** Noor Threads is a fictional brand; all project data is simulated.  
**Tools and review:** Prepared with Copilot assistance using Python/pandas in Jupyter. Calculations were checked against project files; the provided answer key was used to review selected findings.

**Generated:** 2026-12-07  
**Validation source:** `data_validation.ipynb` and the current files in `data/clean/`  
**Scope:** Review of the saved validation results, plus targeted V5, V6, V9, V10, V11, and V12 checks. Validation logic and interpretation were updated where noted; no source data was changed.

## Summary

| Result | Checks |
|---|---|
| Pass | V1–V9, V12 |
| Row-level rule has exceptions; aggregate funnel passes | V10 |
| Partly explained; residual gap remains | V11 |

V9 passes with the corrected GA4 row key. V10 has a 3.5% row-level exception rate, but the full-data aggregate funnel is ordered. V11 shows a stable GA4-to-all-store-orders ratio of about 88% in five months; April is lower at 80%, coinciding with a documented three-day GA4 outage. The outage is a plausible contributor, but does not prove the cause of the gap.

## Results

| ID | Area | Result | Evidence and notes |
|---|---|---|---|
| V1 | Orders | **PASS** | 25,965 raw rows − 80 exact duplicates − 12 test rows = 25,873 clean rows. |
| V2 | Orders | **PASS** | `order_id` values are unique in the clean orders file. |
| V3 | Orders | **PASS** | No listed test orders remain. |
| V4 | Orders | **PASS** | Payment method, order status, and city values are within the allowed sets. |
| V5 | Orders | **PASS** | V5 computes expected revenue from orders whose status is neither Cancelled nor Returned, then compares it with the sum of `delivered_revenue_pkr` using a PKR 0.01 tolerance. Both totals are PKR 132,813,520.00. The check also retains the positive-price and 21,622 delivered-order conditions. |
| V6 | Orders | **PASS** | Cleaned Pakistan-local order dates span 2026-01-01 through 2026-06-30; all 181 expected calendar dates are present (no missing dates). |
| V7 | Meta Ads | **PASS** | 543 rows; spend totals PKR 22,656,611.73. |
| V8 | Google Ads | **PASS** | 362 rows; no missing monthly FX coverage or negative costs. |
| V9 | GA4 sessions | **PASS — corrected key** | The uniqueness check now uses `date + source + medium + city + device`, matching the cleaned GA4 row grain. Rerun result: **0 duplicate-key groups**. The clean row count remains 11,819, and outage dates 2026-04-10 through 2026-04-12 are absent. |
| V10 | GA4 sessions | **ROW-LEVEL EXCEPTIONS** | The strict per-row order has 419 affected rows out of 11,819 (3.5%). Every individual difference is only 1–2 events. The full-data aggregate totals preserve funnel order. Detailed counts, impact, and decision are below. |
| V11 | Cross-file | **PARTLY EXPLAINED** | Headline comparison is GA4 purchases divided by all unique store orders (delivered, cancelled, and returned), because GA4 records the purchase before a later order-status change. The ratio is 87.9%–88.7% in January–March and May–June, averaging 88.1%; April is 80.0%. The three-day April 10–12 GA4 outage (10% of April calendar days) is consistent with the April dip and may contribute, but does not establish causality. The persistent gap in the other months is not fully explained. There are no transaction IDs for order-level reconciliation. The delivered-only comparison is a secondary reference below. |
| V12 | Channel mapping and ad spend | **PASS** | All distinct raw labels found in Meta (6), Google (2), and GA4 (10) have mapping entries. `ad_spend.csv` totals PKR 32,648,269.47, matching Meta plus Google to two decimal places. |

## V10 Funnel Investigation

The row-level rule is sessions ≥ item views ≥ add-to-carts ≥ checkouts ≥ purchases. Counts below are for the 11,819 cleaned GA4 rows. Percentages use all rows as the denominator.

| Pair | Violating rows | Share of all rows | Difference size |
|---|---:|---:|---:|
| Sessions < item views | 48 | 0.41% | 1–2 |
| Item views < add-to-carts | 3 | 0.03% | 1 |
| Add-to-carts < checkouts | 167 | 1.41% | 1–2 |
| Checkouts < purchases | 203 | 1.72% | 1–2 |

There are **419 distinct rows** with at least one violation (**3.545%**, or 3.5%). The pair counts sum to 421 because some rows violate more than one pair. Checkouts versus purchases is the most frequent pair (203 flags, 48.2% of pairwise flags), followed by carts versus checkouts (167). The largest discrepancy in any pair is two events; none is off by dozens or hundreds.

Of the affected rows, **135 (32.2%)** have fewer than 20 sessions. Therefore, most affected rows are not below that low-volume threshold: the median is 39 sessions, the 75th percentile is 78, and the maximum is 470.

At the full-data aggregate level, the funnel is ordered:

| Sessions | Item views | Add-to-carts | Checkouts | Purchases |
|---:|---:|---:|---:|---:|
| 1,257,116 | 775,146 | 61,272 | 36,347 | 22,486 |

**Decision:** Retain all source rows. Dropping rows that fail a row-level ordering rule would bias traffic and conversion totals downward. Use the funnel at aggregate level in the dashboard, not as a row-by-row acceptance rule; continue to interpret sparse filtered segments cautiously. The full-data totals pass the ordering rule, though this does not prove every segment’s tracking is correct.

## Validation Correction Log

- **2026-12-07 — V9 check design bug corrected:** The initial key omitted `medium` and reported 1,494 repeated-key groups. These were legitimate separate source-medium rows (for example, Google `cpc` and Google `organic`), not duplicate records. The key was corrected to include `medium`; rerunning V9 produced **0 duplicate-key groups**. No source rows were modified.
- **2026-12-07 — V5 assertion corrected:** The original V5 printed pass after checking positive prices and the delivered-order count, without asserting the revenue equality in its description. It now calculates expected revenue from non-cancelled, non-returned orders and compares it with `delivered_revenue_pkr` using a PKR 0.01 tolerance. Both totals are PKR 132,813,520.00.
- **2026-12-07 — V6 coverage added:** The original minimum/maximum check did not prove that dates between the endpoints were present. The revised check compares observed dates with all 181 expected dates; none are missing.

## Channel Aggregation for Power BI

GA4 source labels may map to the same standardized channel (for example, `ig` and `instagram` both map to Instagram Paid). The cleaned validation data remains at its detailed row grain; it is **not** summed or aggregated here. Power BI should aggregate the measures by the mapped channel in its model or visuals.

## Limitations

- **GA4 outage:** No GA4 sessions are present for 2026-04-10 through 2026-04-12. April traffic and purchase comparisons are therefore incomplete; the outage is consistent with, but does not prove the cause of, April’s lower capture ratio.
- **WhatsApp attribution:** Some WhatsApp traffic is recorded as `(direct) / (none)`, so GA4 may understate identifiable WhatsApp referrals and overstate Direct traffic.
- **Untagged store orders:** 14,434 of 25,873 orders (**55.8%**) have an untagged/blank UTM source.
- **Paid ROAS attribution:** Blank UTMs prevent those orders and their revenue from being attributed to paid campaigns. Paid ROAS based only on tagged orders can understate paid-attributed outcomes and should be treated as incomplete, not definitive.

## What This Means for the Dashboard

- **Trust the store data** for order counts, order status, and realized revenue.
- **Use GA4 for traffic trends** and directional purchase trends, while keeping the outage and attribution limitations visible. GA4 purchase counts are not an order-level reconciliation.
- **Do not trust the row-level funnel ordering** as a quality gate or record-level conversion path. Use aggregate funnel totals for the dashboard; the full-data aggregate is ordered, but segment-level exceptions may remain.
- **Treat paid ROAS as incomplete** where blank UTMs prevent order/revenue attribution. Keep detailed source rows in the validation data; aggregate mapped channels in Power BI.

## V11 Headline: GA4 Purchases vs All Store Orders

Capture rate is **GA4 purchases ÷ all unique store orders**. Gap is **GA4 purchases minus all store orders**.

| Month | All store orders | GA4 purchases | Capture rate | Gap vs all orders |
|---|---:|---:|---:|---:|---:|
| 2026-01 | 4,038 | 3,550 | 87.9% | −488 |
| 2026-02 | 3,625 | 3,196 | 88.2% | −429 |
| 2026-03 | 6,205 | 5,454 | 87.9% | −751 |
| 2026-04 | 3,800 | 3,040 | **80.0%** | −760 |
| 2026-05 | 4,351 | 3,859 | 88.7% | −492 |
| 2026-06 | 3,854 | 3,387 | 87.9% | −467 |

Five months are tightly grouped around 88% (mean **88.1%** excluding April). The April outage covered 3 of 30 calendar days (**10%**), close to the roughly 9% relative reduction from the non-April baseline. This timing and magnitude are consistent with an outage contribution, but day-level order distribution and other tracking behavior are unknown, so the relationship is not proven.

### Delivered-Orders Side Note

GA4 purchases exceeded delivered orders in five months and were 135 lower in April:

| Month | Delivered orders | GA4 purchases | Gap vs delivered |
|---|---:|---:|---:|
| 2026-01 | 3,375 | 3,550 | +175 |
| 2026-02 | 3,003 | 3,196 | +193 |
| 2026-03 | 5,196 | 5,454 | +258 |
| 2026-04 | 3,175 | 3,040 | −135 |
| 2026-05 | 3,646 | 3,859 | +213 |
| 2026-06 | 3,227 | 3,387 | +160 |

The notebook also contains monthly revenue calculations, but the V11 count comparison uses purchase and order **counts**, not those revenue totals. Keep the two measures distinct when interpreting the results.

## Recommended Follow-up

1. Review GA4 event definitions and tracking for the row-level funnel exceptions without removing those records.
2. Describe the April outage as a plausible contributor to the April dip, not a confirmed cause; the residual gap remains unresolved without transaction-level identifiers or further tracking evidence.
