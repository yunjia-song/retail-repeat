# Verification record

These automated checks ran locally with Python 3.14.0 and SQLite 3.50.4.

| Check | Observed result |
| --- | --- |
| `python3 -B -m unittest -v` | All 5 tests passed on invented records. |
| `python3 -B run.py` | The pinned workbook digest, 541,909 rows and the 2010-12-01 to 2011-12-09 date span matched. |
| Full rerun | All four CSVs and both SVGs were byte-identical across two consecutive runs. |

The five tests in [test_analysis.py](test_analysis.py) cover repeated line items, multiple invoices on a single day and overlap, unordered observations with 1/14/30/31-day gaps, exclusions, and observation boundaries. None of these invented rows contribute to the reported study.

## Reconcile the real-data results

- [Line exclusions](results/line_audit.csv) sum to 541,909. The ordered filters leave 353,985 lines. The missing-ID count in the ordered table only covers lines surviving the earlier filters.
- [Stage totals](results/stages.csv) show 3,916 identifiable UK customers. The opening month contributes 814 and the two incomplete months contribute 331, leaving 2,771.
- Sum only the ten [monthly cohorts](results/cohorts.csv) from January through October 2011. Skip the opening month, both incomplete months and the `Pooled` row. That row already totals the ten months and is also marked `included`.
- Of the 2,771 customer IDs in those ten months, 178 bought on another day within 14 days and 428 within 30 days. Counting a second invoice on days 0–30 gives 512 IDs. In each month, these three counts increase or stay level and none exceeds the cohort size.
- [Gap counts](results/gaps.csv) reconcile to 428 within 30 days and 2,343 others. An independent range join against invoice dates in [run.py](run.py) agrees with the window-function result of 428.
- A separate local read of the same workbook using an existing Excel reader and independently grouped customer records also matched the eligible denominator and all three totals. That additional cross-check is outside the standard-library pipeline.

These checks validate arithmetic and implementation against this workbook. They do not resolve missing identification, historical coverage, refund matching or the business meaning of two invoices on one date. The [source notes](data/README.md) describe the limits of the mirror verification.
