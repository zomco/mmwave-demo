"""Package the exact site-tested binaries for GitHub Releases."""

import shutil
from pathlib import Path

from release import read_json, sha256


def package(site=Path("dist"), output=Path("release-downloads")):
    data = read_json(site / "catalog.json")
    output.mkdir(parents=True, exist_ok=False)
    for model in data["models"]:
        for profile in model["profiles"]:
            folder = site / Path(profile["manifest"]).parent
            for kind in ("factory", "ota"):
                shutil.copy2(folder / f"firmware.{kind}.bin", output / f'{profile["id"]}.{kind}.bin')
            shutil.copy2(folder / "build.json", output / f'{profile["id"]}.build.json')
    # Preserve package/include paths for users downloading the examples.
    shutil.make_archive(str(output / "yaml-examples"), "zip", site / "yaml")
    shutil.copy2(site / "catalog.json", output / "catalog.json")
    checksum = "\n".join(f"{sha256(p)}  {p.name}" for p in sorted(output.iterdir()))
    (output / "SHA256SUMS").write_text(checksum + "\n", encoding="utf-8")


if __name__ == "__main__":
    package()
