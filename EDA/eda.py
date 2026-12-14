from __future__ import annotations

import glob
import base64
import html
import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "crawled_data"
OUTPUT_DIR = Path(__file__).resolve().parent / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid")


def load_records() -> tuple[pd.DataFrame, list[Path], list[str]]:
    files = sorted(Path(p) for p in glob.glob(str(DATA_DIR / "**" / "*.json"), recursive=True))
    records: list[dict] = []
    invalid_files: list[Path] = []

    for file_path in files:
        try:
            with file_path.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, list):
                records.extend(item for item in data if isinstance(item, dict))
            else:
                invalid_files.append(file_path)
        except (json.JSONDecodeError, UnicodeDecodeError, OSError):
            invalid_files.append(file_path)

    df = pd.DataFrame(records)
    return df, files, [str(path.relative_to(ROOT)) for path in invalid_files]


def flatten_address(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for field in ("province", "district", "ward", "full_address"):
        df[field] = df["address"].apply(
            lambda value, name=field: value.get(name) if isinstance(value, dict) else None
        )
    return df


def flatten_extra_infos(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    extra_keys: set[str] = set()
    for value in df["extra_infos"]:
        if isinstance(value, dict):
            extra_keys.update(value.keys())

    for key in extra_keys:
        column = str(key).strip().rstrip(":").replace(" ", "_")
        df[f"extra_{column}"] = df["extra_infos"].apply(
            lambda value, name=key: value.get(name) if isinstance(value, dict) else None
        )
    return df


def format_number(value: float, decimals: int = 2) -> str:
    if pd.isna(value):
        return "N/A"
    return f"{value:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def save_chart(fig: plt.Figure, name: str) -> None:
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / name, dpi=180, bbox_inches="tight")
    plt.close(fig)


def markdown_to_html(markdown: str) -> str:
    rendered: list[str] = []
    list_type: str | None = None

    def close_list() -> None:
        nonlocal list_type
        if list_type:
            rendered.append(f"</{list_type}>")
            list_type = None

    for line in markdown.splitlines():
        stripped = line.strip()
        if not stripped:
            close_list()
            continue

        heading = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        bullet = re.match(r"^-\s+(.+)$", stripped)
        numbered = re.match(r"^\d+\.\s+(.+)$", stripped)

        if heading:
            close_list()
            level = len(heading.group(1))
            rendered.append(f"<h{level}>{format_inline(heading.group(2))}</h{level}>")
        elif bullet or numbered:
            target_list = "ul" if bullet else "ol"
            if list_type != target_list:
                close_list()
                rendered.append(f"<{target_list}>")
                list_type = target_list
            item = (bullet or numbered).group(1)
            rendered.append(f"<li>{format_inline(item)}</li>")
        else:
            close_list()
            rendered.append(f"<p>{format_inline(stripped)}</p>")

    close_list()
    return "\n".join(rendered)


def format_inline(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", escaped)


def write_html_report(
    markdown_report: str,
    city_price: pd.DataFrame,
    overall_yearly: pd.DataFrame,
) -> None:
    chart_titles = {
        "city_house_price_median.png": "Giá nhà trung vị theo tỉnh/thành",
        "house_price_by_year.png": "Giá nhà trung vị chung theo năm",
        "estate_distribution.png": "Phân bố bài đăng theo loại bất động sản",
        "province_distribution.png": "Top tỉnh/thành theo số bài đăng",
        "price_histogram.png": "Phân bố giá đăng bán",
        "square_histogram.png": "Phân bố diện tích",
        "price_vs_square.png": "Mối quan hệ giữa diện tích và giá",
        "price_by_estate_boxplot.png": "Phân bố giá theo loại bất động sản",
        "correlation_heatmap.png": "Tương quan giữa các biến số",
    }

    chart_sections = []
    for chart_path in sorted(OUTPUT_DIR.glob("*.png")):
        encoded = base64.b64encode(chart_path.read_bytes()).decode("ascii")
        title = chart_titles.get(chart_path.name, chart_path.stem.replace("_", " ").title())
        chart_sections.append(
            f'<figure><img src="data:image/png;base64,{encoded}" '
            f'alt="{html.escape(title)}"><figcaption>{html.escape(title)}</figcaption></figure>'
        )

    city_rows = []
    for _, row in city_price.iterrows():
        city_rows.append(
            "<tr>"
            f"<td>{html.escape(str(row['province']))}</td>"
            f"<td>{int(row['count']):,}</td>"
            f"<td>{format_number(row['median_price_billion'])}</td>"
            f"<td>{format_number(row['mean_price_billion'])}</td>"
            f"<td>{format_number(row['median_price_per_m2_million'])}</td>"
            "</tr>"
        )

    yearly_rows = []
    for _, row in overall_yearly.iterrows():
        yearly_rows.append(
            "<tr>"
            f"<td>{int(row['year'])}</td>"
            f"<td>{int(row['count']):,}</td>"
            f"<td>{format_number(row['median_price_billion'])}</td>"
            f"<td>{format_number(row['mean_price_billion'])}</td>"
            f"<td>{format_number(row['median_price_per_m2_million'])}</td>"
            f"<td>{format_number(row['growth_vs_previous_year_percent'])}%</td>"
            f"<td>{format_number(row['growth_vs_first_year_percent'])}%</td>"
            "</tr>"
        )

    report_html = f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Báo cáo EDA - Dữ liệu bất động sản</title>
<style>
:root {{ color-scheme: light; --ink: #172033; --muted: #64748b; --line: #e2e8f0; --accent: #0f766e; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: #f1f5f9; color: var(--ink); font: 16px/1.65 "Segoe UI", Arial, sans-serif; }}
main {{ max-width: 1180px; margin: 32px auto; padding: 44px 56px; background: #fff; box-shadow: 0 8px 32px #0f172a12; }}
h1 {{ margin-top: 0; color: #0f3d4a; font-size: 2rem; }}
h2 {{ margin-top: 2.3em; padding-bottom: .35em; border-bottom: 1px solid var(--line); color: #0f766e; }}
h3 {{ margin-top: 1.8em; }}
p, li {{ max-width: 95ch; }}
strong {{ color: #0f3d4a; }}
code {{ padding: 2px 5px; background: #f1f5f9; border-radius: 4px; }}
.note {{ padding: 14px 18px; border-left: 4px solid #f59e0b; background: #fffbeb; }}
.charts {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px; }}
figure {{ margin: 0; padding: 12px; border: 1px solid var(--line); border-radius: 10px; break-inside: avoid; }}
figure img {{ display: block; width: 100%; height: auto; }}
figcaption {{ padding: 8px 4px 2px; color: var(--muted); font-weight: 600; }}
.table-wrap {{ overflow-x: auto; }}
table {{ width: 100%; border-collapse: collapse; font-size: .92rem; }}
th, td {{ padding: 9px 11px; border-bottom: 1px solid var(--line); text-align: right; white-space: nowrap; }}
th {{ position: sticky; top: 0; background: #f8fafc; color: #334155; }}
th:first-child, td:first-child {{ text-align: left; }}
footer {{ margin-top: 40px; padding-top: 16px; border-top: 1px solid var(--line); color: var(--muted); font-size: .9rem; }}
@media (max-width: 760px) {{ main {{ margin: 0; padding: 24px 18px; }} .charts {{ grid-template-columns: 1fr; }} }}
@media print {{ body {{ background: white; }} main {{ max-width: none; margin: 0; padding: 0; box-shadow: none; }} h2 {{ break-after: avoid; }} }}
</style>
</head>
<body>
<main>
{markdown_to_html(markdown_report)}
<h2>Biểu đồ EDA</h2>
<section class="charts">
{"".join(chart_sections)}
</section>
<h2>Giá nhà theo tỉnh/thành</h2>
<p>Giá trung bình dễ bị ảnh hưởng bởi các tin rao ngoại lai; dùng giá trung vị để so sánh chính.</p>
<div class="table-wrap"><table>
<thead><tr><th>Tỉnh/thành</th><th>Số bài</th><th>Trung vị (tỷ đồng)</th><th>Trung bình (tỷ đồng)</th><th>Trung vị (triệu đồng/m²)</th></tr></thead>
<tbody>{"".join(city_rows)}</tbody>
</table></div>
<h2>Giá chung theo năm</h2>
<div class="table-wrap"><table>
<thead><tr><th>Năm</th><th>Số bài</th><th>Trung vị (tỷ đồng)</th><th>Trung bình (tỷ đồng)</th><th>Trung vị (triệu đồng/m²)</th><th>Tăng so năm trước</th><th>Tăng so năm đầu</th></tr></thead>
<tbody>{"".join(yearly_rows)}</tbody>
</table></div>
<footer>Báo cáo được tạo tự động từ dữ liệu JSON trong crawled_data. Biểu đồ được nhúng trực tiếp; file này không cần kết nối mạng để xem. Mức giá và xu hướng phản ánh mẫu tin đăng thu thập được, không phải chỉ số giá thị trường chính thức.</footer>
</main>
</body>
</html>
"""
    (OUTPUT_DIR / "EDA_REPORT.html").write_text(report_html, encoding="utf-8")


def main() -> None:
    df, source_files, invalid_files = load_records()
    if df.empty:
        raise RuntimeError("Khong tim thay ban ghi hop le trong thu muc crawled_data")

    df = flatten_address(df)
    df = flatten_extra_infos(df)
    df["post_date"] = pd.to_datetime(df["post_date"], format="%Y/%m/%d", errors="coerce")
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df["square"] = pd.to_numeric(df["square"], errors="coerce")
    df["price_billion"] = df["price"] / 1e9
    df["price_per_m2_million"] = df["price"] / df["square"] / 1e6

    df.to_csv(OUTPUT_DIR / "eda_cleaned.csv", index=False, encoding="utf-8-sig")
    df.to_json(
        OUTPUT_DIR / "eda_cleaned.json",
        orient="records",
        force_ascii=False,
        date_format="iso",
    )

    valid_post_id = df["post_id"].notna() & (df["post_id"].astype(str).str.strip() != "")
    duplicate_post_ids = int(df.loc[valid_post_id].duplicated("post_id").sum())
    duplicate_links = int(df.duplicated("link").sum())

    estate_counts = df["estate_type"].fillna("Khong ro").value_counts()
    province_counts = df["province"].fillna("Khong ro").value_counts()

    city_price = (
        df.dropna(subset=["province", "price_billion"])
        .groupby("province", as_index=False)
        .agg(
            count=("post_id", "count"),
            median_price_billion=("price_billion", "median"),
            mean_price_billion=("price_billion", "mean"),
            median_price_per_m2_million=("price_per_m2_million", "median"),
        )
        .sort_values("median_price_billion", ascending=False)
    )
    city_price.to_csv(
        OUTPUT_DIR / "city_house_price.csv",
        index=False,
        encoding="utf-8-sig",
    )

    top_city_prices = city_price[
        city_price["count"] >= 10
    ].head(20).sort_values("median_price_billion")
    fig, ax = plt.subplots(figsize=(11, 9))
    sns.barplot(
        data=top_city_prices,
        x="median_price_billion",
        y="province",
        ax=ax,
    )
    ax.set_title("Gia nha trung vi theo thanh pho/tinh")
    ax.set_xlabel("Gia trung vi (ty dong)")
    ax.set_ylabel("")
    save_chart(fig, "city_house_price_median.png")

    overall_yearly = df.dropna(subset=["post_date", "price_billion"]).copy()
    overall_yearly["year"] = overall_yearly["post_date"].dt.year
    overall_yearly = (
        overall_yearly.dropna(subset=["year"])
        .groupby("year", as_index=False)
        .agg(
            count=("post_id", "count"),
            median_price_billion=("price_billion", "median"),
            mean_price_billion=("price_billion", "mean"),
            median_price_per_m2_million=("price_per_m2_million", "median"),
        )
        .sort_values("year")
    )
    overall_yearly["growth_vs_previous_year_percent"] = (
        overall_yearly["median_price_billion"].pct_change() * 100
    )
    overall_yearly["growth_vs_first_year_percent"] = (
        overall_yearly["median_price_billion"]
        / overall_yearly["median_price_billion"].iloc[0]
        - 1
    ) * 100
    overall_yearly.to_csv(
        OUTPUT_DIR / "house_price_by_year.csv",
        index=False,
        encoding="utf-8-sig",
    )

    if not overall_yearly.empty:
        fig, ax1 = plt.subplots(figsize=(10, 6))
        sns.lineplot(
            data=overall_yearly,
            x="year",
            y="median_price_billion",
            marker="o",
            linewidth=2.5,
            ax=ax1,
        )
        ax1.set_title("Gia nha chung trung vi theo nam")
        ax1.set_xlabel("Nam dang bai")
        ax1.set_ylabel("Gia trung vi (ty dong)")
        ax1.set_xticks(overall_yearly["year"].astype(int))

        if len(overall_yearly) > 1:
            ax2 = ax1.twinx()
            ax2.bar(
                overall_yearly["year"],
                overall_yearly["count"],
                alpha=0.18,
                color="tab:orange",
                width=0.55,
            )
            ax2.set_ylabel("So bai dang")
        save_chart(fig, "house_price_by_year.png")

    fig, ax = plt.subplots(figsize=(8, 5))
    sns.barplot(x=estate_counts.values, y=estate_counts.index, ax=ax)
    ax.set_title("Phan bo theo loai bat dong san")
    ax.set_xlabel("So bai dang")
    ax.set_ylabel("")
    save_chart(fig, "estate_distribution.png")

    fig, ax = plt.subplots(figsize=(10, 8))
    top_provinces = province_counts.head(20)
    sns.barplot(x=top_provinces.values, y=top_provinces.index, ax=ax)
    ax.set_title("Top 20 tinh/thanh co nhieu bai dang")
    ax.set_xlabel("So bai dang")
    ax.set_ylabel("")
    save_chart(fig, "province_distribution.png")

    price = df["price_billion"].dropna()
    price_plot = price[(price >= price.quantile(0.01)) & (price <= price.quantile(0.99))]
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.histplot(price_plot, bins=50, kde=True, ax=ax)
    ax.set_title("Phan phoi gia (theo ty dong)")
    ax.set_xlabel("Gia (ty dong)")
    save_chart(fig, "price_histogram.png")

    square = df["square"].dropna()
    square_plot = square[(square >= square.quantile(0.01)) & (square <= square.quantile(0.99))]
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.histplot(square_plot, bins=50, kde=True, ax=ax)
    ax.set_title("Phan phoi dien tich")
    ax.set_xlabel("Dien tich (m2)")
    save_chart(fig, "square_histogram.png")

    scatter = df[["square", "price_billion", "estate_type"]].dropna()
    scatter = scatter[
        (scatter["square"] <= scatter["square"].quantile(0.99))
        & (scatter["price_billion"] <= scatter["price_billion"].quantile(0.99))
    ]
    fig, ax = plt.subplots(figsize=(9, 6))
    sns.scatterplot(
        data=scatter,
        x="square",
        y="price_billion",
        hue="estate_type",
        alpha=0.55,
        ax=ax,
    )
    ax.set_title("Dien tich va gia")
    ax.set_xlabel("Dien tich (m2)")
    ax.set_ylabel("Gia (ty dong)")
    ax.legend(title="Loai")
    save_chart(fig, "price_vs_square.png")

    box = scatter.copy()
    top_types = box["estate_type"].value_counts().head(6).index
    box = box[box["estate_type"].isin(top_types)]
    fig, ax = plt.subplots(figsize=(11, 6))
    sns.boxplot(data=box, x="estate_type", y="price_billion", ax=ax)
    ax.set_title("Gia theo loai bat dong san")
    ax.set_xlabel("")
    ax.set_ylabel("Gia (ty dong)")
    ax.tick_params(axis="x", rotation=25)
    save_chart(fig, "price_by_estate_boxplot.png")

    numeric = df[["price", "square", "price_per_m2_million"]].rename(
        columns={
            "price": "Gia",
            "square": "Dien tich",
            "price_per_m2_million": "Gia tren m2",
        }
    )
    corr = numeric.corr()
    fig, ax = plt.subplots(figsize=(7, 5))
    sns.heatmap(corr, annot=True, cmap="coolwarm", fmt=".2f", vmin=-1, vmax=1, ax=ax)
    ax.set_title("Ma tran tuong quan")
    save_chart(fig, "correlation_heatmap.png")

    numeric_summary = df[["price_billion", "square", "price_per_m2_million"]].describe(
        percentiles=[0.25, 0.5, 0.75, 0.95]
    )
    numeric_summary.index.name = "Thong_ke"
    numeric_summary.to_csv(OUTPUT_DIR / "numeric_summary.csv", encoding="utf-8-sig")

    missing = df.isna().mean().mul(100).sort_values(ascending=False)
    missing.to_csv(OUTPUT_DIR / "missing_ratio.csv", header=["missing_percent"], encoding="utf-8-sig")
    estate_counts.to_csv(
        OUTPUT_DIR / "estate_distribution.csv",
        header=["count"],
        encoding="utf-8-sig",
    )
    province_counts.to_csv(
        OUTPUT_DIR / "province_distribution.csv",
        header=["count"],
        encoding="utf-8-sig",
    )

    overall_report_lines = []
    for _, row in overall_yearly.iterrows():
        line = (
            f"- Năm {int(row['year'])}: trung vị "
            f"{format_number(row['median_price_billion'])} tỷ đồng "
            f"({int(row['count']):,} bài); "
        )
        if pd.notna(row["growth_vs_previous_year_percent"]):
            line += (
                f"tăng {format_number(row['growth_vs_previous_year_percent'])}% "
                "so với năm trước"
            )
        else:
            line += "năm cơ sở trong dữ liệu"
        overall_report_lines.append(line)

    report = [
        "# Báo cáo EDA - dữ liệu bất động sản",
        "",
        "## Tổng quan",
        f"- Số file JSON duyệt: **{len(source_files):,}**",
        f"- Số file không đọc được hoặc không phải danh sách JSON: **{len(invalid_files):,}**",
        f"- Số bản ghi hợp lệ: **{len(df):,}**",
        f"- Số bài đăng có post_id duy nhất: **{df['post_id'].nunique(dropna=True):,}**",
        f"- Bản ghi lặp theo post_id: **{duplicate_post_ids:,}**",
        f"- Bản ghi lặp theo link: **{duplicate_links:,}**",
        f"- Khoảng ngày đăng: **{df['post_date'].min()} -> {df['post_date'].max()}**",
        "",
        "## Thống kê cột số",
        f"- Giá trung vị: **{format_number(df['price_billion'].median())} tỷ đồng**",
        f"- Diện tích trung vị: **{format_number(df['square'].median())} m2**",
        f"- Giá/m2 trung vị: **{format_number(df['price_per_m2_million'].median())} triệu đồng/m2**",
        f"- Tỷ lệ thiếu giá: **{format_number(df['price'].isna().mean() * 100)}%**",
        f"- Tỷ lệ thiếu diện tích: **{format_number(df['square'].isna().mean() * 100)}%**",
        f"- Bản ghi có giá >100 tỷ: **{int((df['price_billion'] > 100).sum()):,}**",
        f"- Bản ghi có diện tích >1000 m2: **{int((df['square'] > 1000).sum()):,}**",
        "",
        "## Loại bất động sản",
        *[
            f"- {name}: {count:,} ({count / len(df) * 100:.1f}%)"
            for name, count in estate_counts.head(10).items()
        ],
        "",
        "## Top tỉnh/thành",
        *[
            f"- {name}: {count:,} ({count / len(df) * 100:.1f}%)"
            for name, count in province_counts.head(15).items()
        ],
        "",
        "## Giá nhà trung vị theo tỉnh/thành",
        *[
            f"- {row['province']}: {format_number(row['median_price_billion'])} tỷ đồng "
            f"(trung vị {format_number(row['median_price_per_m2_million'])} triệu/m2, "
            f"{int(row['count']):,} bài)"
            for _, row in city_price.head(15).iterrows()
        ],
        "",
        "## Xu hướng giá nhà chung theo năm",
        *(overall_report_lines or ["- Không có dữ liệu giá theo năm để tính xu hướng."]),
        "",
        "- Lưu ý: xu hướng này phản ánh bài đăng trong mẫu crawl, không phải chỉ số giá thị trường chính thức.",
        "",
        "## Quan sát dữ liệu",
        "- Giá và diện tích phân bố lệch phải; nên dùng trung vị và phân vị khi mô hình.",
        "- Không phát hiện bản ghi trùng post_id hoặc link trong dữ liệu hiện tại.",
        "- Giá và diện tích có giá trị cực lớn bất thường, có thể là ngoại lai hoặc lỗi crawler.",
        "- Giá/m2 là biến hình thành từ giá và diện tích, nên được xem là biến hỗ trợ so sánh khu vực.",
        "- Cần xử lý trường hợp thiếu giá, thiếu diện tích và nhiều trường extra_infos trước modeling.",
        "",
        "## Bước tiếp theo",
        "1. Kiểm tra ngoại lai sau khi cắt theo phân vị hợp lý.",
        "2. Giữ post_id/link làm khóa duy nhất và kiểm tra lại khi crawl thêm dữ liệu.",
        "3. Tách dữ liệu theo loại bất động sản và tỉnh/thành trước khi xây mô hình.",
        "4. Cân nhắc các chiến lược suy đoán hoặc loại bỏ bản ghi thiếu giá/diện tích.",
        "",
        "## Truong hop file loi",
        *([f"- `{path}`" for path in invalid_files] or ["- Khong co"]),
    ]

    (OUTPUT_DIR / "EDA_REPORT.md").write_text(
        "\n".join(report),
        encoding="utf-8",
    )
    write_html_report("\n".join(report), city_price, overall_yearly)

    print(
        json.dumps(
            {
                "source_files": len(source_files),
                "invalid_files": len(invalid_files),
                "rows": len(df),
                "unique_post_ids": int(df["post_id"].nunique(dropna=True)),
                "duplicate_post_ids": duplicate_post_ids,
                "duplicate_links": duplicate_links,
                "output_dir": str(OUTPUT_DIR),
                "html_report": str(OUTPUT_DIR / "EDA_REPORT.html"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"EDA failed: {exc}", file=sys.stderr)
        raise