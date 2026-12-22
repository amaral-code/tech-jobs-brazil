"""One command: download, convert, query, study and dashboard."""

from analysis import run as study
from dashboard import build
from extract import download, lake

if __name__ == "__main__":
    download.main()
    lake.main()
    study.main()
    build.main()
