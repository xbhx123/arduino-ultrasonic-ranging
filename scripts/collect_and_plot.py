#!/usr/bin/env python3
"""
LY-F2 超声波测距实验：免直尺滤波抗噪与声速补偿稳定性实验脚本 (DHT11 版)
用法示例:
  1. 查看串口列表:  python scripts/collect_and_plot.py ports
  2. 采集抗噪数据:  python scripts/collect_and_plot.py noise --port auto --frames 100
  3. 绘图并回填报告: python scripts/collect_and_plot.py plot
"""

import argparse
import csv
import re
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
FIG_DIR = BASE_DIR / "figures"
REPORT_DIR = BASE_DIR / "report"

CSV_COLUMNS = [
    "time_ms",
    "hum_pct",
    "temp_C",
    "raw_us",
    "raw_340_cm",
    "filt_340_cm",
    "comp_cm",
    "thr_cm",
    "mode",
    "alarm_lvl",
]


def ensure_dirs():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)


def import_serial():
    try:
        import serial
        import serial.tools.list_ports
        return serial
    except ImportError:
        print("[错误] 缺少 pyserial 库，请先运行: pip install pyserial numpy matplotlib")
        sys.exit(1)


def import_plot_libs():
    try:
        import numpy as np
        import matplotlib.pyplot as plt
        plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
        plt.rcParams["axes.unicode_minus"] = False
        plt.rcParams["figure.dpi"] = 150
        plt.rcParams["savefig.dpi"] = 300
        return np, plt
    except ImportError:
        print("[错误] 缺少 numpy 或 matplotlib，请先运行: pip install numpy matplotlib")
        sys.exit(1)


def cmd_ports(_args):
    serial = import_serial()
    ports = list(serial.tools.list_ports.comports())
    if not ports:
        print("未检测到任何串口设备，请检查 USB 线和 CH340 驱动。")
        return
    print("检测到以下串口：")
    for p in ports:
        print(f"  {p.device:8s} - {p.description}")


def resolve_port(port: str) -> str:
    if port and port.lower() != "auto":
        return port
    serial = import_serial()
    ports = list(serial.tools.list_ports.comports())
    for p in ports:
        desc = (p.description or "").upper()
        if any(k in desc for k in ("CH340", "ARDUINO", "USB-SERIAL", "CP210", "FT232")):
            return p.device
    if ports:
        return ports[0].device
    print("[错误] 未检测到任何可用串口，请先连接 LY-F2 开发板。")
    sys.exit(1)


def parse_csv_line(line: str):
    parts = line.strip().split(",")
    if len(parts) != len(CSV_COLUMNS) or parts[0] == "time_ms":
        return None
    try:
        return {
            "time_ms": int(parts[0]),
            "hum_pct": float(parts[1]),
            "temp_C": float(parts[2]),
            "raw_us": int(parts[3]),
            "raw_340_cm": float(parts[4]),
            "filt_340_cm": float(parts[5]),
            "comp_cm": float(parts[6]),
            "thr_cm": int(parts[7]),
            "mode": parts[8],
            "alarm_lvl": int(parts[9]),
        }
    except ValueError:
        return None


def open_serial(port: str, baud: int):
    serial = import_serial()
    real_port = resolve_port(port)
    ser = serial.Serial(real_port, baud, timeout=2.5)
    time.sleep(2.5)
    ser.reset_input_buffer()
    return ser, real_port


def cmd_noise(args):
    ensure_dirs()
    out_path = DATA_DIR / "noise_data.csv"
    ser, real_port = open_serial(args.port, args.baud)
    print(f"已连接 {real_port} ({args.baud} bps)。")
    print(f"开始连续采集 {args.frames} 帧数据（无需直尺测量距离；探头前放任意固定遮挡物，中途可快速挥手 1~2 次制造突发毛刺）...")

    rows = []
    try:
        while len(rows) < args.frames:
            raw = ser.readline().decode("utf-8", errors="ignore")
            parsed = parse_csv_line(raw)
            if parsed and parsed["raw_us"] > 0:
                rows.append(parsed)
                if len(rows) % 10 == 0 or len(rows) == args.frames:
                    print(
                        f"  进度: {len(rows):3d}/{args.frames} | "
                        f"raw={parsed['raw_340_cm']:.2f} cm, filt={parsed['filt_340_cm']:.2f} cm, "
                        f"comp={parsed['comp_cm']:.2f} cm (T={parsed['temp_C']:.1f}C, RH={parsed['hum_pct']:.0f}%)"
                    )
    finally:
        ser.close()

    with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\n[完成] 共保存 {len(rows)} 帧实验数据至: {out_path}")


