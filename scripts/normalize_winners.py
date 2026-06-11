"""winners.json の政党名をアプリ側データの表記に正規化する。

- 略称・別表記をアプリの正式表記へ変換（自民党→自由民主党 等）
- 脚注記号（[注 1]等）を除去
- アプリの結果データに無い小政党は「諸派」へ統合し、氏名に党名を付記
- 「無所属 (○○籍)」は「無所属」へ統合
"""

import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "src" / "data"

# 別表記 → 候補リスト（その選挙の結果データに存在するものを採用する）。
# 同名政党が時代によって別物（1950年代の自由党と小沢自由党等）のための仕組み。
ALIASES: dict[str, list[str]] = {
    "自民党": ["自由民主党"],
    "共産党": ["日本共産党"],
    "社民党": ["社会民主党"],
    "社会党": ["日本社会党"],
    "維新の会": ["日本維新の会"],
    "おおさか維新の会": ["日本維新の会"],
    "日本未来の党": ["未来の党"],
    "自由党": ["自由党", "自由党（小沢）", "自由党（明治）"],
    "民主党": ["民主党", "民主党（昭和）"],
    "国民民主党": ["国民民主党", "国民民主党（昭和）"],
    "日本社会党（左派）": ["左派社会党"],
    "日本社会党（右派）": ["右派社会党"],
    "左派社会党": ["左派社会党"],
    "右派社会党": ["右派社会党"],
    "協同民主党": ["国民協同党"],
    "国民党": ["国民協同党", "立憲国民党"],
    "政友会": ["立憲政友会"],
    "民政党": ["立憲民政党"],
    "同志会": ["立憲同志会"],
    "改進党": ["改進党", "立憲改進党"],
    "翼賛政治体制協議会推薦": ["翼賛推薦"],
    "推薦": ["翼賛推薦"],
    "社会民衆党": ["無産政党", "社会大衆党"],
    "日本労農党": ["無産政党"],
    "労働農民党": ["無産政党"],
    "社会大衆党": ["社会大衆党", "無産政党"],
    "分党派自由党": ["分派自由党"],
    "鳩山自由党": ["分派自由党"],
    "社会党左派": ["左派社会党"],
    "社会党右派": ["右派社会党"],
    "公明政治連盟": ["公明党"],
    "新自ク": ["新自由クラブ"],
    "社民連": ["社会民主連合"],
}


def parties_of(path: Path) -> dict[int, set[str]]:
    """データJSから 回次→政党名集合 を抽出する。"""
    txt = path.read_text(encoding="utf-8")
    out: dict[int, set[str]] = {}
    for block in re.split(r"\{\s*\n\s*no:", txt)[1:]:
        no = int(block.split(",")[0])
        out[no] = set(re.findall(r'\["([^"]+)", \d+\]', block))
    return out


def normalize_party(raw: str, known: set[str]) -> str:
    """党名表記を正規化する（脚注除去・無所属統合・別名変換）。

    Args:
        raw: Wikipedia上の党名表記。
        known: その選挙の結果データに存在する政党名の集合。

    Returns:
        正規化後の党名。knownに無ければ元の表記のまま返す。
    """
    name = re.sub(r"\[[^\]]*\]", "", raw).strip()
    if name.startswith("無所属"):
        return "無所属"
    if name in known:
        return name
    for candidate in ALIASES.get(name, []):
        if candidate in known:
            return candidate
    return name


def merge_entry(merged: dict[str, list[str]], party: str, names: list[str]) -> None:
    """当選者リストを政党キーに統合する。"""
    merged.setdefault(party, []).extend(names)


def main() -> None:
    """winners.json を正規化して上書き保存する。"""
    sys.stdout.reconfigure(encoding="utf-8")
    winners = json.loads((BASE / "winners_raw.json").read_text(encoding="utf-8"))
    ours = {
        "shugiin": parties_of(BASE / "shugiin.js"),
        "sangiin": parties_of(BASE / "sangiin.js"),
    }
    for chamber, data in winners.items():
        if not isinstance(data, dict) or chamber.startswith("_"):
            continue
        for no, parties in data.items():
            if no.startswith("_"):
                continue
            known = ours[chamber].get(int(no), set())
            merged: dict[str, list[str]] = {}
            for raw, names in parties.items():
                party = normalize_party(raw, known)
                if party in known:
                    merge_entry(merged, party, names)
                    continue
                # 結果データに無い小政党 → 諸派へ統合し党名を付記
                bucket = "諸派" if "諸派" in known else "無所属"
                tagged = [n.replace("（", f"（{party}・", 1) for n in names]
                print(f"{chamber} 第{no}回: {party} {len(names)}名 → {bucket}")
                merge_entry(merged, bucket, tagged)
            # 複数ソース（選挙記事＋選挙区ページ）由来の重複を除去
            data[no] = {p: list(dict.fromkeys(ns)) for p, ns in merged.items()}
    for key in [k for k in winners if k.startswith("_")]:
        del winners[key]
    (BASE / "winners.json").write_text(
        json.dumps(winners, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print("正規化完了")


if __name__ == "__main__":
    main()
