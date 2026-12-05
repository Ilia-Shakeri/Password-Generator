"""Build the Windows x64 executable and portable download."""

import argparse
import hashlib
from importlib.metadata import distribution, version
import os
from pathlib import Path
import re
import shutil
import subprocess
import sysconfig
import tempfile
from urllib.parse import urlsplit
from urllib.request import urlopen
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
APP_NAME = "Password Generator"
DOWNLOAD_NAME = "Password-Generator-Windows-x64"
PYTHON_VERSION = "3.14.10"
PYTHON_ZIP = f"python-{PYTHON_VERSION}-embed-amd64.zip"
PYTHON_SHA256 = "90905e64a840557d8c1bc4f5b74db3d7ee85e3ffb217611cac1c7813acea4159"


def sha256(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def install_runtime(runtime, work):
    cached = work / PYTHON_ZIP
    if not cached.exists() or sha256(cached) != PYTHON_SHA256:
        url = f"https://www.python.org/ftp/python/{PYTHON_VERSION}/{PYTHON_ZIP}"
        with urlopen(url, timeout=30) as response:
            archive_data = response.read()
        if hashlib.sha256(archive_data).hexdigest() != PYTHON_SHA256:
            raise RuntimeError("The downloaded Python runtime has the wrong checksum.")
        cached.write_bytes(archive_data)
    with ZipFile(cached) as archive:
        archive.extractall(runtime)
    paths = next(runtime.glob("python*._pth"))
    paths.write_text("python314.zip\n.\napp\npackages\n", encoding="ascii")

    packages = runtime / "packages"
    for name, module in (("PySide6-Essentials", "PySide6"), ("shiboken6", "shiboken6")):
        package = distribution(name).locate_file(module)
        shutil.copytree(package, packages / module, ignore=shutil.ignore_patterns("__pycache__"))
    app = runtime / "app"
    app.mkdir()
    for name in ("Password Generator.py", "password_generator.py", "password_generator_qt.py", "x11_clipboard.py"):
        shutil.copyfile(ROOT / name, app / name)


def write_notices(bundle, runtime):
    shutil.copyfile(ROOT / "LICENSE", bundle / "LICENSE.txt")
    licenses = bundle / "licenses"
    shutil.copytree(ROOT / "packaging" / "licenses", licenses)
    shutil.copyfile(runtime / "LICENSE.txt", licenses / "Python.txt")

    qt_version = version("PySide6-Essentials")
    (bundle / "Read Me.txt").write_text(
        "Extract the whole ZIP. Open Password Generator.exe.\n"
        "Keep the _internal folder beside the executable.\n"
        "The bundle includes Python and Qt.\n"
        "The app uses the MIT License in LICENSE.txt.\n"
        "See Third Party Notices.txt for bundled libraries and their source.\n",
        encoding="utf-8",
    )
    (bundle / "Third Party Notices.txt").write_text(
        f"This app uses Qt, PySide6 Essentials, and Shiboken6 {qt_version} under LGPL v3.\n"
        "The Qt libraries are separate DLLs in _internal/packages. Compatible builds can replace those DLLs.\n"
        "The licenses folder includes the LGPL v3 and GPL v3 texts.\n"
        f"Qt source https://download.qt.io/archive/qt/{'.'.join(qt_version.split('.')[:2])}/{qt_version}/submodules/\n"
        f"PySide6 and Shiboken6 source https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v{qt_version}\n"
        "Qt third-party notices https://doc.qt.io/qt-6/licenses-used-in-qt.html\n"
        "PySide6 third-party notices https://doc.qt.io/qtforpython-6/licenses.html\n"
        f"Python {PYTHON_VERSION} source https://github.com/python/cpython/tree/v{PYTHON_VERSION}\n",
        encoding="utf-8",
    )


def read_options():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default="0.0.0", help="Windows product version as MAJOR.MINOR.PATCH")
    parser.add_argument("--certificate-thumbprint", metavar="HEX", help="Code signing certificate in CurrentUser\\My")
    parser.add_argument("--timestamp-url", metavar="URL", help="RFC 3161 timestamp server")
    options = parser.parse_args()
    if not re.fullmatch(r"(?:0|[1-9][0-9]{0,4})(?:\.(?:0|[1-9][0-9]{0,4})){2}", options.version):
        parser.error("Use a numeric version like 1.2.3.")
    if any(int(part) > 65534 for part in options.version.split(".")):
        parser.error("Each version part must be 65534 or less.")
    if bool(options.certificate_thumbprint) != bool(options.timestamp_url):
        parser.error("Provide both --certificate-thumbprint and --timestamp-url to sign the launcher.")
    if options.certificate_thumbprint:
        if not re.fullmatch(r"[a-fA-F0-9]{40}", options.certificate_thumbprint):
            parser.error("The certificate thumbprint must contain 40 hexadecimal characters.")
        try:
            timestamp = urlsplit(options.timestamp_url)
            valid_timestamp_url = timestamp.scheme in {"http", "https"} and timestamp.hostname
        except ValueError:
            valid_timestamp_url = False
        if not valid_timestamp_url:
            parser.error("The timestamp server must be an HTTP or HTTPS URL.")
    return options


