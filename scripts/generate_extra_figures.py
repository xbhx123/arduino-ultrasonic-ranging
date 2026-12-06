#!/usr/bin/env python3
"""
生成补充高清配图 (300 DPI)：
1. figures/fig0c_sound_speed_model.png   —— 温湿度声速双参数补偿物理模型与固定声速系统误差曲线
2. figures/fig3_demo_keyframes.png       —— 三级声光预警实拍视频关键帧序列（安全 / 警戒 / 近场危险）
3. figures/fig4_spike_zoom_and_steady.png —— 单帧毛刺剥离局部放大与末尾稳态收敛特征对比
"""

import csv
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from matplotlib.patches import FancyBboxPatch

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
FIG_DIR = BASE_DIR / "figures"
FRAME_DIR = Path(
    r"C:\Users\姜世骥\.gemini\antigravity\brain\6c5bc4b0-9b53-4a85-bfa4-3bba0cc6dbcf\scratch\vid_frames"
)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

COLOR_SLATE = "#4A6572"
COLOR_BLUE_GRAY = "#7B93A0"
COLOR_TERRA = "#C27A5E"
COLOR_DARK = "#2C3E50"
COLOR_WARN = "#D97706"


def build_sound_speed_figure():
    T = np.linspace(0.0, 40.0, 200)
    v_rh0 = 331.4 + 0.607 * T + 0.0124 * 0.0
    v_rh50 = 331.4 + 0.607 * T + 0.0124 * 50.0
    v_rh100 = 331.4 + 0.607 * T + 0.0124 * 100.0

    # 本次实测平均工况点 (27.55°C, 46% RH -> 348.69 m/s)
    t_exp, h_exp = 27.55, 46.0
    v_exp = 331.4 + 0.607 * t_exp + 0.0124 * h_exp

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 3.85), dpi=300)

    # 左图：声速随温度与湿度变化曲线
    ax1.plot(T, v_rh0, "--", color=COLOR_BLUE_GRAY, lw=1.4, label="RH = 0% (干空气)")
    ax1.plot(T, v_rh50, "-", color=COLOR_SLATE, lw=1.8, label="RH = 50% (常温室内)")
    ax1.plot(T, v_rh100, ":", color=COLOR_DARK, lw=1.6, label="RH = 100% (饱和湿空气)")
    ax1.axhline(340.0, color="#6B7280", linestyle="-.", lw=1.1, label="常规硬编码基准 340.0 m/s")
    ax1.scatter([t_exp], [v_exp], color=COLOR_TERRA, s=55, zorder=5)
    ax1.annotate(
        f"实测工况 (27.6°C, 46%)\nv = {v_exp:.1f} m/s (+2.56%)",
        xy=(t_exp, v_exp),
        xytext=(10.5, 353.2),
        fontsize=8.2,
        fontweight="bold",
        color="#8C4830",
        arrowprops=dict(arrowstyle="->", color=COLOR_TERRA, lw=1.3),
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#FBF2EE", edgecolor=COLOR_TERRA, lw=1.0),
    )
    ax1.set_xlabel("环境温度 $T$ (°C)")
    ax1.set_ylabel("空气声速 $v$ (m/s)")
    ax1.set_title("(a) 空气声速温湿度双参数补偿曲线")
    ax1.set_xlim(0, 40)
    ax1.set_ylim(330, 359)
    ax1.grid(True, linestyle=":", alpha=0.55)
    ax1.legend(loc="lower right", fontsize=7.8, frameon=True)

    # 右图：硬编码 340 m/s 引入的系统绝对偏差
    d_true = np.linspace(0.0, 200.0, 200)
    bias_cm = d_true * (340.0 / v_exp - 1.0)
    ax2.plot(d_true, bias_cm, "-", color=COLOR_TERRA, lw=2.0, label="340 m/s 硬编码系统偏差")
    ax2.fill_between(d_true, bias_cm, 0, color=COLOR_TERRA, alpha=0.14)
    ax2.axhline(0.0, color=COLOR_SLATE, linestyle="--", lw=1.1, label="温湿度补偿后零系统偏置")

    for d_mark in (20.0, 100.0, 200.0):
        b_val = d_mark * (340.0 / v_exp - 1.0)
        ax2.scatter([d_mark], [b_val], color=COLOR_DARK, s=30, zorder=5)
        if d_mark == 20.0:
            offset_xy = (14.0, b_val - 0.65)
        elif d_mark == 100.0:
            offset_xy = (d_mark + 6.0, b_val + 0.35)
        else:
            offset_xy = (138.0, b_val + 0.50)
        ax2.annotate(
            f"{d_mark:.0f} cm: {b_val:+.2f} cm",
            xy=(d_mark, b_val),
            xytext=offset_xy,
            fontsize=8.0,
            color=COLOR_DARK,
        )

    ax2.set_xlabel("真实目标距离 $d_{\\mathrm{true}}$ (cm)")
    ax2.set_ylabel("测距系统偏差 $\\Delta d$ (cm)")
    ax2.set_title("(b) 未补偿固定声速引起的测距偏低误差")
    ax2.set_xlim(0, 205)
    ax2.set_ylim(-5.6, 0.7)
    ax2.grid(True, linestyle=":", alpha=0.55)
    ax2.legend(loc="lower left", fontsize=7.8, frameon=True)

    fig.tight_layout(pad=1.0)
    out = FIG_DIR / "fig0c_sound_speed_model.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("Generated:", out)


