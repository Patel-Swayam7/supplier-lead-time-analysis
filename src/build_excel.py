# Builds the Excel workbook from the CSV files that lead_time_analysis.py saves.
#
# Run after lead_time_analysis.py:
#   python src/build_excel.py
#
# Sheets: Summary, Cleaning, Lead Time by Mode, Lead Time by Country,
#         Lead Time Country x Mode, Vendor Scorecard, On Time by Year

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

OUTPUT_FOLDER = "outputs/"

log = pd.read_csv(OUTPUT_FOLDER + "cleaning_log.csv")
info = pd.read_csv(OUTPUT_FOLDER + "run_info.csv").set_index("Item")["Value"]
by_mode = pd.read_csv(OUTPUT_FOLDER + "lead_time_by_mode.csv")
by_country = pd.read_csv(OUTPUT_FOLDER + "lead_time_by_country.csv")
by_country_mode = pd.read_csv(OUTPUT_FOLDER + "lead_time_by_country_and_mode.csv")
vendors = pd.read_csv(OUTPUT_FOLDER + "vendor_scorecard.csv")
by_year = pd.read_csv(OUTPUT_FOLDER + "on_time_by_year.csv")
by_fulfill = pd.read_csv(OUTPUT_FOLDER + "on_time_by_fulfill_via.csv")

BOLD = Font(name="Arial", bold=True)
WHITE_BOLD = Font(name="Arial", bold=True, color="FFFFFF")
GREY_ITALIC = Font(name="Arial", italic=True, color="666666")
DARK_FILL = PatternFill("solid", fgColor="1F3864")
LIGHT_FILL = PatternFill("solid", fgColor="F2F2F2")


def write_header(sheet, row, headers, widths):
    for col, text in enumerate(headers, start=1):
        cell = sheet.cell(row=row, column=col, value=text)
        cell.font = WHITE_BOLD
        cell.fill = DARK_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        sheet.column_dimensions[cell.column_letter].width = widths[col - 1]
    sheet.row_dimensions[row].height = 32


def write_lead_table(sheet, data, first_cols, note):
    """Lead time table: grouping column(s), Lines, Median, P90, and a small-sample flag."""
    headers = first_cols + ["Lines", "Median lead time (days)", "90th percentile (days)",
                            "Small sample (under 10 lines)"]
    widths = [22] * len(first_cols) + [10, 14, 14, 14]
    sheet["A1"] = note
    sheet["A1"].font = GREY_ITALIC
    write_header(sheet, 3, headers, widths)
    n = len(first_cols)
    for i, r in enumerate(data.itertuples(index=False), start=4):
        values = list(r)
        for j in range(n):
            sheet.cell(i, j + 1, values[j])
        lines_col = sheet.cell(i, n + 1, int(r.Lines)).column_letter
        sheet.cell(i, n + 2, float(r.MedianDays)).number_format = "0.0"
        sheet.cell(i, n + 3, round(float(r.P90Days), 1)).number_format = "0.0"
        sheet.cell(i, n + 4, f'=IF({lines_col}{i}<10,"Yes","No")')
    sheet.freeze_panes = "A4"
    sheet.auto_filter.ref = f"A3:{sheet.cell(3, n + 4).column_letter}{len(data) + 3}"


wb = Workbook()
wb._named_styles["Normal"].font = Font(name="Arial", size=10)

summary = wb.active
summary.title = "Summary"
clean_ws = wb.create_sheet("Cleaning")
mode_ws = wb.create_sheet("Lead Time by Mode")
country_ws = wb.create_sheet("Lead Time by Country")
cm_ws = wb.create_sheet("Lead Time Country x Mode")
vendor_ws = wb.create_sheet("Vendor Scorecard")
year_ws = wb.create_sheet("On Time by Year")

LT_NOTE = ("Lead time = days from PO Sent to Vendor Date to Delivered to Client Date. "
           f"Based on {int(info['lines_with_lead_time']):,} direct from vendor lines with a real PO date. "
           "Median and 90th percentile calculated in Python.")

# ---------------- Lead time sheets ----------------
write_lead_table(mode_ws, by_mode, ["Shipment mode"], LT_NOTE)
write_lead_table(country_ws, by_country, ["Country"], LT_NOTE)
cm = by_country_mode.sort_values(["Country", "Lines"], ascending=[True, False])
write_lead_table(cm_ws, cm, ["Country", "Shipment mode"], LT_NOTE)

