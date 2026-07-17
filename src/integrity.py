import hashlib
from pathlib import Path
from typing import List, Tuple

from src.config import VaultShiftError


class IntegrityChecker:
    """
    Verificador de integridad usando BLAKE3.
    Métodos estáticos: generate y verify.
    """

    CHUNK_SIZE = 65536

    @staticmethod
    def generate(snapshot_path: Path) -> Path:
        """
        Genera un manifiesto con hashes BLAKE3 de todos los ficheros
        bajo snapshot_path (recursivamente).
        Devuelve la ruta al manifiesto creado.
        """
        manifest_path = snapshot_path / 'manifest.blake3'
        lines = []
        for file_path in sorted(snapshot_path.rglob('*')):
            if file_path.is_file() and file_path.name != 'manifest.blake3':
                rel_path = file_path.relative_to(snapshot_path)
                hash_hex = IntegrityChecker._compute_blake3(file_path)
                lines.append(f"{hash_hex}  {rel_path}")
        manifest_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        return manifest_path

    @staticmethod
    def verify(snapshot_path: Path) -> Tuple[bool, List[str]]:
        """
        Verifica la integridad de los ficheros en snapshot_path
        comparando sus hashes BLAKE3 con los almacenados en manifest.blake3.
        Devuelve (True, []) si todo es correcto,
        o (False, lista_de_rutas_con_discrepancia) en caso contrario.
        Lanza VaultShiftError si no existe el manifiesto.
        """
        manifest_path = snapshot_path / 'manifest.blake3'
        if not manifest_path.exists():
            raise VaultShiftError(f"Manifiesto no encontrado: {manifest_path}")

        errors = []
        for line in manifest_path.read_text(encoding='utf-8').strip().split('\n'):
            if not line:
                continue
            # Formato: <hash>  <ruta_relativa> (dos espacios)
            parts = line.split('  ', 1)
            if len(parts) != 2:
                continue
            stored_hash, rel_path = parts
            file_path = snapshot_path / rel_path
            if not file_path.exists():
                errors.append(str(rel_path))
                continue
            current_hash = IntegrityChecker._compute_blake3(file_path)
            if current_hash != stored_hash:
                errors.append(str(rel_path))
        if errors:
            return False, errors
        return True, []

    @staticmethod
    def _compute_blake3(file_path: Path) -> str:
        """
        Calcula el hash BLAKE3 de un fichero leyendo en chunks.
        """
        hasher = hashlib.blake3()
        with open(file_path, 'rb') as f:
            while chunk := f.read(IntegrityChecker.CHUNK_SIZE):
                hasher.update(chunk)
        return hasher.hexdigest()
