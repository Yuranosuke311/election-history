"""衆50回の不良エントリ（人名キー等）を除去し、欠落選挙区を再クロール対象に戻す。"""

import json
import re
import sys

from fetch_districts import PARTYISH_RE, district_pages
from fetch_winners import OUT_PATH


def main() -> None:
    """winners_raw.json の衆50回を修復し、欠落分を _districts_done から外す。"""
    sys.stdout.reconfigure(encoding="utf-8")
    raw = json.loads(OUT_PATH.read_text(encoding="utf-8"))
    r50 = raw["shugiin"]["50"]

    # 政党名らしくないキー（誤って人名が党派になったもの）を削除
    bad_keys = [k for k in r50 if not PARTYISH_RE.search(k) and k not in ("非推薦",)]
    for k in bad_keys:
        print("不良キー削除:", k, r50[k])
        del r50[k]

    # 収録済み選挙区を集計し、欠落分を特定
    present: set[str] = set()
    for names in r50.values():
        for entry in names:
            m = re.search(r"（(.+?)(\d+)区）", entry)
            if m and "比例" not in m.group(1):
                present.add(f"{m.group(1)}第{m.group(2)}区")
    expected = set(district_pages())
    missing = sorted(expected - present)
    print(f"欠落選挙区 {len(missing)}件: {missing}")

    done = set(raw.get("_districts_done", []))
    raw["_districts_done"] = sorted(done - set(missing))
    OUT_PATH.write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding="utf-8")
    print("修復保存完了")


if __name__ == "__main__":
    main()
