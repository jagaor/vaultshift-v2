#!/usr/bin/env python3
"""VaultShift — Punto de entrada CLI."""

import sys
from pathlib import Path

import click
from rich.console import Console

from src.config import ConfigLoader
from src.engine import BackupEngine
from src.integrity import IntegrityChecker
from src.reporter import VaultShiftError

console = Console()
VERSION = "1.0.0"


@click.group()
def cli():
    """VaultShift: backups cifrados incrementales con rsync + age."""
    pass


@cli.command()
@click.option("--config", required=True, type=click.Path(exists=True, dir_okay=False, path_type=Path),
              help="Ruta al archivo de configuración TOML.")
@click.option("--profile", default="default", show_default=True,
              help="Nombre del perfil en la configuración.")
@click.option("--dry-run", is_flag=True, default=False,
              help="Simula la ejecución sin escribir nada.")
def backup(config, profile, dry_run):
    """Ejecuta un backup completo."""
    console.print(f"[bold cyan]VaultShift v{VERSION} — Backup[/bold cyan]")
    console.print(f"Config: {config} | Perfil: {profile} | Dry-run: {dry_run}\n")
    try:
        loader = ConfigLoader(config)
        profile_data = loader.get_profile(profile)
        engine = BackupEngine(profile_data)
        result = engine.run(dry_run=dry_run)
        if dry_run:
            console.print("[yellow]Dry-run completado. No se escribió nada.[/yellow]")
        else:
            console.print(f"[green]Backup completado: {result.snapshot_id}[/green]")
    except VaultShiftError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)


@cli.command()
@click.option("--snapshot", required=True, type=click.Path(exists=True, file_okay=False, path_type=Path),
              help="Ruta al directorio del snapshot a verificar.")
def verify(snapshot):
    """Verifica la integridad de un snapshot existente."""
    console.print(f"[bold cyan]VaultShift v{VERSION} — Verificación[/bold cyan]\n")
    try:
        checker = IntegrityChecker()
        ok, errors = checker.verify(snapshot)
        if ok:
            console.print("[green]Integridad verificada: todos los archivos OK.[/green]")
        else:
            console.print("[bold red]Discrepancias encontradas:[/bold red]")
            for path in errors:
                console.print(f"  [red]{path}[/red]")
            sys.exit(1)
    except VaultShiftError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)


if __name__ == "__main__":
    cli()
