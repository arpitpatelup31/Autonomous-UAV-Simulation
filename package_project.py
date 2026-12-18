"""Package application sources and selected simulation artifacts for review."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
files = [root / "README.md", *root.glob("*.py"), *root.glob("*.sh")]
files = [path for path in files if not path.is_symlink()]
for run in (root / "examples").iterdir():
    if (run/"verification.txt").is_file():
        for pattern in ("*.png", "*.csv", "*.txt", "model", "mav.parm", "mission.log"):
            files.extend(run.glob(pattern))
with ZipFile(root/"UAV-Interview.zip", "w", ZIP_DEFLATED) as out:
    for path in sorted(files):
        out.write(path, Path("UAV_Project") / path.relative_to(root))
with ZipFile(root/"UAV-Interview.zip") as archive:
    if archive.testzip():
        raise RuntimeError("Archive integrity check failed")
    print(len(archive.namelist()), "files verified")
