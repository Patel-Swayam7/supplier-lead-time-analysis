# Supplier Lead Time and Delivery Performance Analysis (USAID SCMS)

This project looks at how long suppliers really take to deliver, and how often they deliver on time. The data is about 10,000 lines of real health product shipments (HIV medicines and test kits) that USAID's SCMS program sent to 43 countries between 2006 and 2015.

The output is the kind of thing a supply planner uses day to day:
- A lead time table by shipment mode and country, to plan with
- A vendor scorecard showing who delivers late
- A one page Power BI vendor scorecard, plus a guide for rebuilding it

## The problem

Planners set reorder timing from lead times, which are often quoted by the supplier or copied from an old system. If the real lead time is longer, or varies more than the quoted one, stock runs out. If a few vendors cause most of the late deliveries, that's where to spend follow up time. I wanted to answer four questions from the data:

1. How long does it actually take from sending a PO to the vendor until the goods reach the client?
2. What share of lines arrive on or before the scheduled date?
3. What lead time should a planner use by shipment mode and by country, both a typical figure and a safe one?
4. Which vendors cause most of the late lines?

## Data

**USAID Supply Chain Shipment Pricing Data** (Supply Chain Management System, SCMS)
- 10,324 shipment lines, 33 columns
- Deliveries from 2 May 2006 to 14 Sep 2015
- Columns used:
  - Country, Vendor, Shipment Mode and Fulfill Via
  - PO Sent to Vendor Date, Scheduled Delivery Date and Delivered to Client Date
- Original source: USAID, data.usaid.gov dataset a3rc-nmf6. That site is no longer online.
- Downloaded from Kaggle: https://www.kaggle.com/datasets/apoorvwatsky/supply-chain-shipment-pricing-data (file `SCMS_Delivery_History_Dataset_20150929.csv`)

The raw data and the cleaned line level file are not in this repo. Download the CSV and the scripts rebuild everything (see "How to rerun").

One thing to know about this data: **"Fulfill Via" splits the lines into two groups.**
- **Direct Drop (4,920 lines):** the vendor shipped straight to the country.
- **From RDC (5,404 lines):** the goods came out of one of SCMS's own regional distribution centers (warehouses). These lines show "SCMS from RDC" as the vendor and "N/A - From RDC" as the PO date.

This split shapes most of the decisions below.

## Method

### 1. Cleaning

I checked for duplicate rows and for scheduled or delivered dates that were missing or couldn't be read. There were none. All 10,324 lines have both dates, so **all 10,324 lines are used for on time analysis**.

Lead time needs a real PO date, so these lines are left out of the lead time numbers only:

| Reason | Lines |
|---|---:|
| Shipped from SCMS warehouse (no PO to vendor date) | 5,404 |
| PO date marked "Date Not Captured" | 328 |
| Negative lead time (delivered before the PO was sent, a data error) | 5 |
| **Lines with a usable lead time** | **4,587** |

The dates come in two formats: `2-Jun-06` for the delivery dates and `8/27/2014` for the PO date. The file also isn't UTF-8 (Côte d'Ivoire has an accented letter), so I read it as latin-1.

### 2. Lead time

Lead time (days) = Delivered to Client Date minus PO Sent to Vendor Date

This is the full time a planner waits: the vendor's production time, shipping, customs and delivery to the client.

### 3. On time delivery

A line is **on time** if it was delivered on or before the Scheduled Delivery Date. Delivered on the same day as scheduled counts as on time.

I calculated this overall, for each Fulfill Via group, for each vendor and for each year.

### 4. Lead time table

For each shipment mode and each country, I calculated two numbers:
- **Median:** the typical lead time. Half the lines arrived faster, half slower.
- **90th percentile:** 9 out of 10 lines arrived within this many days. A cautious planner would use this number, because it covers the slow deliveries too.

I used the 90th percentile instead of the average because a few very slow shipments pull the average up, and a planner cares more about "how bad can it get" than about the average. The percentile uses the same method as Excel's PERCENTILE.INC and Power BI's PERCENTILE.INC, so all three tools give the same numbers.

Countries with fewer than 10 lines are flagged as small samples.

### 5. Vendor ranking

