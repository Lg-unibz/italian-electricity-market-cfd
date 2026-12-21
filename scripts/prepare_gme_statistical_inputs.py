"""Rebuild the required GME workbook layout from the public statistics archives."""

import argparse
import io
import re
import sys
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

import xlrd


ZONE_CODES = {
    "Centro Nord": "CNOR",
    "Centro Sud": "CSUD",
    "Nord": "NORD",
    "Sardegna": "SARD",
    "Sicilia": "SICI",
    "Sud": "SUD",
    "Calabria": "CALA",
}
SHEET_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
OFFICE_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CONTENT_TYPES = """\
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
</Types>"""


def statistical_rows(archive, read_xlsx):
    with ZipFile(archive) as bundle:
        workbook, = (
            name for name in bundle.namelist()
            if name.lower().endswith((".xls", ".xlsx")) and not name.startswith("__MACOSX/")
        )
        content = bundle.read(workbook)
    if workbook.lower().endswith(".xlsx"):
        return read_xlsx(io.BytesIO(content), sheet_name_contains="Prezzi-Prices")
    book = xlrd.open_workbook(file_contents=content, on_demand=True)
    try:
        sheet = book.sheet_by_name("Prezzi-Prices")
        return [sheet.row_values(index) for index in range(sheet.nrows)]
    finally:
        book.release_resources()


def market_date(value):
    text = str(value).strip()
    if re.fullmatch(r"\d{8}(?:\.0+)?", text):
        return datetime.strptime(text.split(".")[0], "%Y%m%d").date()
    return datetime.strptime(text, "%d/%m/%Y").date()


def write_workbook(path, rows):
    sheet = io.StringIO()
    sheet.write(f'<worksheet xmlns="{SHEET_NS}"><sheetData>')
    for row_index, row in enumerate(rows, start=1):
        sheet.write(f'<row r="{row_index}">')
        for column, value in zip("ABCDEFGHI", row, strict=False):
            address = f"{column}{row_index}"
            if isinstance(value, str):
                sheet.write(f'<c r="{address}" t="inlineStr"><is><t>{escape(value)}</t></is></c>')
            else:
                sheet.write(f'<c r="{address}"><v>{value}</v></c>')
        sheet.write("</row>")
    sheet.write("</sheetData></worksheet>")
    with ZipFile(path, mode="x", compression=ZIP_DEFLATED) as bundle:
        bundle.writestr("[Content_Types].xml", CONTENT_TYPES)
        bundle.writestr("_rels/.rels", f'<Relationships xmlns="{PACKAGE_REL}">'
                        f'<Relationship Id="rId1" Type="{OFFICE_REL}/officeDocument" Target="xl/workbook.xml"/>'
                        "</Relationships>")
        bundle.writestr("xl/workbook.xml", f'<workbook xmlns="{SHEET_NS}" xmlns:r="{OFFICE_REL}">'
                        '<sheets><sheet name="Prices" sheetId="1" r:id="rId1"/></sheets></workbook>')
        bundle.writestr("xl/_rels/workbook.xml.rels", f'<Relationships xmlns="{PACKAGE_REL}">'
                        f'<Relationship Id="rId1" Type="{OFFICE_REL}/worksheet" Target="worksheets/sheet1.xml"/>'
                        "</Relationships>")
        bundle.writestr("xl/worksheets/sheet1.xml", sheet.getvalue())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--archives-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.package_root.resolve() / "src"))
    from cfd_analysis.historical_inputs import HISTORICAL_YEARS, local_delivery_slots
    from market_preprocessing.xlsx_io import read_sheet_rows

    args.output_dir.mkdir(parents=True, exist_ok=True)
    for year in HISTORICAL_YEARS:
        raw = statistical_rows(args.archives_dir / f"Anno{year}.zip", read_sheet_rows)
        headers = [str(value or "").strip().upper() for value in raw[0]]
        zones = {zone: headers.index(code) for zone, code in ZONE_CODES.items() if year >= 2021 or code != "CALA"}
        records = [row for row in raw[1:] if row and row[0]]
        dates = [market_date(row[0]) for row in records]
        slots = local_delivery_slots(year)["timestamp_utc"].dt.tz_convert("Europe/Rome")
        if dates != slots.dt.date.tolist():
            raise ValueError(f"{year}: mismatched market date sequence")
        reconciled = [["Data", "Ora", *zones]]
        for day, row in zip(dates, records, strict=True):
            prices = [
                Decimal(str(row[index]).replace(",", ".")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                for index in zones.values()
            ]
            reconciled.append([day.strftime("%d/%m/%Y"), Decimal(str(row[1])), *prices])
        output = args.output_dir / f"{year}0101_{year}1231_MGP_PrezziZonali.xlsx"
        write_workbook(output, reconciled)
        print(f"{output.name}: {len(records)} hourly rows, {len(zones)} active zones")


if __name__ == "__main__":
    main()
