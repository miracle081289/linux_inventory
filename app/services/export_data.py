from __future__ import annotations

from collections.abc import Iterable

from app.services.compliance import format_uptime, last_reboot_at, lifecycle_status
from app.services.host_health import server_health

SERVER_EXPORT_HEADERS = [
    "hostname",
    "ip_address",
    "environment",
    "system",
    "proxmox",
    "datacenter",
    "virtual",
    "vendor",
    "model",
    "cpu_cores",
    "ram_gb",
    "uptime_seconds",
    "uptime",
    "last_reboot_at",
    "health_score",
    "health_status",
    "cpu_utilization_pct",
    "memory_utilization_pct",
    "load_average_1m",
    "root_disk_total_gb",
    "root_disk_used_gb",
    "root_disk_used_pct",
    "disk_max_mount",
    "disk_max_used_pct",
    "metrics_collected_at",
    "os_name",
    "os_family",
    "os_version",
    "os_support_end_date",
    "os_lifecycle_status",
    "owner",
    "department",
    "business_service",
    "criticality",
    "monitoring_status",
    "problem_count",
    "support_end_date",
    "zabbix_hostid",
    "zabbix_host_name",
    "zabbix_last_sync_at",
]


def _excel_datetime(value):
    return value.replace(tzinfo=None) if value else None


def apply_text_columns(ws, headers: list[str], column_names: Iterable[str]) -> None:
    for column_name in column_names:
        column_index = headers.index(column_name) + 1
        for row_index in range(2, ws.max_row + 1):
            cell = ws.cell(row=row_index, column=column_index)
            if cell.value is None:
                continue
            cell.value = str(cell.value)
            cell.data_type = "s"
            cell.number_format = "@"


def server_export_row(host) -> list[object]:
    health = server_health(host)
    last_reboot = last_reboot_at(
        host.uptime_seconds,
        host.zabbix_last_sync_at,
    )
    return [
        host.hostname,
        host.ip_address,
        host.environment,
        host.system,
        host.proxmox,
        host.datacenter,
        "Virtual" if host.virtual else "Physical",
        host.vendor,
        host.model,
        host.cpu_cores,
        host.ram_gb,
        host.uptime_seconds,
        format_uptime(host.uptime_seconds),
        _excel_datetime(last_reboot),
        health.score,
        health.status,
        host.cpu_utilization_pct,
        host.memory_utilization_pct,
        host.load_average_1m,
        host.root_disk_total_gb,
        host.root_disk_used_gb,
        host.root_disk_used_pct,
        host.disk_max_mount,
        host.disk_max_used_pct,
        _excel_datetime(host.metrics_collected_at),
        host.os_name,
        host.os_family,
        host.os_version,
        host.os_support_end_date,
        lifecycle_status(host.os_support_end_date),
        host.owner,
        host.department,
        host.business_service,
        host.criticality,
        host.monitoring_status,
        host.problem_count,
        host.support_end_date,
        host.zabbix_hostid,
        host.zabbix_host_name,
        _excel_datetime(host.zabbix_last_sync_at),
    ]
