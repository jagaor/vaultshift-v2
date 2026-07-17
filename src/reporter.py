#!/usr/bin/env python3
"""
Módulo ReportBuilder para VaultShift.
Genera resúmenes visuales con Rich y registros estructurados en fichero de log.
"""

import json
import logging
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table


class ReportBuilder:
    """Constructor del reporte: configura logging y prepara consola Rich."""

    def __init__(self, log_file: Path, log_level: str = "INFO"):
        self.log_file = log_file
        self.log_level = log_level.upper()
        self.console = Console()

        # Configurar logging a fichero
        logging.basicConfig(
            filename=str(self.log_file),
            level=getattr(logging, self.log_level, logging.INFO),
            format="%(message)s",
            force=True
        )
        self.logger = logging.getLogger("VaultShift")

    def print_summary(self, stats: dict) -> None:
        """Muestra un resumen tabular en consola usando Rich."""
        # Formatear bytes a KB/MB/GB
        bytes_val = stats.get("bytes_transferred", 0)
        if bytes_val >= 1_073_741_824:
            bytes_str = f"{bytes_val / 1_073_741_824:.2f} GB"
        elif bytes_val >= 1_048_576:
            bytes_str = f"{bytes_val / 1_048_576:.2f} MB"
        elif bytes_val >= 1_024:
            bytes_str = f"{bytes_val / 1_024:.2f} KB"
        else:
            bytes_str = f"{bytes_val} B"

        # Formatear duración
        duration = stats.get("duration_seconds", 0.0)
        duration_str = f"{duration:.2f}s"

        # Estado con color
        status = stats.get("status", "UNKNOWN")
        if status == "OK":
            status_str = "[green]OK[/green]"
        elif status == "ERROR":
            status_str = "[red]ERROR[/red]"
        else:
            status_str = status

        # Construir tabla
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Campo", style="bold")
        table.add_column("Valor")

        table.add_row("Snapshot ID", stats.get("snapshot_id", "N/A"))
        table.add_row("Ficheros sincronizados", str(stats.get("files_synced", 0)))
        table.add_row("Ficheros cifrados", str(stats.get("files_encrypted", 0)))
        table.add_row("Bytes transferidos", bytes_str)
        table.add_row("Duración", duration_str)
        table.add_row("Estado", status_str)

        # Panel contenedor
        panel = Panel(table, title="VaultShift - Resumen del backup", border_style="blue")
        self.console.print(panel)

    def log_entry(self, stats: dict) -> None:
        """Escribe una entrada JSON estructurada al fichero de log."""
        entry = stats.copy()
        entry["timestamp"] = datetime.utcnow().isoformat()
        self.logger.info(json.dumps(entry, ensure_ascii=False))