def load_csv(path: Path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def backfill_report(stats: dict):
    tex_path = REPORT_DIR / "experiment_report.tex"
    if not tex_path.exists():
        return
    tex = tex_path.read_text(encoding="utf-8")

    new_table = (
        "\\begin{table}[H]\n"
        "\\centering\n"
        f"\\caption{{滤波抗噪与温湿度声速补偿实测统计表（样本数 $N={stats['n']}$，温度 ${stats['t_mean']:.1f}\\ ^\\circ\\mathrm{{C}}$，湿度 ${stats['h_mean']:.0f}\\%$，补偿声速 $v={stats['v_mean']:.1f}\\ \\mathrm{{m/s}}$）}}\n"
        "\\label{tab:noise_stats}\n"
        "{\\small\n"
        "\\begin{tabular}{lcccc}\n"
        "\\toprule\n"
        "数据通道 & 均值 $\\bar{d}$ (cm) & 标准差 $\\sigma$ (cm) & 极差 $R_{\\mathrm{pp}}$ (cm) & 相对固定声速修正 (cm) \\\\\n"
        "\\midrule\n"
        f"原始单次采样 ($340\\ \\mathrm{{m/s}}$) & {stats['raw_mean']:.2f} & {stats['raw_std']:.3f} & {stats['raw_pp']:.2f} & 0.00 \\\\\n"
        f"去极值中位平均滤波 ($340\\ \\mathrm{{m/s}}$) & {stats['filt_mean']:.2f} & {stats['filt_std']:.3f} & {stats['filt_pp']:.2f} & 0.00 \\\\\n"
        f"滤波 + 温湿度声速补偿 ($v(T,RH)$) & {stats['comp_mean']:.2f} & {stats['comp_std']:.3f} & {stats['comp_pp']:.2f} & {stats['comp_shift']:+.2f} \\\\\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "}\n"
        "\\end{table}\n\n"
        f"\\noindent 实测结果显示：在 $N={stats['n']}$ 帧连续采样（环境温度 ${stats['t_mean']:.1f}\\ ^\\circ\\mathrm{{C}}$、相对湿度 ${stats['h_mean']:.0f}\\%$，对应空气声速 ${stats['v_mean']:.1f}\\ \\mathrm{{m/s}}$）下，"
        f"原始单次采样标准差为 $\\sigma_{{\\mathrm{{raw}}}} = {stats['raw_std']:.3f}\\ \\mathrm{{cm}}$、极差为 ${stats['raw_pp']:.2f}\\ \\mathrm{{cm}}$；"
        f"经 5 帧去极值中位值平均滤波后，标准差降至 $\\sigma_{{\\mathrm{{filt}}}} = {stats['filt_std']:.3f}\\ \\mathrm{{cm}}$（降幅 ${stats['std_drop_pct']:.1f}\\%$），极差收敛至 ${stats['filt_pp']:.2f}\\ \\mathrm{{cm}}$；"
        f"同时温湿度声速补偿相对固定 $340\\ \\mathrm{{m/s}}$ 基准给出 ${stats['comp_shift']:+.2f}\\ \\mathrm{{cm}}$ 的物理声速修正。"
    )

    tex = re.sub(
        r"\\begin\{table\}\[H\]\s*\\centering\s*\\caption\{滤波抗噪与温湿度声速补偿实测统计表[\s\S]*?\\end\{table\}(?:\s*\\noindent 实测结果显示：[^\n]*)?",
        lambda _m: new_table,
        tex,
        count=1,
    )
    tex_path.write_text(tex, encoding="utf-8")
    print(f"[已回填] 实测统计数据已自动写入: {tex_path}")


