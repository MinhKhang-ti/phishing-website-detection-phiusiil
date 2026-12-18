"""Generate clean 2D PhishLens slide canvases, exact web-app SVG logos,
and 2D data figures derived strictly from project logs.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "reports" / "slide_assets"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def rainbow_rgb(t: np.ndarray) -> np.ndarray:
    """Interpolate the PhishLens cyan->violet->magenta->coral->yellow->lime gradient."""
    stops = np.array([0.00, 0.22, 0.44, 0.64, 0.82, 1.00])
    colors = np.array([
        [56, 232, 255],   # cyan
        [98, 120, 255],   # electric blue-violet
        [218, 92, 245],   # magenta-violet
        [255, 118, 138],  # coral pink
        [255, 224, 72],   # golden yellow
        [165, 255, 92],   # neon lime
    ], dtype=np.float32)
    t_clipped = np.clip(t, 0.0, 1.0)
    out = np.zeros((*t_clipped.shape, 3), dtype=np.float32)
    for c in range(3):
        out[..., c] = np.interp(t_clipped, stops, colors[:, c])
    return out.astype(np.uint8)


def draw_webapp_icon_svg(out_path: Path, size: int = 260) -> None:
    """Exact 2D vector render of web/public/icon.svg (flat #2563EB shield + white magnifying glass)."""
    from matplotlib.path import Path as MplPath
    from matplotlib.patches import PathPatch, Circle

    fig = plt.figure(figsize=(size / 200.0, size / 200.0), dpi=200)
    fig.patch.set_alpha(0.0)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor("none")
    ax.set_xlim(-2, 42)
    ax.set_ylim(45, -1)
    ax.set_aspect("equal")
    ax.axis("off")

    verts = [
        (20, 1),
        (15, 5), (8, 7), (2, 8),
        (2, 20),
        (2, 30), (10, 37), (20, 42),
        (30, 37), (38, 30), (38, 20),
        (38, 8),
        (32, 7), (25, 5), (20, 1),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
    ]
    ax.add_patch(PathPatch(MplPath(verts, codes), facecolor="#2563EB", edgecolor="#93C5FD", linewidth=0.8, zorder=2))
    ax.add_patch(Circle((18, 19), 7.0, facecolor="none", edgecolor="#FFFFFF", linewidth=6.2, zorder=4))
    ax.plot([23.0, 29.0], [24.0, 30.0], color="#FFFFFF", linewidth=6.4, solid_capstyle="round", zorder=4)

    plt.savefig(out_path, dpi=200, transparent=True)
    plt.close(fig)


def draw_webapp_shield_hero(out_path: Path, size: int = 840) -> None:
    """Exact 2D vector render of web/public/shield.svg (PhishLens web app hero shield)."""
    from matplotlib.path import Path as MplPath
    from matplotlib.patches import PathPatch, Circle

    fig = plt.figure(figsize=(size / 200.0, size / 200.0), dpi=200)
    fig.patch.set_alpha(0.0)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor("none")
    ax.set_xlim(75, 405)
    ax.set_ylim(315, -15)
    ax.set_aspect("equal")
    ax.axis("off")

    cx, cy = 238.0, 150.0
    ax.add_patch(Circle((cx, cy), 146, facecolor="none", edgecolor="#93C5FD", linewidth=1.6, alpha=0.45, zorder=1))
    ax.add_patch(Circle((cx, cy), 136, facecolor="none", edgecolor="#BAE6FD", linewidth=3.4, linestyle=(0, (1.2, 4.5)), alpha=0.60, zorder=1))
    ax.add_patch(Circle((cx, cy), 122, facecolor="#1D4ED8", edgecolor="#93C5FD", linewidth=1.8, alpha=0.22, zorder=1))
    ax.add_patch(Circle((cx, cy), 110, facecolor="none", edgecolor="#60A5FA", linewidth=1.8, linestyle=(0, (4, 5)), alpha=0.70, zorder=1))

    traces = [
        [(82, 92), (112, 92), (145, 125)],
        [(88, 206), (118, 206), (148, 174)],
        [(395, 108), (362, 108), (332, 138)],
        [(390, 212), (358, 212), (328, 182)],
    ]
    for tr in traces:
        xs, ys = zip(*tr)
        ax.plot(xs, ys, color="#93C5FD", linewidth=1.8, alpha=0.55, zorder=2)
        ax.scatter([xs[0]], [ys[0]], s=55, color="#38BDF8", edgecolors="#FFFFFF", linewidths=1.2, zorder=3)

    def skew(pts, dx=0.0, dy=0.0):
        k = np.tan(np.deg2rad(-5.0))
        return [(x + dx + (y - cy) * k, y + dy) for x, y in pts]

    plate_pts = [
        (238, 49),
        (265, 66), (300, 73), (324, 76),
        (324, 139),
        (324, 203), (238, 251),
        (152, 203), (152, 139),
        (152, 76),
        (184, 72), (213, 64), (238, 49),
    ]
    plate_codes = [
        MplPath.MOVETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE3, MplPath.CURVE3,
        MplPath.CURVE3, MplPath.CURVE3,
        MplPath.LINETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
    ]
    left_pts = [
        (238, 51), (238, 249),
        (152, 203), (153, 139),
        (153, 77),
        (184, 73), (213, 65), (238, 51),
    ]
    left_codes = [
        MplPath.MOVETO, MplPath.LINETO,
        MplPath.CURVE3, MplPath.CURVE3,
        MplPath.LINETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
    ]

    ax.add_patch(PathPatch(MplPath(skew(plate_pts, 8, 5), plate_codes), facecolor="#0C338C", edgecolor="#2563EB", linewidth=2.5, zorder=4))
    ax.add_patch(PathPatch(MplPath(skew(plate_pts), plate_codes), facecolor="#2160E9", edgecolor="#93C5FD", linewidth=3.0, zorder=5))
    ax.add_patch(PathPatch(MplPath(skew(left_pts), left_codes), facecolor="#357FF5", edgecolor="none", zorder=6))
    inner_pts = [(cx + (x - cx) * 0.87, cy + (y - cy) * 0.87) for x, y in plate_pts]
    ax.add_patch(PathPatch(MplPath(skew(inner_pts), plate_codes), facecolor="none", edgecolor="#BFDBFE", linewidth=1.6, alpha=0.65, zorder=7))

    chk_pts = skew([(201, 146), (226, 172), (276, 117)])
    chk_sh = skew([(201, 146), (226, 172), (276, 117)], 2, 5)
    ax.plot([p[0] for p in chk_sh], [p[1] for p in chk_sh], color="#173DA7", linewidth=19, alpha=0.6, solid_capstyle="round", solid_joinstyle="round", zorder=8)
    ax.plot([p[0] for p in chk_pts], [p[1] for p in chk_pts], color="#EFF6FF", linewidth=17.5, solid_capstyle="round", solid_joinstyle="round", zorder=9)

    plt.savefig(out_path, dpi=200, transparent=True)
    plt.close(fig)


def make_dark_hero_bg(out_path: Path, with_logo: bool = True) -> None:
    """Dark indigo->royal-blue diagonal split background with PTIT report logo + web app shield.svg."""
    W, H = 2080, 1170
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xn, yn = xx / W, yy / H

    left_r = 46 * (1 - xn) + 12 * xn - 10 * yn
    left_g = 24 * (1 - xn) + 28 * xn + 8 * yn
    left_b = 148 * (1 - xn) + 110 * xn - 15 * yn

    right_r = 10 * (1 - yn) + 0 * yn
    right_g = 78 * (1 - yn) + 150 * yn
    right_b = 212 * (1 - yn) + 240 * yn

    diag_x = 0.695 * W - 0.18 * yy
    is_right = xx > diag_x

    arr = np.zeros((H, W, 3), dtype=np.uint8)
    arr[..., 0] = np.clip(np.where(is_right, right_r, left_r), 0, 255).astype(np.uint8)
    arr[..., 1] = np.clip(np.where(is_right, right_g, left_g), 0, 255).astype(np.uint8)
    arr[..., 2] = np.clip(np.where(is_right, right_b, left_b), 0, 255).astype(np.uint8)

    stripe_mask = np.abs(xx - diag_x) <= 11
    stripe_rgb = rainbow_rgb(1.0 - yn)
    arr[stripe_mask] = stripe_rgb[stripe_mask]

    top_mask = (yy < 12) & (xx >= diag_x)
    top_rgb = rainbow_rgb((xx - diag_x) / max(1.0, W * 0.35))
    arr[top_mask] = top_rgb[top_mask]

    img = Image.fromarray(arr, "RGB").convert("RGBA")
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle((112, 108, 1020, 196), radius=44, fill=(88, 86, 224, 155), outline=(255, 255, 255, 240), width=5)
    draw.ellipse((142, 134, 178, 170), outline=(255, 255, 255, 255), width=5)
    draw.ellipse((154, 146, 166, 158), fill=(255, 255, 255, 255))

    bar_x0, bar_x1, bar_y0, bar_y1 = 116, 940, 496, 510
    bar_w = bar_x1 - bar_x0
    bar_grad = rainbow_rgb(np.linspace(0, 1, bar_w)[None, :]).repeat(bar_y1 - bar_y0, axis=0)
    bar_img = Image.fromarray(bar_grad, "RGB").convert("RGBA")
    bar_mask = Image.new("L", (bar_w, bar_y1 - bar_y0), 0)
    ImageDraw.Draw(bar_mask).rounded_rectangle((0, 0, bar_w, bar_y1 - bar_y0), radius=7, fill=255)
    img.paste(bar_img, (bar_x0, bar_y0), bar_mask)

    if with_logo:
        ptit_path = OUT_DIR / "logo_ptit_report.png"
        if ptit_path.exists():
            ptit = Image.open(ptit_path).convert("RGBA").resize((104, 104), Image.Resampling.LANCZOS)
            draw.rounded_rectangle((1892, 42, 2024, 174), radius=24, fill=(255, 255, 255, 250), outline=(147, 197, 253, 255), width=4)
            img.alpha_composite(ptit, (1906, 56))
        hero_logo = Image.open(OUT_DIR / "logo_phishlens_hero.png").convert("RGBA").resize((820, 820), Image.Resampling.LANCZOS)
        img.alpha_composite(hero_logo, (1585 - 410, 590 - 410))

    img.convert("RGB").save(out_path, quality=95)


def make_dark_content_bg(out_path: Path, show_pill: bool = True) -> None:
    """Dark royal-blue content slide (Slides 6, 11) with web-app icon.svg + bottom takeaway capsule."""
    W, H = 2080, 1170
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xn, yn = xx / W, yy / H

    r = 20 * (1 - xn) + 2 * xn
    g = 24 * (1 - xn) + 126 * xn + 18 * yn
    b = 148 * (1 - xn) + 230 * xn + 10 * yn
    arr = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    arr[:12, :] = rainbow_rgb(xn[:12, :])

    img = Image.fromarray(arr, "RGB").convert("RGBA")
    draw = ImageDraw.Draw(img)

    small_logo = Image.open(OUT_DIR / "logo_phishlens_small.png").convert("RGBA").resize((86, 86), Image.Resampling.LANCZOS)
    img.alpha_composite(small_logo, (72, 34))
    draw.line((465, 52, 465, 102), fill=(92, 225, 255, 210), width=4)
    draw.rounded_rectangle((1835, 48, 1980, 114), radius=18, fill=(223, 255, 28, 255), outline=(16, 25, 71, 255), width=5)

    bx0, bx1, by0, by1 = 114, 412, 260, 270
    bw = bx1 - bx0
    bg = rainbow_rgb(np.linspace(0, 1, bw)[None, :]).repeat(by1 - by0, axis=0)
    bimg = Image.fromarray(bg, "RGB").convert("RGBA")
    bmask = Image.new("L", (bw, by1 - by0), 0)
    ImageDraw.Draw(bmask).rounded_rectangle((0, 0, bw, by1 - by0), radius=5, fill=255)
    img.paste(bimg, (bx0, by0), bmask)

    if show_pill:
        px0, py0, px1, py1 = 114, 948, 1966, 1074
        pw, ph = px1 - px0, py1 - py0
        t = np.linspace(0, 1, pw)[None, :]
        pr = np.interp(t, [0, 1], [134, 92]).astype(np.uint8)
        pg = np.interp(t, [0, 1], [122, 46]).astype(np.uint8)
        pb = np.interp(t, [0, 1], [248, 228]).astype(np.uint8)
        pill_arr = np.stack([pr, pg, pb], axis=-1).repeat(ph, axis=0)
        pill_img = Image.fromarray(pill_arr, "RGB").convert("RGBA")
        pmask = Image.new("L", (pw, ph), 0)
        ImageDraw.Draw(pmask).rounded_rectangle((0, 0, pw, ph), radius=ph // 2, fill=255)
        img.paste(pill_img, (px0, py0), pmask)
        draw.rounded_rectangle((px0, py0, px1, py1), radius=ph // 2, outline=(255, 255, 255, 240), width=5)
        draw.ellipse((px0 + 30, py0 + ph // 2 - 18, px0 + 66, py0 + ph // 2 + 18), outline=(255, 255, 255, 255), width=5)
        draw.ellipse((px0 + 42, py0 + ph // 2 - 6, px0 + 54, py0 + ph // 2 + 6), fill=(255, 255, 255, 255))

    img.convert("RGB").save(out_path, quality=95)


def make_light_content_bg(out_path: Path, show_pill: bool = True) -> None:
    """Light white PhishLens slide with rainbow rounded border & web-app icon.svg."""
    W, H = 2080, 1170
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xn = xx / W

    img = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    img.paste(Image.fromarray(rainbow_rgb(xn[:12, :]), "RGB"), (0, 0))

    frame_grad = rainbow_rgb((xx / W * 0.85 + yy / H * 0.15))
    frame_img = Image.fromarray(frame_grad, "RGB").convert("RGBA")
    border_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(border_mask).rounded_rectangle((34, 26, W - 34, H - 32), radius=34, outline=255, width=7)
    img.paste(frame_img, (0, 0), border_mask)

    draw = ImageDraw.Draw(img)
    small_logo = Image.open(OUT_DIR / "logo_phishlens_small.png").convert("RGBA").resize((84, 84), Image.Resampling.LANCZOS)
    img.alpha_composite(small_logo, (72, 40))
    draw.line((465, 56, 465, 106), fill=(185, 198, 228, 255), width=4)
    draw.rounded_rectangle((1835, 48, 1980, 114), radius=18, fill=(223, 255, 28, 255), outline=(16, 25, 71, 255), width=5)

    bx0, bx1, by0, by1 = 114, 412, 260, 270
    bw = bx1 - bx0
    bg = rainbow_rgb(np.linspace(0, 1, bw)[None, :]).repeat(by1 - by0, axis=0)
    bimg = Image.fromarray(bg, "RGB").convert("RGBA")
    bmask = Image.new("L", (bw, by1 - by0), 0)
    ImageDraw.Draw(bmask).rounded_rectangle((0, 0, bw, by1 - by0), radius=5, fill=255)
    img.paste(bimg, (bx0, by0), bmask)

    if show_pill:
        px0, py0, px1, py1 = 114, 962, 1966, 1072
        pw, ph = px1 - px0, py1 - py0
        draw.rounded_rectangle((px0, py0 + 6, px1, py1 + 6), radius=ph // 2, outline=(21, 28, 105, 230), width=5)
        t = np.linspace(0, 1, pw)[None, :]
        pr = np.interp(t, [0, 1], [134, 92]).astype(np.uint8)
        pg = np.interp(t, [0, 1], [122, 46]).astype(np.uint8)
        pb = np.interp(t, [0, 1], [248, 228]).astype(np.uint8)
        pill_arr = np.stack([pr, pg, pb], axis=-1).repeat(ph, axis=0)
        pill_img = Image.fromarray(pill_arr, "RGB").convert("RGBA")
        pmask = Image.new("L", (pw, ph), 0)
        ImageDraw.Draw(pmask).rounded_rectangle((0, 0, pw, ph), radius=ph // 2, fill=255)
        img.paste(pill_img, (px0, py0), pmask)
        draw.rounded_rectangle((px0, py0, px1, py1), radius=ph // 2, outline=(255, 255, 255, 230), width=4)
        draw.ellipse((px0 + 28, py0 + ph // 2 - 16, px0 + 60, py0 + ph // 2 + 16), outline=(255, 255, 255, 255), width=4)
        draw.ellipse((px0 + 39, py0 + ph // 2 - 5, px0 + 49, py0 + ph // 2 + 5), fill=(255, 255, 255, 255))

    img.convert("RGB").save(out_path, quality=95)


def make_dark_conclusion_bg(out_path: Path) -> None:
    """Clean 2D dark diagonal split conclusion slide (real web-app screenshot placed on top in PPTX)."""
    make_dark_hero_bg(out_path, with_logo=False)
    img = Image.open(out_path).convert("RGBA")
    W, H = img.size
    yy, xx = np.mgrid[0:240, 0:1080].astype(np.float32)
    xn, yn = xx / W, yy / H
    lr = np.clip(46 * (1 - xn) + 12 * xn - 10 * yn, 0, 255).astype(np.uint8)
    lg = np.clip(24 * (1 - xn) + 28 * xn + 8 * yn, 0, 255).astype(np.uint8)
    lb = np.clip(148 * (1 - xn) + 110 * xn - 15 * yn, 0, 255).astype(np.uint8)
    img.paste(Image.fromarray(np.stack([lr, lg, lb], axis=-1), "RGB").convert("RGBA"), (0, 0))

    yy2, xx2 = np.mgrid[480:530, 100:960].astype(np.float32)
    xn2, yn2 = xx2 / W, yy2 / H
    lr2 = np.clip(46 * (1 - xn2) + 12 * xn2 - 10 * yn2, 0, 255).astype(np.uint8)
    lg2 = np.clip(24 * (1 - xn2) + 28 * xn2 + 8 * yn2, 0, 255).astype(np.uint8)
    lb2 = np.clip(148 * (1 - xn2) + 110 * xn2 - 15 * yn2, 0, 255).astype(np.uint8)
    img.paste(Image.fromarray(np.stack([lr2, lg2, lb2], axis=-1), "RGB").convert("RGBA"), (100, 480))

    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((112, 98, 496, 168), radius=20, fill=(223, 255, 28, 255), outline=(16, 25, 71, 255), width=5)

    # Small web-app icon.svg at bottom-left
    small_logo = Image.open(OUT_DIR / "logo_phishlens_small.png").convert("RGBA").resize((68, 68), Image.Resampling.LANCZOS)
    img.alpha_composite(small_logo, (112, 1020))

    img.convert("RGB").save(out_path, quality=95)


def make_2d_infra_ssl_chart(out_path: Path) -> None:
    """Flat 2D bar comparison plotted directly from infrastructure_study.json (Slide 13)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.8, 4.6), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")

    l1 = ["Structure +\nText", "+ Domain\nAge", "+ DNS\nRecords", "+ Age &\nDNS"]
    v1 = [88.84, 88.76, 89.93, 90.37]
    c1 = ["#64748B", "#3B82F6", "#5C3EDE", "#036D72"]
    b1 = ax1.bar(l1, v1, color=c1, width=0.58, edgecolor="#101947", linewidth=1.2, zorder=3)
    ax1.set_ylim(85, 92.5)
    ax1.set_ylabel("F1 Score (%)", fontweight="bold", color="#101947", fontsize=10)
    ax1.set_title("Controlled Complete Cases\n(Kaggle 2026 · n = 8,818)", fontweight="bold", color="#151C69", fontsize=10.8, pad=8)
    ax1.grid(axis="y", linestyle="--", alpha=0.45, zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.tick_params(axis="x", labelsize=8.8, colors="#101947")
    for bar, val in zip(b1, v1):
        ax1.text(bar.get_x() + bar.get_width() / 2, val + 0.18, f"{val:.2f}%", ha="center", va="bottom", fontweight="bold", fontsize=9.5, color="#101947")
    ax1.annotate("+1.54 pp", xy=(3, 91.05), xytext=(1.75, 91.85),
                 arrowprops=dict(arrowstyle="->", color="#036D72", lw=1.8),
                 fontsize=9.5, fontweight="bold", color="#036D72")

    l2 = ["7 URL\nFeatures", "+ Age, DNS\n& Traffic", "+ SSLfinal\nState"]
    v2 = [71.82, 78.45, 90.53]
    c2 = ["#38B6FF", "#7C3AED", "#AE174F"]
    b2 = ax2.bar(l2, v2, color=c2, width=0.54, edgecolor="#101947", linewidth=1.2, zorder=3)
    ax2.set_ylim(60, 99)
    ax2.set_title("Separate SSL Study\n(UCI 327 · 5-Fold · n = 11,055)", fontweight="bold", color="#151C69", fontsize=10.8, pad=8)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.tick_params(axis="x", labelsize=8.8, colors="#101947")
    for bar, val in zip(b2, v2):
        ax2.text(bar.get_x() + bar.get_width() / 2, val + 0.8, f"{val:.2f}%", ha="center", va="bottom", fontweight="bold", fontsize=9.5, color="#101947")
    ax2.annotate("+12.08 pp", xy=(2, 93.6), xytext=(0.65, 95.2),
                 arrowprops=dict(arrowstyle="->", color="#AE174F", lw=1.8),
                 fontsize=9.5, fontweight="bold", color="#AE174F")

    plt.tight_layout(pad=1.6)
    plt.savefig(out_path, dpi=220, facecolor="#FFFFFF")
    plt.close(fig)


def make_pipeline_diagram(out_path: Path) -> None:
    """Clean flat 2D 6-stage PhishLens workflow diagram (Slide 2)."""
    fig, ax = plt.subplots(figsize=(11.8, 2.35), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0, 12.0)
    ax.set_ylim(0, 2.4)
    ax.axis("off")

    stages = [
        ("PHASE 0-1", "Audit & Collect", "UCI 967 (235.8k)\nSHA-256 · Leakage", "#151C69"),
        ("PHASE 2-3", "EDA & Group Split", "231.7k clean rows\n0% group overlap", "#1D4ED8"),
        ("PHASE 4-5", "Ablation & Tuning", "Track A (46) vs B (19)\nHGB Val F1 = 99.75%", "#5C3EDE"),
        ("PHASE 6-8", "Test & Bias Check", "Test F1 = 99.71%\n43/49 www misses", "#AE174F"),
        ("CH. 5 & 6", "SQLite & Cosine", "231.7k SQL profiles\nTop-5 P@5 = 97.8%", "#036D72"),
        ("PHISHLENS", "v2.1 Web App", "Dual Host + Path\nSubdomain & Demo", "#0F766E"),
    ]
    xs = np.linspace(0.12, 10.12, 6)
    bw, bh = 1.72, 1.85
    for idx, (tag, title, desc, col) in enumerate(stages):
        x = xs[idx]
        ax.add_patch(FancyBboxPatch((x, 0.24), bw, bh, boxstyle="round,pad=0.04,rounding_size=0.14",
                                    facecolor="#FFFFFF", edgecolor="#101947", linewidth=1.6, zorder=2))
        ax.add_patch(FancyBboxPatch((x + 0.06, 1.60), bw - 0.12, 0.40, boxstyle="round,pad=0.02,rounding_size=0.10",
                                    facecolor=col, edgecolor="none", zorder=3))
        ax.text(x + bw / 2, 1.80, tag, color="#FFFFFF", fontsize=9.2, fontweight="bold", ha="center", va="center", zorder=4)
        ax.text(x + bw / 2, 1.22, title, color="#101947", fontsize=10.2, fontweight="bold", ha="center", va="center", zorder=4)
        ax.text(x + bw / 2, 0.66, desc, color="#4F6187", fontsize=8.4, ha="center", va="center", linespacing=1.35, zorder=4)

        if idx < 5:
            ax.annotate("", xy=(xs[idx + 1] - 0.03, 1.16), xytext=(x + bw + 0.05, 1.16),
                        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.35", color="#5C3EDE", lw=2.2), zorder=5)

    plt.tight_layout(pad=0.1)
    plt.savefig(out_path, dpi=220, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    print("1. Creating exact 2D web-app SVG logos...")
    draw_webapp_shield_hero(OUT_DIR / "logo_phishlens_hero.png", size=840)
    draw_webapp_icon_svg(OUT_DIR / "logo_phishlens_small.png", size=260)

    print("2. Creating HD 2080x1170 2D PhishLens slide canvases...")
    make_dark_hero_bg(OUT_DIR / "bg_dark_hero.png", with_logo=True)
    make_dark_content_bg(OUT_DIR / "bg_dark_content.png", show_pill=True)
    make_light_content_bg(OUT_DIR / "bg_light_pill.png", show_pill=True)
    make_dark_conclusion_bg(OUT_DIR / "bg_dark_conclusion.png")

    print("3. Rendering 2D data chart & pipeline diagram...")
    make_2d_infra_ssl_chart(OUT_DIR / "chart_2d_infra_ssl.png")
    make_pipeline_diagram(OUT_DIR / "chart_pipeline_flow.png")
    print("All clean 2D assets saved to:", OUT_DIR)


if __name__ == "__main__":
    main()
