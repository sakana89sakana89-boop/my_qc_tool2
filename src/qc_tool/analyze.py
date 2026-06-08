import argparse
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


def _ensure_outdirs(outdir: Path):
	(outdir / "charts").mkdir(parents=True, exist_ok=True)


def load_input(path: Path) -> pd.DataFrame:
	# Try utf-8 first; fallback to cp932 (common on Windows JP)
	try:
		return pd.read_csv(path)
	except UnicodeDecodeError:
		return pd.read_csv(path, encoding="cp932")


def preprocess(df: pd.DataFrame) -> pd.DataFrame:
	df = df.copy()
	# Dates
	if "試験日" in df.columns:
		df["試験日"] = pd.to_datetime(df["試験日"], errors="coerce")
	# Numeric columns
	for c in ["水温", "精油定量1", "精油定量2", "精油定量3", "c_平均精油定量", "flg_試験中断", "flg_再試験"]:
		if c in df.columns:
			df[c] = pd.to_numeric(df[c], errors="coerce")
	return df


def make_charts(df: pd.DataFrame, outdir: Path) -> list[Path]:
	sns.set_theme(style="whitegrid")
	charts = []

	# 1) Average essential oil amount distribution
	if "c_平均精油定量" in df.columns:
		plt.figure(figsize=(8, 4.5))
		sns.histplot(df["c_平均精油定量"].dropna(), bins=30, kde=True)
		plt.title("平均精油定量の分布")
		plt.xlabel("c_平均精油定量")
		plt.tight_layout()
		p = outdir / "charts" / "avg_amount_distribution.png"
		plt.savefig(p, dpi=160)
		plt.close()
		charts.append(p)

	# 2) Trend by test date (daily mean)
	if "試験日" in df.columns and "c_平均精油定量" in df.columns:
		tmp = (
			df.dropna(subset=["試験日"])
			.groupby(df["試験日"].dt.date, dropna=True)["c_平均精油定量"]
			.agg(["count", "mean"])
			.reset_index()
		)
		plt.figure(figsize=(9, 4.5))
		sns.lineplot(data=tmp, x="試験日", y="mean", marker="o")
		plt.title("試験日別 平均精油定量（平均）")
		plt.xlabel("試験日")
		plt.ylabel("平均")
		plt.xticks(rotation=45, ha="right")
		plt.tight_layout()
		p = outdir / "charts" / "avg_amount_trend_by_date.png"
		plt.savefig(p, dpi=160)
		plt.close()
		charts.append(p)

	# 3) By type (種類)
	if "種類" in df.columns and "c_平均精油定量" in df.columns:
		tmp = (
			df.groupby("種類", dropna=False)["c_平均精油定量"]
			.agg(["count", "mean", "std"])
			.sort_values("count", ascending=False)
			.reset_index()
		)
		# limit to top 25 for readability
		tmp2 = tmp.head(25)
		plt.figure(figsize=(10, max(4.5, 0.3 * len(tmp2) + 1.5)))
		sns.barplot(data=tmp2, y="種類", x="mean")
		plt.title("種類別 平均精油定量（平均）※件数上位")
		plt.xlabel("平均")
		plt.ylabel("種類")
		plt.tight_layout()
		p = outdir / "charts" / "avg_amount_by_type.png"
		plt.savefig(p, dpi=160)
		plt.close()
		charts.append(p)

	# 4) Flags count
	flag_cols = [c for c in ["flg_試験中断", "flg_再試験"] if c in df.columns]
	if flag_cols:
		counts = {c: int((df[c] == 1).sum()) for c in flag_cols}
		plt.figure(figsize=(6, 4))
		sns.barplot(x=list(counts.keys()), y=list(counts.values()))
		plt.title("フラグ件数")
		plt.xlabel("フラグ")
		plt.ylabel("件数")
		plt.tight_layout()
		p = outdir / "charts" / "flag_counts.png"
		plt.savefig(p, dpi=160)
		plt.close()
		charts.append(p)

	return charts


def write_report(df: pd.DataFrame, outdir: Path, charts: list[Path]):
	lines = []
	lines.append("# 品質試験データ 分析レポート\n")
	lines.append(f"対象行数: **{len(df)}**\n")
	lines.append("## 主要サマリー\n")

	if "c_平均精油定量" in df.columns:
		desc = df["c_平均精油定量"].describe()
		lines.append("### 平均精油定量（c_平均精油定量）\n")
		# Avoid optional dependency (tabulate)
		lines.append("| metric | value |\n|---:|---:|")
		for k, v in desc.items():
			lines.append(f"| {k} | {v} |")
		lines.append("\n")

	if "種類" in df.columns:
		lines.append("### 種類の件数（上位）\n")
		vc = df["種類"].fillna("(空)").value_counts().head(15)
		lines.append("| 種類 | 件数 |\n|---|---:|")
		for k, v in vc.items():
			lines.append(f"| {k} | {int(v)} |")
		lines.append("\n")

	for c in ["flg_試験中断", "flg_再試験"]:
		if c in df.columns:
			lines.append(f"- {c}=1 の件数: **{int((df[c]==1).sum())}**")
	lines.append("\n")

	lines.append("## グラフ\n")
	for p in charts:
		rel = p.relative_to(outdir)
		lines.append(f"- ![{rel.name}](./{rel.as_posix()})")
	lines.append("\n")

	(outdir / "report.md").write_text("\n".join(lines), encoding="utf-8")


def write_dashboard(outdir: Path, charts: list[Path]):
	imgs_html = "\n".join(
		[f'<div class="card"><h3>{p.name}</h3><img src="charts/{p.name}"/></div>' for p in charts]
	)
	html = f"""<!doctype html>
<html lang=\"ja\">
<head>
	<meta charset=\"utf-8\"/>
	<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"/>
	<title>QC Dashboard</title>
	<style>
		body  font-family: system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial; margin: 24px; 
		h1  margin: 0 0 12px; 
		.grid  display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; 
		.card  border: 1px solid #e5e7eb; border-radius: 12px; padding: 12px; background: #fff; 
		img  width: 100%; height: auto; border-radius: 8px; 
		.small  color: #6b7280; font-size: 12px; 
	</style>
</head>
<body>
	<h1>QC Dashboard</h1>
	<p class=\"small\">Generated locally by my_qc_tool2</p>
	<div class=\"grid\">
		{imgs_html}
	</div>
</body>
</html>
"""
	(outdir / "dashboard.html").write_text(html, encoding="utf-8")


def main():
	ap = argparse.ArgumentParser()
	ap.add_argument("--input", required=True, help="Input CSV path")
	ap.add_argument("--outdir", default="output", help="Output directory")
	args = ap.parse_args()

	inp = Path(args.input)
	outdir = Path(args.outdir)
	_ensure_outdirs(outdir)

	df = preprocess(load_input(inp))
	charts = make_charts(df, outdir)
	write_report(df, outdir, charts)
	write_dashboard(outdir, charts)
	print(f"Wrote: {outdir/'report.md'}")
	print(f"Wrote: {outdir/'dashboard.html'}")
	print(f"Charts: {len(charts)}")


if __name__ == "__main__":
	main()
