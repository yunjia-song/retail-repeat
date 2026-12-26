"""Read the pinned UCI workbook with the Python standard library.

This is a small adapter for this particular XLSX layout, not a general reader.
The business rules are in analysis.sql.
"""
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

SOURCE = Path(__file__).resolve().parent / "data" / "raw" / "Online Retail.xlsx"
SHA256 = "43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
HEADERS = ["InvoiceNo", "StockCode", "Description", "Quantity",
           "InvoiceDate", "UnitPrice", "CustomerID", "Country"]


def verify(path=SOURCE):
    if not path.is_file():
        raise SystemExit(f"Missing {path}. See README.md for the UCI download.")
    if sha256(path.read_bytes()).hexdigest() != SHA256:
        raise SystemExit("Unexpected workbook hash. Check the source and download again.")


def rows(path=SOURCE):
    # Shared strings store values such as country names once, by index.
    with ZipFile(path) as book:
        strings = ["".join(item.itertext()) for item in
                   ET.fromstring(book.read("xl/sharedStrings.xml"))]
        with book.open("xl/worksheets/sheet1.xml") as sheet:
            for _, row in ET.iterparse(sheet):
                if row.tag != NS + "row":
                    continue
                # A missing ID may omit column G, so use cell addresses.
                fields = {}
                for cell in row:
                    column = cell.attrib["r"][0]
                    value = cell.findtext(NS + "v", "")
                    if cell.get("t") == "s":
                        value = strings[int(value)]
                    fields[column] = value.strip()
                number = row.attrib["r"]
                row.clear()
                if number == "1":
                    if [fields.get(c) for c in "ABCDEFGH"] != HEADERS:
                        raise ValueError("Unexpected sheet columns")
                    continue
                # The source uses Excel's 1900 date system. Its fractional
                # part represents clock time, irrelevant for calendar days.
                day = date(1899, 12, 30) + timedelta(days=int(float(fields["E"])))
                yield (fields["A"], fields["B"], int(fields["D"]),
                       day.isoformat(), float(fields["F"]),
                       fields.get("G") or None, fields["H"])
