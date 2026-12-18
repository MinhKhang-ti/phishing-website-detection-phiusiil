"""Plot the results computed by the SQLite metrics query."""
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def plot_results(report, path):
    data = {(row["model"], row["cohort"]): row for row in report["metrics"]}
    keys = ["format_rule", "url17", "url19", "url17_sim"]
    labels = ["Quy tắc định dạng", "17 biến URL", "19 biến URL", "17 biến + chỉ số tương đồng*"]
    colors = ["#64748b", "#008376", "#075998", "#b45309"]
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.3), sharey=True)
    fig.subplots_adjust(top=.72, bottom=.22, left=.255, right=.96, wspace=.16)
    fig.text(.035, .89, "Mô hình bỏ sót những URL giả mạo nào?", fontsize=17,
             fontweight="bold", color="#132e49")
    fig.text(.035, .81, "Recall trên tập test PhiUSIIL  /  13.850 URL giả mạo, trong đó 119 URL có dạng trang chủ https://www.",
             fontsize=10, color="#475569")
    for ax, cohort, title in zip(axes, ["all", "www_home"], ["Toàn bộ URL giả mạo", "Chỉ trang chủ https://www."]):
        ax.set_title(title, loc="left", fontsize=11, fontweight="bold", pad=10)
        for y, (key, color) in enumerate(zip(keys, colors)):
            r = data[key, cohort]
            value = r["recall_phish"]
            ax.barh(y, value, height=.49, color=color)
            ax.text(value+.018, y, f"{value:.2%}".replace(".", ","), va="center", fontsize=9, color="#132e49")
        ax.set_xlim(0, 1.23)
        ax.set_xticks([0, .25, .5, .75, 1])
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.set_yticks(range(len(labels)), labels)
        ax.set_axisbelow(True)
        ax.grid(False)
        ax.grid(axis="x", alpha=.2)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6, colors="#334155")
    axes[0].invert_yaxis()
    fig.text(.035, .045, "* URLSimilarityIndex chỉ dùng để kiểm tra nguy cơ rò rỉ. Ngưỡng của từng mô hình được chọn trên validation.",
             fontsize=9, color="#475569")
    fig.savefig(path, dpi=160, facecolor="white")
    plt.close(fig)
