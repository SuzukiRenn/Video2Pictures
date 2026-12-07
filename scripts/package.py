import argparse
import os
import platform
import plistlib
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
NAME = "Video2Pictures"
MAC_PACKAGE_ID = "io.github.suzukirenn.video2pictures"


def find_iscc() -> Path | None:
    on_path = shutil.which("ISCC.exe")
    if on_path:
        return Path(on_path).resolve()
    for variable in ("ProgramFiles", "ProgramFiles(x86)"):
        if directory := os.environ.get(variable):
            for version in ("7", "6"):
                candidate = Path(directory) / f"Inno Setup {version}" / "ISCC.exe"
                if candidate.is_file():
                    return candidate
    return None


def build_windows_installer(iscc: Path, payload: Path, release: Path, version: str) -> Path:
    command = [str(iscc), f"/DAppVersion={version}", f"/DPayloadDir={payload}", f"/O{release}"]
    chinese = iscc.parent / "Languages" / "ChineseSimplified.isl"
    if chinese.is_file():
        command.append(f"/DChineseMessages={chinese}")
    subprocess.run([*command, str(ROOT / "packaging" / f"{NAME}.iss")], check=True)
    return release / f"{NAME}-windows-x64-setup.exe"


def build_mac_installer(app: Path, work: Path, output: Path, version: str, architecture: str) -> None:
    with TemporaryDirectory(prefix="installer-", dir=work) as temporary:
        staging = Path(temporary)
        payload = staging / "payload"
        payload.mkdir()
        subprocess.run(["/usr/bin/ditto", str(app), str(payload / app.name)], check=True)
        components_path = staging / "components.plist"
        subprocess.run(["/usr/bin/pkgbuild", "--analyze", "--root", str(payload), str(components_path)], check=True)
        components = plistlib.loads(components_path.read_bytes())
        app_component = next(component for component in components if component["RootRelativeBundlePath"] == app.name)
        app_component["BundleIsRelocatable"] = False
        app_component["BundleHasStrictIdentifier"] = True
        app_component["BundleOverwriteAction"] = "upgrade"
        components_path.write_bytes(plistlib.dumps(components))
        component_pkg = staging / f"{NAME}-component.pkg"
        subprocess.run([
            "/usr/bin/pkgbuild", "--root", str(payload), "--component-plist", str(components_path),
            "--install-location", "/Applications", "--identifier", MAC_PACKAGE_ID, "--version", version,
            str(component_pkg),
        ], check=True)
        requirements = staging / "requirements.plist"
        requirements.write_bytes(plistlib.dumps({"arch": [architecture]}))
        subprocess.run([
            "/usr/bin/productbuild", "--product", str(requirements), "--package", str(component_pkg),
            "--version", version, str(output),
        ], check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a native Video2Pictures ZIP and optionally an installer.")
    parser.add_argument("--dist-dir", type=Path, default=ROOT / "dist")
    parser.add_argument("--work-dir", type=Path, default=ROOT / "build")
    parser.add_argument("--release-dir", type=Path, default=ROOT / "release")
    parser.add_argument("--installer-version", metavar="VERSION", help="Also build an installer for this release.")
    parser.add_argument("--iscc", type=Path, help="Path to the Inno Setup compiler on Windows.")
    args = parser.parse_args()
    dist, work, release = (path.resolve() for path in (args.dist_dir, args.work_dir, args.release_dir))
    machine = platform.machine().lower()
    if sys.platform == "win32" and machine in {"x86_64", "amd64"}:
        target = "windows-x64"
    elif sys.platform == "darwin" and machine in {"arm64", "x86_64"}:
        target = "macos-arm64" if machine == "arm64" else "macos-x64"
    else:
        parser.error(f"Unsupported build host: {sys.platform} {machine}")

    version = args.installer_version
    if version is not None:
        version = version.removeprefix("v")
        if re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) is None:
            parser.error("--installer-version requires a version such as 1.2.0 or v1.2.0")
    iscc = None
    if version and sys.platform == "win32":
        iscc = args.iscc.resolve() if args.iscc else find_iscc()
        if iscc is None or not iscc.is_file():
            parser.error("Inno Setup 6.3+ or 7 is required. Pass its ISCC.exe with --iscc.")

    environment = os.environ.copy()
    if version:
        environment["VIDEO2PICTURES_BUILD_VERSION"] = version
    conda_libraries = Path(sys.base_prefix) / "Library" / "bin"
    if sys.platform == "win32" and conda_libraries.is_dir():
        environment["PATH"] = str(conda_libraries) + os.pathsep + environment.get("PATH", "")
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--distpath", str(dist), "--workpath", str(work), str(ROOT / f"{NAME}.spec"),
    ], cwd=ROOT, env=environment, check=True)

    release.mkdir(parents=True, exist_ok=True)
    basename = release / f"{NAME}-{target}"
    if sys.platform == "darwin":
        subprocess.run([
            "ditto", "-c", "-k", "--sequesterRsrc", "--keepParent",
            str(dist / f"{NAME}.app"), str(basename.with_suffix(".zip")),
        ], check=True)
    else:
        shutil.make_archive(str(basename), "zip", root_dir=dist, base_dir=NAME)
    print(basename.with_suffix(".zip"))
    if version:
        if iscc is not None:
            installer = build_windows_installer(iscc, dist / NAME, release, version)
        else:
            installer = basename.with_suffix(".pkg")
            build_mac_installer(dist / f"{NAME}.app", work, installer, version, machine)
        print(installer)


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    main()
