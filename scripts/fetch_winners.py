"""Wikipedia日本語版から国政選挙の全当選者名簿を取得する。

各選挙記事をMediaWiki API（action=parse）で1記事1リクエスト取得し、
「○○当選者」見出しの節に含まれる表を解析する。政党の判定は
節冒頭の凡例（政党名と背景色の対応）とセル背景色の照合による。

出力: src/data/winners.json
  { "shugiin": { "49": { "政党名": ["氏名（選挙区）", ...] } }, "sangiin": {...} }

ライセンス: 取得データはWikipedia日本語版由来（CC BY-SA 4.0）。
アプリ側で出典表記をすること。
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from bs4 import BeautifulSoup, Tag

API = "https://ja.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "election-history-app/0.1 (personal study project)"}
OUT_PATH = Path(__file__).resolve().parent.parent / "src" / "data" / "winners_raw.json"

SECTION_EXCLUDE = (
    "内訳",
    "数",
    "繰上",
    "繰り上げ",
    "初当選",
    "補欠",
    "記録",
    "談話",
    "注釈",
    "落選",
    "統計",
)
DISTRICT_RE = re.compile(r"^\d+区$")
HEX_RE = re.compile(r"background(?:-color)?\s*:\s*(#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3}))\b")
HEADING_SPLIT_RE = re.compile(r'(?=<div class="mw-heading)')


def api_get(params: dict, retries: int = 5) -> dict:
    """MediaWiki APIをGETで呼び出してJSONを返す。429は指数バックオフで再試行。

    Args:
        params: クエリパラメータ。
        retries: 再試行回数の上限。

    Returns:
        APIレスポンスの辞書。

    Raises:
        HTTPError: 再試行しても429が解消しない場合など。
    """
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json"})
    wait = 5.0
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req) as res:
                return json.load(res)
        except urllib.error.HTTPError as err:
            if err.code == 429 and attempt < retries - 1:
                print(f"  … 429 rate limit。{wait:.0f}秒待機")
                time.sleep(wait)
                wait *= 2
                continue
            raise
    raise RuntimeError("unreachable")


def norm_hex(color: str) -> str:
    """#9E9 のような3桁HEXを6桁小文字に正規化する。"""
    c = color.lower().lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return "#" + c


def cell_color(cell: Tag) -> str | None:
    """セルの背景色をstyle属性またはbgcolor属性から取得する。"""
    m = HEX_RE.search(cell.get("style", "") or "")
    if m:
        return norm_hex(m.group(1))
    bg = cell.get("bgcolor")
    if bg and re.fullmatch(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})", bg):
        return norm_hex(bg)
    return None


def parse_legend(soup: BeautifulSoup) -> dict[str, str]:
    """節冒頭の凡例から 背景色→政党名 の対応表を作る。"""
    legend: dict[str, str] = {}
    for span in soup.find_all("span", style=HEX_RE):
        m = HEX_RE.search(span.get("style", ""))
        text = span.get_text(strip=True).replace("\xa0", "")
        if m and text and len(text) <= 12:
            legend[norm_hex(m.group(1))] = text
    return legend


def to_rgb(hex6: str) -> tuple[int, int, int]:
    """#rrggbb をRGBタプルに変換する。"""
    c = hex6.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def match_party(legend: dict[str, str], color: str | None) -> str | None:
    """セル色に対応する政党を返す。完全一致がなければ近似色で照合する。

    記事によって凡例とセルで微妙に色が違う（#9E9 と #9F9 等）ため、
    各チャンネル差が0x40以内なら同色とみなす。
    """
    if color is None:
        return None
    if color in legend:
        return legend[color]
    cr, cg, cb = to_rgb(color)
    best: tuple[int, str] | None = None
    for lc, party in legend.items():
        lr, lg, lb = to_rgb(lc)
        diff = max(abs(cr - lr), abs(cg - lg), abs(cb - lb))
        if diff <= 0x40 and (best is None or diff < best[0]):
            best = (diff, party)
    return best[1] if best else None


def clean_name(title: str) -> str:
    """記事タイトルから曖昧さ回避の括弧を除いて人名にする。"""
    return re.sub(r"\s*\([^)]*\)\s*$", "", title).strip()


DISTRICT_FULL_RE = re.compile(r"^[一-龥]{2,5}第?\d+区")


def district_label(th: Tag) -> str | None:
    """「1区」「北海道第1区」等のthセルから「北海道1区」形式のラベルを得る。"""
    text = th.get_text(strip=True)
    if not (DISTRICT_RE.match(text) or DISTRICT_FULL_RE.match(text)):
        return None
    a = th.find("a")
    label = a["title"] if a and a.get("title") else text
    label = re.sub(r"\s*[\(（][^)）]*[\)）]\s*$", "", label)
    return label.replace("第", "")


PREF_RE = re.compile(r"^[一-龥]{1,4}[都道府県]$|・")


