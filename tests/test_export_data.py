import unittest
from io import BytesIO
from types import SimpleNamespace

from openpyxl import Workbook, load_workbook

from app.services.export_data import (
    SERVER_EXPORT_HEADERS,
    apply_text_columns,
    server_export_row,
)


class ExportDataTests(unittest.TestCase):
    def test_server_export_includes_system_and_proxmox_in_matching_columns(self):
        values = {
            header: None
            for header in SERVER_EXPORT_HEADERS
        }
        values.update(
            hostname="lsi-prod-app01",
            environment="PROD",
            system="01-02",
            proxmox="pve-cluster-01",
            datacenter="MAIN",
            virtual=True,
            monitoring_status="ok",
            problem_count=0,
        )
        host = SimpleNamespace(**values)

        row = server_export_row(host)

        self.assertEqual(len(row), len(SERVER_EXPORT_HEADERS))
        self.assertEqual(
            row[SERVER_EXPORT_HEADERS.index("system")],
            "01-02",
        )
        self.assertEqual(
            row[SERVER_EXPORT_HEADERS.index("proxmox")],
            "pve-cluster-01",
        )

    def test_system_column_is_written_as_excel_text(self):
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.append(SERVER_EXPORT_HEADERS)
        worksheet.append(
            [
                "01-02" if header == "system" else None
                for header in SERVER_EXPORT_HEADERS
            ]
        )

        apply_text_columns(
            worksheet,
            SERVER_EXPORT_HEADERS,
            ("system",),
        )

        cell = worksheet.cell(
            row=2,
            column=SERVER_EXPORT_HEADERS.index("system") + 1,
        )
        self.assertEqual(cell.value, "01-02")
        self.assertEqual(cell.data_type, "s")
        self.assertEqual(cell.number_format, "@")

        stream = BytesIO()
        workbook.save(stream)
        stream.seek(0)
        reloaded_cell = load_workbook(stream).active.cell(
            row=2,
            column=SERVER_EXPORT_HEADERS.index("system") + 1,
        )
        self.assertEqual(reloaded_cell.value, "01-02")
        self.assertEqual(reloaded_cell.data_type, "s")
        self.assertEqual(reloaded_cell.number_format, "@")