# ---------------- Vendor Scorecard ----------------
vendor_ws["A1"] = ("Late = delivered after the Scheduled Delivery Date. 'SCMS from RDC' is SCMS's own "
                   "warehouse, not a vendor, so it is kept out of the share of vendor late lines.")
vendor_ws["A1"].font = GREY_ITALIC
write_header(vendor_ws, 3, ["Vendor", "Lines", "Late lines", "Late rate", "On time %",
                            "Share of vendor late lines", "Median days late (late lines)",
                            "Lines with lead time", "Median lead time (days)",
                            "90th percentile lead time (days)", "Volume rank",
                            "Low volume (under 20 lines)", "Type"],
             [46, 9, 9, 9, 9, 12, 12, 11, 12, 12, 9, 11, 12])
last = len(vendors) + 3
for i, r in enumerate(vendors.itertuples(index=False), start=4):
    vendor_ws.cell(i, 1, r.Vendor)
    vendor_ws.cell(i, 2, int(r.Lines))
    vendor_ws.cell(i, 3, int(r.LateLines))
    vendor_ws.cell(i, 4, f"=C{i}/B{i}").number_format = "0.0%"
    vendor_ws.cell(i, 5, f"=1-D{i}").number_format = "0.0%"
    vendor_ws.cell(i, 6, f'=IF(M{i}="Warehouse","",C{i}/SUMIF($M$4:$M${last},"Vendor",$C$4:$C${last}))')
    vendor_ws.cell(i, 6).number_format = "0.0%"
    if pd.notna(r.MedianDaysLateWhenLate):
        vendor_ws.cell(i, 7, float(r.MedianDaysLateWhenLate)).number_format = "0.0"
    vendor_ws.cell(i, 8, int(r.LeadTimeLines))
    if pd.notna(r.MedianLeadTimeDays):
        vendor_ws.cell(i, 9, float(r.MedianLeadTimeDays)).number_format = "0.0"
        vendor_ws.cell(i, 10, round(float(r.P90LeadTimeDays), 1)).number_format = "0.0"
    if pd.notna(r.VolumeRank):
        vendor_ws.cell(i, 11, int(r.VolumeRank))
    vendor_ws.cell(i, 12, f'=IF(B{i}<20,"Yes","No")')
    vendor_ws.cell(i, 13, "Warehouse" if r.IsWarehouse else "Vendor")
    if r.IsWarehouse:
        for col in range(1, 14):
            vendor_ws.cell(i, col).fill = LIGHT_FILL
vendor_ws.freeze_panes = "B4"
vendor_ws.auto_filter.ref = f"A3:M{last}"

# ---------------- On Time by Year ----------------
year_ws["A1"] = "On time delivery by year the line was delivered (all lines)."
year_ws["A1"].font = GREY_ITALIC
write_header(year_ws, 3, ["Delivery year", "Lines", "Late lines", "On time %"], [14, 10, 10, 10])
for i, r in enumerate(by_year.itertuples(index=False), start=4):
    year_ws.cell(i, 1, str(int(r.DeliveryYear)))
    year_ws.cell(i, 2, int(r.Lines))
    year_ws.cell(i, 3, int(r.LateLines))
    year_ws.cell(i, 4, f"=1-C{i}/B{i}").number_format = "0.0%"

# ---------------- Cleaning ----------------
clean_ws["A1"] = "Data cleaning"
clean_ws["A1"].font = Font(name="Arial", bold=True, size=12)
write_header(clean_ws, 3, ["Applies to", "Reason", "Lines"], [14, 60, 12])
for i, r in enumerate(log.itertuples(index=False), start=4):
    clean_ws.cell(i, 1, r.AppliesTo)
    clean_ws.cell(i, 2, r.Reason)
    clean_ws.cell(i, 3, int(r.Lines)).number_format = "#,##0"
row = 4 + len(log) + 1
clean_ws.cell(row, 2, "Raw lines in the file").font = BOLD
clean_ws.cell(row, 3, int(info["raw_rows"])).number_format = "#,##0"
clean_ws.cell(row + 1, 2, "Lines used for on time analysis").font = BOLD
clean_ws.cell(row + 1, 3, f"=C{row}-C4-C5").number_format = "#,##0"
clean_ws.cell(row + 2, 2, "Lines used for lead time analysis").font = BOLD
clean_ws.cell(row + 2, 3, f"=C{row + 1}-C6-C7-C8").number_format = "#,##0"
clean_ws.cell(row + 4, 2, ("Lines left out of lead time are still used for on time, because every line "
                           "has a scheduled and a delivered date.")).font = GREY_ITALIC

