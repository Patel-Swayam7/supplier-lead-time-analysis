# Supplier Lead Time and Delivery Performance Analysis
# Data: USAID Supply Chain Shipment Pricing Data (SCMS delivery history, 2006 to 2015)
#
# Steps:
#   1. Clean the data and count what gets dropped
#   2. Lead time = days from PO Sent to Vendor Date to Delivered to Client Date
#   3. On time = delivered on or before the Scheduled Delivery Date (overall and by vendor)
#   4. Lead time table: median and 90th percentile days by shipment mode and by country
#   5. Rank vendors by volume and late rate, and find which vendors cause most late lines
#
# Run from the project folder:
#   python src/lead_time_analysis.py

import sqlite3

import pandas as pd

DATA_FILE = "data/SCMS_Delivery_History_Dataset_20150929.csv"
OUTPUT_FOLDER = "outputs/"

# "SCMS from RDC" is not a vendor. It means the line was shipped from one of
# SCMS's own regional distribution centers (warehouses).
WAREHOUSE = "SCMS from RDC"

# Vendors with fewer lines than this get flagged, because a late rate based on
# a handful of lines is not reliable (1 late out of 2 = 50%).
MIN_LINES_FOR_RATE = 20


# ---------------------------------------------------------------
# Load
# ---------------------------------------------------------------
# The file is not UTF-8 (Cote d'Ivoire has a special character), so use latin-1
df = pd.read_csv(DATA_FILE, encoding="latin-1")
print("Rows loaded:", len(df))


# ---------------------------------------------------------------
# Step 1: Clean
# ---------------------------------------------------------------
# The two delivery dates use the format 2-Jun-06.
# The PO date uses 8/27/2014, and has text like "N/A - From RDC" or
# "Date Not Captured" when there is no date. errors="coerce" turns that text into blank.
df["ScheduledDate"] = pd.to_datetime(df["Scheduled Delivery Date"], format="%d-%b-%y", errors="coerce")
df["DeliveredDate"] = pd.to_datetime(df["Delivered to Client Date"], format="%d-%b-%y", errors="coerce")
df["POSentDate"] = pd.to_datetime(df["PO Sent to Vendor Date"], format="%m/%d/%Y", errors="coerce")

cleaning_log = []

# Duplicate lines
dupes = df.duplicated()
cleaning_log.append(["All lines", "Duplicate rows", dupes.sum()])
df = df[~dupes]

# Lines without a usable scheduled or delivered date can't be scored on time
no_dates = df["ScheduledDate"].isna() | df["DeliveredDate"].isna()
cleaning_log.append(["All lines", "Missing or unreadable scheduled / delivered date", no_dates.sum()])
df = df[~no_dates].copy()

print("\n--- Cleaning ---")
print("Lines kept for on time analysis:", len(df))

# Step 2: Lead time, in days
df["LeadTimeDays"] = (df["DeliveredDate"] - df["POSentDate"]).dt.days

# Lead time needs a real PO date. Count why each line can't be used.
from_warehouse = df["Fulfill Via"] == "From RDC"
not_captured = (~from_warehouse) & df["POSentDate"].isna()
negative = df["LeadTimeDays"] < 0      # delivered before the PO was sent = data error

cleaning_log.append(["Lead time", "Shipped from SCMS warehouse (no PO to vendor date)", from_warehouse.sum()])
cleaning_log.append(["Lead time", "PO date marked 'Date Not Captured'", not_captured.sum()])
cleaning_log.append(["Lead time", "Negative lead time (delivered before PO sent)", negative.sum()])

# Blank out the lead time for those lines so they are left out of lead time stats
df.loc[from_warehouse | not_captured | negative, "LeadTimeDays"] = None
df["HasLeadTime"] = df["LeadTimeDays"].notna()

for table, reason, n in cleaning_log:
    print(f"[{table}] {reason}: {n}")
print("Lines with a usable lead time:", df["HasLeadTime"].sum())

log = pd.DataFrame(cleaning_log, columns=["AppliesTo", "Reason", "Lines"])
log.to_csv(OUTPUT_FOLDER + "cleaning_log.csv", index=False)


