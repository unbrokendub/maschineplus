"""Simulate copying the release folder to a clean card and an existing backup."""
from pathlib import Path
import io
import shutil
import sys
import tempfile
import zipfile

from package_sd import BASE, DESTINATION, KNOWN, VERSION, make_archive, sha


def test(stock):
    raw = make_archive(stock)
    assert make_archive(stock) == raw
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        extracted = root / "unzipped"
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            wanted = {f"{VERSION}/{k}" for k in KNOWN}
            assert set(archive.namelist()) == wanted | {"SD-INSTALL.txt", "OFL.txt", "SHA256SUMS.txt"}
            assert all(member.external_attr >> 16 == 0o100644 for member in archive.infolist())
            archive.extractall(extracted)
        assert (extracted / "OFL.txt").read_bytes() == (BASE / "src/OFL.txt").read_bytes()
        manifest = (extracted / "SHA256SUMS.txt").read_text().splitlines()
        assert len(manifest) == len(KNOWN)
        assert {line[66:] for line in manifest} == wanted
        for line in manifest:
            digest, name = line.split("  ", 1)
            assert sha((extracted / name).read_bytes()) == digest
        card = root / "SD"
        custom = card / DESTINATION
        target = custom / VERSION
        for existing in (False, True):
            if existing:
                target.mkdir(parents=True)
                (target / "other-mod").write_bytes(b"keep")
                target.rename(root / "backup")
            shutil.copytree(extracted / VERSION, target)
            files = {str(f.relative_to(target)) for f in target.rglob("*") if f.is_file()}
            assert files == set(KNOWN)
            for name in files:
                assert sha((target / name).read_bytes()) in KNOWN[name]
            target.rename(root / f"theme-{existing}")
            if existing:
                (root / "backup").rename(target)
                assert (target / "other-mod").read_bytes() == b"keep"
            else:
                assert not any(custom.iterdir())
    print("Verified ZIP allowlist, hashes, SD copy and backup restore")


if __name__ == "__main__":
    test(Path(sys.argv[1]))
