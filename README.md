# 日本選挙史 — 帝國議會から令和まで

1890年の第1回衆議院議員総選挙から2026年の第51回衆議院議員総選挙まで、
日本の国政選挙の制度と結果をまとめたインタラクティブな年表アプリ。

**公開サイト**: https://election-history.nanaka-yaruyan.workers.dev

## 起動方法

```bash
cd election-history
npm install
npm run dev
```

## 収録データ

- 衆議院議員総選挙: 第1回（1890）〜第51回（2026）の全51回
- 参議院議員通常選挙: 第1回（1947）〜第27回（2025）の全27回
- 各選挙: 選挙制度・選挙権（年齢/性別/納税要件）・有権者数・投票率・定数・
  選挙時の内閣・主な争点・政党別議席数
- **全当選者名簿 約26,000名**（`src/data/winners.json`）— 戦前を含む全回収録

### データの注意

- 議席数・投票率・有権者数は**概数を含む**。正確な数値は総務省統計局・国立国会図書館・各議院の公式資料を参照。
- 当選者名簿はWikipedia日本語版より取得（**CC BY-SA 4.0、出典表記必須**）。
  公認当選者のみで、追加公認・繰上当選・補欠選挙による交代は含まないため、
  議席数と数名ずれる場合がある。
- 結果データに無い小政党の当選者は「諸派」に党名付きで統合している。

### 当選者データの更新パイプライン

```bash
# .claude/tools/.venv の Python を使用（beautifulsoup4 が必要）
python scripts/fetch_winners.py      # 選挙記事の当選者節を取得 → winners_raw.json（取得済みはスキップ）
python scripts/fetch_districts.py    # 衆院小選挙区ページの選出議員表を取得（第50回の小選挙区補完用）
python scripts/normalize_winners.py  # 政党名をアプリ表記に正規化 → winners.json
python scripts/validate_winners.py   # アプリ側データとの整合チェック
```

データソースについての調査メモ:
- e-Stat（政府統計API）: 結果調は2003年以降のPDFファイル提供のみで、APIで名簿は取れない
- 総務省 結果調: 戦後のみ。Excelは集計表で当選人名簿はPDF
- 戦前: 公式の機械可読データは存在しない（『衆議院議員選挙の実績』等の冊子のみ）が、
  Wikipedia日本語版の各選挙記事に第1回からの当選者表が完備されていたためOCR不要で収録できた

## 構成

```
src/
├── App.jsx                  # 議院切り替え・選挙選択の状態管理
├── utils.js                 # 元号判定など
├── data/
│   ├── parties.js           # 政党カラー定義
│   ├── shugiin.js           # 衆議院 全50回のデータ
│   └── sangiin.js           # 参議院 全27回のデータ
└── components/
    ├── Timeline.jsx         # 横スクロール年表
    ├── ElectionDetail.jsx   # 選挙の基本情報
    ├── SeatChart.jsx        # 半円議席チャート（SVG）
    └── PartyPanel.jsx       # 政党タップ時の詳細・当選者パネル
```
