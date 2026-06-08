# my_qc_tool2

CSV/Excelの品質試験データを読み込み、以下を自動生成します。

- `output/report.md`（Markdownレポート）
- `output/charts/*.png`（グラフ）
- `output/dashboard.html`（簡易ダッシュボード）

## 使い方

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .

qc-analyze --input data/2026_memo_essential_oils.csv --outdir output
```

## 入力CSVで想定している列

このリポジトリには、いただいたCSVの列に合わせた初期実装が入っています：

- `年`, `種類`, `製品種類`, `ロット番号`, `試験日`
- `試験時間_From`, `試験時間_To`
- `水温`
- `精油定量1`, `精油定量2`, `精油定量3`, `c_平均精油定量`
- `備考`, `flg_試験中断`, `flg_再試験`, `初回入力日`, `入力担当者`
