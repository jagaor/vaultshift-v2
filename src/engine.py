#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Autor: Javier Garrido Ortiz
# Módulo BackupEngine de VaultShift

import subprocess
import shutil
import time
import re
from pathlib import Path
from datetime import datetime
from typing import Optional

from .config import VaultShiftConfig
from .integrity import IntegrityChecker
from .reporter import ReportBuilder


class VaultShiftError(Exception):
    pass


class BackupEngine:
    def __init__(self, config: VaultShiftConfig):
        self.config = config
        self.profile = config.profile

    def run(self, dry_run: bool = False) -> dict:
        """Ejecuta el flujo completo de backup.

        Args:
            dry_run: Si True, solo muestra lo que se haría sin modificar nada.

        Returns:
            Diccionario con estadísticas del backup.
        """
        start_time = time.time()
        snapshot_id = datetime.now().strftime('%Y-%m-%dT%H-%M-%S')
        destination = Path(self.profile['destination'])
        staging = destination / '.staging' / snapshot_id
        output = destination / 'snapshots' / snapshot_id

        # Paso 1: rsync incremental
        latest = self._get_latest_snapshot()
        link_dest = destination / 'snapshots' / latest if latest else None
        rsync_stats = self._run_rsync(staging, link_dest, dry_run)
        files_synced = rsync_stats['files_transferred']
        bytes_transferred = rsync_stats['bytes_transferred']

        if not dry_run:
            # Asegurar que el directorio de salida existe
            output.mkdir(parents=True, exist_ok=True)

            # Paso 2: cifrado de ficheros en staging
            files_encrypted = self._encrypt_staging(staging, output, dry_run)

            # Paso 3: generar manifiesto de integridad
            IntegrityChecker.generate(output)

            # Limpiar staging
            shutil.rmtree(staging)
        else:
            files_encrypted = 0
            # En dry-run, staging no se crea realmente, pero rsync ya mostró lo que haría

        duration = time.time() - start_time
        status = 'success' if not dry_run else 'dry-run'

        stats = {
            'snapshot_id': snapshot_id,
            'files_synced': files_synced,
            'files_encrypted': files_encrypted,
            'bytes_transferred': bytes_transferred,
            'duration_seconds': round(duration, 2),
            'status': status
        }

        # Reporte
        ReportBuilder.log(self.config, stats, dry_run)

        return stats

    def _get_latest_snapshot(self) -> Optional[str]:
        """Busca el snapshot más reciente en el directorio de destino.

        Returns:
            Nombre del directorio del snapshot más reciente (formato ISO) o None.
        """
        snapshots_dir = Path(self.profile['destination']) / 'snapshots'
        if not snapshots_dir.exists():
            return None
        # Buscar directorios que coincidan con el patrón ISO
        pattern = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}$')
        candidates = [d.name for d in snapshots_dir.iterdir() if d.is_dir() and pattern.match(d.name)]
        if not candidates:
            return None
        # Ordenar por nombre (que es fecha) y tomar el último
        candidates.sort()
        return candidates[-1]

    def _run_rsync(self, staging: Path, link_dest: Optional[Path], dry_run: bool) -> dict:
        """Ejecuta rsync para sincronizar origen con staging.

        Args:
            staging: Directorio de staging donde se copian los archivos.
            link_dest: Directorio del snapshot anterior para hardlinks.
            dry_run: Si True, ejecuta rsync en modo simulación.

        Returns:
            Diccionario con files_transferred y bytes_transferred.

        Raises:
            VaultShiftError si rsync falla.
        """
        cmd = ['rsync', '-a', '--checksum', '--delete', '--stats', '--human-readable']
        if link_dest:
            cmd.append(f'--link-dest={link_dest}')
        if dry_run:
            cmd.append('--dry-run')
        cmd.append(self.profile['source'] + '/')
        cmd.append(str(staging) + '/')

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise VaultShiftError(f"rsync falló con código {result.returncode}: {result.stderr}")

        # Parsear salida para obtener estadísticas
        files_transferred = 0
        bytes_transferred = 0
        for line in result.stdout.split('\n'):
            match = re.search(r'Number of regular files transferred:\s+(\d+)', line)
            if match:
                files_transferred = int(match.group(1))
            match = re.search(r'Total transferred file size:\s+([\d,.]+)', line)
            if match:
                # El tamaño viene en bytes, quitar comas y puntos
                size_str = match.group(1).replace(',', '')
                bytes_transferred = int(float(size_str))

        return {
            'files_transferred': files_transferred,
            'bytes_transferred': bytes_transferred
        }

    def _encrypt_staging(self, staging: Path, output: Path, dry_run: bool) -> int:
        """Cifra recursivamente todos los ficheros en staging con age.

        Args:
            staging: Directorio con los ficheros a cifrar.
            output: Directorio donde se escribirán los ficheros .age.
            dry_run: Si True, solo cuenta los ficheros sin cifrar.

        Returns:
            Número de ficheros cifrados.
        """
        age_recipient = self.profile['age_recipient']
        count = 0
        for file_path in staging.rglob('*'):
            if not file_path.is_file():
                continue
            relative = file_path.relative_to(staging)
            output_file = output / relative
            output_file = output_file.with_suffix(output_file.suffix + '.age')
            output_file.parent.mkdir(parents=True, exist_ok=True)
            if not dry_run:
                cmd = [
                    'age', '--encrypt',
                    '--recipient', age_recipient,
                    '-o', str(output_file),
                    str(file_path)
                ]
                result = subprocess.run(cmd, capture_output=True, text=True)
                if result.returncode != 0:
                    raise VaultShiftError(f"age falló cifrando {file_path}: {result.stderr}")
            count += 1
        return count
