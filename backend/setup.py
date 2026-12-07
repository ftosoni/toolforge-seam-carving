"""Build the seam-carving C++ binary while pip installs this package.

On Toolforge the compiler exists only in the build image, not in the runtime
image, so the binary must be compiled during `pip install -r requirements.txt`
and shipped inside the virtual environment. On Linux libstdc++, libgcc and the
OpenMP runtime (libgomp) are linked statically, so the runtime image only needs
glibc. A fully static binary is not used: CMake's FindOpenMP fails with -static.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py
from setuptools.dist import Distribution

SOURCE_DIR = Path(__file__).resolve().parent.parent / "seam-carving"


def cmake_build(build_dir, extra_args):
    subprocess.run(
        ["cmake", "-S", str(SOURCE_DIR), "-B", str(build_dir),
         "-DCMAKE_BUILD_TYPE=Release", "-DBUILD_TESTS=OFF", *extra_args],
        check=True,
    )
    subprocess.run(
        ["cmake", "--build", str(build_dir), "--config", "Release",
         "--target", "seam_carving", "--parallel"],
        check=True,
    )
    for candidate in ("seam_carving", "seam_carving.exe",
                      "Release/seam_carving.exe"):
        exe = build_dir / candidate
        if exe.is_file():
            return exe
    raise RuntimeError(f"seam_carving binary not found in {build_dir}")


def static_args():
    cxx = os.environ.get("CXX", "g++")
    libgomp = subprocess.run([cxx, "-print-file-name=libgomp.a"], check=True,
                             capture_output=True, text=True).stdout.strip()
    if not os.path.isabs(libgomp):
        raise RuntimeError("static libgomp.a not found")
    return ["-DCMAKE_EXE_LINKER_FLAGS=-static-libstdc++ -static-libgcc",
            f"-DOpenMP_gomp_LIBRARY={libgomp}"]


class BuildWithBinary(build_py):
    def run(self):
        super().run()
        if not (SOURCE_DIR / "CMakeLists.txt").is_file():
            raise RuntimeError(
                f"{SOURCE_DIR} is empty: the seam-carving git submodule was not "
                "checked out (git submodule update --init)."
            )
        with tempfile.TemporaryDirectory() as tmp:
            exe = None
            if sys.platform.startswith("linux"):
                try:
                    exe = cmake_build(Path(tmp) / "static", static_args())
                except (OSError, subprocess.CalledProcessError, RuntimeError) as err:
                    print(f"Static build failed ({err}); retrying with a "
                          "dynamically linked binary.", file=sys.stderr)
            if exe is None:
                exe = cmake_build(Path(tmp) / "dynamic", [])
            dest = Path(self.build_lib) / "seam_carving_bin" / exe.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(exe, dest)
            dest.chmod(0o755)


class BinaryDistribution(Distribution):
    """Mark the wheel as platform specific: it contains a native binary."""

    def has_ext_modules(self):
        return True


setup(cmdclass={"build_py": BuildWithBinary}, distclass=BinaryDistribution)
