# Power BI build guide: one page vendor scorecard

This is how I built the scorecard in `docs/vendor_scorecard.png`. It answers two questions for a planner:
- How reliable is each vendor?
- What lead time should I plan with?

I built it in Power BI in the browser (app.powerbi.com), because Power BI Desktop only runs on Windows. The same steps work in Power BI Desktop.

## 1. Load the data

1. Run `python src/lead_time_analysis.py` first, so that `outputs/shipment_lines_clean.csv` exists.
2. In Power BI, go to **Create > CSV**, choose **Upload file**, and pick `outputs/shipment_lines_clean.csv`.
3. On the preview screen, set **Data type detection** to **Based on entire data set**. The first 200 rows are all direct from vendor lines, so detecting types from them alone can guess wrong.
4. Click **Next** to open Power Query.

## 2. Set the column types in Power Query

Set these types:

| Column | Type |
|---|---|
| POSentDate, ScheduledDate, DeliveredDate | Date |
| LeadTimeDays, DaysLate, Line Item Quantity, Line Item Value | Decimal number |
| ID, DeliveryYear | Whole number |
| OnTime, Late, HasLeadTime | True/False |
| Everything else | Text |

LeadTimeDays is blank for lines with no usable PO date. Leave the blanks as they are. Don't replace them with 0, or the lead time numbers will be wrong.

Next, add one column that marks the SCMS warehouse lines:
1. Go to **Add column > Custom column**.
2. Name it `VendorType` and set the data type to Text.
3. Use this formula:
   ```
   if [Vendor] = "SCMS from RDC" then "Warehouse" else "Vendor"
   ```

Rename the query to `Shipments` and click **Create a report**.

## 3. Create the measures

I wrote these in **DAX query view** and used **Update model with changes** to save them. You can also add them one at a time with **New measure**.

**Overall measures**, used in the KPI cards and charts:

```
Total Lines = COUNTROWS(Shipments)

Late Lines = CALCULATE(COUNTROWS(Shipments), Shipments[Late] = TRUE())

On Time % = DIVIDE(COUNTROWS(Shipments) - [Late Lines], COUNTROWS(Shipments))

Late Rate = DIVIDE([Late Lines], [Total Lines])

Median Lead Time (days) =
    CALCULATE(MEDIAN(Shipments[LeadTimeDays]), Shipments[HasLeadTime] = TRUE())

P90 Lead Time (days) =
    CALCULATE(PERCENTILE.INC(Shipments[LeadTimeDays], 0.9), Shipments[HasLeadTime] = TRUE())

Median Days Late = CALCULATE(MEDIAN(Shipments[DaysLate]), Shipments[Late] = TRUE())
```

**Card labels.** The card visual shortens big numbers to "10K". These two measures make it show the full number:

```
Shipment Lines = FORMAT([Total Lines], "#,0")

Late Shipment Lines = FORMAT([Late Lines], "#,0")
```

**Vendor only measures**, used in the vendor chart and table. They return blank for the SCMS warehouse row, so it drops out of the vendor ranking without needing a filter:

```
Vendor Lines = CALCULATE([Total Lines], KEEPFILTERS(Shipments[VendorType] = "Vendor"))

Vendor Late Lines = CALCULATE([Late Lines], KEEPFILTERS(Shipments[VendorType] = "Vendor"))

Vendor Late Rate = DIVIDE(COALESCE([Vendor Late Lines], 0), [Vendor Lines])

Vendor On Time % = IF(ISBLANK([Vendor Lines]), BLANK(), 1 - [Vendor Late Rate])

Vendor Share of Late Lines =
    DIVIDE(
        [Vendor Late Lines],
        CALCULATE([Late Lines], ALL(Shipments[Vendor]), Shipments[VendorType] = "Vendor")
    )
```

Set these five measures to **Percentage** format:
- On Time %
- Late Rate
- Vendor Late Rate
- Vendor On Time %
- Vendor Share of Late Lines

## 4. Lay out the page

The page is 1920 x 1080. I set each visual's size and position under **Format > General > Properties**.

| Visual | Fields | Position (x, y) | Size (w x h) |
|---|---|---|---|
| Card | Shipment Lines, On Time %, Late Shipment Lines, Median Lead Time (days), P90 Lead Time (days) | 10, 10 | 1900 x 140 |
| Clustered bar chart | Y axis: Vendor. X axis: Vendor Late Lines | 10, 160 | 620 x 500 |
| Table | Vendor, Vendor Lines, Vendor Late Lines, Vendor Late Rate, Vendor On Time %, Vendor Share of Late Lines, Median Lead Time (days), P90 Lead Time (days) | 640, 160 | 1270 x 410 |
| Clustered column chart | X axis: Shipment Mode. Y axis: Median Lead Time (days), P90 Lead Time (days). Data labels on | 10, 670 | 940 x 410 |
| Line chart | X axis: DeliveredDate (Year only). Y axis: On Time %. Legend: Fulfill Via | 960, 670 | 950 x 410 |

Two more settings:
- **Table sort:** sort by Vendor Late Lines, highest first, by clicking the column header.
- **Line chart axis:** DeliveredDate comes in as a date hierarchy. Remove Quarter, Month and Day from the X axis so only Year is left.

## 5. Check the numbers

The cards should match the Python run:

| Card | Expected |
|---|---:|
| Shipment Lines | 10,324 |
| On Time % | 88.51% |
| Late Shipment Lines | 1,186 |
| Median Lead Time (days) | 92 |
| P90 Lead Time (days) | 208 |

Two more checks:
- The table's total row should show 4,920 vendor lines, 259 late lines and 94.74% on time.
- The top three vendors should be Orgenics, Ltd (98), Aurobindo Pharma Limited (94) and CIPLA LIMITED (23).

## 6. Save and share

1. Save the report.
2. Go to **File > Download this file > A copy of your report and data (.pbix)** and keep the .pbix in the `powerbi/` folder. It's gitignored because it contains the full line level data.
3. Go to **File > Export > PDF** to get a picture of the page. I turned the PDF into `docs/vendor_scorecard.png` for the README.
