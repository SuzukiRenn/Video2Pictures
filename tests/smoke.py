import argparse
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from PIL import Image

from tests.fixtures import COLORS, VIDEO_SIZE, make_dicom, make_video


def extract_executable(archive: Path, work: Path) -> Path:
    if sys.platform == "darwin":
        subprocess.run(["ditto", "-x", "-k", str(archive), str(work)], check=True)
        return work / "Video2Pictures.app" / "Contents" / "MacOS" / "Video2Pictures"
    with ZipFile(archive) as package:
        package.extractall(work)
    return work / "Video2Pictures" / "Video2Pictures.exe"


def verify_application(executable: Path, work: Path) -> None:
    environment = os.environ.copy()
    for key in ("PYTHONHOME", "PYTHONPATH", "TCL_LIBRARY", "TK_LIBRARY", "DYLD_LIBRARY_PATH"):
        environment.pop(key, None)
    if sys.platform == "win32":
        system = Path(os.environ["SystemRoot"])
        environment["PATH"] = os.pathsep.join(map(str, (system / "System32", system)))
        resources = executable.parent / "_internal"
        tcl_tk_version = "8.6.15"
    else:
        environment["PATH"] = "/usr/bin:/bin:/usr/sbin:/sbin"
        resources = executable.parents[1] / "Resources"
        tcl_tk_version = "9.0.3"

    project_license = (Path(__file__).resolve().parents[1] / "LICENSE").read_bytes()
    if project_license.splitlines()[:3] != [b"MIT License", b"", b"Copyright (c) 2026 SuzukiRenn"]:
        raise AssertionError("Unexpected Video2Pictures project license in the repository")
    packaged_license = resources / "LICENSE"
    if not packaged_license.is_file() or packaged_license.read_bytes() != project_license:
        raise AssertionError("Missing or mismatched Video2Pictures project license in the package")

    notices = resources / "third-party"
    for document in (
        "README.md",
        "licenses/CPython-3.14.6/LICENSE",
        f"licenses/Tcl-Tk/tcl-{tcl_tk_version}.terms",
        f"licenses/Tcl-Tk/tk-{tcl_tk_version}.terms",
        "licenses/FFmpeg/COPYING.LGPLv3",
        "licenses/FFmpeg-dependencies/x264.txt",
        "licenses/FFmpeg-dependencies/x265.txt",
        "wheel-notices/av-17.0.1/LICENSE.txt",
        "wheel-notices/numpy-2.4.4/LICENSE.txt",
        "wheel-notices/Pillow-12.2.0/LICENSE",
        "wheel-notices/pydicom-3.0.2/LICENSE",
        "wheel-notices/PyInstaller-6.22.3/COPYING.txt",
    ):
        path = notices / document
        if not path.is_file() or path.stat().st_size < 200:
            raise AssertionError(f"Missing third-party notice: {document}")
    print("Project license and third-party notices verified")

    video = make_video(work / "合成视频.mkv")
    gray = np.full((2, 16, 16), 45, dtype=np.uint8)
    gray[1].fill(201)
    dicom = make_dicom(work / "合成影像.dcm", gray, jpeg=True)
    for source, expected, expected_size, value in (
        (video, len(COLORS), VIDEO_SIZE, COLORS[-1]),
        (dicom, 2, (16, 16), 201),
    ):
        output = work / (source.stem + "_结果")
        subprocess.run([str(executable), "--smoke-test", str(source), str(output)],
                       cwd=work, env=environment, timeout=45, check=True)
        names = sorted(path.name for path in output.iterdir())
        if names != [f"frame_{number:06d}.png" for number in range(1, expected + 1)]:
            raise AssertionError(f"Unexpected output names: {names}")
        with Image.open(output / names[-1]) as image:
            actual = (image.size, image.getpixel((5, 5)))
            if actual != (expected_size, value):
                raise AssertionError(f"Unexpected decoded image: {actual}")
        print(f"{source.suffix}: {expected} PNGs verified")


def main() -> None:
    parser = argparse.ArgumentParser(description="Smoke-test a portable ZIP or installed executable.")
    parser.add_argument("path", type=Path)
    parser.add_argument("--installed", action="store_true", help="Treat path as the installed executable.")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="Video2Pictures 验证 ") as directory:
        work = Path(directory)
        path = args.path.resolve()
        executable = path if args.installed else extract_executable(path, work)
        verify_application(executable, work)


if __name__ == "__main__":
    main()
