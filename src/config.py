import tomllib
from dataclasses import dataclass, field
from pathlib import Path
import shutil
from typing import List


class VaultShiftError(Exception):
    """Excepción personalizada para errores de VaultShift."""
    pass


@dataclass
class VaultShiftConfig:
    """Configuración de un perfil de backup."""
    source: Path
    destination: Path
    age_recipient: str
    retention_days: int = 30
    rsync_exclude: List[str] = field(default_factory=list)
    log_file: Path = Path('backup.log')
    log_level: str = 'INFO'


class ConfigLoader:
    """Cargador de configuración desde fichero TOML."""

    @staticmethod
    def load(config_path: Path, profile: str) -> VaultShiftConfig:
        """Carga la configuración de un perfil desde el fichero TOML.

        Args:
            config_path: Ruta al fichero de configuración TOML.
            profile: Nombre del perfil a cargar.

        Returns:
            Instancia de VaultShiftConfig con los valores del perfil.

        Raises:
            VaultShiftError: Si el perfil no existe, faltan campos obligatorios
                o no se encuentran los binarios necesarios.
        """
        # Verificar que los binarios necesarios existen en PATH
        if not shutil.which('rsync'):
            raise VaultShiftError("No se encontró el binario 'rsync' en el PATH.")
        if not shutil.which('age'):
            raise VaultShiftError("No se encontró el binario 'age' en el PATH.")

        # Abrir y parsear el fichero TOML
        try:
            with open(config_path, 'rb') as f:
                data = tomllib.load(f)
        except FileNotFoundError:
            raise VaultShiftError(f"Fichero de configuración no encontrado: {config_path}")
        except tomllib.TOMLDecodeError as e:
            raise VaultShiftError(f"Error al parsear el TOML: {e}")

        # Navegar al perfil solicitado
        if 'profiles' not in data or profile not in data['profiles']:
            raise VaultShiftError(f"Perfil '{profile}' no encontrado en la configuración.")

        profile_data = data['profiles'][profile]

        # Validar campos obligatorios
        required_fields = ['source', 'destination', 'age_recipient']
        missing = [f for f in required_fields if f not in profile_data]
        if missing:
            raise VaultShiftError(f"Faltan campos obligatorios en el perfil '{profile}': {', '.join(missing)}")

        # Construir y devolver la configuración
        return VaultShiftConfig(
            source=Path(profile_data['source']),
            destination=Path(profile_data['destination']),
            age_recipient=profile_data['age_recipient'],
            retention_days=profile_data.get('retention_days', 30),
            rsync_exclude=profile_data.get('rsync_exclude', []),
            log_file=Path(profile_data.get('log_file', 'backup.log')),
            log_level=profile_data.get('log_level', 'INFO')
        )
