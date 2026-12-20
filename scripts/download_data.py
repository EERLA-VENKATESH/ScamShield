"""Download the UCI SMS Spam Collection (mirrored on GitHub) into data/raw/."""
import urllib.request
from pathlib import Path

URL = "https://raw.githubusercontent.com/justmarkham/pycon-2016-tutorial/master/data/sms.tsv"
OUT = Path(__file__).resolve().parent.parent / "data" / "raw" / "sms.tsv"


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(URL, OUT)
    n = sum(1 for _ in open(OUT, encoding="utf-8"))
    assert n == 5574, f"expected 5574 messages, got {n}"
    print(f"Saved {n} messages to {OUT}")


if __name__ == "__main__":
    main()