# ---------------------------------------------------------------
# Step 3: On time delivery
# ---------------------------------------------------------------
df["OnTime"] = df["DeliveredDate"] <= df["ScheduledDate"]
df["Late"] = ~df["OnTime"]
df["DaysLate"] = (df["DeliveredDate"] - df["ScheduledDate"]).dt.days.clip(lower=0)
df["DeliveryYear"] = df["DeliveredDate"].dt.year

total_lines = len(df)
late_lines = df["Late"].sum()
print("\n--- On time ---")
print(f"Overall on time: {df['OnTime'].mean():.2%} ({total_lines - late_lines} of {total_lines} lines)")
print("Late lines:", late_lines)
print("Median days late (late lines only):", df.loc[df["Late"], "DaysLate"].median())
print(df.groupby("Fulfill Via")["OnTime"].agg(["mean", "count"]))

on_time_by_fulfill = df.groupby("Fulfill Via").agg(
    Lines=("ID", "count"), LateLines=("Late", "sum"), OnTimePct=("OnTime", "mean")).reset_index()
on_time_by_fulfill.to_csv(OUTPUT_FOLDER + "on_time_by_fulfill_via.csv", index=False)

on_time_by_year = df.groupby("DeliveryYear").agg(
    Lines=("ID", "count"), LateLines=("Late", "sum"), OnTimePct=("OnTime", "mean")).reset_index()
on_time_by_year.to_csv(OUTPUT_FOLDER + "on_time_by_year.csv", index=False)


# ---------------------------------------------------------------
# Step 4: Lead time table (median and 90th percentile)
# 90th percentile = 9 out of 10 lines arrived within this many days.
# ---------------------------------------------------------------
lt = df[df["HasLeadTime"]].copy()
lt["Shipment Mode"] = lt["Shipment Mode"].fillna("Not recorded")


def p90(x):
    return x.quantile(0.9)


lead_by_mode = lt.groupby("Shipment Mode")["LeadTimeDays"].agg(
    Lines="count", MedianDays="median", P90Days=p90, MeanDays="mean").reset_index()
lead_by_mode = lead_by_mode.sort_values("Lines", ascending=False)

lead_by_country = lt.groupby("Country")["LeadTimeDays"].agg(
    Lines="count", MedianDays="median", P90Days=p90, MeanDays="mean").reset_index()
lead_by_country = lead_by_country.sort_values("Lines", ascending=False)

lead_by_mode_country = lt.groupby(["Country", "Shipment Mode"])["LeadTimeDays"].agg(
    Lines="count", MedianDays="median", P90Days=p90).reset_index()

print("\n--- Lead time by shipment mode ---")
print(lead_by_mode.to_string(index=False))
print("Overall median lead time:", lt["LeadTimeDays"].median(), "days, P90:", p90(lt["LeadTimeDays"]))

lead_by_mode.to_csv(OUTPUT_FOLDER + "lead_time_by_mode.csv", index=False)
lead_by_country.to_csv(OUTPUT_FOLDER + "lead_time_by_country.csv", index=False)
lead_by_mode_country.to_csv(OUTPUT_FOLDER + "lead_time_by_country_and_mode.csv", index=False)


# ---------------------------------------------------------------
# Step 5: Vendor ranking
# ---------------------------------------------------------------
vendors = df.groupby("Vendor").agg(
    Lines=("ID", "count"),
    LateLines=("Late", "sum"),
    OnTimePct=("OnTime", "mean"),
    MedianDaysLateWhenLate=("DaysLate", lambda x: x[x > 0].median()),
    LeadTimeLines=("HasLeadTime", "sum"),
    MedianLeadTimeDays=("LeadTimeDays", "median"),
    P90LeadTimeDays=("LeadTimeDays", p90),
).reset_index()
vendors["LateRate"] = vendors["LateLines"] / vendors["Lines"]
vendors["IsWarehouse"] = vendors["Vendor"] == WAREHOUSE
vendors["LowVolume"] = vendors["Lines"] < MIN_LINES_FOR_RATE