For each vendor I counted:
- lines and late lines
- late rate
- median days late (on the late lines only)
- median and 90th percentile lead time

Vendors are ranked by late lines, because that's where follow up has the most impact, and also by volume. I also flagged vendors with fewer than 20 lines, since 1 late line out of 2 looks like a 50% late rate but means very little.

"SCMS from RDC" is SCMS's own warehouse network, not a vendor. It gets its own row on the scorecard, but it isn't counted in the vendor ranking.

## Assumptions

- **Scheduled Delivery Date is the right target.** I took it as recorded. If the program updated scheduled dates after the PO was sent, the on time rate would look better than it really was. The data doesn't say whether that happened.
- **Lead time is measured to delivery at the client**, not to the vendor's ship date, because the dataset has no ship date.
- **Vendor names are used as they appear.** For example, ABBVIE LOGISTICS, ABBVIE SRL and Abbott GmbH appear as separate names. I didn't merge them, because they could be different legal entities.
- **Same day lead times are real.** 352 lines have a lead time of 0 days. All of them are in South Africa, delivered by truck from local wholesalers such as PHARMACY DIRECT and S. BUYS WHOLESALER, so they look like local purchases rather than errors. I kept them.

## Results

**Overall:** 10,324 shipment lines, 72 vendors (plus SCMS's warehouses), 43 countries.

**On time:** 88.51% of lines were delivered on or before the scheduled date. That's 9,138 of 10,324, leaving 1,186 late lines. When a line was late, the median delay was 12 days.

| How the line was fulfilled | Lines | Late lines | On time |
|---|---:|---:|---:|
| Direct from vendor (Direct Drop) | 4,920 | 259 | 94.7% |
| From SCMS warehouse (From RDC) | 5,404 | 927 | 82.8% |

Most lateness happened after the goods were already in SCMS's own warehouses: 927 of the 1,186 late lines (78.2%).

On time performance dropped from over 96% in 2007 to 2009 down to 76.2% in 2011, and stayed between 83% and 92% after that.

**Lead time** (4,587 direct from vendor lines). Overall, the median is 92 days and the 90th percentile is 208 days.

| Shipment mode | Lines | Median (days) | 90th percentile (days) |
|---|---:|---:|---:|
| Air | 3,367 | 99 | 190 |
| Truck | 792 | 4 | 287 |
| Ocean | 366 | 167 | 260 |
| Not recorded | 44 | 3.5 | 78 |
| Air Charter | 18 | 64 | 113 |

Truck is a good example of why the 90th percentile matters. 777 of the 792 truck lines are in South Africa, and most of those are local wholesalers delivering within a day or two, so the median is only 4 days. But the 90th percentile is 287 days, so some truck lines took most of a year. Planning truck lines on the median alone would cause stockouts. The workbook has a country by mode table that separates these cases.

The full country table is in the workbook. A few examples:

| Country | Lines | Median (days) | 90th percentile (days) |
|---|---:|---:|---:|
| South Africa | 1,179 | 42 | 280.4 |
| Vietnam | 675 | 127 | 175 |
| Haiti | 327 | 105 | 196 |
| Côte d'Ivoire | 245 | 103 | 238.6 |
| Nigeria | 243 | 86 | 147 |

**Vendors behind the late lines.** Vendors shipping direct caused 259 late lines in total. Three vendors account for 215 of them (83.0%):

| Vendor | Lines | Late lines | Late rate | Share of vendor late lines |
|---|---:|---:|---:|---:|
| Orgenics, Ltd | 754 | 98 | 13.0% | 37.8% |
| Aurobindo Pharma Limited | 668 | 94 | 14.1% | 36.3% |
| CIPLA LIMITED | 175 | 23 | 13.1% | 8.9% |
| S. BUYS WHOLESALER | 715 | 11 | 1.5% | 4.2% |
| ABBVIE LOGISTICS (FORMERLY ABBOTT LOGISTICS BV) | 347 | 4 | 1.2% | 1.5% |

Volume alone doesn't explain it. S. BUYS WHOLESALER ships about as many lines as Aurobindo but is late on only 1.5% of them. Among vendors with at least 20 lines, the highest late rates are:
- BIO-RAD LABORATORIES (FRANCE): 14.3%
- Aurobindo: 14.1%
- Cipla: 13.1%
- Orgenics: 13.0%

## Power BI vendor scorecard

I built the scorecard as a one page report in Power BI (in the browser version, since I'm on a Mac). It reads the cleaned line level file, and the card numbers match the Python run: 10,324 lines, 88.51% on time, 1,186 late lines, 92 day median and 208 day 90th percentile lead time.

![Vendor scorecard](docs/vendor_scorecard.png)

How to read it:
- **Top row:** overall KPIs for all lines.
- **Left:** late lines by vendor. The SCMS warehouses are left out, so this only ranks real vendors.
- **Right:** the vendor table, sorted by late lines, with late rate, on time %, share of vendor late lines and lead time.
- **Bottom left:** median vs 90th percentile lead time by shipment mode. The gap between the two bars is the extra buffer a planner would need.
- **Bottom right:** on time % by year, split into direct from vendor and from SCMS warehouse. Warehouse lines fell to 63.8% on time in 2011 and 62.6% in 2014, while direct from vendor lines stayed at 87.9% and 98.0% in those years. That matches the finding that most late lines came from the warehouses.

The steps and DAX measures are in `docs/power_bi_scorecard_guide.md`. The .pbix file isn't in the repo because it contains the full line level data (see "Data" above).

## Limitations

- **Lead time covers 4,587 of the 10,324 lines (44%).** Warehouse lines have no PO to vendor date, so the original vendor's lead time for those lines can't be measured.
- **The original vendor of warehouse lines is unknown,** so late warehouse lines can't be traced back to a vendor.
- **Counts are by line, not by shipment.** One shipment can contain several lines, so a single late truck can show up as several late lines.
- **Small samples:** some countries have fewer than 10 lead time lines, so their numbers are flagged in the workbook and shouldn't be used to plan.
- **The data is old** (2006 to 2015). The method carries over to current data, but the actual lead times may not.
- **Vendor names aren't standardized,** so one company can show up under more than one name.

## Project structure

```
supplier-lead-time-analysis/
  data/                          put the Kaggle CSV here (not included)
  src/
    lead_time_analysis.py        cleaning, lead time, on time, lead time tables, vendor ranking
    build_excel.py               builds the Excel workbook from the outputs
  sql/
    delivery_queries.sql         the same counts and on time numbers in SQL
  docs/
    power_bi_scorecard_guide.md  how the one page vendor scorecard is built in Power BI
    vendor_scorecard.png         picture of the finished scorecard
  powerbi/                       the .pbix file goes here (not included)
  outputs/
    supplier_lead_time_analysis.xlsx
    lead_time_by_mode.csv
    lead_time_by_country.csv
    lead_time_by_country_and_mode.csv
    vendor_scorecard.csv
    on_time_by_fulfill_via.csv
    on_time_by_year.csv
    cleaning_log.csv
    run_info.csv
```

The workbook has seven sheets:
- **Summary:** headline numbers and top late vendors
- **Cleaning:** what was dropped and why
- **Lead Time by Mode**, **Lead Time by Country** and **Lead Time Country x Mode**
- **Vendor Scorecard**
- **On Time by Year**

## How to rerun

1. Download the CSV from the Kaggle link above and put `SCMS_Delivery_History_Dataset_20150929.csv` in the `data/` folder.
2. Install the packages:
   ```
   pip install -r requirements.txt
   ```
3. From the project folder, run:
   ```
   python src/lead_time_analysis.py
   python src/build_excel.py
   ```
   The first script prints the results and saves the tables to `outputs/`. It also saves two more files:
   - the cleaned line level file `outputs/shipment_lines_clean.csv`, which Power BI uses
   - `data/shipments.db`, which the SQL file uses

   The second script builds `outputs/supplier_lead_time_analysis.xlsx`.
4. Optional: run `sqlite3 data/shipments.db < sql/delivery_queries.sql`. It gives the same line count, on time percent and vendor late lines as the Python script.
5. For the Power BI scorecard, load `outputs/shipment_lines_clean.csv` and follow `docs/power_bi_scorecard_guide.md`.
