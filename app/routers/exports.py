from io import BytesIO
from typing import Iterable

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Host, HostFilesystem
from app.routers.common import (
    apply_host_filters,
    apply_operational_filters,
)
from app.services.export_data import (
    SERVER_EXPORT_HEADERS,
    apply_text_columns,
    server_export_row,
)
from app.services.zabbix_refresh import maybe_refresh_zabbix_cache

router = APIRouter(prefix="/exports", tags=["exports"])


def apply_sheet_style(ws, headers: Iterable[str]) -> None:
    header_fill = PatternFill("solid", fgColor="E9EEF5")
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = header_fill
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for index, header in enumerate(headers, start=1):
        ws.column_dimensions[ws.cell(row=1, column=index).column_letter].width = max(14, len(header) + 2)


@router.get("/hosts.xlsx")
def export_hosts(
    environment: str | None = None,
    virtual: str | None = None,
    proxmox: str | None = None,
    system: str | None = None,
    criticality: str | None = None,
    lifecycle: str | None = None,
    health: str | None = None,
    db: Session = Depends(get_db),
):
    maybe_refresh_zabbix_cache(db)
    stmt = select(Host).order_by(Host.hostname)
    stmt = apply_host_filters(stmt, environment, virtual, proxmox, system, criticality)
    hosts = db.scalars(stmt).all()
    hosts = apply_operational_filters(hosts, lifecycle=lifecycle, health=health)

    headers = SERVER_EXPORT_HEADERS
    workbook = Workbook()
    ws = workbook.active
    ws.title = "Servers"
    ws.append(headers)
    for host in hosts:
        ws.append(server_export_row(host))
    apply_text_columns(ws, headers, ("system", "proxmox"))
    apply_sheet_style(ws, headers)

    filesystem_headers = [
        "hostname",
        "mount_point",
        "total_gb",
        "used_gb",
        "used_pct",
        "collected_at",
    ]
    filesystem_ws = workbook.create_sheet("Filesystems")
    filesystem_ws.append(filesystem_headers)
    hostnames_by_id = {host.id: host.hostname for host in hosts}
    if hostnames_by_id:
        filesystems = db.scalars(
            select(HostFilesystem)
            .where(HostFilesystem.host_id.in_(list(hostnames_by_id)))
            .order_by(HostFilesystem.host_id, HostFilesystem.mount_point)
        ).all()
        for filesystem in filesystems:
            filesystem_ws.append(
                [
                    hostnames_by_id.get(filesystem.host_id),
                    filesystem.mount_point,
                    filesystem.total_gb,
                    filesystem.used_gb,
                    filesystem.used_pct,
                    filesystem.collected_at.replace(tzinfo=None),
                ]
            )
    apply_sheet_style(filesystem_ws, filesystem_headers)

    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)
    return StreamingResponse(
        stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="server_inventory_hosts.xlsx"'},
    )