def main():
    options = read_options()
    if sysconfig.get_platform() != "win-amd64":
        raise SystemExit("Run the bundle build with x64 Python on Windows.")
    compiler = Path(os.environ["SystemRoot"]) / "Microsoft.NET" / "Framework64" / "v4.0.30319" / "csc.exe"
    if not compiler.is_file():
        raise SystemExit("The Windows .NET Framework C# compiler is missing.")
    signtool = None
    if options.certificate_thumbprint:
        signtool = shutil.which("signtool.exe")
        if signtool is None:
            raise SystemExit("Put the Windows SDK SignTool on PATH before signing.")

    work = ROOT / "build" / "windows"
    dist = ROOT / "dist"
    bundle = dist / APP_NAME
    archive = dist / f"{DOWNLOAD_NAME}.zip"
    checksum = archive.with_suffix(".zip.sha256")
    for target in (work, dist, bundle, archive, checksum, work / PYTHON_ZIP):
        if not target.resolve().is_relative_to(ROOT):
            raise SystemExit(f"Build path leaves the project folder: {target}")
    work.mkdir(parents=True, exist_ok=True)
    dist.mkdir(exist_ok=True)

    with tempfile.TemporaryDirectory(dir=work) as folder:
        stage = Path(folder)
        app = stage / APP_NAME
        runtime = app / "_internal"
        launcher = app / f"{APP_NAME}.exe"
        windows_version = f"{options.version}.0"
        version_source = stage / "WindowsLauncherVersion.cs"
        version_source.write_text(
            "using System.Reflection;\n"
            f'[assembly: AssemblyFileVersion("{windows_version}")]\n'
            f'[assembly: AssemblyInformationalVersion("{windows_version}")]\n',
            encoding="ascii",
        )
        install_runtime(runtime, work)
        subprocess.run([
            str(compiler), "/nologo", "/target:winexe", "/platform:x64", "/optimize+",
            "/reference:System.Windows.Forms.dll", f"/out:{launcher}",
            str(ROOT / "packaging" / "WindowsLauncher.cs"), str(version_source),
        ], cwd=ROOT, check=True)
        if signtool is not None:
            subprocess.run([
                signtool, "sign", "/sha1", options.certificate_thumbprint, "/fd", "SHA256",
                "/tr", options.timestamp_url, "/td", "SHA256", str(launcher),
            ], check=True)
            subprocess.run([signtool, "verify", "/pa", "/tw", "/v", str(launcher)], check=True)
        write_notices(app, runtime)

        zipped = Path(shutil.make_archive(str(stage / DOWNLOAD_NAME), "zip", stage, APP_NAME))
        digest = sha256(zipped)
        if bundle.exists():
            shutil.rmtree(bundle)
        app.rename(bundle)
        zipped.replace(archive)
        checksum.write_text(f"{digest}  {archive.name}\n", encoding="ascii")
    print(bundle / f"{APP_NAME}.exe")
    print(archive)
    print(f"SHA-256 {digest}")


if __name__ == "__main__":
    main()
