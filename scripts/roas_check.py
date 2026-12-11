"""
ROAS sensitivity check: does the Instagram vs Google answer hold
when revenue is credited to channels in two different ways?

  Method A - store orders: delivered revenue, channel from utm_source.
             Understated for paid channels: 55.8% of orders have no utm_source,
             and about 30% of paid orders lose their tag (answer key).
  Method B - GA4: purchaseRevenue by sessionSourceMedium.
             Gross (before cancellations/returns) and missing 2026-04-10 to 04-12.

Neither method is right on its own. If both rank the channels the same way,
the recommendation is stronger.

Run after clean_data.py:
    python scripts/roas_check.py
"""

from pathlib import Path

import pandas as pd

CLEAN = Path(__file__).resolve().parents[1] / "data" / "clean"
PAID = ["Instagram Paid", "Google Search Paid", "Facebook Paid"]


def main() -> None:
    orders = pd.read_csv(CLEAN / "shop_orders.csv")
    sessions = pd.read_csv(CLEAN / "ga4_sessions.csv")
    ad_spend = pd.read_csv(CLEAN / "ad_spend.csv")

    table = pd.DataFrame({
        "spend_pkr": ad_spend.groupby("channel")["spend_pkr"].sum(),
        "store_orders": orders.groupby("channel")["order_id"].count(),
        "store_delivered_revenue_pkr": orders.groupby("channel")["delivered_revenue_pkr"].sum(),
        "ga4_purchases": sessions.groupby("channel")["purchases"].sum(),
        "ga4_revenue_pkr": sessions.groupby("channel")["purchase_revenue_pkr"].sum(),
    }).loc[PAID]

    table["roas_store"] = table["store_delivered_revenue_pkr"] / table["spend_pkr"]
    table["roas_ga4"] = table["ga4_revenue_pkr"] / table["spend_pkr"]

    # Missing tags lower both channels. The ranking only flips if Instagram loses
    # far more tags than Google. How much more Instagram revenue would it need?
    ig, gg = table.loc["Instagram Paid"], table.loc["Google Search Paid"]
    needed = gg["roas_store"] / ig["roas_store"]
    table["note"] = ""
    table.loc["Instagram Paid", "note"] = (
        f"store revenue would need to be {needed:.2f}x higher to match Google "
        f"(i.e. {1 - 1 / needed:.0%} of Instagram orders untagged while Google lost none)"
    )

    pd.set_option("display.width", 200)
    print(table.drop(columns="note").round(2).to_string())
    print("\nSame ranking under both methods:",
          table["roas_store"].rank().equals(table["roas_ga4"].rank()))
    print("Instagram:", table.loc["Instagram Paid", "note"])

    table.round(4).to_csv(CLEAN / "roas_sensitivity.csv", index_label="channel")
    print(f"\nSaved {CLEAN / 'roas_sensitivity.csv'}")


if __name__ == "__main__":
    main()
