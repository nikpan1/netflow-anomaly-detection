"""Pakuj wyłącznie rozwiązanie. Opcja --check porównuje gotowy ZIP z repozytorium."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "NetFlow_Nikodem_Panknin.zip"
FILES = (
    "README.md",
    "requirements.txt",
    "detector_notebook.ipynb",
    "model.pkl",
    "netflow.py",
    "detector.py",
    "evaluation.py",
    "series.py",
    "report/RAPORT.md",
    "report/pomiary.json",
    "report/algorytm.svg",
    "report/hourly.svg",
    "report/rp1-flow.svg",
)


def verify(path):
    with ZipFile(path) as archive:
        if sorted(archive.namelist()) != sorted(FILES):
            raise SystemExit("Lista plików w ZIP różni się od listy wydania.")
        for name in FILES:
            if archive.read(name) != (ROOT / name).read_bytes():
                raise SystemExit(f"Zawartość {name} różni się od wersji w ZIP.")


def build():
    with TemporaryDirectory(dir=ROOT) as folder:
        candidate = Path(folder) / ARCHIVE.name
        with ZipFile(candidate, "w") as archive:
            for name in FILES:
                # Stałe metadane zapewniają powtarzalność niezależnie od daty klonowania.
                entry = ZipInfo(name)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, (ROOT / name).read_bytes(), ZIP_DEFLATED, 9)
        verify(candidate)
        candidate.replace(ARCHIVE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="sprawdź ZIP bez zapisywania")
    if parser.parse_args().check:
        verify(ARCHIVE)
    else:
        build()
    print(f"{ARCHIVE.name} · {len(FILES)} plików zgodnych z projektem")
