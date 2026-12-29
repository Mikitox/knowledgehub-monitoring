"""Package only the public application source and dependency manifest."""
from pathlib import Path
import sys
import zipfile

FILES = ("app.py","storage.py","wsgi.py","requirements.txt")


def build(source, target):
    """Refuse to replace an archive or include a symlink."""
    if any((source/name).is_symlink() or not (source/name).is_file() for name in FILES):
        raise ValueError("An application file is missing or is a symlink.")
    target.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for name in FILES:
            z.write(source/name,name)
    with zipfile.ZipFile(target) as z:
        if z.testzip() or tuple(z.namelist()) != FILES:
            raise RuntimeError("Release verification failed")
        print("BUILD "+target.name+"  |  "+", ".join(z.namelist()))


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    build(root, Path(sys.argv[1]) if len(sys.argv)>1 else root/"release"/"knowledgehub-api.zip")
