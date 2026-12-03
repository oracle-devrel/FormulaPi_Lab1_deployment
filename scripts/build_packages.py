#!/usr/bin/env python3
"""Build deterministic, self-contained lab downloads from reviewed source files."""
import argparse
import gzip
import io
from pathlib import Path
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TF = ROOT / "l1deploy/terraform/f1-simulator-tf"
EXCLUDED = {".git", ".terraform", "__pycache__", "dev", "dist", "log", "Wallet", ".local"}

def sources(directory):
    for p in sorted(directory.rglob("*"), key=lambda p: p.relative_to(directory).as_posix()):
        relative = p.relative_to(directory)
        if not p.is_file() or any(part in EXCLUDED for part in relative.parts):
            continue
        if p.name in {"f1store.yaml", "f1env.sh", "id_rsa", "build.info"} or p.suffix in {".pyc", ".zip", ".log", ".tfvars", ".pem", ".sso", ".p12"}:
            continue
        data = p.read_bytes()
        if p.suffix in {".tf", ".yaml", ".yml", ".sh", ".sql", ".py", ".hcl", ".example", ".template", ".xml", ".css", ".apx", ".json"}:
            data = data.replace(b"\r\n", b"\n")
        yield relative.as_posix(), data

def tar_bytes(files):
    out = io.BytesIO()
    with gzip.GzipFile(fileobj=out, mode="wb", mtime=0, filename="") as gz:
        with tarfile.open(fileobj=gz, mode="w") as archive:
            for name, content in files:
                info = tarfile.TarInfo(name)
                info.size = len(content)
                info.mode = 0o755 if name.endswith(".sh") else 0o644
                info.mtime = 0
                archive.addfile(info, io.BytesIO(content))
    return out.getvalue()

def zip_bytes(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in sorted(files):
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            archive.writestr(info, content)
    return out.getvalue()

def packages():
    files = []
    for name, data in sources(TF):
        if name.startswith("assets/"):
            continue
        # Explicit allowlist excludes operator files even if placed beside main.tf.
        if name.endswith((".tf", ".yaml", ".sh")) or name in {".terraform.lock.hcl", "terraform.tfvars.example", "LICENSE"}:
            files.append((name, data))
    files.extend(("assets/cloud/" + n, b) for n, b in sources(ROOT / "l1deploy/scripts/cloud") if n.startswith(("bin/", "model/")))
    files.append(("assets/ingestion.tar.gz", tar_bytes((n, b) for n, b in sources(ROOT / "l2dataingest/scripts") if not n.endswith((".glb", ".usdz")))))
    return {
        ROOT / "l1deploy/terraform/f1-simulator-tf.zip": zip_bytes(files),
        ROOT / "l3apex/files/APEXapps.zip": zip_bytes(sources(ROOT / "l3apex/apexlang")),
    }, files

def archive_contents(content):
    # zlib output can differ between Windows and Oracle Linux. Compare the
    # packaged content, including decompressed nested tar bytes, across hosts.
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        result = {}
        for name in archive.namelist():
            data = archive.read(name)
            result[name] = gzip.decompress(data) if name.endswith(".tar.gz") else data
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail when committed downloads are stale")
    args = parser.parse_args()
    artifacts, files = packages()
    for path, content in artifacts.items():
        if args.check:
            if not path.exists() or archive_contents(path.read_bytes()) != archive_contents(content):
                raise SystemExit(f"Stale package: {path.relative_to(ROOT)}; run python scripts/build_packages.py")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        print(f"{'Checked' if args.check else 'Built'} {path.relative_to(ROOT)}")
    # Materialize the same assets for local Terraform runs (ignored by git).
    if not args.check:
        for name, content in files:
            if name.startswith("assets/"):
                p = TF / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(content)

if __name__ == "__main__":
    main()
