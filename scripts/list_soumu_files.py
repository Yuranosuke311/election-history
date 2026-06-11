"""総務省の選挙結果ページからExcel/CSVリンクを列挙する補助スクリプト。"""

import re
import sys
import urllib.request

URL = sys.argv[1] if len(sys.argv) > 1 else (
    "https://www.soumu.go.jp/senkyo/senkyo_s/data/shugiin50/index.html"
)


def main() -> None:
    """指定ページのxls/xlsx/csvリンクとラベルを表示する。"""
    sys.stdout.reconfigure(encoding="utf-8")
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req).read().decode("utf-8", "ignore")
    pat = re.compile(r'<a[^>]+href="([^"]+\.(?:xlsx?|csv))"[^>]*>(.*?)</a>', re.S)
    for m in pat.finditer(html):
        label = re.sub(r"<[^>]+>", "", m.group(2)).strip()
        print(label, "->", m.group(1))


if __name__ == "__main__":
    main()
