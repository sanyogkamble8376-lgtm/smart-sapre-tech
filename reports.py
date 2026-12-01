from io import BytesIO
import pandas as pd
from openpyxl.styles import Font, Alignment, Border, Side


def build_excel_report(df: pd.DataFrame, title: str = "SMART SAPRE TECH - CNC AND VMC PRODUCTION REPORT") -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        sheet_name = "Production_Report"
        df.to_excel(writer, sheet_name=sheet_name, startrow=3, index=False)
        ws = writer.sheets[sheet_name]

        ws["A1"] = title.upper()
        ws["A1"].font = Font(size=14, bold=True)
        ws["A2"] = f"TOTAL RECORDS: {len(df)}"
        ws["A2"].font = Font(size=10, bold=True)

        sig_row = len(df) + 6
        thin = Side(border_style="thin", color="000000")
        box_border = Border(top=thin, bottom=thin, left=thin, right=thin)

        headers = [
            ("A", "PREPARED BY (OPERATOR / ENGINEER)"),
            ("C", "CHECKED BY (SUPERVISOR)"),
            ("E", "APPROVED BY (PLANT HEAD / ADMIN)"),
        ]
        for col, label in headers:
            cell_label = ws[f"{col}{sig_row}"]
            cell_sign = ws[f"{col}{sig_row + 1}"]
            cell_label.value = label
            cell_label.font = Font(size=10, bold=True)
            cell_label.alignment = Alignment(horizontal="center")
            cell_sign.value = "SIGN: ___________________   DATE: ____________"
            cell_sign.font = Font(size=9)
            cell_sign.alignment = Alignment(horizontal="center")
            cell_label.border = box_border
            cell_sign.border = box_border

    output.seek(0)
    return output.getvalue()
