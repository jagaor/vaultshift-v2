import pytest
import os
import shutil
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.engine import BackupEngine
from src.integrity import IntegrityChecker
from src.config import ConfigLoader, VaultShiftError


class TestBackupEngine:
    def test_rsync_dry_run_no_files_written(self, tmp_path):
        # Arrange
        config = {
            "profile": {
                "source": str(tmp_path / "source"),
                "destination": str(tmp_path / "dest"),
                "age_public_key": "age1abc123",
                "retention": 5
            }
        }
        (tmp_path / "source").mkdir()
        (tmp_path / "source" / "file.txt").write_text("hello")
        engine = BackupEngine(config["profile"])
        mock_result = MagicMock()
        mock_result.stdout = "Number of files: 1\nNumber of created files: 1\nNumber of deleted files: 0\nNumber of regular files transferred: 1\nTotal file size: 5 bytes\nTotal transferred file size: 5 bytes\nLiteral data: 5 bytes\nMatched data: 0 bytes\nFile list size: 0\nFile list generation time: 0.001 seconds\nFile list transfer time: 0.000 seconds\nTotal bytes sent: 100\nTotal bytes received: 50\n"
        mock_result.returncode = 0
        with patch('subprocess.run', return_value=mock_result):
            # Act
            engine.run(dry_run=True)
        # Assert: no snapshot directory created
        snapshots = list(Path(config["profile"]["destination"]).glob("*"))
        assert len(snapshots) == 0


class TestIntegrityChecker:
    def test_integrity_generate_and_verify(self, tmp_path):
        # Arrange
        snapshot = tmp_path / "snapshot"
        snapshot.mkdir()
        (snapshot / "a.txt").write_text("content a")
        (snapshot / "b.txt").write_text("content b")
        subdir = snapshot / "sub"
        subdir.mkdir()
        (subdir / "c.txt").write_text("content c")
        checker = IntegrityChecker()
        # Act
        checker.generate(snapshot)
        # Assert manifest exists
        manifest = snapshot / "manifest.blake3"
        assert manifest.exists()
        # Verify
        ok, errors = checker.verify(snapshot)
        assert ok
        assert errors == []

    def test_integrity_detects_tampering(self, tmp_path):
        # Arrange
        snapshot = tmp_path / "snapshot"
        snapshot.mkdir()
        (snapshot / "a.txt").write_text("original content")
        checker = IntegrityChecker()
        checker.generate(snapshot)
        # Tamper
        (snapshot / "a.txt").write_text("modified content")
        # Act
        ok, errors = checker.verify(snapshot)
        # Assert
        assert not ok
        assert len(errors) == 1
        assert "a.txt" in errors[0]


class TestConfigLoader:
    def test_missing_profile(self, tmp_path):
        # Arrange
        config_path = tmp_path / "config.toml"
        config_path.write_text("[other_profile]\nsource = '/tmp'\n")
        loader = ConfigLoader(str(config_path))
        # Act & Assert
        with pytest.raises(VaultShiftError, match="Profile 'default' not found"):
            loader.load("default")

    def test_missing_binary(self, tmp_path):
        # Arrange
        config_path = tmp_path / "config.toml"
        config_path.write_text("[default]\nsource = '/tmp'\ndestination = '/tmp2'\nage_public_key = 'key'\nretention = 3\n")
        loader = ConfigLoader(str(config_path))
        with patch('shutil.which', return_value=None):
            # Act & Assert
            with pytest.raises(VaultShiftError, match="Required binary 'rsync' not found"):
                loader.load("default")
