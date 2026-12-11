# Noor Threads – Marketing Performance Dashboard

> Noor Threads is a fictional Karachi fashion retailer and all data is simulated. Read the findings as hypotheses to test, not as proven results.

![Marketing Dashboard](powerbi/Marketing%20Dashboard.JPG)

## 1. Business Question

Noor Threads spent Rs 32.65M on Meta and Google ads from January to June 2026. Which channels return the most revenue per rupee, and where is revenue being lost between a visit and a delivered order?

## 2. Process

1. **Collect the sources:** store orders, GA4 sessions and pages, Meta Ads, Google Ads and monthly USD→PKR exchange rates (`data/raw/`).
2. **Clean and standardise** (`scripts/clean_data.py`): removed 80 duplicate and 12 test orders plus 465 duplicated GA4 rows, converted USD ad spend to PKR, and mapped every system's source names (e.g. `ig / paid_social`, `IG_story`, `IG_Prospecting_Lawn`) to one shared channel list.
3. **Validate** (`data_validation.ipynb`, [validation_report.md](validation_report.md)): ran 12 checks that reconcile order, revenue, spend and session totals against the source files, and recorded the known gaps (the GA4 outage on 10–12 April and untagged orders).
4. **Analyse** (`data_investigate.ipynb`, `scripts/roas_check.py`): calculated ROAS by channel using two revenue methods (store net revenue and GA4 revenue), plus the conversion funnel, COD vs prepaid losses, collections, cities and Eid seasonality.
5. **Present:** built a Power BI dashboard (`powerbi/noor_threads.pbix`) and a 3-page findings and recommendations report ([PDF](Noor_Threads_Findings_and_Recommendations.pdf)).

## 3. Findings and Recommendations

**Headline numbers (Jan–Jun 2026):** Rs 132.8M net revenue (after cancellations and returns) · Rs 32.65M ad spend · 25,873 orders · 16.4% of orders cancelled or returned · 1.79% conversion rate.

### What the data shows

**1. Most of the ad budget goes to the channel with the lowest return.**
- Instagram Paid gets **57% of ad spend** (Rs 18.7M) but returns only **Rs 1.15** of net revenue per Rs 1 spent.
- Google Search Paid gets 31% (Rs 10.0M) and returns **Rs 2.11**. Facebook Paid gets 12% (Rs 4.0M) and returns Rs 1.26.
- GA4 revenue gives the same ranking (Google 3.11, Facebook 1.53, Instagram 1.31), so the result holds under both methods.
- Instagram Paid brings 31% of all sessions but converts at only 1.02%, against 2.16% for Google Search Paid.
- ROAS dropped for every channel during the Eid month (March), but Google stayed first.

**2. Eid drives the peak.** March had 6,205 orders, 1.7 times February's 3,625, and sessions and spend peaked at the same time. Part of April's dip comes from GA4 recording nothing on 10–12 April, so it reflects missing data, not missing customers.

**3. The biggest funnel leak is between product view and add to cart.** 61.7% of sessions view a product, but only **7.9%** of those viewers add to cart. After that the funnel holds up: 59.3% of carts reach checkout and 61.9% of checkouts end in a purchase. The leak is worst for paid social: 6.0% of Instagram Paid visitors add to cart, against 10.9% of Direct visitors.

**4. Cash on delivery (COD) is the largest revenue leak.** COD makes up 62% of orders, and **22.1%** of COD orders are cancelled or returned, against **7.2%** of prepaid orders. COD accounts for about 83% of the 4,251 lost orders.

**5. Direct and loyal channels convert better than paid social.** Direct converts best (3.07%), then Google Organic (2.52%) and WhatsApp (2.48%). Instagram and Facebook, paid and organic, all convert at about 1%. WhatsApp brings 3.1% of sessions but 8.3% of net revenue, and its true share is probably larger because GA4 counts many WhatsApp visits as Direct.

**6. Lawn sells the most, and Bridal earns a lot from few orders.** Lawn brings Rs 40.7M (31% of net revenue), then Formal Wear (Rs 28.7M) and Bridal (Rs 24.2M). Bridal reaches Rs 24.2M from only 875 delivered orders. Every collection loses about 16–17% of its orders, so cancellations are not tied to any one collection.

**7. City revenue follows city size.** Karachi brings Rs 66.2M (half of net revenue), then Lahore and Islamabad. Conversion is almost the same in all three (1.77–1.79%), so the bigger cities earn more because they are bigger, not because they convert better.

### Recommendations

| # | Action | Why | Metric to track |
|---|---|---|---|
| 1 | **Test moving 20% of Instagram Paid's pre-Eid budget to Google Search** for about 3 weeks | Instagram returns Rs 1.15 per rupee against Rs 2.11 for Google. Each Rs 1M moved could add up to about Rs 0.97M (about Rs 0.67M at March rates), so treat that as a ceiling | Net revenue per Rs 1 of spend, by channel |
| 2 | **Confirm every COD order** by phone or WhatsApp before dispatch, and **offer a small discount for paying online** | COD loses 22.1% of orders against 7.2% for prepaid, and makes up 83% of lost orders | COD cancellation rate |
| 3 | **Fix the product-view-to-cart step:** review prices, size charts, photos and mobile page speed, and test one change at a time | Only 7.9% of product viewers add to cart | View-to-cart rate |
| 4 | **Record the source of every order** (campaign, device and WhatsApp source) at checkout | 55.9% of net revenue (Rs 74.2M) cannot be traced to a channel today | Share of revenue with a known channel |
| 5 | **Plan budget and stock around Eid** | March orders were 1.7 times February's | Weekly orders and ROAS during the Eid weeks |

**Bottom line:** Noor Threads has enough traffic. The problems are where the ad budget goes and where revenue leaks out (COD cancellations and the product-to-cart drop). The first three things to do: test moving Instagram budget to Google Search, confirm or prepay COD orders, and record the source of every order. The dashboard can track all three each month.

### Caveats
- The brand is fictional and the data is simulated.
- About 30% of paid orders have no UTM tag, so ROAS is understated for every paid channel. Both revenue methods still rank the channels the same way.
- GA4 captures about 88% of store purchases and has no data for 10–12 April.
- Orders carry no campaign or device data, and Google Search includes brand searches, which may inflate its ROAS.

## Project Structure

```
data/raw/        original source files (never modified)
data/clean/      cleaned outputs used by Power BI
scripts/         generate_data.py, clean_data.py, roas_check.py
powerbi/         Power BI file and dashboard screenshot
data_validation.ipynb / validation_report.md   data quality checks
data_investigate.ipynb                         exploratory analysis
```

**Tools:** Python (pandas), Jupyter, Power BI
