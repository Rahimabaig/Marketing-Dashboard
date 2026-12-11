"""
Noor Threads - raw data generator (fictional Karachi fashion retailer).

Simulates the exports of separate systems, each with its own format and flaws:
  1. ga4_sessions.csv - GA4 export (traffic and funnel)
  2. ga4_pages.csv    - GA4 export (page views per page path)
  3. meta_ads.csv     - Meta Ads Manager export (spend in PKR, numbers as text)
  4. google_ads.csv   - Google Ads export (cost in micros, USD)
  5. shop_orders.csv  - Store admin export (one row per order)
  6. fx_rates.csv     - Monthly USD to PKR rates (assumed values)

All data is simulated. Every injected problem is listed in _answer_key.csv.
Do NOT open that file until you have finished your own validation.
"""
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)  # fixed seed so results are repeatable

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

DAYS = pd.date_range("2026-01-01", "2026-06-30")
RAMADAN_START = pd.Timestamp("2026-02-18")  # approximate, adjust if you want
EID_FITR = pd.Timestamp("2026-03-20")       # approximate
EID_ADHA = pd.Timestamp("2026-05-27")       # approximate
FX_USD_PKR = {1: 279.5, 2: 279.8, 3: 280.2, 4: 280.6, 5: 281.0, 6: 281.4}  # assumed

ISSUES = []


def log_issue(file, issue, detail):
    ISSUES.append({"file": file, "issue": issue, "detail": detail})


# ---------------------------------------------------------------- settings
# Paid campaigns: the marketer sets the budget, traffic is the RESULT.
# name: (platform, channel, daily budget PKR, average cost per click PKR)
CAMPAIGNS = {
    "IG_Prospecting_Lawn": ("meta", "Instagram Paid", 70000, 30),
    "IG_Retargeting": ("meta", "Instagram Paid", 25000, 24),
    "FB_Catalog_Sales": ("meta", "Facebook Paid", 20000, 28),
    "Brand_Search": ("google", "Google Paid", 10000, 12),
    "Generic_Search_Lawn": ("google", "Google Paid", 40000, 60),
}
CLICK_TO_SESSION = 0.88  # some clicks never finish loading the site

# Organic channels: average daily sessions before the demand multiplier
ORGANIC_SESSIONS = {"Google Organic": 700, "Direct": 600, "WhatsApp": 450}

# Funnel step rates per channel: views, add to cart, checkout, order
FUNNEL = {
    "Instagram Paid": (0.55, 0.060, 0.55, 0.60),
    "Facebook Paid": (0.50, 0.070, 0.55, 0.60),
    "Google Paid": (0.70, 0.080, 0.60, 0.70),
    "Google Organic": (0.70, 0.090, 0.62, 0.70),
    "Direct": (0.70, 0.110, 0.65, 0.70),
    "WhatsApp": (0.65, 0.100, 0.62, 0.70),
}
CITY_SHARE = {"Karachi": 0.50, "Lahore": 0.25, "Islamabad": 0.15, "Other": 0.10}
DEVICE_SHARE = {"mobile": 0.70, "desktop": 0.25, "tablet": 0.05}
OTHER_CITIES = ["Faisalabad", "Multan", "Hyderabad", "Peshawar", "Quetta", "Sialkot", "Rawalpindi"]

# collection: (base traffic weight, average order value PKR)
COLLECTIONS = {
    "Lawn": (0.30, 6200), "Kurta": (0.20, 4800), "Formal Wear": (0.15, 9500),
    "Kids Wear": (0.12, 3200), "Bridal": (0.04, 28000),
    "Winter Shawls": (0.05, 5600), "Accessories": (0.14, 1800),
}
DISCOUNTS = {"WELCOME10": 0.10, "EID20": 0.20, "LAWN15": 0.15}

