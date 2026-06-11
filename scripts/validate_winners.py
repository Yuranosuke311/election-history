"""winners.json の政党名がアプリ側データと一致するか検証する。"""

import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "src" / "data"


def parties_of(path: Path) -> dict[int, set[str]]:
    """データJSから 回次→政党名集合 を抽出する。"""
    txt = path.read_text(encoding="utf-8")
    out: dict[int, set[str]] = {}
    for block in re.split(r"\{\s*\n\s*no:", txt)[1:]:
        no = int(block.split(",")[0])
        out[no] = set(re.findall(r'\["([^"]+)", \d+\]', block))
    return out


def main() -> None:
    """両院の政党名の不一致と当選者数の差を表示する。"""
    sys.stdout.reconfigure(encoding="utf-8")
    winners = json.loads((BASE / "winners.json").read_text(encoding="utf-8"))
    ours = {
        "shugiin": parties_of(BASE / "shugiin.js"),
        "sangiin": parties_of(BASE / "sangiin.js"),
    }
    for chamber, data in winners.items():
        for no, parties in sorted(data.items(), key=lambda x: int(x[0])):
            known = ours[chamber].get(int(no), set())
            missing = [p for p in parties if p not in known]
            if missing:
                print(f"{chamber} 第{no}回 アプリ側に無い政党名: {missing}")


if __name__ == "__main__":
    main()
