#!/usr/bin/env python3
"""
生成实验报告所需的 300 DPI 高清原理框图与程序流程图：
- figures/fig0_system_architecture.png
- figures/fig0b_software_flowchart.png
"""

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

BASE_DIR = Path(__file__).resolve().parent.parent
FIG_DIR = BASE_DIR / "figures"

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

COLOR_SLATE = "#4A6572"
COLOR_SLATE_LIGHT = "#EDF2F5"
COLOR_TERRA = "#C27A5E"
COLOR_TERRA_LIGHT = "#FBF2EE"
COLOR_BLUE_GRAY = "#7B93A0"
COLOR_BG_GRAY = "#F7F9FA"
COLOR_TEXT = "#1F2933"
COLOR_SUBTEXT = "#4B5563"


def draw_box(ax, x, y, w, h, title, subtitle="", facecolor=COLOR_SLATE_LIGHT,
             edgecolor=COLOR_SLATE, lw=1.6, title_size=10.0, sub_size=8.3,
             title_color=COLOR_TEXT, radius=1.2):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.2,rounding_size={radius}",
        facecolor=facecolor, edgecolor=edgecolor, linewidth=lw, zorder=3
    )
    ax.add_patch(box)
    cx = x + w / 2.0
    if subtitle:
        ax.text(cx, y + h * 0.66, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold", color=title_color, zorder=4)
        ax.text(cx, y + h * 0.30, subtitle, ha="center", va="center",
                fontsize=sub_size, color=COLOR_SUBTEXT, linespacing=1.35, zorder=4)
    else:
        ax.text(cx, y + h / 2.0, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold", color=title_color, zorder=4)
    return box


def draw_arrow(ax, pts, color=COLOR_SLATE, lw=1.6, label=None, label_pos=None,
               label_color=COLOR_TEXT, style="-|>"):
    if len(pts) == 2:
        arr = FancyArrowPatch(
            pts[0], pts[1],
            arrowstyle=f"{style},head_length=6,head_width=3.5",
            color=color, linewidth=lw, zorder=2
        )
        ax.add_patch(arr)
    else:
        xs = [p[0] for p in pts[:-1]]
        ys = [p[1] for p in pts[:-1]]
        ax.plot(xs, ys, color=color, linewidth=lw, solid_capstyle="round", zorder=2)
        arr = FancyArrowPatch(
            pts[-2], pts[-1],
            arrowstyle=f"{style},head_length=6,head_width=3.5",
            color=color, linewidth=lw, zorder=2
        )
        ax.add_patch(arr)
    if label and label_pos:
        ax.text(label_pos[0], label_pos[1], label, ha="center", va="center",
                fontsize=8.2, fontweight="bold", color=label_color,
                bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.88),
                zorder=5)


def build_architecture_diagram():
    fig, ax = plt.subplots(figsize=(10.6, 5.6), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 56)
    ax.axis("off")

    ax.text(50, 53.3, "基于 LY-F2 的温湿度声速补偿超声波测距与抗噪预警系统总体架构",
            ha="center", va="center", fontsize=12.5, fontweight="bold", color=COLOR_TEXT)

    # 三列区域背景虚线框
    zones = [
        (2.0, 3.0, 28.0, 46.5, "感知与人机输入层", COLOR_BLUE_GRAY),
        (35.0, 6.0, 30.0, 41.5, "核心控制与算法解算层", COLOR_TERRA),
        (70.0, 3.0, 28.0, 46.5, "显示、预警与上位机层", COLOR_SLATE),
    ]
    for zx, zy, zw, zh, zlabel, zcol in zones:
        bg = FancyBboxPatch(
            (zx, zy), zw, zh,
            boxstyle="round,pad=0.2,rounding_size=1.5",
            facecolor=COLOR_BG_GRAY, edgecolor=zcol, linewidth=1.1, linestyle="--", alpha=0.85, zorder=1
        )
        ax.add_patch(bg)
        ax.text(zx + zw / 2.0, zy + zh - 2.1, zlabel, ha="center", va="center",
                fontsize=9.5, fontweight="bold", color=zcol, zorder=2)

    # 左列：传感器与按键
    draw_box(ax, 4.0, 35.0, 24.0, 9.5,
             "HC-SR04 超声波模块",
             "Trig → D9 (10 μs 触发)\nEcho → D8 (25 ms 超时门限)",
             facecolor="white", edgecolor=COLOR_SLATE)
    draw_box(ax, 4.0, 20.5, 24.0, 9.5,
             "DHT11 数字温湿度模块",
             "DATA → A0 (D14) 单总线\n4.7k/10kΩ 上拉至 5V (2 s 周期)",
             facecolor="white", edgecolor=COLOR_SLATE)
    draw_box(ax, 4.0, 6.0, 24.0, 9.5,
             "双交互功能按键",
             "KEY_MODE → D7 (COMP/RAW/HOLD)\nKEY_THR → D6 (15/30/50cm/OFF)",
             facecolor="white", edgecolor=COLOR_SLATE)

    # 中列：LY-F2 主控板及内部模块
    core = FancyBboxPatch(
        (36.8, 8.2), 26.4, 34.8,
        boxstyle="round,pad=0.2,rounding_size=1.4",
        facecolor=COLOR_TERRA_LIGHT, edgecolor=COLOR_TERRA, linewidth=2.0, zorder=2
    )
    ax.add_patch(core)
    ax.text(50.0, 40.5, "LY-F2 v3.0 主控板", ha="center", va="center",
            fontsize=11.0, fontweight="bold", color="#8C4830", zorder=4)
    ax.text(50.0, 37.8, "ATmega328P @ 16 MHz (UNO R3 兼容)", ha="center", va="center",
            fontsize=8.4, color=COLOR_SUBTEXT, zorder=4)

    draw_box(ax, 38.6, 28.0, 22.8, 7.2,
             "非阻塞 millis() 时间片调度",
             "超声 50 ms | DHT11 2 s | LCD 250 ms",
             facecolor="white", edgecolor=COLOR_TERRA, lw=1.3, title_size=9.2, sub_size=7.9)
    draw_box(ax, 38.6, 19.0, 22.8, 7.2,
             "5 帧去极值中位值平均滤波",
             "有效脉宽 115~20000 μs · 剔极值求中均",
             facecolor="white", edgecolor=COLOR_TERRA, lw=1.3, title_size=9.2, sub_size=7.9)
    draw_box(ax, 38.6, 10.0, 22.8, 7.2,
             "温湿度双参数声速补偿解算",
             "v = 331.4 + 0.607T + 0.0124RH (m/s)",
             facecolor="white", edgecolor=COLOR_TERRA, lw=1.3, title_size=9.2, sub_size=7.9)

    # 右列：LCD、蜂鸣器/LED、上位机
    draw_box(ax, 72.0, 35.0, 24.0, 9.5,
             "LCD1602 液晶屏 (4-bit)",
             "RS D12 / E D11 / RW GND\nD4–D7 → D5–D2 · V0 100kΩ 调偏压",
             facecolor="white", edgecolor=COLOR_SLATE)
    draw_box(ax, 72.0, 20.5, 24.0, 9.5,
             "三级声光预警执行单元",
             "无源蜂鸣器 → D10 (Timer2 tone)\n报警 LED → D13 (串 220Ω 同步)",
             facecolor="white", edgecolor=COLOR_SLATE)
    draw_box(ax, 72.0, 6.0, 24.0, 9.5,
             "上位机 Python 数据平台",
             "USB-UART (CH340) 115200 bps\n200 ms/帧 10 列 CSV 采集与绘图",
             facecolor="white", edgecolor=COLOR_SLATE)

    # 连接箭头
    draw_arrow(ax, [(28.2, 39.8), (32.5, 39.8), (32.5, 31.6), (36.6, 31.6)], color=COLOR_SLATE)
    draw_arrow(ax, [(28.2, 25.2), (36.6, 25.2)], color=COLOR_SLATE)
    draw_arrow(ax, [(28.2, 10.8), (32.5, 10.8), (32.5, 19.0), (36.6, 19.0)], color=COLOR_SLATE)

    draw_arrow(ax, [(63.4, 31.6), (67.5, 31.6), (67.5, 39.8), (71.8, 39.8)], color=COLOR_TERRA)
    draw_arrow(ax, [(63.4, 25.2), (71.8, 25.2)], color=COLOR_TERRA)
    draw_arrow(ax, [(63.4, 18.8), (67.5, 18.8), (67.5, 10.8), (71.8, 10.8)], color=COLOR_TERRA)

    fig.tight_layout(pad=0.3)
    out = FIG_DIR / "fig0_system_architecture.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("Generated:", out)


def build_flowchart_diagram():
    fig, ax = plt.subplots(figsize=(9.8, 6.9), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 74)
    ax.axis("off")

    ax.text(50, 71.5, "主程序非阻塞时间片轮询与多级声光预警流程图",
            ha="center", va="center", fontsize=12.5, fontweight="bold", color=COLOR_TEXT)

    # 主干（居中偏左 x=15..51, 中心 x=33）
    draw_box(ax, 15.0, 61.5, 36.0, 6.8,
             "上电初始化 (setup)",
             "初始化 LCD1602 / DHT11 / 串口 115200 bps\n短鸣 2 kHz，delay(1000) 等待温湿度稳定",
             facecolor=COLOR_SLATE_LIGHT, edgecolor=COLOR_SLATE, radius=2.4)

    draw_box(ax, 15.0, 51.0, 36.0, 6.8,
             "非阻塞按键扫描与消抖 (30 ms)",
             "KEY_MODE 切换 COMP/RAW/HOLD | KEY_THR 切换阈值",
             facecolor="white", edgecolor=COLOR_SLATE)

    draw_box(ax, 15.0, 40.5, 36.0, 6.8,
             "DHT11 周期判断 (now - lastDhtMs >= 2000 ms)",
             "满足周期则触发右侧温湿度更新，否则直接跳过",
             facecolor=COLOR_TERRA_LIGHT, edgecolor=COLOR_TERRA)

    draw_box(ax, 15.0, 29.8, 36.0, 6.8,
             "超声测距周期判断 (now - lastSampleMs >= 50 ms)",
             "满足周期则触发右侧采脉宽、去极值滤波与声速补偿",
             facecolor=COLOR_TERRA_LIGHT, edgecolor=COLOR_TERRA)

    draw_box(ax, 15.0, 17.5, 36.0, 8.2,
             "三级声光预警状态机 (updateAlarm)",
             "Hold/OFF/安全(>THR): 静默 | 警戒(0.5THR~THR): 缓鸣 1500Hz\n近场危险(<=0.5THR): 急鸣 2400Hz (D10 蜂鸣器 + D13 LED)",
             facecolor="white", edgecolor=COLOR_SLATE)

    draw_box(ax, 15.0, 5.2, 36.0, 8.0,
             "LCD1602 定时刷新与串口 CSV 上传",
             "LCD (250 ms): 16×2 定长覆盖防闪烁\nUART (200 ms): 输出 10 字段 CSV 实时数据帧",
             facecolor=COLOR_SLATE_LIGHT, edgecolor=COLOR_SLATE)

    # 右侧支路框
    draw_box(ax, 59.0, 40.5, 37.0, 6.8,
             "更新 DHT11 温湿度 (updateDht11)",
             "读取 T, RH 缓存；若返回 NaN 则保留上次有效值",
             facecolor="white", edgecolor=COLOR_BLUE_GRAY, title_size=9.5, sub_size=8.0)

    draw_box(ax, 59.0, 23.6, 37.0, 12.6,
             "HC-SR04 采样、滤波与声速补偿",
             "1. D9 发 10 μs 触发，pulseIn(D8, 25 ms) 测脉宽\n"
             "2. 有效性门限过滤：115 μs <= us <= 20000 μs\n"
             "3. N=5 环形窗排序，去首尾极值求中间 3 帧均值\n"
             "4. v = 331.4 + 0.607T + 0.0124RH -> 解算 comp_cm",
             facecolor="white", edgecolor=COLOR_BLUE_GRAY, title_size=9.5, sub_size=7.9)

    # 主干垂直连接
    draw_arrow(ax, [(33.0, 61.3), (33.0, 58.0)], color=COLOR_SLATE)
    draw_arrow(ax, [(33.0, 50.8), (33.0, 47.5)], color=COLOR_SLATE)
    draw_arrow(ax, [(33.0, 40.3), (33.0, 36.8)], color=COLOR_SLATE, label="否", label_pos=(31.0, 38.6))
    draw_arrow(ax, [(33.0, 29.6), (33.0, 25.9)], color=COLOR_SLATE, label="否", label_pos=(31.0, 27.8))
    draw_arrow(ax, [(33.0, 17.3), (33.0, 13.4)], color=COLOR_SLATE)

    # 右侧分支连接（返回线在 y=38.6 汇入主干，完全避开下方“是”标签）
    draw_arrow(ax, [(51.2, 43.9), (58.8, 43.9)], color=COLOR_TERRA, label="是", label_pos=(54.8, 45.4))
    draw_arrow(ax, [(77.5, 40.3), (77.5, 38.6), (33.3, 38.6)],
               color=COLOR_BLUE_GRAY, lw=1.4)

    draw_arrow(ax, [(51.2, 33.2), (55.0, 33.2), (55.0, 30.0), (58.8, 30.0)],
               color=COLOR_TERRA, label="是", label_pos=(54.8, 34.7))
    draw_arrow(ax, [(77.5, 23.4), (77.5, 21.6), (51.2, 21.6)], color=COLOR_BLUE_GRAY, lw=1.5)

    # 左侧 loop() 循环返回线
    draw_arrow(ax, [(14.8, 9.2), (6.0, 9.2), (6.0, 54.4), (14.8, 54.4)],
               color=COLOR_TERRA, lw=1.8, label="loop() 主循环持续轮询", label_pos=(6.0, 32.0), label_color="#8C4830")

    fig.tight_layout(pad=0.3)
    out = FIG_DIR / "fig0b_software_flowchart.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("Generated:", out)


if __name__ == "__main__":
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    build_architecture_diagram()
    build_flowchart_diagram()