PAYMENT_P = {"COD": 0.62, "Card": 0.18, "JazzCash": 0.10, "Easypaisa": 0.10}
PAYMENT_TEXT = {
    "COD": ["COD", "COD", "COD", "cod", "Cash on Delivery"],
    "Card": ["Card"],
    "JazzCash": ["JazzCash", "Jazzcash"],
    "Easypaisa": ["Easypaisa", "EasyPaisa"],
}
CITY_TEXT = {
    "Karachi": ["Karachi"] * 6 + ["karachi", "KARACHI", "Karachi ", "Khi", "Karachi, Sindh"],
    "Lahore": ["Lahore"] * 6 + ["lahore", "Lhr", "Lahore "],
    "Islamabad": ["Islamabad"] * 6 + ["islamabad", "Isb", "Islamabad "],
}
UTM_TEXT = {
    "Instagram Paid": ["instagram", "instagram", "ig", "IG_story"],
    "Facebook Paid": ["facebook", "fb", "Facebook"],
    "Google Paid": ["google"],
    "WhatsApp": ["whatsapp"],
    "Google Organic": [],
    "Direct": [],
}
# Hour-of-day weights: normal days vs Ramadan (late-night peak after iftar)
HOUR_WEIGHTS = [3, 2, 1, 1, 1, 1, 1, 2, 3, 4, 5, 5, 5, 5, 5, 5, 5, 6, 7, 9, 10, 10, 8, 5]
HOUR_WEIGHTS_RAMADAN = [4, 4, 3, 2, 2, 2, 1, 1, 2, 3, 3, 3, 3, 3, 3, 3, 4, 6, 6, 5, 9, 12, 12, 9]
HOUR_P = np.array(HOUR_WEIGHTS) / sum(HOUR_WEIGHTS)
HOUR_P_RAMADAN = np.array(HOUR_WEIGHTS_RAMADAN) / sum(HOUR_WEIGHTS_RAMADAN)


# ------------------------------------------------------------ demand logic
def demand_multiplier(day):
    boost = 1 + 1.5 * np.exp(-(((EID_FITR - day).days - 5) ** 2) / 150)  # Eid-ul-Fitr peak
    boost += 0.4 * np.exp(-(((EID_ADHA - day).days - 4) ** 2) / 80)      # smaller Eid-ul-Adha bump
    if RAMADAN_START <= day < EID_FITR:
        boost *= 1.10
    if day.dayofweek >= 4:  # Friday to Sunday browsing is higher
        boost *= 1.12
    if day.day <= 3 or day.day >= 28:  # salary week
        boost *= 1.10
    return boost


def collection_weights(day):
    weights = {name: w for name, (w, _) in COLLECTIONS.items()}
    weights["Winter Shawls"] *= 3.0 if day.month <= 2 else 0.2
    weights["Lawn"] *= 0.7 if day.month <= 2 else 1.2
    total = sum(weights.values())
    return {name: w / total for name, w in weights.items()}


# ------------------------------------------------- "truth" (hidden reality)
def build_ads_truth():
    rows = []
    for day in DAYS:
        boost = demand_multiplier(day)
        for name, (platform, channel, budget, cpc) in CAMPAIGNS.items():
            if name == "IG_Retargeting" and pd.Timestamp("2026-04-01") <= day <= pd.Timestamp("2026-04-07"):
                continue  # campaign paused for a week
            spend = budget * (0.7 + 0.3 * boost) * rng.normal(1, 0.06)
            cost_per_click = cpc * (1 + 0.15 * (boost - 1)) * rng.normal(1, 0.05)
            clicks = int(spend / cost_per_click)
            ctr = 0.011 if platform == "meta" else 0.045
            impressions = int(clicks / ctr * rng.normal(1, 0.05))
            rows.append({
                "date": day, "campaign": name, "platform": platform, "channel": channel,
                "spend_pkr": round(spend, 2), "impressions": impressions, "clicks": clicks,
            })
    return pd.DataFrame(rows)


