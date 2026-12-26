# Workbook and attribution

Daqing Chen (2015). [Online Retail](https://doi.org/10.24432/C5BW33). [UCI Machine Learning Repository, dataset 352](https://archive.ics.uci.edu/dataset/352/online+retail). The dataset is available under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).

This is one UK online retailer's transaction history from 1 December 2010 through 9 December 2011. The source describes many customers as wholesalers and identifies an invoice beginning with C as a cancellation. The workbook itself contains blank customer IDs despite the catalog's missing-value flag. The program counts missing IDs directly.

## Get the input

1. Create the folder `data/raw/` inside the project if needed. The workbook is excluded from version control.
2. Download the [official UCI ZIP](https://archive.ics.uci.edu/static/public/352/online+retail.zip), extract `Online Retail.xlsx`, and place the workbook inside `data/raw/` relative to the project root.
3. Run `python3 run.py` from the project root. The reader checks the SHA-256 digest of the **workbook** before opening it. If it differs, check the source version before interpreting any results.

| Workbook check | Reference |
| --- | --- |
| Size | 23,715,344 bytes |
| CRC-32 | `911c7ee5` |
| SHA-256 | `43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d` |

### Local provenance

The official UCI download timed out. The full workbook used here was obtained from [a public mirror of the Excel file](https://github.com/pplonski/datasets-for-start/blob/master/online-retail/Online-Retail.xlsx). Its size and CRC-32 matched the UCI ZIP entry header. The first 2,461,177 available workbook bytes matched the UCI copy, and the internal XLSX archive passed its member checks. The SHA-256 above also matches the [published digest for another copy](https://huggingface.co/datasets/michaelmallari/online-retail/blob/main/online-retail.xlsx). A full byte-for-byte comparison against a complete official download remains open.

### Transformations

[workbook.py](../workbook.py) reads the first worksheet, converts Excel dates to calendar dates and retains the fields needed for analysis. [analysis.sql](../analysis.sql) filters lines, aggregates invoice dates, constructs cohorts and calculates repeat-purchase counts. [run.py](../run.py) writes aggregate CSVs and calls [chart.py](../chart.py) to draw the chart. No customer identifiers appear in the outputs. The original workbook is kept outside the proposed public files.
