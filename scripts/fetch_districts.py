"""衆議院の小選挙区ページ289件から第50回・第51回の当選者を取得する。

各選挙区記事（例: 東京都第1区）の「選出議員」表は
  回次リンク | 年 | 当選者名 | 党派
の行構造になっており、政党名がテキストで得られる（色判定不要）。

選挙区名の一覧は winners_raw.json の第49回小選挙区ラベルから生成する
（第49回以降は289選挙区で区割り数が同じ）。

出力: winners_raw.json の shugiin["50"]["…"] / ["51"] に追記。
"""

from __future__ import annotations

import json
import re
import sys
import time

from bs4 import BeautifulSoup

from fetch_winners import OUT_PATH, api_get, clean_name, expand_grid

TARGET_ROUNDS = ("50",)


def district_pages() -> list[str]:
    """第48・49回の小選挙区ラベルからページ名一覧（東京都第1区 形式）を作る。"""
    raw = json.loads(OUT_PATH.read_text(encoding="utf-8"))
    labels: set[str] = set()
    for rnd in ("48", "49"):
        for names in raw["shugiin"].get(rnd, {}).values():
            for entry in names:
                m = re.search(r"（(.+?)(\d+)区）", entry)
                if m and "比例" not in m.group(1):
                    labels.add(f"{m.group(1)}第{m.group(2)}区")
    return sorted(labels)


PARTYISH_RE = re.compile(r"(党|の会|クラブ|連合|協会|同盟|連盟|新選組|無所属|諸派)$")


def parse_members_table(html: str, page: str) -> dict[str, tuple[str, str]]:
    """選出議員表から 回次→(当選者名, 党派) を抽出する。

    連続当選で氏名セルがrowspanにより前の行へ統合されているため、
    rowspan/colspanを展開した格子上で「回次セル→年セルを読み飛ばした
    次の非空セル＝氏名、その次＝党派」とみなす。
    """
    soup = BeautifulSoup(html, "html.parser")
    out: dict[str, tuple[str, str]] = {}
    for table in soup.find_all("table"):
        if "回衆議院議員総選挙" not in table.get_text():
            continue
        for row in expand_grid(table):
            texts = [(c.get_text(strip=True) if c is not None else "") for c in row]
            m = None
            for j, t in enumerate(texts):
                m = re.match(r"第(\d+)回衆議院議員総選挙", t)
                if m:
                    break
            if not m or m.group(1) not in TARGET_ROUNDS or "補欠" in " ".join(texts):
                continue
            k = j + 1
            rest = [
                (idx, t)
                for idx, t in enumerate(texts[k:], k)
                if t and not re.match(r"^\d{4}年", t)
            ]
            if len(rest) < 2:
                continue
            (kn, name), (kp, party) = rest[0], rest[1]
            # 列順がページにより逆のことがあるため、政党らしい方を党派とする
            if PARTYISH_RE.search(name) and not PARTYISH_RE.search(party):
                (kn, name), (kp, party) = (kp, party), (kn, name)
            nlink = row[kn].find("a") if row[kn] is not None else None
            if nlink and nlink.get("title"):
                name = clean_name(nlink["title"])
            plink = row[kp].find("a") if row[kp] is not None else None
            if plink and plink.get("title"):
                party = clean_name(plink["title"])
            name = re.sub(r"\[[^\]]*\]", "", name).strip()
            party = re.sub(r"\[[^\]]*\]", "", party).strip()
            if name and len(name) <= 12 and not PARTYISH_RE.search(name):
                out[m.group(1)] = (name, party or "無所属")
    return out


def main() -> None:
    """289選挙区を巡回し、第50回・第51回の小選挙区当選者を追記する。"""
    sys.stdout.reconfigure(encoding="utf-8")
    pages = district_pages()
    print(f"対象選挙区: {len(pages)}件")
    raw = json.loads(OUT_PATH.read_text(encoding="utf-8"))
    done_key = "_districts_done"
    done: set[str] = set(raw.get(done_key, []))
    for i, page in enumerate(pages):
        if page in done:
            continue
        res = api_get({"action": "parse", "page": page, "prop": "text", "redirects": 1})
        if "error" in res:
            print(f"  ! ページなし: {page}")
            done.add(page)
            continue
        found = parse_members_table(res["parse"]["text"]["*"], page)
        district = re.sub(r"第(\d+)区", r"\1区", page)
        for rnd, (name, party) in found.items():
            bucket = raw["shugiin"].setdefault(rnd, {})
            bucket.setdefault(party, []).append(f"{name}（{district}）")
        done.add(page)
        if (i + 1) % 20 == 0 or i == len(pages) - 1:
            raw[done_key] = sorted(done)
            OUT_PATH.write_text(
                json.dumps(raw, ensure_ascii=False, indent=1), encoding="utf-8"
            )
            print(f"  {i + 1}/{len(pages)} 保存済み（直近: {page} → {found}）")
        time.sleep(1.2)
    raw[done_key] = sorted(done)
    OUT_PATH.write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding="utf-8")
    print("完了")


if __name__ == "__main__":
    main()
