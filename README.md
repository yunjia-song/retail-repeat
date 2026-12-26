# How many customers came back within 30 days?

A retailer wants to track return visits. Two invoices on one day could come from a split order. Counting them as a return changes the reported rate by **3.03 percentage points** on the same [UCI Online Retail](data/README.md) records.

Both definitions use the same 2,771 UK customer IDs first seen making a qualifying purchase from January through October 2011. Day 0 is that first observed purchase date.

| What qualifies as a repeat? | IDs counted | Rate |
| --- | ---: | ---: |
| Another purchase on days 1–30 | 428 / 2,771 | **15.45%** |
| Another invoice on days 0–30, including the first day | 512 / 2,771 | **18.48%** |

Of 104 IDs with multiple first-day invoices, 20 also bought on a later day within 30 days. That leaves **84 additional IDs** under the invoice definition. The difference comes from the counting rule alone.

## Which measure belongs in the report?

For return visits, use distinct purchase dates. This avoids counting possible split orders, at the cost of missing genuine same-day visits. A checkout or session identifier would help tell them apart. Neither measure establishes the effect of a marketing campaign.

<picture>
  <source media="(max-width: 680px)" srcset="results/repeat-mobile.svg">
  <img src="results/repeat.svg" alt="Of the same 2,771 IDs, 15.45% bought on another day and 18.48% had a second invoice including same-day invoices.">
</picture>

May ranks above June by invoice (18.36% versus 17.29%) and below June by purchase date (12.50% versus 14.49%). These small differences describe this sample. No statistical significance test was run.

[Monthly counts](results/cohorts.csv) · [SQL](analysis.sql) · [Data source](data/README.md)

## From line items to customer IDs

1. Keep UK lines with an ID, positive price and quantity, and a stock code starting with a digit. Exclude invoices starting with C. The stock code rule approximates merchandise and can miss genuine items. Later refunds are not matched back to purchases.
2. Group line items by customer and invoice, then by customer and date. Use `ROW_NUMBER` and `LEAD` to find the first two distinct purchase dates for each ID across the full file. The main window includes days 1 and 30. Shortening it to 14 days captures 178 of the same 2,771 IDs (6.42%).
3. Set aside December 2010, the first month on file. Exclude November and December 2011 because a full 30 days of follow-up is unavailable for some customers in those months. Even in the ten retained months, a first observed purchase may come from a longtime customer.
4. Pool customer counts across the ten months so each ID has equal weight. See the [ordered exclusions](results/line_audit.csv), [counts at each step](results/stages.csv) and [days to another purchase](results/gaps.csv).

**Coverage matters.** Across all countries, 135,080 of 541,909 lines lack customer IDs. Their repeat behavior is unknown. The file covers one retailer whose customers include wholesalers.

## Reproduce locally

Use Python 3.10+ with its standard library and SQLite 3.25+. Follow the [source instructions](data/README.md) to obtain the workbook and place it at `data/raw/Online Retail.xlsx`. From the project directory, run

```sh
python3 -B -m unittest -v
python3 -B run.py
```

Five tests use synthetic boundary cases. The main script checks the workbook, runs SQL in memory and regenerates four aggregate CSVs and both chart sizes. To redraw just the [desktop](results/repeat.svg) and [mobile](results/repeat-mobile.svg) figures from the saved counts, run `python3 -B chart.py`. See the [verification record](CHECKS.md).

Daqing Chen (2015), [Online Retail](https://doi.org/10.24432/C5BW33), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The tables and chart are filtered, aggregated adaptations. The local workbook came from a [public mirror](https://github.com/pplonski/datasets-for-start/blob/master/online-retail/Online-Retail.xlsx). [Source checks and limitations](data/README.md) document the partial comparison with UCI.