def cmd_plot(_args):
    ensure_dirs()
    np, plt = import_plot_libs()

    noise_path = DATA_DIR / "noise_data.csv"
    if not noise_path.exists():
        print("[提示] 未找到实测 CSV 数据，请先运行 noise 命令采集数据：")
        print(f"  预期路径: {noise_path}")
        return

    rows = load_csv(noise_path)
    if len(rows) < 2:
        print("[错误] 样本数不足 2 帧，无法统计。")
        return

    t_s = np.array([(int(r["time_ms"]) - int(rows[0]["time_ms"])) / 1000.0 for r in rows])
    raw_arr = np.array([float(r["raw_340_cm"]) for r in rows])
    filt_arr = np.array([float(r["filt_340_cm"]) for r in rows])
    comp_arr = np.array([float(r["comp_cm"]) for r in rows])
    t_mean = float(np.mean([float(r["temp_C"]) for r in rows]))
    h_mean = float(np.mean([float(r["hum_pct"]) for r in rows]))
    v_mean = 331.4 + 0.607 * t_mean + 0.0124 * h_mean

    raw_std = float(raw_arr.std(ddof=1))
    filt_std = float(filt_arr.std(ddof=1))
    comp_std = float(comp_arr.std(ddof=1))
    raw_pp = float(raw_arr.max() - raw_arr.min())
    filt_pp = float(filt_arr.max() - filt_arr.min())
    comp_pp = float(comp_arr.max() - comp_arr.min())
    std_drop_pct = ((raw_std - filt_std) / raw_std * 100.0) if raw_std > 1e-9 else 0.0

    stats = {
        "n": len(rows),
        "t_mean": t_mean,
        "h_mean": h_mean,
        "v_mean": v_mean,
        "raw_mean": float(raw_arr.mean()),
        "filt_mean": float(filt_arr.mean()),
        "comp_mean": float(comp_arr.mean()),
        "raw_std": raw_std,
        "filt_std": filt_std,
        "comp_std": comp_std,
        "raw_pp": raw_pp,
        "filt_pp": filt_pp,
        "comp_pp": comp_pp,
        "comp_shift": float(comp_arr.mean() - filt_arr.mean()),
        "std_drop_pct": std_drop_pct,
    }

    print("\n================ 滤波抗噪与声速补偿实测统计 ================")
    print(f"样本帧数: {stats['n']} | 环境温度: {t_mean:.1f}°C | 相对湿度: {h_mean:.0f}% | 声速: {v_mean:.1f} m/s")
    print(f"原始单次采样 (340 m/s): 均值={stats['raw_mean']:.2f} cm, σ={raw_std:.3f} cm, 极差={raw_pp:.2f} cm")
    print(f"去极值滤波   (340 m/s): 均值={stats['filt_mean']:.2f} cm, σ={filt_std:.3f} cm, 极差={filt_pp:.2f} cm")
    print(f"温湿度补偿   (v={v_mean:.1f}): 均值={stats['comp_mean']:.2f} cm, σ={comp_std:.3f} cm, 修正={stats['comp_shift']:+.2f} cm")

    # 图1：时序抗噪与补偿曲线对比
    fig, ax = plt.subplots(figsize=(6.8, 4.3))
    ax.plot(t_s, raw_arr, "--", color="#7B93A0", alpha=0.85, lw=1.2,
            label=f"原始单次采样 340 m/s (σ={raw_std:.2f} cm)")
    ax.plot(t_s, filt_arr, "-", color="#4A6572", lw=1.6,
            label=f"去极值中位平均滤波 340 m/s (σ={filt_std:.2f} cm)")
    ax.plot(t_s, comp_arr, "-", color="#C27A5E", lw=2.0,
            label=f"滤波 + DHT11声速补偿 ({t_mean:.1f}°C, {h_mean:.0f}%)")
    ax.set_xlabel("采集时间 $t$ (s)")
    ax.set_ylabel("测量距离 $d$ (cm)")
    ax.set_title("去极值中位值平均滤波抗噪与温湿度声速补偿时序对比")
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(frameon=True, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig1_filter_timeseries.png")
    plt.close(fig)

    # 图2：相对中位稳态值的抖动偏差分布对比
    dev_raw = raw_arr - np.median(raw_arr)
    dev_filt = filt_arr - np.median(filt_arr)
    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    bins = np.linspace(
        min(dev_raw.min(), dev_filt.min()) - 0.1,
        max(dev_raw.max(), dev_filt.max()) + 0.1,
        25,
    )
    ax.hist(dev_raw, bins=bins, alpha=0.55, color="#7B93A0", edgecolor="white",
            label=f"原始单次抖动 (极差={raw_pp:.2f} cm)")
    ax.hist(dev_filt, bins=bins, alpha=0.75, color="#C27A5E", edgecolor="white",
            label=f"滤波后抖动 (极差={filt_pp:.2f} cm)")
    ax.axvline(0, color="#333333", linestyle="--", lw=1.0)
    ax.set_xlabel("相对中位值偏差 $\\Delta d$ (cm)")
    ax.set_ylabel("样本帧数 (帧)")
    ax.set_title("滤波前后测距稳态抖动分布收敛对比")
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(frameon=True, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_stability_hist.png")
    plt.close(fig)

    print(f"[已生成] {FIG_DIR / 'fig1_filter_timeseries.png'}")
    print(f"[已生成] {FIG_DIR / 'fig2_stability_hist.png'}")
    backfill_report(stats)


def main():
    parser = argparse.ArgumentParser(description="LY-F2 超声波测距免直尺滤波抗噪实验工具")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ports = sub.add_parser("ports", help="列出本机可用串口")
    p_ports.set_defaults(func=cmd_ports)

    p_noise = sub.add_parser("noise", help="连续采集滤波抗噪与声速补偿对比数据")
    p_noise.add_argument("--port", default="auto", help="串口号，默认 auto 自动识别 CH340")
    p_noise.add_argument("--baud", type=int, default=115200, help="波特率 (默认 115200)")
    p_noise.add_argument("--frames", type=int, default=100, help="总采集帧数 (默认 100)")
    p_noise.set_defaults(func=cmd_noise)

    p_plot = sub.add_parser("plot", help="分析实测 CSV、导出图表并自动回填 LaTeX 报告")
    p_plot.set_defaults(func=cmd_plot)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
