# Power BI build guide: one page vendor scorecard

This guide builds a single report page that answers two questions for a planner:
- How reliable is each vendor?
- What lead time should I plan with?

It uses the cleaned line level file that `src/lead_time_analysis.py` creates.

You need Power BI Desktop (free, Windows). On a Mac you can use Power BI in a browser through a Windows virtual machine, or build the same page on a work or school Windows computer.

## 1. Load the data

1. Run `python src/lead_time_analysis.py` first, so that `outputs/shipment_lines_clean.csv` exists.
2. In Power BI Desktop, go to **Home > Get data > Text/CSV** and pick `outputs/shipment_lines_clean.csv`.
3. Click **Transform Data** (not Load), so you can check the column types in Power Query.

## 2. Check the columns in Power Query

Set these types. Power BI usually guesses them right, but check:

| Column | Type |
|---|---|
| POSentDate, ScheduledDate, DeliveredDate | Date |
| LeadTimeDays, DaysLate, Line Item Quantity, Line Item Value | Decimal number |
| DeliveryYear | Whole number |
| OnTime, Late, HasLeadTime | True/False |
| Everything else | Text |

LeadTimeDays is blank for lines with no usable PO date. Leave the blanks as they are. Don't replace them with 0, or the lead time numbers will be wrong.

Next, add one column that marks the SCMS warehouse lines:
1. Go to **Add Column > Conditional Column**.
2. Name it `VendorType`.
3. Rule: if `Vendor` equals `SCMS from RDC`, then `Warehouse`, else `Vendor`.

Click **Close & Apply**. Rename the table to `Shipments`, which makes the measures below easier to read.

## 3. Create the measures

Go to **Modeling > New measure** and add these one at a time:

```
Total Lines = COUNTROWS(Shipments)

Late Lines = CALCULATE([Total Lines], Shipments[Late] = TRUE())

On Time % = DIVIDE([Total Lines] - [Late Lines], [Total Lines])

Late Rate = DIVIDE([Late Lines], [Total Lines])

Median Lead Time (days) =
    CALCULATE(MEDIAN(Shipments[LeadTimeDays]), Shipments[HasLeadTime] = TRUE())

P90 Lead Time (days) =
    CALCULATE(PERCENTILE.INC(Shipments[LeadTimeDays], 0.9), Shipments[HasLeadTime] = TRUE())

Median Days Late =
    CALCULATE(MEDIAN(Shipments[DaysLate]), Shipments[Late] = TRUE())

Share of Vendor Late Lines =
    DIVIDE(
        [Late Lines],
        CALCULATE([Late Lines], ALL(Shipments[Vendor]), Shipments[VendorType] = "Vendor")
    )
```

Set the formats in the **Measure tools** ribbon:
- On Time %, Late Rate and Share of Vendor Late Lines: Percentage, 1 decimal
- The lead time and days late measures: whole number

## 4. Lay out the page

Use a 16:9 page. Top to bottom:

**Row 1: title and slicers**
- Text box: "Vendor Delivery Scorecard, USAID SCMS 2006 to 2015"
- Slicers:
  - DeliveryYear (style: Between)
  - Country (dropdown)
  - Shipment Mode (dropdown)
  - Fulfill Via (buttons)

**Row 2: KPI cards (five cards)**
- Total Lines
- On Time %
- Late Lines
- Median Lead Time (days)
- P90 Lead Time (days)

**Row 3, left: "Which vendors cause the late lines"**
- Visual: Clustered bar chart
- Y axis: Vendor. X axis: Late Lines.
- Filters on this visual:
  - VendorType is Vendor
  - Vendor: Top N, 10, by Late Lines
- Sort by Late Lines, descending.

**Row 3, right: vendor scorecard table**
- Visual: Table
- Columns:
  - Vendor
  - Total Lines
  - Late Lines
  - Late Rate
  - On Time %
  - Share of Vendor Late Lines
  - Median Days Late
  - Median Lead Time (days)
  - P90 Lead Time (days)
- Filters on this visual:
  - VendorType is Vendor
  - Total Lines is greater than or equal to 20 (hides vendors whose late rate isn't reliable)
- Conditional formatting: on Late Rate, add a background color scale from white (low) to red (high).
- Sort by Late Lines, descending.

**Row 4, left: "Lead time to plan with, by shipment mode"**
- Visual: Clustered column chart
- X axis: Shipment Mode
- Y axis: Median Lead Time (days) and P90 Lead Time (days)
- Turn on data labels.

**Row 4, right: "On time trend"**
- Visual: Line chart
- X axis: DeliveryYear. Y axis: On Time %.
- Add a second line for each Fulfill Via (put Fulfill Via in Legend), so direct from vendor and warehouse lines can be compared.

## 5. Check the numbers

With no slicers selected, the cards should match the Python run:

| Card | Expected |
|---|---:|
| Total Lines | 10,324 |
| On Time % | 88.5% |
| Late Lines | 1,186 |
| Median Lead Time (days) | 92 |
| P90 Lead Time (days) | 208 |

The top three bars should be Orgenics, Ltd (98), Aurobindo Pharma Limited (94) and CIPLA LIMITED (23).

If a lead time card is wrong, check that the blank LeadTimeDays weren't replaced with 0 in Power Query.

## 6. Save and share

1. Save the file as `powerbi/vendor_scorecard.pbix`.
2. Export a picture of the page with **File > Export > Export to PDF**, or take a screenshot. Save it as `docs/vendor_scorecard.png`.
3. Add it to the README with `![Vendor scorecard](docs/vendor_scorecard.png)`.