def build_traffic_truth(ads):
    paid_sessions = (ads.groupby(["date", "channel"])["clicks"].sum() * CLICK_TO_SESSION).to_dict()
    cells = [(c, d) for c in CITY_SHARE for d in DEVICE_SHARE]
    probs = [CITY_SHARE[c] * DEVICE_SHARE[d] for c, d in cells]
    rows = []
    for day in DAYS:
        boost = demand_multiplier(day)
        for channel, rates in FUNNEL.items():
            if channel in ORGANIC_SESSIONS:
                expected = ORGANIC_SESSIONS[channel] * boost
                total = max(int(rng.normal(expected, expected * 0.08)), 0)
            else:
                total = int(paid_sessions.get((day, channel), 0))
            counts = rng.multinomial(total, probs)
            for (city, device), sessions in zip(cells, counts):
                views = rng.binomial(sessions, rates[0])
                carts = rng.binomial(views, rates[1])
                checkouts = rng.binomial(carts, rates[2])
                orders = rng.binomial(checkouts, rates[3])
                rows.append({
                    "date": day, "channel": channel, "city": city, "device": device,
                    "sessions": sessions, "product_views": views, "add_to_cart": carts,
                    "checkouts": checkouts, "orders": orders,
                })
    return pd.DataFrame(rows)