# ---------------- Summary ----------------
s = summary
s.column_dimensions["A"].width = 52
for col in "BCD":
    s.column_dimensions[col].width = 16
s["A1"] = "Supplier Lead Time and Delivery Performance: USAID SCMS shipments"
s["A1"].font = Font(name="Arial", bold=True, size=14)
s["A2"] = (f"Data: USAID Supply Chain Shipment Pricing Data, deliveries {info['first_delivery']} "
           f"to {info['last_delivery']}.")
s["A2"].font = GREY_ITALIC

write_header(s, 4, ["Headline numbers", "Value", "", ""], [52, 16, 16, 16])
v_last = last
headline = [
    ("Shipment lines after cleaning", f"=SUM('Vendor Scorecard'!B4:B{v_last})", "#,##0"),
    ("Vendors (excluding SCMS warehouse)", f"=COUNTIF('Vendor Scorecard'!M4:M{v_last},\"Vendor\")", "#,##0"),
    ("Countries", int(info["countries"]), "#,##0"),
    ("Late lines", f"=SUM('Vendor Scorecard'!C4:C{v_last})", "#,##0"),
    ("On time % (delivered on or before scheduled date)", "=1-B8/B5", "0.00%"),
    ("Median days late (late lines only)", float(info["median_days_late"]), "0.0"),
    ("Lines with a usable lead time", int(info["lines_with_lead_time"]), "#,##0"),
    ("Median lead time, all modes (days)", float(info["overall_median_lead_time"]), "0.0"),
    ("90th percentile lead time, all modes (days)", float(info["overall_p90_lead_time"]), "0.0"),
]
for k, (label, value, fmt) in enumerate(headline):
    r = 5 + k
    s.cell(r, 1, label)
    s.cell(r, 2, value).number_format = fmt

write_header(s, 15, ["On time by fulfillment", "Lines", "Late lines", "On time %"], [52, 16, 16, 16])
names = {"Direct Drop": "Direct from vendor (Direct Drop)", "From RDC": "From SCMS warehouse (From RDC)"}
for k, r in enumerate(by_fulfill.itertuples(index=False)):
    row = 16 + k
    s.cell(row, 1, names.get(r[0], r[0]))
    s.cell(row, 2, int(r.Lines)).number_format = "#,##0"
    s.cell(row, 3, int(r.LateLines)).number_format = "#,##0"
    s.cell(row, 4, f"=1-C{row}/B{row}").number_format = "0.0%"

write_header(s, 19, ["Top vendors by late lines", "Lines", "Late lines", "Share of vendor late lines"],
             [52, 16, 16, 16])
top = vendors[~vendors["IsWarehouse"]].head(5).reset_index(drop=True)
for k in range(len(top)):
    row = 20 + k
    src = 4 + k   # real vendors are listed first on the scorecard, sorted by late lines
    s.cell(row, 1, f"='Vendor Scorecard'!A{src}")
    s.cell(row, 2, f"='Vendor Scorecard'!B{src}").number_format = "#,##0"
    s.cell(row, 3, f"='Vendor Scorecard'!C{src}").number_format = "#,##0"
    s.cell(row, 4, f"='Vendor Scorecard'!F{src}").number_format = "0.0%"
    for col in range(1, 5):
        s.cell(row, col).font = Font(name="Arial", color="008000")
s.cell(25, 1, "Top 3 vendors together").font = BOLD
s.cell(25, 3, "=SUM(C20:C22)").number_format = "#,##0"
s.cell(25, 4, "=SUM(D20:D22)").number_format = "0.0%"
s.cell(27, 1, ("Note: 'SCMS from RDC' (SCMS's own warehouses) has its own row on the Vendor Scorecard. "
               "It is not a vendor, so it is not ranked here.")).font = GREY_ITALIC

wb.save(OUTPUT_FOLDER + "supplier_lead_time_analysis.xlsx")
print("Saved", OUTPUT_FOLDER + "supplier_lead_time_analysis.xlsx")
