![banner](docs/banner.png)

## Architecture

![architecture](docs/architecture.png)

## Demo

![demo](docs/demo.png)

> 🇪🇸 Lee esto en [español](README.md).

# VaultShift

**Encrypted incremental backups with rsync + age: your data travels safe or not at all.**

VaultShift is a CLI tool that performs incremental backups over rsync, encrypts each file with age, and verifies integrity using BLAKE3 hashes. It is designed for simplicity, security, and transparency.

## Features

- **Incremental backups** using rsync's `--link-dest` for hardlink-based deduplication.
- **End-to-end encryption** with age: each file is encrypted individually using your public key.
- **Integrity verification** via BLAKE3 manifest (`manifest.blake3`), rechecked with `vaultshift verify`.
- **Multiple profiles** in a single `config.toml`.
- **Dry-run mode** to preview changes without writing anything.
- **Rich terminal output** and structured logging to `backup.log`.

## Requirements

- Python 3.11+
- rsync
- age (install via your package manager or [age GitHub](https://github.com/FiloSottile/age))
- Python packages (see `requirements.txt`): click, rich, blake3, toml

## Installation

```bash
git clone https://github.com/youruser/vaultshift.git
cd vaultshift
pip install -r requirements.txt
```

Make sure `age` and `rsync` are in your PATH.

## Configuration

Edit `config.toml` with your profiles. Example:

```toml
[profile "backup-src"]
source = "/home/user/documents"
destination = "/mnt/backup/documents"
public_key = "age1abc123..."
retention = 30

[profile "server-data"]
source = "/var/www/html"
destination = "user@remote:/backup/html"
public_key = "age1xyz456..."
retention = 7
```

- `source`: local path to back up.
- `destination`: local or remote path (rsync-compatible).
- `public_key`: age public key used for encryption.
- `retention`: number of snapshots to keep (older ones are pruned).

## Usage

### Run a backup

```bash
python src/main.py backup --profile backup-src
```

### Dry-run

```bash
python src/main.py backup --profile backup-src --dry-run
```

### Verify a snapshot

```bash
python src/main.py verify --snapshot /mnt/backup/documents/2025-03-27_120000
```

### List profiles (if implemented)

```bash
python src/main.py list-profiles
```

## How it works

1. **rsync** copies files from source to a new snapshot directory, using `--link-dest` to hardlink unchanged files from the previous snapshot.
2. **age** encrypts each transferred file in a staging area, producing `.age` files.
3. **BLAKE3** hashes are computed for every encrypted file and stored in `manifest.blake3`.
4. The snapshot directory is moved to its final location.
5. Old snapshots beyond the retention limit are removed.

## Project structure

```
vaultshift/
├── README.md
├── README.en.md
├── config.toml
├── requirements.txt
├── LICENSE
├── .gitignore
├── src/
│   ├── main.py          # CLI entry point (Click)
│   ├── config.py        # Config loader (TOML)
│   ├── engine.py        # Backup orchestration
│   ├── integrity.py     # BLAKE3 manifest handling
│   └── reporter.py      # Rich output & logging
└── tests/
    └── test_engine.py
```

## Security

- **No private keys** are stored or handled. Only the public key is used for encryption.
- **Encryption at file level** means you can selectively restore files by decrypting individual `.age` files with your private key.
- **Integrity manifest** ensures tampering is detected during verification.

## License

MIT License. See `LICENSE`.

## Contributing

Issues and pull requests are welcome. Please ensure tests pass (`pytest tests/`).

---

*VaultShift — because your backups should be safe, even in transit.*