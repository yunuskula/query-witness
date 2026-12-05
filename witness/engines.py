"""Materialize a SQLite shell from a checksum-locked release archive."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

LOCK = json.loads(Path(__file__).with_name("releases.json").read_text())
FLAGS = ["-O0", "-DSQLITE_ENABLE_FTS5", "-DSQLITE_SHELL_IS_UTF8=1",
         "-DSQLITE_OMIT_LOAD_EXTENSION"]
CACHE = Path(".cache")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def compiler():
    chosen = os.environ.get("CC")
    name = chosen or next((c for c in ("cc", "clang", "zig", "gcc") if shutil.which(c)), None)
    if not name:
        raise RuntimeError("Install a C compiler or set CC to the path of clang, gcc or zig.")
    return [name, "cc"] if Path(name).stem.lower() == "zig" else [name]


def prepare(version, cache=CACHE, offline=False):
    release = LOCK[version]
    archive_name = release["url"].rsplit("/", 1)[-1]
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / archive_name
    host = f"{sys.platform}-{platform.machine()}"
    # Invalidate built shells when the sources or recipe change.
    recipe = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]
    target = cache / f"{host}-{version}-{recipe}"
    binary = target / ("sqlite3.exe" if os.name == "nt" else "sqlite3")
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        work = Path(tmp)
        if not archive.is_file():
            if offline:
                raise RuntimeError(f"Missing offline archive: {archive}")
            download = work / archive_name
            with urllib.request.urlopen(release["url"], timeout=60) as src, download.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            if digest(download) != release["sha256"]:
                raise ValueError(f"Checksum mismatch for downloaded {archive_name}")
            os.replace(download, archive)
        if digest(archive) != release["sha256"]:
            raise ValueError(f"Checksum mismatch: remove {archive} and retry")
        if binary.is_file():
            return binary.resolve()
        prefix = archive.stem + "/"
        with zipfile.ZipFile(archive) as zipped:
            for name in ("shell.c", "sqlite3.c", "sqlite3.h", "sqlite3ext.h"):
                with zipped.open(prefix + name) as src, (work / name).open("wb") as dst:
                    shutil.copyfileobj(src, dst)
        libs = ["-lm"]
        if sys.platform.startswith("linux"):
            libs += ["-ldl", "-lpthread"]
        cmd = compiler() + FLAGS + ["shell.c", "sqlite3.c", "-o", binary.name] + libs
        print(f"Building SQLite {version} ...", file=sys.stderr, flush=True)
        subprocess.run(cmd, cwd=work, check=True, timeout=600)
        target.mkdir(exist_ok=True)
        os.replace(work / binary.name, binary)
    return binary.resolve()
