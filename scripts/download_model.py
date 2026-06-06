from pathlib import Path
import urllib.request
import gzip
import shutil

URL = "https://dl.fbaipublicfiles.com/fasttext/vectors-crawl/cc.en.300.bin.gz"
OUT_DIR = Path("models")
OUT_DIR.mkdir(exist_ok=True)

gz_path = OUT_DIR / "cc.en.300.bin.gz"
bin_path = OUT_DIR / "cc.en.300.bin"

if not bin_path.exists():
    urllib.request.urlretrieve(URL, gz_path)

    with gzip.open(gz_path, "rb") as f_in:
        with open(bin_path, "wb") as f_out:
            shutil.copyfileobj(f_in, f_out)

    gz_path.unlink()
