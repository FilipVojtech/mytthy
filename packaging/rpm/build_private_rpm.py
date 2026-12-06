#!/usr/bin/env python3
"""Build a private Fedora 45 RPM; preserve the exact executable in the payload."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tarfile
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[2]
TARGET = "x86_64-unknown-linux-gnu"


def run(*args, **kwargs):
    return subprocess.run(args, check=True, text=True, **kwargs)


def output(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def licenses(metadata, destination):
    ids = {node["id"] for node in metadata["resolve"]["nodes"]}
    packages = sorted((p for p in metadata["packages"] if p["id"] in ids and p["name"] != "mytthy"),
                      key=lambda p: (p["name"], p["version"]))
    iced = next(p for p in packages if p["name"] == "iced")
    entries = []
    for package in packages:
        source = Path(package["manifest_path"]).parent
        texts = sorted(p for p in source.iterdir() if p.is_file() and
                       p.name.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE")))
        inherited = False
        if not texts and package["repository"] == iced["repository"] and package["license"] == iced["license"]:
            texts = [Path(iced["manifest_path"]).parent / "LICENSE"]
            inherited = True
        if not texts:
            raise RuntimeError(f"No license texts found for {package['name']}; review before packaging")
        name = f"{package['name']}-{package['version']}"
        dest = destination / name
        dest.mkdir(parents=True)
        for text in texts:
            shutil.copyfile(text, dest / text.name)
        entries.append({"name": package["name"], "version": package["version"],
                        "license": package["license"], "repository": package["repository"],
                        "texts": [f"{name}/{p.name}" for p in texts],
                        "iced_workspace_license": inherited})
    (destination / "inventory.json").write_text(json.dumps(entries, indent=2) + "\n")
    return len(entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist/private")
    parser.add_argument("--binary", type=Path,
                        help="Package an existing binary provisionally; its source provenance is not asserted")
    parser.add_argument("--rpmbuild", default=os.environ.get("RPMBUILD", "rpmbuild"))
    parser.add_argument("--rpm-helper-dir", type=Path,
                        help="Optional extracted rpm-build usr/lib/rpm directory for isolated builders")
    args = parser.parse_args()
    os_info = platform.freedesktop_os_release()
    if platform.machine() != "x86_64" or os_info.get("ID") != "fedora" or os_info.get("VERSION_ID") != "45":
        parser.error("Only a native Fedora 45 x86_64 build is currently supported")
    version = tomllib.loads((ROOT / "Cargo.toml").read_text())["package"]["version"]
    if version != "0.1.0":
        parser.error("Update the RPM spec and preview policy before changing the version")
    revision = output("git", "rev-parse", "HEAD")
    dirty = bool(output("git", "status", "--porcelain"))
    epoch = int(os.environ.get("SOURCE_DATE_EPOCH", output("git", "show", "-s", "--format=%ct", "HEAD")))
    env = os.environ | {"SOURCE_DATE_EPOCH": str(epoch)}
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.binary:
        binary = args.binary.resolve()
    else:
        run("cargo", "build", "--locked", "--release", "--no-default-features", "--features", "iced-frontend",
            "--bin", "mytthy", cwd=ROOT, env=env)
        target = Path(os.environ.get("CARGO_TARGET_DIR", ROOT / "target"))
        binary = target.resolve() / "release/mytthy"
    if not binary.is_file():
        parser.error(f"Release executable not found: {binary}")
    metadata = json.loads(output("cargo", "metadata", "--offline", "--locked", "--format-version", "1",
                                 "--no-default-features", "--features", "iced-frontend", "--filter-platform", TARGET))
    names = {p["name"] for p in metadata["packages"] if p["id"] in {n["id"] for n in metadata["resolve"]["nodes"]}}
    forbidden = names & {"gtk4", "vte4", "x11-dl", "x11rb", "wgpu"}
    if forbidden:
        raise RuntimeError(f"Unexpected default dependencies: {sorted(forbidden)}")
    features = output("cargo", "tree", "--offline", "--locked", "--no-default-features", "--features", "iced-frontend", "-e", "features")
    if 'winit feature "x11"' in features:
        raise RuntimeError("Unexpected winit X11 feature")
    needed = output("readelf", "-d", str(binary))
    if any(name in needed.lower() for name in ("libx11", "libgtk", "libvte", "libvulkan")):
        raise RuntimeError("Unexpected native dependency in release executable")
    with tempfile.TemporaryDirectory(prefix="mytthy-rpm-") as temporary:
        work = Path(temporary)
        payload = work / f"mytthy-{version}"
        payload.mkdir()
        for name in ("mytthy.desktop", "mytthy.svg", "PRIVATE-CANDIDATE.txt"):
            shutil.copyfile(ROOT / "packaging/rpm" / name, payload / name)
        shutil.copyfile(ROOT / "README.md", payload / "README.md")
        shutil.copyfile(ROOT / "LICENSE", payload / "LICENSE")
        shutil.copyfile(binary, payload / "mytthy")
        (payload / "mytthy").chmod(0o755)
        count = licenses(metadata, payload / "third-party")
        dependency_expressions = sorted({p["license"].replace("/", " OR ") for p in metadata["packages"]
                                         if p["id"] in {n["id"] for n in metadata["resolve"]["nodes"]}})
        bundled_licenses = " AND ".join(f"({expr})" for expr in dependency_expressions)
        manifest = {"version": version, "channel": "private-preview", "project_license": "MIT",
                    "signed": False, "source_revision": revision, "source_dirty": dirty,
                    "binary_origin": "externally-supplied-unverified" if args.binary else "locked-cargo-build",
                    "binary_sha256": sha256(binary), "cargo_lock_sha256": sha256(ROOT / "Cargo.lock"),
                    "target": TARGET, "supported_environment": "Fedora 45 KDE Plasma Wayland x86_64",
                    "source_date_epoch": epoch, "dependency_inventory_count": count,
                    "rustc": output("rustc", "--version"), "cargo": output("cargo", "--version"),
                    "build_features": "--no-default-features --features iced-frontend --bin mytthy",
                    "release_verification": "pending; see MYT-014/015/016/018"}
        (payload / "build-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        top = work / "rpmbuild"
        for name in ("SOURCES", "SPECS", "BUILD", "BUILDROOT", "RPMS", "SRPMS"):
            (top / name).mkdir(parents=True)
        archive = top / "SOURCES" / f"mytthy-{version}.tar.gz"
        # gzip mtime and archive ownership/order are fixed for repeatable packaging.
        import gzip
        with archive.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=epoch) as zipped:
            with tarfile.open(fileobj=zipped, mode="w") as tar:
                for path in [payload] + sorted(payload.rglob("*")):
                    info = tar.gettarinfo(str(path), arcname=str(path.relative_to(work)))
                    info.uid = info.gid = 0
                    info.uname = info.gname = "root"
                    info.mtime = epoch
                    if path.is_file():
                        with path.open("rb") as data:
                            tar.addfile(info, data)
                    else:
                        tar.addfile(info)
        command = [args.rpmbuild, "-bb", "--define", f"_topdir {top}",
                   "--define", "_buildhost reproducible.local", "--define", "dist .fc45",
                   "--define", "use_source_date_epoch_as_buildtime 1",
                   "--define", "clamp_mtime_to_source_date_epoch 1",
                   "--define", f"bundled_licenses {bundled_licenses}"]
        if args.rpm_helper_dir:
            helper = args.rpm_helper_dir.resolve()
            command += ["--define", f"_fileattrsdir {helper}/fileattrs",
                        "--define", f"_rpmconfigdir {helper}",
                        "--define", f"__arch_install_post {helper}/check-buildroot",
                        "--define", f"__rpmuncompress {helper.parent.parent / 'bin/rpmuncompress'}"]
                    # RPM loads file-attribute macros during startup, before --define.
            for attribute in sorted((helper / "fileattrs").glob("*.attr")):
                command += ["--load", str(attribute)]
        command.append(str(ROOT / "packaging/rpm/mytthy.spec"))
        run(*command, cwd=ROOT, env=env)
        rpms = list((top / "RPMS").rglob("*.rpm"))
        if len(rpms) != 1:
            raise RuntimeError(f"Expected one binary RPM, found {len(rpms)}")
        result = args.output / rpms[0].name
        shutil.copyfile(rpms[0], result)
        (args.output / "build-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        # Avoid embedding private checkout paths in the durable audit.
        (args.output / "features.txt").write_text(features.replace(str(ROOT), "<checkout>") + "\n")
        (args.output / "elf-dynamic.txt").write_text(needed + "\n")
        requires = output("rpm", "-qp", "--requires", str(result))
        if "libc.so.6" not in requires or "libgcc_s.so.1" not in requires:
            raise RuntimeError("RPM ELF dependency generation failed; refusing incomplete package")
        (args.output / "requires.txt").write_text(requires + "\n")
        (args.output / "SHA256SUMS").write_text(f"{sha256(result)}  {result.name}\n")
        print(result)


if __name__ == "__main__":
    main()
