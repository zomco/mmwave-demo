import copy
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zipfile
import re

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import release


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.artifacts = self.root / "artifacts"
        self.output = self.root / "dist"
        (self.root / "firmware").mkdir()
        (self.root / "firmware/ld2450.yaml").write_text("test: fixture")
        (self.root / "docs/models").mkdir(parents=True)
        (self.root / "docs/models/ld2450.md").write_text("# LD2450")
        (self.root / "site/assets").mkdir(parents=True)
        (self.root / "site/assets/install-button.js").write_text("// fixture")
        (self.root / "site/index.html").write_text("<html></html>")
        (self.root / "requirements.txt").write_text("esphome==2026.11.2\n")
        self.profile = {"id": "ld2450", "config": "firmware/ld2450.yaml", "device_name": "mmwave-ld2450", "baud_rate": 256000, "project_name": "zomco.mmwave_ld2450"}
        self.data = {
            "schema_version": 1, "esphome_version": "2026.11.2",
            "models": [{
                "id": "ld2450", "name": "LD2450", "status": "adapted",
                "component": "ld2450", "guide": "docs/models/ld2450.md",
                "documentation": "https://esphome.io/", "profiles": [self.profile],
                "uart_note": "256000", "capability_note": "Three targets",
                "wiring": {"power_pin": "5V", "radar_power_pin": "VCC", "radar_rx_pin": "RX",
                           "radar_tx_pin": "TX", "note": "Common ground"},
            }],
        }
        self.write_catalog()
        self.make_artifact("ld2450")

    def write_catalog(self):
        release.write_json(self.root / "catalog.json", self.data)

    def image(self, chip=5):
        image = bytearray(64)
        image[0] = 0xE9
        struct.pack_into("<H", image, 12, chip)
        return image

    def make_artifact(self, profile, version="1.0.0"):
        folder = self.artifacts / profile
        folder.mkdir(parents=True, exist_ok=True)
        files = {}
        for name in ("firmware.factory.bin", "firmware.ota.bin"):
            (folder / name).write_bytes(self.image())
            files[name] = {"sha256": release.sha256(folder / name), "size": 64}
        release.write_json(folder / "build.json", {
            "profile": profile, "version": version, "commit": "a" * 40,
            "esphome_version": "2026.11.2", "files": files,
        })

    def test_manifest_and_same_origin_assets(self):
        result = release.assemble(self.artifacts, self.output, self.root)
        manifest = release.read_json(self.output / result["models"][0]["profiles"][0]["manifest"])
        self.assertEqual(manifest["builds"], [{"chipFamily": "ESP32-C3", "parts": [{"path": "firmware.factory.bin", "offset": 0}]}])
        self.assertTrue((self.output / "yaml/ld2450.yaml").is_file())
        self.assertIn("a" * 40, result["models"][0]["guide_url"])
        self.assertIn("firmware/1.0.0/ld2450/firmware.factory.bin", (self.output / "SHA256SUMS").read_text())

    def test_tampered_binary_stops_publication(self):
        (self.artifacts / "ld2450/firmware.factory.bin").write_bytes(self.image() + b"tamper")
        with self.assertRaisesRegex(ValueError, "checksum"):
            release.assemble(self.artifacts, self.output, self.root)
        self.assertFalse(self.output.exists())

    def test_missing_binary_stops_publication(self):
        (self.artifacts / "ld2450/firmware.factory.bin").unlink()
        with self.assertRaises(FileNotFoundError):
            release.assemble(self.artifacts, self.output, self.root)

    def test_mixed_release_stops_publication(self):
        second = {**self.profile, "id": "ld2450-9600"}
        self.data["models"][0]["profiles"].append(second)
        self.write_catalog()
        self.make_artifact("ld2450-9600", "old-version")
        with self.assertRaisesRegex(ValueError, "Mixed"):
            release.assemble(self.artifacts, self.output, self.root)

    def test_nonempty_output_rejected(self):
        self.output.mkdir()
        (self.output / "old").touch()
        with self.assertRaisesRegex(ValueError, "empty"):
            release.assemble(self.artifacts, self.output, self.root)

    def test_planned_models_cannot_be_flashable(self):
        self.data["models"][0]["status"] = "planned"
        self.write_catalog()
        with self.assertRaisesRegex(ValueError, "Unadapted"):
            release.catalog(self.root)

    def test_wrong_chip_rejected(self):
        with self.assertRaisesRegex(ValueError, "chip id"):
            release.check_image(self.image(0))

    def test_factory_pair_requires_bootloader_partition_and_matching_app(self):
        ota = self.image()
        partitions = bytearray(32)
        struct.pack_into("<HBBII", partitions, 0, 0x50AA, 0, 0x10, 0x10000, 0x1C0000)
        factory = bytearray(b"\xff" * (0x10000 + len(ota)))
        factory[:64] = self.image()
        factory[0x8000:0x8020] = partitions
        factory[0x10000:] = ota
        (self.root / "factory.bin").write_bytes(factory)
        (self.root / "ota.bin").write_bytes(ota)
        (self.root / "partitions.bin").write_bytes(partitions)
        release.verify_pair(self.root / "factory.bin", self.root / "ota.bin", self.root / "partitions.bin")
        factory[-1] ^= 1
        (self.root / "factory.bin").write_bytes(factory)
        with self.assertRaisesRegex(ValueError, "matching app"):
            release.verify_pair(self.root / "factory.bin", self.root / "ota.bin", self.root / "partitions.bin")

    def test_duplicate_ids_and_traversal_rejected(self):
        for profile in [{**self.profile, "config": "../private.yaml"}, self.profile]:
            self.data["models"][0]["profiles"].append(copy.copy(profile))
            self.write_catalog()
            with self.assertRaises(ValueError):
                release.catalog(self.root)
            self.data["models"][0]["profiles"].pop()

    def test_missing_or_external_guide_and_incomplete_wiring_stop_publication(self):
        model = self.data["models"][0]
        for guide in ("docs/models/missing.md", "../private.md", "https://example.com/guide.md"):
            with self.subTest(guide=guide):
                model["guide"] = guide
                self.write_catalog()
                with self.assertRaisesRegex(ValueError, "guide"):
                    release.catalog(self.root)
        model["guide"] = "docs/models/ld2450.md"
        del model["wiring"]["power_pin"]
        self.write_catalog()
        with self.assertRaisesRegex(ValueError, "wiring"):
            release.catalog(self.root)

    def test_download_archive_preserves_nested_includes_and_excludes_secrets(self):
        common = self.root / "firmware/common"
        common.mkdir()
        (common / "esp32c3.yaml").write_text("logger: {}")
        (self.root / "firmware/ld2450.yaml").write_text("packages:\n  base: !include common/esp32c3.yaml\n")
        (self.root / "firmware/secrets.yaml").write_text("password: PRIVATE")
        (self.root / "firmware/.esphome").mkdir()
        (self.root / "firmware/.esphome/private.json").write_text("PRIVATE")
        release.assemble(self.artifacts, self.output, self.root)
        with zipfile.ZipFile(self.output / "yaml-examples.zip") as archive:
            extracted = self.root / "extracted"
            archive.extractall(extracted)
            for path in extracted.rglob("*.yaml"):
                for include in re.findall(r"!include\s+([^\s]+)", path.read_text()):
                    self.assertTrue((path.parent / include).is_file())
            self.assertTrue((extracted / "common/esp32c3.yaml").is_file())
            self.assertFalse((extracted / "secrets.yaml").exists())
            self.assertFalse((extracted / ".esphome").exists())


if __name__ == "__main__":
    unittest.main()
