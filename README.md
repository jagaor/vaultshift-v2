![banner](docs/banner.png)

## Arquitectura

![architecture](docs/architecture.png)

## Demo

![demo](docs/demo.png)

> 🇬🇧 Read this in [English](README.en.md).

# VaultShift

![MIT License](https://img.shields.io/badge/license-MIT-green)
![Python 3.11](https://img.shields.io/badge/python-3.11-blue)
![Status](https://img.shields.io/badge/status-stable-brightgreen)

**Backups cifrados incrementales con rsync + age: tus datos viajan seguros o no viajan.**

## Motivación

Hacer backups incrementales con rsync es eficiente, pero los datos viajan en claro. Age cifra archivos de forma sencilla y segura. BLAKE3 garantiza integridad con hashes ultrarrápidos. VaultShift une estas tres herramientas en un flujo automatizado: rsync transfiere los cambios, age cifra cada archivo y BLAKE3 genera un manifiesto de integridad. El resultado: backups incrementales, cifrados y verificables.

## Arquitectura

VaultShift se organiza en cuatro módulos Python:

- **`main.py`**: Punto de entrada con Click. Expone los subcomandos `backup` y `verify`.
- **`config.py`**: Carga la configuración desde `config.toml` (perfiles con origen, destino, clave pública age, retención).
- **`engine.py`**: Orquesta el backup: rsync incremental, cifrado con age en staging, y generación del manifiesto.
- **`integrity.py`**: Calcula hashes BLAKE3 y verifica el manifiesto.
- **`reporter.py`**: Muestra resumen con Rich y escribe en `backup.log`.

Flujo del comando `backup`:

1. Rsync con `--archive --checksum --delete --link-dest` apuntando al snapshot anterior.
2. Cifrado recursivo con `age --encrypt --recipient <pubkey>` en un directorio temporal.
3. Cálculo de hashes BLAKE3 de cada archivo `.age` y escritura de `manifest.blake3`.
4. Reporte en consola y log.

## Requisitos del sistema

- rsync >= 3.2
- age >= 1.1
- Python 3.11
- BLAKE3 CLI (opcional, para verificar fuera de VaultShift)

## Instalación

```bash
git clone https://github.com/tuusuario/vaultshift.git
cd vaultshift
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Instala rsync y age con el gestor de paquetes de tu sistema:

- Debian/Ubuntu: `sudo apt install rsync age`
- macOS: `brew install rsync age`
- Windows: usa WSL o instala manualmente.

## Configuración

Copia y edita `config.toml`:

```toml
[profile.default]
# Directorio de origen a respaldar
source = "/home/usuario/datos"

# Directorio destino donde se almacenarán los snapshots
destination = "/mnt/backup/vaultshift"

# Clave pública age (generada con `age-keygen -o clave.txt`)
public_key = "age1..."

# Número máximo de snapshots a conservar (los más antiguos se eliminan)
retention = 7
```

## Uso

### Backup completo

```bash
python src/main.py backup --profile default
```

### Backup en seco (dry-run)

```bash
python src/main.py backup --profile default --dry-run
```

### Verificar un snapshot

```bash
python src/main.py verify --snapshot /mnt/backup/vaultshift/20250321_120000
```

## Formato del manifiesto

El archivo `manifest.blake3` sigue el formato de `sha256sum`:

```
<hash_blake3>  <ruta_relativa_al_snapshot>
```

Ejemplo:

```
9e107d9d372bb6826bd81d3542a419d6  documentos/contrato.pdf.age
```

## Formato del log

`backup.log` almacena entradas estructuradas:

```
2025-03-21T12:00:00 | snapshot: 20250321_120000 | files: 150 | bytes: 52428800 | status: success
```

## Advertencias de seguridad

- **Protege tu clave privada age**: es la única forma de descifrar los backups. Guárdala offline y con permisos 600.
- **Permisos del directorio destino**: asegúrate de que solo el usuario de VaultShift tenga acceso de escritura.
- **No almacenes claves privadas en config.toml**: VaultShift nunca las necesita.

## Licencia

MIT © Javier Garrido Ortiz