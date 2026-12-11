"""
Clean the raw Noor Threads files for the Power BI marketing dashboard.

Raw files in data/raw are only read, never changed.
Cleaned files are written to data/clean.

Run from the project folder:
    python scripts/clean_data.py
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"

LOCAL_TZ = "Asia/Karachi"
FX_YEAR = 2026  # fx_rates.csv has a month column but no year


# ---------------------------------------------------------------------------
# Shared channel mapping
# One table used by every system, so "ig / paid_social" (GA4), "IG_story"
# (store orders) and "IG_Prospecting_Lawn" (Meta) all become "Instagram Paid".
# Keys are lower-case and trimmed.
# ---------------------------------------------------------------------------
CHANNEL_MAP = {
    # GA4 sessionSourceMedium
    "instagram / paid_social": "Instagram Paid",
    "ig / paid_social": "Instagram Paid",
    "facebook / paid_social": "Facebook Paid",
    "fb / paid_social": "Facebook Paid",
    "google / cpc": "Google Search Paid",
    "google / organic": "Google Organic",
    "l.instagram.com / referral": "Instagram Organic",
    "m.facebook.com / referral": "Facebook Organic",
    "whatsapp / referral": "WhatsApp",
    "(direct) / (none)": "Direct",
    # Store orders utm_source
    "instagram": "Instagram Paid",
    "ig": "Instagram Paid",
    "ig_story": "Instagram Paid",
    "facebook": "Facebook Paid",
    "fb": "Facebook Paid",
    "google": "Google Search Paid",
    "whatsapp": "WhatsApp",
    # Meta Ads campaigns (old and new names)
    "ig_prospecting_lawn": "Instagram Paid",
    "ig | prospecting | lawn 2026": "Instagram Paid",
    "ig_retargeting": "Instagram Paid",
    "ig | retargeting | all": "Instagram Paid",
    "fb_catalog_sales": "Facebook Paid",
    "fb | catalog | sales": "Facebook Paid",
    # Google Ads campaigns
    "brand_search": "Google Search Paid",
    "generic_search_lawn": "Google Search Paid",
}

PAID_CHANNELS = {"Instagram Paid", "Facebook Paid", "Google Search Paid"}
UNTAGGED = "Untagged"  # store orders with a blank utm_source


def map_channel(values: pd.Series) -> pd.Series:
    """Map raw source labels to the shared channel. Fails loudly on unknown labels."""
    key = values.astype("string").str.strip().str.lower()
    channel = key.map(CHANNEL_MAP)
    unknown = key[channel.isna() & key.notna() & (key != "")].unique()
    if len(unknown):
        raise ValueError(f"No channel mapping for: {list(unknown)}. Add them to CHANNEL_MAP.")
    return channel.fillna(UNTAGGED)


def channel_mapping_table() -> pd.DataFrame:
    """The mapping as a table, saved for the README and Power BI."""
    table = pd.DataFrame(sorted(CHANNEL_MAP.items()), columns=["raw_label", "channel"])
    table["is_paid"] = table["channel"].isin(PAID_CHANNELS)
    return table


# ---------------------------------------------------------------------------
# Other label mappings
# ---------------------------------------------------------------------------
META_CAMPAIGN_MAP = {
    "IG_Prospecting_Lawn": "IG Prospecting Lawn",
    "IG | Prospecting | Lawn 2026": "IG Prospecting Lawn",
    "IG_Retargeting": "IG Retargeting",
    "IG | Retargeting | All": "IG Retargeting",
    "FB_Catalog_Sales": "FB Catalog Sales",
    "FB | Catalog | Sales": "FB Catalog Sales",
}

CITY_ABBREVIATIONS = {"Khi": "Karachi", "Lhr": "Lahore", "Isb": "Islamabad"}

PAYMENT_MAP = {
    "cod": "COD",
    "cash on delivery": "COD",
    "card": "Card",
    "jazzcash": "JazzCash",
    "easypaisa": "Easypaisa",
}


def clean_city(values: pd.Series) -> pd.Series:
    """'Karachi, Sindh', 'KARACHI', 'Khi ' -> 'Karachi'. '(not set)' -> 'Unknown'."""
    city = values.astype("string").str.split(",").str[0].str.strip().str.title()
    city = city.replace(CITY_ABBREVIATIONS)
    return city.replace({"(Not Set)": "Unknown", "": "Unknown"}).fillna("Unknown")


def to_number(values: pd.Series) -> pd.Series:
    """'Rs. 6,500' and '6500.00' -> 6500.0"""
    text = values.astype("string").str.strip()
    text = text.str.replace(r"^Rs\.?\s*", "", regex=True).str.replace(",", "", regex=False)
    return pd.to_numeric(text, errors="raise")


# Every row a cleaning step removes is recorded here, then saved to
# data/clean/rejected_rows.csv, so "N rows removed" can be checked row by row.
REJECTED: list[pd.DataFrame] = []


def reject(rows: pd.DataFrame, source_file: str, reason: str) -> None:
    """Record removed rows. raw_line is the line number in the raw file (header = line 1)."""
    if rows.empty:
        return
    REJECTED.append(pd.DataFrame({
        "source_file": source_file,
        "raw_line": rows.index + 2,
        "reason": reason,
        "raw_record": rows.to_csv(header=False, index=False).splitlines(),
    }))


def check_unmapped(original: pd.Series, mapped: pd.Series, name: str) -> None:
    missing = original[mapped.isna() & original.notna()].unique()
    if len(missing):
        raise ValueError(f"Unmapped {name} values: {list(missing)}")


# ---------------------------------------------------------------------------
# One function per file
# ---------------------------------------------------------------------------
def clean_shop_orders() -> pd.DataFrame:
    df = pd.read_csv(RAW / "shop_orders.csv")
    rows_in = len(df)

    # Exact duplicate rows (same order exported twice): keep the first copy
    is_dupe = df.duplicated()
    reject(df[is_dupe], "shop_orders.csv", "exact duplicate of an earlier row")
    df = df[~is_dupe]
    dupes = int(is_dupe.sum())

    # Test orders are not real sales
    is_test = df["tags"].astype("string").str.strip().str.lower().eq("test").fillna(False)
    tests = int(is_test.sum())
    reject(df[is_test], "shop_orders.csv", "test order (tags = test)")
    df = df[~is_test].copy()

    # Mixed UTC (Z) and +05:00 -> Pakistan local time, then take the date
    local = pd.to_datetime(df["created_at"], utc=True).dt.tz_convert(LOCAL_TZ)
    df["created_at_pk"] = local.dt.tz_localize(None)
    df["order_date"] = local.dt.normalize().dt.tz_localize(None)

    df["city"] = clean_city(df["customer_city"])

    df["payment_method"] = df["payment_method"].str.strip().str.lower().map(PAYMENT_MAP)
    df["payment_type"] = df["payment_method"].map(lambda p: "COD" if p == "COD" else "Prepaid")

    df["order_status"] = df["order_status"].str.strip().str.title()
    df["is_delivered"] = df["order_status"].eq("Delivered")
    df["is_cancelled"] = df["order_status"].eq("Cancelled")
    df["is_returned"] = df["order_status"].eq("Returned")

    df["total_price_pkr"] = to_number(df["total_price"])
    # Revenue that actually reached the business: cancelled and returned orders count 0
    df["delivered_revenue_pkr"] = df["total_price_pkr"].where(df["is_delivered"], 0.0)

    df["discount_code"] = df["discount_code"].astype("string").str.strip().str.upper()
    df["has_discount"] = df["discount_code"].notna()

    df["utm_source_raw"] = df["utm_source"]
    df["channel"] = map_channel(df["utm_source"])
    df["is_paid_channel"] = df["channel"].isin(PAID_CHANNELS)

    df["collection"] = df["primary_collection"].str.strip()

    out = df[[
        "order_id", "created_at_pk", "order_date", "city", "payment_method", "payment_type",
        "order_status", "is_delivered", "is_cancelled", "is_returned",
        "total_price_pkr", "delivered_revenue_pkr", "discount_code", "has_discount",
        "utm_source_raw", "channel", "is_paid_channel", "collection",
    ]]

    assert len(out) == rows_in - dupes - tests, "orders lost unexpectedly"
    assert out["order_id"].is_unique, "order_id still has duplicates"
    assert out["payment_method"].notna().all(), "unmapped payment_method"
    assert out["order_status"].isin(["Delivered", "Cancelled", "Returned"]).all()

    print(f"shop_orders:  {rows_in:,} rows in -> {len(out):,} out "
          f"(removed {dupes} duplicates, {tests} test orders)")
    return out


def clean_meta_ads() -> pd.DataFrame:
    df = pd.read_csv(RAW / "meta_ads.csv")
    rows_in = len(df)

    # The export ends with a "Total" row; keeping it would double spend
    is_total = df["Reporting starts"].astype("string").str.strip().eq("Total").fillna(False)
    reject(df[is_total], "meta_ads.csv", "export Total row")
    df = df[~is_total].copy()

    df = df.rename(columns={
        "Reporting starts": "date",
        "Campaign name": "campaign_raw",
        "Amount spent (PKR)": "spend_pkr",
        "Impressions": "impressions",
        "Link clicks": "clicks",
    })
    df["date"] = pd.to_datetime(df["date"], format="%d/%m/%Y")
    df["spend_pkr"] = to_number(df["spend_pkr"])

    df["campaign"] = df["campaign_raw"].str.strip().map(META_CAMPAIGN_MAP)
    check_unmapped(df["campaign_raw"], df["campaign"], "Meta campaign")
    df["channel"] = map_channel(df["campaign_raw"])

    # Paused campaigns have no rows (e.g. IG Retargeting, 1-7 Apr).
    # Add those days back with 0 spend so daily charts show the pause.
    filled = []
    for campaign, g in df.groupby("campaign"):
        days = pd.date_range(g["date"].min(), g["date"].max(), name="date")
        g = g.set_index("date").reindex(days)
        g["is_paused"] = g["campaign"].isna()
        g["campaign"] = campaign
        g["channel"] = g["channel"].ffill().bfill()
        g[["spend_pkr", "impressions", "clicks"]] = g[["spend_pkr", "impressions", "clicks"]].fillna(0)
        filled.append(g.reset_index())
    df = pd.concat(filled, ignore_index=True)

    df["platform"] = "Meta"
    df["impressions"] = df["impressions"].astype(int)
    df["clicks"] = df["clicks"].astype(int)

    out = df[["date", "platform", "campaign", "channel", "spend_pkr",
              "impressions", "clicks", "is_paused"]].sort_values(["date", "campaign"])

    assert not out.duplicated(["date", "campaign"]).any()
    print(f"meta_ads:     {rows_in:,} rows in -> {len(out):,} out "
          f"(removed Total row, added {int(out['is_paused'].sum())} paused days at 0 spend)")
    return out.reset_index(drop=True)


def clean_fx_rates() -> pd.DataFrame:
    df = pd.read_csv(RAW / "fx_rates.csv")
    df["year"] = FX_YEAR
    assert not df["month"].duplicated().any() and df["usd_pkr"].notna().all()
    # A typo like 28.06 instead of 280.6 would slip past a total check; catch it per month
    median = df["usd_pkr"].median()
    outliers = df[(df["usd_pkr"] / median - 1).abs() > 0.10]
    if not outliers.empty:
        raise ValueError(f"FX rate more than 10% from the median:\n{outliers}")
    print(f"fx_rates:     {len(df)} months (year assumed {FX_YEAR})")
    return df[["year", "month", "usd_pkr"]]


def clean_google_ads(fx: pd.DataFrame) -> pd.DataFrame:
    # Two report-title lines sit above the header
    df = pd.read_csv(RAW / "google_ads.csv", skiprows=2)
    rows_in = len(df)

    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d")
    df["campaign_raw"] = df["campaign"]
    df["campaign"] = df["campaign"].str.strip()  # 'Generic_Search_Lawn ' has a trailing space
    df["channel"] = map_channel(df["campaign"])

    # cost_micros is USD x 1,000,000; convert to PKR with that month's rate
    if (df["cost_micros"] < 0).any():
        raise ValueError("Negative Google Ads cost found")
    df["cost_usd"] = df["cost_micros"] / 1_000_000
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df = df.merge(fx, on=["year", "month"], how="left", validate="many_to_one")
    if df["usd_pkr"].isna().any():
        raise ValueError("Some Google Ads months have no FX rate")
    df["spend_pkr"] = df["cost_usd"] * df["usd_pkr"]

    # Google's conversions are modelled estimates, not store orders
    df = df.rename(columns={"conversions": "platform_conversions"})
    df["platform"] = "Google"

    # Checks that do not repeat the conversion logic:
    # 1. every month in the data has exactly one rate (no gaps, no double-joined rows)
    months_in_data = set(zip(df["year"], df["month"]))
    months_in_fx = set(zip(fx["year"], fx["month"]))
    if not months_in_data <= months_in_fx:
        raise ValueError(f"No FX rate for {sorted(months_in_data - months_in_fx)}")
    if len(df) != rows_in:
        raise ValueError("FX join changed the row count")
    # 2. the PKR total is close to (total USD x simple average rate); rates move < 1% in 6 months
    rough_pkr = df["cost_usd"].sum() * fx["usd_pkr"].mean()
    if abs(df["spend_pkr"].sum() / rough_pkr - 1) > 0.01:
        raise ValueError(f"PKR total {df['spend_pkr'].sum():,.0f} is far from rough {rough_pkr:,.0f}")

    out = df[["date", "platform", "campaign", "channel", "spend_pkr", "cost_usd", "usd_pkr",
              "impressions", "clicks", "platform_conversions"]].sort_values(["date", "campaign"])

    assert len(out) == rows_in
    assert not out.duplicated(["date", "campaign"]).any()
    print(f"google_ads:   {rows_in:,} rows; spend USD {out['cost_usd'].sum():,.2f} "
          f"= PKR {out['spend_pkr'].sum():,.0f}")
    return out.reset_index(drop=True)


def clean_ga4_sessions() -> pd.DataFrame:
    df = pd.read_csv(RAW / "ga4_sessions.csv")
    rows_in = len(df)

    # The week 2026-02-09 to 2026-02-15 was exported twice
    is_dupe = df.duplicated()
    reject(df[is_dupe], "ga4_sessions.csv", "exact duplicate of an earlier row")
    df = df[~is_dupe].copy()
    dupes = int(is_dupe.sum())

    df["date"] = pd.to_datetime(df["date"].astype(str), format="%Y%m%d")

    parts = df["sessionSourceMedium"].str.split(" / ", n=1, expand=True)
    df["source"] = parts[0].str.strip().str.lower()
    df["medium"] = parts[1].str.strip().str.lower()
    df["channel"] = map_channel(df["sessionSourceMedium"])
    df["is_paid_channel"] = df["channel"].isin(PAID_CHANNELS)

    df["city"] = clean_city(df["city"])
    df["device"] = df["deviceCategory"].str.strip().str.title()

    df = df.rename(columns={
        "itemViews": "item_views",
        "addToCarts": "add_to_carts",
        "ecommercePurchases": "purchases",
        "purchaseRevenue": "purchase_revenue_pkr",
    })

    out = df[["date", "source", "medium", "channel", "is_paid_channel", "city", "device",
              "sessions", "item_views", "add_to_carts", "checkouts", "purchases",
              "purchase_revenue_pkr"]].sort_values(["date", "channel"])

    # Not fixable here, documented in the README:
    #  - 2026-04-10 to 2026-04-12 have no data (tracking outage)
    #  - part of WhatsApp traffic is recorded as (direct) / (none)
    print(f"ga4_sessions: {rows_in:,} rows in -> {len(out):,} out (removed {dupes} duplicates)")
    return out.reset_index(drop=True)


def clean_ga4_pages() -> pd.DataFrame:
    df = pd.read_csv(RAW / "ga4_pages.csv")
    rows_in = len(df)

    df["date"] = pd.to_datetime(df["date"].astype(str), format="%Y%m%d")

    # '/collections/lawn?utm_source=instagram&utm_medium=paid_social' is the same page
    # as '/collections/lawn'; the query string tells us the view came from Instagram ads
    split = df["pagePath"].str.split("?", n=1, expand=True)
    df["page_path"] = split[0].str.strip().str.rstrip("/").replace("", "/")
    df["traffic"] = split[1].fillna("").str.contains("utm_source=instagram").map(
        {True: "Instagram Paid", False: "Other"})

    df["page_name"] = (df["page_path"].str.split("/").str[-1].str.replace("-", " ").str.title()
                       .replace({"": "Home"}))

    out = (df.groupby(["date", "page_path", "page_name", "traffic"], as_index=False)
             ["screenPageViews"].sum()
             .rename(columns={"screenPageViews": "page_views"}))

    assert out["page_views"].sum() == df["screenPageViews"].sum()
    print(f"ga4_pages:    {rows_in:,} rows; {df['pagePath'].nunique()} raw paths -> "
          f"{out['page_path'].nunique()} pages")
    return out


def build_ad_spend(meta: pd.DataFrame, google: pd.DataFrame) -> pd.DataFrame:
    """Meta and Google daily spend in one table, for spend and ROAS charts."""
    cols = ["date", "platform", "campaign", "channel", "spend_pkr", "impressions", "clicks"]
    return pd.concat([meta[cols], google[cols]], ignore_index=True).sort_values(cols[:3])


# ---------------------------------------------------------------------------
def main() -> None:
    CLEAN.mkdir(parents=True, exist_ok=True)
    REJECTED.clear()

    orders = clean_shop_orders()
    meta = clean_meta_ads()
    fx = clean_fx_rates()
    google = clean_google_ads(fx)
    sessions = clean_ga4_sessions()
    pages = clean_ga4_pages()
    ad_spend = build_ad_spend(meta, google)

    outputs = {
        "shop_orders.csv": orders,
        "meta_ads.csv": meta,
        "google_ads.csv": google,
        "ga4_sessions.csv": sessions,
        "ga4_pages.csv": pages,
        "fx_rates.csv": fx,
        "ad_spend.csv": ad_spend,
        "channel_mapping.csv": channel_mapping_table(),
        "rejected_rows.csv": pd.concat(REJECTED, ignore_index=True),
    }
    for name, frame in outputs.items():
        frame.to_csv(CLEAN / name, index=False)

    print("\nRemoved rows (saved in rejected_rows.csv):")
    print(outputs["rejected_rows.csv"].groupby(["source_file", "reason"]).size().to_string())
    print(f"\nWrote {len(outputs)} files to {CLEAN}")


if __name__ == "__main__":
    main()