# Share of late lines: only among real vendors (warehouse left out)
real = ~vendors["IsWarehouse"]
vendor_late_total = vendors.loc[real, "LateLines"].sum()
vendors["ShareOfVendorLateLines"] = vendors["LateLines"] / vendor_late_total
vendors.loc[~real, "ShareOfVendorLateLines"] = None

vendors["VolumeRank"] = vendors.loc[real, "Lines"].rank(ascending=False, method="min")
vendors = vendors.sort_values(["IsWarehouse", "LateLines", "Lines"], ascending=[True, False, False])
vendors.to_csv(OUTPUT_FOLDER + "vendor_scorecard.csv", index=False)

n_vendors = real.sum()
print("\n--- Vendors ---")
print("Vendor names in data:", vendors["Vendor"].nunique(), f"(real vendors, excluding '{WAREHOUSE}': {n_vendors})")
print("Countries:", df["Country"].nunique())
wh = vendors[vendors["IsWarehouse"]].iloc[0]
print(f"Warehouse lines: {wh['Lines']}, late: {wh['LateLines']} "
      f"({wh['LateLines'] / late_lines:.1%} of all late lines), on time {wh['OnTimePct']:.2%}")
print(f"Late lines from real vendors: {vendor_late_total}")
top = vendors[~vendors["IsWarehouse"]].head(5).copy()
top["CumShare"] = top["ShareOfVendorLateLines"].cumsum()
print(top[["Vendor", "Lines", "LateLines", "LateRate", "ShareOfVendorLateLines", "CumShare"]].to_string(index=False))

print("\nHighest late rate among vendors with 20+ lines:")
big = vendors[~vendors["IsWarehouse"] & ~vendors["LowVolume"]].sort_values("LateRate", ascending=False)
print(big[["Vendor", "Lines", "LateLines", "LateRate"]].head(5).to_string(index=False))


# ---------------------------------------------------------------
# Save the cleaned line level data (used by Power BI and the SQL file)
# ---------------------------------------------------------------
keep = ["ID", "Project Code", "Country", "Managed By", "Fulfill Via", "Vendor INCO Term",
        "Shipment Mode", "Product Group", "Sub Classification", "Vendor",
        "Line Item Quantity", "Line Item Value", "POSentDate", "ScheduledDate",
        "DeliveredDate", "DeliveryYear", "LeadTimeDays", "HasLeadTime", "OnTime", "Late", "DaysLate"]
clean = df[keep].copy()
clean["Shipment Mode"] = clean["Shipment Mode"].fillna("Not recorded")
clean.to_csv(OUTPUT_FOLDER + "shipment_lines_clean.csv", index=False)

conn = sqlite3.connect("data/shipments.db")
for col in ["POSentDate", "ScheduledDate", "DeliveredDate"]:
    clean[col] = clean[col].dt.strftime("%Y-%m-%d")
clean.to_sql("shipments", conn, if_exists="replace", index=False)
conn.close()

# A few values the Excel script needs
run_info = pd.DataFrame([
    ["raw_rows", len(pd.read_csv(DATA_FILE, encoding="latin-1"))],
    ["lines_after_cleaning", total_lines],
    ["lines_with_lead_time", int(df["HasLeadTime"].sum())],
    ["vendor_names_in_data", vendors["Vendor"].nunique()],
    ["real_vendors", int(n_vendors)],
    ["countries", df["Country"].nunique()],
    ["late_lines", int(late_lines)],
    ["on_time_pct", df["OnTime"].mean()],
    ["median_days_late", df.loc[df["Late"], "DaysLate"].median()],
    ["overall_median_lead_time", lt["LeadTimeDays"].median()],
    ["overall_p90_lead_time", p90(lt["LeadTimeDays"])],
    ["first_delivery", df["DeliveredDate"].min().date()],
    ["last_delivery", df["DeliveredDate"].max().date()],
], columns=["Item", "Value"])
run_info.to_csv(OUTPUT_FOLDER + "run_info.csv", index=False)
print("\nSaved outputs to", OUTPUT_FOLDER)