def expand_grid(table: Tag) -> list[list[Tag | None]]:
    """rowspan/colspanを展開してセルの格子を作る。"""
    grid: list[list[Tag | None]] = []
    for r, tr in enumerate(table.find_all("tr")):
        while len(grid) <= r:
            grid.append([])
        c = 0
        for cell in tr.find_all(["th", "td"], recursive=False):
            while c < len(grid[r]) and grid[r][c] is not None:
                c += 1
            rowspan = int(cell.get("rowspan", 1) or 1)
            colspan = int(cell.get("colspan", 1) or 1)
            for dr in range(rowspan):
                while len(grid) <= r + dr:
                    grid.append([])
                row = grid[r + dr]
                while len(row) < c + colspan:
                    row.append(None)
                for dc in range(colspan):
                    row[c + dc] = cell
            c += colspan
    return grid


def th_label(cell: Tag) -> str | None:
    """thセルから選挙区ラベル（「北海道1区」または都道府県名）を得る。"""
    label = district_label(cell)
    if label:
        return label
    text = cell.get_text(strip=True)
    if PREF_RE.search(text):
        return text
    return None


def find_district(grid: list[list[Tag | None]], r: int, c: int) -> str | None:
    """同じ行の左（衆院型）または同じ列の上（参院型）から選挙区名を探す。"""
    for cc in range(c - 1, -1, -1):
        cell = grid[r][cc]
        if cell is not None and cell.name == "th":
            label = th_label(cell)
            if label:
                return label
            break
    for rr in range(r - 1, -1, -1):
        cell = grid[rr][c] if c < len(grid[rr]) else None
        if cell is not None and cell.name == "th":
            label = th_label(cell)
            if label:
                return label
    return None


def parse_winner_chunk(chunk_html: str, pr_section: bool) -> dict[str, list[str]]:
    """当選者節のHTML断片から 政党名→当選者リスト を抽出する。

    Args:
        chunk_html: 見出しからその節の末尾までのHTML。
        pr_section: 比例区の節ならTrue（選挙区ラベルを「比例」にする）。

    Returns:
        政党名をキー、当選者表示文字列のリストを値とする辞書。
    """
    soup = BeautifulSoup(chunk_html, "html.parser")
    legend = parse_legend(soup)
    if not legend:
        return {}
    winners: dict[str, list[str]] = {}
    for table in soup.find_all("table", class_="wikitable"):
        grid = expand_grid(table)
        seen: set[int] = set()
        for r, row in enumerate(grid):
            for c, cell in enumerate(row):
                if cell is None or cell.name != "td" or id(cell) in seen:
                    continue
                seen.add(id(cell))
                color = cell_color(cell)
                party = match_party(legend, color)
                if not party:
                    continue
                a = cell.find("a")
                if not a or not a.get("title"):
                    continue
                name = clean_name(a["title"])
                if not name or "ブロック" in name or "選挙区" in name:
                    continue
                where = (
                    "比例" if pr_section else (find_district(grid, r, c) or "選挙区")
                )
                winners.setdefault(party, []).append(f"{name}（{where}）")
    return winners


def fetch_election(page: str) -> dict[str, list[str]]:
    """1つの選挙記事（1リクエスト）から全当選者を取得する。"""
    res = api_get({"action": "parse", "page": page, "prop": "text", "redirects": 1})
    if "error" in res:
        print(f"  ! ページなし: {page}")
        return {}
    html = res["parse"]["text"]["*"]
    merged: dict[str, list[str]] = {}
    for chunk in HEADING_SPLIT_RE.split(html):
        head_m = re.search(r"<h[23][^>]*>(.*?)</h[23]>", chunk[:600], re.S)
        if not head_m:
            continue
        heading = re.sub(r"<[^>]+>", "", head_m.group(1)).strip()
        wanted = "当選" in heading or "選出議員" in heading
        if not wanted or any(x in heading for x in SECTION_EXCLUDE):
            continue
        part = parse_winner_chunk(chunk, pr_section="比例" in heading)
        for party, names in part.items():
            merged.setdefault(party, []).extend(names)
    return merged


def main() -> None:
    """衆議院・参議院の指定範囲を取得して winners.json に保存する。"""
    sys.stdout.reconfigure(encoding="utf-8")
    out: dict[str, dict[str, dict[str, list[str]]]] = {"shugiin": {}, "sangiin": {}}
    if OUT_PATH.exists():
        out = json.loads(OUT_PATH.read_text(encoding="utf-8"))

    jobs = [("shugiin", f"第{n}回衆議院議員総選挙", n) for n in range(1, 52)] + [
        ("sangiin", f"第{n}回参議院議員通常選挙", n) for n in range(1, 28)
    ]
    for chamber, page, no in jobs:
        if str(no) in out.get(chamber, {}):
            print(f"{page}: 取得済みスキップ")
            continue
        data = fetch_election(page)
        total = sum(len(v) for v in data.values())
        print(f"{page}: {total}名 / {len(data)}政党")
        if data:
            out.setdefault(chamber, {})[str(no)] = data
            OUT_PATH.write_text(
                json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8"
            )
        time.sleep(2.0)

    print(f"保存: {OUT_PATH}")


if __name__ == "__main__":
    main()