def build_orders(traffic):
    rows = []
    order_no = 10000
    for rec in traffic[traffic["orders"] > 0].itertuples():
        n = int(rec.orders)
        day = rec.date
        weights = collection_weights(day)
        collections = rng.choice(list(weights), size=n, p=list(weights.values()))
        payments = rng.choice(list(PAYMENT_P), size=n, p=list(PAYMENT_P.values()))
        in_ramadan = RAMADAN_START <= day < EID_FITR
        hours = rng.choice(24, size=n, p=HOUR_P_RAMADAN if in_ramadan else HOUR_P)
        for i in range(n):
            order_no += 1
            payment = payments[i]
            cancel_p, return_p = (0.14, 0.08) if payment == "COD" else (0.03, 0.04)
            roll = rng.random()
            if roll < cancel_p:
                status = "cancelled"
            elif roll < cancel_p + return_p:
                status = "returned"
            else:
                status = "delivered"
            if rng.random() < 0.10:
                status = status.title()  # inconsistent capitalisation

            price = round(COLLECTIONS[collections[i]][1] * rng.lognormal(0, 0.25) / 50) * 50
            code = ""
            if rng.random() < 0.35:
                code = str(rng.choice(list(DISCOUNTS)))
                price = round(price * (1 - DISCOUNTS[code]) / 10) * 10
            price = int(price)

            local = day + pd.Timedelta(
                hours=int(hours[i]), minutes=int(rng.integers(0, 60)), seconds=int(rng.integers(0, 60))
            )
            if rng.random() < 0.15:  # part of the orders are exported in UTC
                created_at = (local - pd.Timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
            else:
                created_at = local.strftime("%Y-%m-%dT%H:%M:%S+05:00")

            if rec.city == "Other":
                city_text = str(rng.choice(OTHER_CITIES))
            else:
                city_text = str(rng.choice(CITY_TEXT[rec.city]))

            utm_options = UTM_TEXT[rec.channel]
            utm = "" if (not utm_options or rng.random() < 0.30) else str(rng.choice(utm_options))

            # WhatsApp orders are typed in manually by staff, so the price is text
            price_text = f"Rs. {price:,.0f}" if rec.channel == "WhatsApp" else f"{price:.2f}"

            rows.append({
                "order_id": f"NT-{order_no}",
                "created_at": created_at,
                "customer_city": city_text,
                "payment_method": str(rng.choice(PAYMENT_TEXT[payment])),
                "order_status": status,
                "total_price": price_text,
                "discount_code": code,
                "utm_source": utm,
                "primary_collection": str(collections[i]),
                "tags": "",
                "_date": day, "_channel": rec.channel, "_city": rec.city,
                "_device": rec.device, "_total_pkr": price,
            })
    return pd.DataFrame(rows)


# ---------------------------------------------------- system exports (messy)
GA4_SOURCE = {
    "Google Organic": "google / organic",
    "Direct": "(direct) / (none)",
    "WhatsApp": "whatsapp / referral",
}


def ga4_label(channel):
    roll = rng.random()
    if channel == "WhatsApp" and roll < 0.60:
        return "(direct) / (none)"  # in-app browser drops the referrer
    if channel == "Instagram Paid":
        if roll < 0.25:
            return "l.instagram.com / referral"
        return "ig / paid_social" if roll < 0.30 else "instagram / paid_social"
    if channel == "Facebook Paid":
        if roll < 0.20:
            return "m.facebook.com / referral"
        return "fb / paid_social" if roll < 0.25 else "facebook / paid_social"
    if channel == "Google Paid":
        return "google / CPC" if roll < 0.08 else "google / cpc"
    return GA4_SOURCE[channel]


def build_ga4_sessions(traffic, orders_truth):
    df = traffic.copy()
    revenue = (
        orders_truth.groupby(["_date", "_channel", "_city", "_device"])["_total_pkr"].sum()
        .rename("revenue").reset_index()
        .rename(columns={"_date": "date", "_channel": "channel", "_city": "city", "_device": "device"})
    )
    df = df.merge(revenue, on=["date", "channel", "city", "device"], how="left").fillna({"revenue": 0})

    # GA4 misses some sessions, and more purchases (ad blockers, cookie consent)
    for col in ["sessions", "product_views", "add_to_cart", "checkouts"]:
        df[col] = rng.binomial(df[col].to_numpy(), 0.95)
    captured = rng.binomial(df["orders"].to_numpy(), 0.88)
    df["revenue"] = np.where(df["orders"] > 0, df["revenue"] * captured / df["orders"].clip(lower=1), 0)
    df["orders"] = captured

    other_names = pd.Series(rng.choice(OTHER_CITIES, size=len(df)), index=df.index)
    city = df["city"].where(df["city"] != "Other", other_names)
    city = pd.Series(np.where(rng.random(len(df)) < 0.06, "(not set)", city), index=df.index)

    out = pd.DataFrame({
        "date": df["date"],
        "sessionSourceMedium": [ga4_label(c) for c in df["channel"]],
        "city": city,
        "deviceCategory": df["device"],
        "sessions": df["sessions"],
        "itemViews": df["product_views"],
        "addToCarts": df["add_to_cart"],
        "checkouts": df["checkouts"],
        "ecommercePurchases": df["orders"],
        "purchaseRevenue": df["revenue"],
    })
    out = out.groupby(["date", "sessionSourceMedium", "city", "deviceCategory"], as_index=False).sum()
    out["purchaseRevenue"] = out["purchaseRevenue"].round(2)
    out = out[out["sessions"] > 0]

    outage = out["date"].between(pd.Timestamp("2026-04-10"), pd.Timestamp("2026-04-12"))
    log_issue("ga4_sessions.csv", "tracking outage",
              f"{int(outage.sum())} rows missing for 2026-04-10 to 2026-04-12 (tag broken). Orders and ad spend continue.")
    out = out[~outage]

    dup_week = out[out["date"].between(pd.Timestamp("2026-02-09"), pd.Timestamp("2026-02-15"))]
    log_issue("ga4_sessions.csv", "duplicated week",
              f"{len(dup_week)} rows for 2026-02-09 to 2026-02-15 appear twice (export appended twice).")
    out = pd.concat([out, dup_week], ignore_index=True)
    out["date"] = out["date"].dt.strftime("%Y%m%d")

    log_issue("ga4_sessions.csv", "date format", "date is text YYYYMMDD, not a real date.")
    log_issue("ga4_sessions.csv", "inconsistent source labels",
              "Instagram/Facebook appear as ig, fb, l.instagram.com, m.facebook.com; 'google / CPC' vs 'google / cpc'.")
    log_issue("ga4_sessions.csv", "WhatsApp traffic hidden",
              "About 60% of WhatsApp visits are labelled (direct) / (none).")
    log_issue("ga4_sessions.csv", "(not set) city", "About 6% of rows have city '(not set)'.")
    log_issue("ga4_sessions.csv", "undercounting vs store",
              "GA4 captures about 88% of purchases and 95% of sessions. Revenue includes orders later cancelled or returned.")
    return out


def build_ga4_pages(traffic):
    daily = traffic.groupby("date")["sessions"].sum()
    rows = []
    for day, sessions in daily.items():
        stamp = day.strftime("%Y%m%d")
        for name, weight in collection_weights(day).items():
            views = int(sessions * 1.5 * weight * rng.normal(1, 0.10))
            slug = name.lower().replace(" ", "-")
            clean = int(views * 0.75)
            rows.append({"date": stamp, "pagePath": f"/collections/{slug}", "screenPageViews": clean})
            rows.append({"date": stamp,
                         "pagePath": f"/collections/{slug}?utm_source=instagram&utm_medium=paid_social",
                         "screenPageViews": views - clean})
        for path, factor in [("/", 0.90), ("/cart", 0.12), ("/pages/size-guide", 0.05)]:
            rows.append({"date": stamp, "pagePath": path,
                         "screenPageViews": int(sessions * factor * rng.normal(1, 0.08))})
    out = pd.DataFrame(rows)
    outage = (out["date"] >= "20260410") & (out["date"] <= "20260412")
    out = out[~outage]
    log_issue("ga4_pages.csv", "same page split in two",
              "Each collection appears with and without UTM parameters in pagePath. Must be merged.")
    log_issue("ga4_pages.csv", "non-content pages mixed in",
              "Rows for /, /cart and /pages/size-guide are not collections. Same tracking outage 2026-04-10 to 2026-04-12.")
    return out


def build_meta_export(ads):
    df = ads[ads["platform"] == "meta"].copy()
    renamed = {
        "IG_Prospecting_Lawn": "IG | Prospecting | Lawn 2026",
        "IG_Retargeting": "IG | Retargeting | All",
        "FB_Catalog_Sales": "FB | Catalog | Sales",
    }
    after = df["date"] >= pd.Timestamp("2026-03-01")
    df.loc[after, "campaign"] = df.loc[after, "campaign"].map(renamed)
    out = pd.DataFrame({
        "Reporting starts": df["date"].dt.strftime("%d/%m/%Y"),
        "Campaign name": df["campaign"],
        "Amount spent (PKR)": df["spend_pkr"].map(lambda v: f"{v:,.2f}"),
        "Impressions": df["impressions"],
        "Link clicks": df["clicks"],
    })
    totals = pd.DataFrame([{
        "Reporting starts": "Total", "Campaign name": "",
        "Amount spent (PKR)": f"{df['spend_pkr'].sum():,.2f}",
        "Impressions": int(df["impressions"].sum()), "Link clicks": int(df["clicks"].sum()),
    }])
    log_issue("meta_ads.csv", "date format", "Dates are DD/MM/YYYY text.")
    log_issue("meta_ads.csv", "numbers stored as text", "Amount spent has thousands commas, e.g. '45,210.50'.")
    log_issue("meta_ads.csv", "campaign renamed", "From 2026-03-01 campaign names change to 'IG | Prospecting | Lawn 2026' style.")
    log_issue("meta_ads.csv", "missing days", "IG retargeting has no rows 2026-04-01 to 2026-04-07 (paused).")
    log_issue("meta_ads.csv", "totals row", "Last row is a 'Total' row that must be removed.")
    return pd.concat([out, totals], ignore_index=True)


def build_google_export(ads):
    df = ads[ads["platform"] == "google"].copy()
    rate = df["date"].dt.month.map(FX_USD_PKR)
    out = pd.DataFrame({
        "date": df["date"].dt.strftime("%Y-%m-%d"),
        "campaign": df["campaign"],
        "impressions": df["impressions"],
        "clicks": df["clicks"],
        "cost_micros": (df["spend_pkr"] / rate * 1_000_000).round().astype("int64"),
        "conversions": (df["clicks"] * 0.025 * rng.normal(1, 0.15, len(df))).round(2),
    })
    mask = (out["campaign"] == "Generic_Search_Lawn") & (out["date"] >= "2026-03-10")
    out.loc[mask, "campaign"] = "Generic_Search_Lawn "
    log_issue("google_ads.csv", "cost in micros and USD",
              "cost_micros / 1,000,000 = USD. Convert to PKR with fx_rates.csv.")
    log_issue("google_ads.csv", "junk lines above header", "First 2 lines are a report title and date range. Use skiprows=2.")
    log_issue("google_ads.csv", "trailing space in campaign name",
              "'Generic_Search_Lawn ' has a trailing space from 2026-03-10.")
    log_issue("google_ads.csv", "conversions are not orders",
              "Platform-reported conversions are estimates and will not match store orders.")
    return out


def build_shop_export(orders_truth):
    df = orders_truth[[c for c in orders_truth.columns if not c.startswith("_")]].copy()
    test_rows = []
    for i in range(12):
        day = pd.Timestamp(rng.choice(DAYS))
        test_rows.append({
            "order_id": f"NT-TEST-{i + 1}", "created_at": f"{day:%Y-%m-%d}T11:00:00+05:00",
            "customer_city": "Karachi", "payment_method": "COD", "order_status": "delivered",
            "total_price": "1.00", "discount_code": "", "utm_source": "",
            "primary_collection": "Accessories", "tags": "test",
        })
    duplicates = df.sample(n=80, random_state=3)
    df = pd.concat([df, pd.DataFrame(test_rows), duplicates], ignore_index=True)
    df = df.sort_values("order_id", kind="stable").reset_index(drop=True)
    log_issue("shop_orders.csv", "mixed time zones", "About 15% of created_at values are UTC (Z), the rest are +05:00.")
    log_issue("shop_orders.csv", "city spelling variants", "Karachi appears as karachi, KARACHI, Khi, 'Karachi ', etc.")
    log_issue("shop_orders.csv", "price formats", "WhatsApp orders have text prices like 'Rs. 6,500'; others are '6500.00'.")
    log_issue("shop_orders.csv", "test orders", "12 orders with tag 'test' and total 1.00.")
    log_issue("shop_orders.csv", "duplicate rows", "80 order_ids appear twice (double export).")
    log_issue("shop_orders.csv", "label variants", "payment_method (cod / COD / Cash on Delivery) and order_status capitalisation vary.")
    log_issue("shop_orders.csv", "utm_source mostly blank or different labels",
              "About 30% of paid orders have blank utm_source; labels do not match GA4 labels.")
    log_issue("shop_orders.csv", "cancelled and returned orders",
              "Cancelled and returned orders are included. COD has far higher cancel and return rates than prepaid.")
    return df


# -------------------------------------------------------------------- main
if __name__ == "__main__":
    ads_truth = build_ads_truth()
    traffic_truth = build_traffic_truth(ads_truth)
    orders_truth = build_orders(traffic_truth)

    exports = {
        "ga4_sessions.csv": build_ga4_sessions(traffic_truth, orders_truth),
        "ga4_pages.csv": build_ga4_pages(traffic_truth),
        "meta_ads.csv": build_meta_export(ads_truth),
        "google_ads.csv": build_google_export(ads_truth),
        "shop_orders.csv": build_shop_export(orders_truth),
    }
    for filename, frame in exports.items():
        path = RAW_DIR / filename
        with open(path, "w", newline="", encoding="utf-8") as f:
            if filename == "google_ads.csv":
                f.write("Campaign performance report\n")
                f.write("January 1, 2026 - June 30, 2026\n")
            frame.to_csv(f, index=False)
        print(f"{filename}: {len(frame):,} rows, {len(frame.columns)} columns")

    pd.DataFrame({"month": list(FX_USD_PKR), "usd_pkr": list(FX_USD_PKR.values())}).to_csv(
        RAW_DIR / "fx_rates.csv", index=False)
    pd.DataFrame(ISSUES).to_csv(RAW_DIR / "_answer_key.csv", index=False)
    print("Done. Raw files are in:", RAW_DIR)
    print("Do not open _answer_key.csv until you have finished your own validation.")