def build_keyframes_figure():
    specs = [
        ("frame_1.0.jpg", "(a) 安全区 (d = 30.5 cm > 30 cm)", "蜂鸣器静默 · 报警 LED 熄灭", COLOR_SLATE),
        ("frame_4.4.jpg", "(b) 警戒区 (d = 16.1 cm ∈ 15~30 cm)", "1500 Hz 间歇缓鸣 · LED 慢闪", COLOR_WARN),
        ("frame_7.5.jpg", "(c) 近场危险区 (d = 10.2 cm ≤ 15 cm)", "2400 Hz 高频急鸣 · LED 快闪", COLOR_TERRA),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.2), dpi=300)
    for ax, (fname, title_top, status_bot, col) in zip(axes, specs):
        img = mpimg.imread(FRAME_DIR / fname)
        ax.imshow(img)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_edgecolor(col)
            spine.set_linewidth(2.2)
        ax.set_title(title_top, fontsize=9.0, fontweight="bold", color=col, pad=6)
        ax.set_xlabel(status_bot, fontsize=8.4, fontweight="bold", color="#1F2933", labelpad=5)

    fig.suptitle("三级近场声光预警实拍演示关键帧序列（阈值 THR = 30 cm，模式 COMP）",
                 fontsize=10.8, fontweight="bold", color="#1F2933", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.94], pad=0.7)
    out = FIG_DIR / "fig3_demo_keyframes.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("Generated:", out)


def build_spike_zoom_and_steady():
    with open(DATA_DIR / "noise_data.csv", "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    t0 = int(rows[0]["time_ms"])
    t_s = np.array([(int(r["time_ms"]) - t0) / 1000.0 for r in rows])
    raw_arr = np.array([float(r["raw_340_cm"]) for r in rows])
    filt_arr = np.array([float(r["filt_340_cm"]) for r in rows])
    comp_arr = np.array([float(r["comp_cm"]) for r in rows])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 3.85), dpi=300)

    # 左图：1.0s ~ 4.2s 单帧突发毛刺抑制局部放大
    m1 = (t_s >= 1.0) & (t_s <= 4.2)
    ax1.plot(t_s[m1], raw_arr[m1], "--o", markersize=3.5, color=COLOR_BLUE_GRAY, lw=1.3,
             label="原始单次采样 (340 m/s)")
    ax1.plot(t_s[m1], filt_arr[m1], "-s", markersize=3.2, color=COLOR_SLATE, lw=1.7,
             label="去极值中位平均滤波 (340 m/s)")
    ax1.plot(t_s[m1], comp_arr[m1], "-", color=COLOR_TERRA, lw=1.9,
             label="滤波 + 温湿度声速补偿")

    # 标注第10帧与第17帧毛刺
    ax1.annotate(
        f"第 10 帧毛刺\n原始 {raw_arr[9]:.2f} → 滤波 {filt_arr[9]:.2f} cm",
        xy=(t_s[9], raw_arr[9]),
        xytext=(1.15, 7.3),
        fontsize=7.8,
        color="#1F2933",
        arrowprops=dict(arrowstyle="->", color=COLOR_BLUE_GRAY, lw=1.2),
        bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=COLOR_BLUE_GRAY, lw=0.9),
    )
    ax1.annotate(
        f"第 17 帧毛刺\n原始 {raw_arr[16]:.2f} → 滤波 {filt_arr[16]:.2f} cm",
        xy=(t_s[16], raw_arr[16]),
        xytext=(2.55, 10.6),
        fontsize=7.8,
        color="#1F2933",
        arrowprops=dict(arrowstyle="->", color=COLOR_BLUE_GRAY, lw=1.2),
        bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=COLOR_BLUE_GRAY, lw=0.9),
    )
    ax1.set_xlabel("采集时间 $t$ (s)")
    ax1.set_ylabel("测量距离 $d$ (cm)")
    ax1.set_title("(a) 孤立单帧突发尖峰毛刺剥离局部放大")
    ax1.set_ylim(4.0, 22.0)
    ax1.grid(True, linestyle=":", alpha=0.55)
    ax1.legend(loc="lower right", fontsize=7.6, frameon=True)

    # 右图：17.6s ~ 20.0s 末尾静态无遮挡稳态收敛
    m2 = t_s >= 17.6
    ax2.plot(t_s[m2], raw_arr[m2], "--o", markersize=3.5, color=COLOR_BLUE_GRAY, lw=1.3,
             label="原始单次采样 (340 m/s, σ=0.003 cm)")
    ax2.plot(t_s[m2], filt_arr[m2], "-s", markersize=3.2, color=COLOR_SLATE, lw=1.8,
             label="去极值滤波 (340 m/s, σ=0.000 cm)")
    ax2.plot(t_s[m2], comp_arr[m2], "-^", markersize=3.5, color=COLOR_TERRA, lw=1.9,
             label="滤波 + 补偿 (348.7 m/s, ~19.38 cm)")

    ax2.annotate(
        "",
        xy=(19.1, 19.378),
        xytext=(19.1, 18.89),
        arrowprops=dict(arrowstyle="<->", color=COLOR_TERRA, lw=1.5),
    )
    ax2.text(
        18.65, 19.13, "+0.49 cm\n声速修正", ha="right", va="center",
        fontsize=8.2, fontweight="bold", color="#8C4830"
    )
    ax2.set_xlabel("采集时间 $t$ (s)")
    ax2.set_ylabel("测量距离 $d$ (cm)")
    ax2.set_title("(b) 末尾静态稳态段收敛与声速补偿偏移")
    ax2.set_ylim(18.65, 19.60)
    ax2.grid(True, linestyle=":", alpha=0.55)
    ax2.legend(loc="lower left", fontsize=7.5, frameon=True)

    fig.tight_layout(pad=1.0)
    out = FIG_DIR / "fig4_spike_zoom_and_steady.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("Generated:", out)


if __name__ == "__main__":
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    build_sound_speed_figure()
    build_keyframes_figure()
    build_spike_zoom_and_steady()
