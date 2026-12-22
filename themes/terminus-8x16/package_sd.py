"""Build and check a versioned SD release from the validated stock inputs."""
import argparse
import io
from pathlib import Path
import re
import zipfile

from deploy import BASE, INPUTS, KNOWN, assemble, sha

VERSION = "3.7.3"
DESTINATION = Path("Native Instruments/Maschine Resources/Custom")


def make_archive(stock):
    payload = assemble(b"".join((stock / name).read_bytes() for name in INPUTS))
    entries = {}
    for name in sorted(KNOWN):
        if not name.startswith(("Scripts/", "pictures/", "stylesheets/")):
            raise ValueError(f"Unexpected override path {name}")
        entries[f"{VERSION}/{name}"] = payload[name]
    entries["SD-INSTALL.txt"] = (BASE / "SD-INSTALL.txt").read_bytes()
    entries["OFL.txt"] = (BASE / "src/OFL.txt").read_bytes()
    entries["SHA256SUMS.txt"] = "".join(
        f"{sha(data)}  {name}\n" for name, data in entries.items() if name.startswith(VERSION + "/")
    ).encode("ascii")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for name, data in entries.items():
            info = zipfile.ZipInfo(name, (2026, 12, 22, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(buf) as archive:
        if archive.namelist() != list(entries) or archive.testzip() is not None:
            raise ValueError("Unexpected ZIP contents or CRC failure")
        for name, data in entries.items():
            if archive.read(name) != data:
                raise ValueError(f"ZIP round trip failed for {name}")
    return buf.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", type=Path, required=True)
    parser.add_argument("--version", required=True, help="Theme version, e.g. 1.0.0")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", args.version):
        parser.error("Use a three-part numeric version")
    data = make_archive(args.stock)
    target = BASE / "state" / "releases" / f"Terminus-8x16-v{args.version}-MaschinePlus-{VERSION}.zip"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    checksum = f"{sha(data)}  {target.name}\n"
    target.with_suffix(".zip.sha256").write_text(checksum, encoding="ascii")
    print(f"Verified {len(KNOWN)} SD files for {DESTINATION / VERSION}")
    print(checksum, end="")


if __name__ == "__main__":
    main()
