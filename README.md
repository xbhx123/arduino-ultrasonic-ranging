# 基于 LY-F2 的温湿度声速补偿超声波测距与抗噪预警仪

[![License: MITNC-1.1](https://img.shields.io/badge/License-MITNC--1.1-red.svg)](LICENSE)

> **在线视频演示与交互展示页（GitHub Pages）**：<https://xbhx123.github.io/arduino-ultrasonic-ranging/>

本项目为东北大学《大学物理实验（Arduino单片机入门实验）》课程项目，基于 **LY-F2 v3.0（ATmega328P @ 16 MHz，兼容 Arduino UNO R3）** 开发板与配套传感器套件设计并实现。系统通过 **DHT11** 实时采集环境温湿度修正空气声速，结合 **5 帧去极值中位值平均滤波** 抑制突发遮挡尖峰毛刺，并在 **LCD1602** 上实现非阻塞实时显示与多级声光预警。

## 项目亮点

- **温湿度双参数声速补偿**：采用工程修正公式 $v(T, RH) = 331.4 + 0.607\,T + 0.0124\,RH\ (\mathrm{m/s})$ 替代硬编码 $340\ \mathrm{m/s}$，在室内实测环境（$27.6\ ^\circ\mathrm{C},\ 46\%\,\mathrm{RH}$，$v = 348.7\ \mathrm{m/s}$）下消除约 $2.56\%$ 的系统偏低误差。
- **去极值中位值平均滤波**：设置 $N=5$ 环形滑动窗口，先过滤 $<115\ \mu\mathrm{s}$ 或 $>20000\ \mu\mathrm{s}$ 的异常脉宽，再排序剔除最大与最小极值并对中间 3 帧求平均。实测 100 帧对比下标准差由 $2.886\ \mathrm{cm}$ 降至 $2.049\ \mathrm{cm}$（**降幅 $29.0\%$**）。
- **非阻塞时间片轮询架构**：基于 `millis()` 协调按键消抖（30 ms）、超声采样（50 ms）、DHT11 采样（2000 ms）、LCD 刷新（250 ms）、串口 CSV 上传（200 ms）与三级蜂鸣器/LED 预警。
- **三级交互模式与动态预警**：支持 `COMP`（声速补偿）/ `RAW`（340 m/s 对比）/ `HOLD`（读数锁定）模式切换，以及 `15 / 30 / 50 cm / OFF` 报警阈值切换（安全区静默 / 警戒区 1500 Hz 缓鸣 / 近场危险 2400 Hz 急鸣）。

## 硬件引脚分配

| 外设模块 | 模块引脚 | LY-F2 引脚 | 说明 |
| :--- | :--- | :--- | :--- |
| **HC-SR04 超声波** | `Trig / Echo` | `D9 / D8` | 采样周期 `50 ms`，超时 `25000 μs` |
| **DHT11 温湿度** | `DATA` | `A0 (D14)` | 并接 `4.7k/10kΩ` 上拉至 `5V`，周期 `2000 ms` |
| **LCD1602 (4-bit)** | `RS / E / RW` | `D12 / D11 / GND` | `RW` 接地固定写模式；`V0` 接 `100 kΩ` 电位器中脚 |
| **LCD1602 数据线** | `D4 – D7` | `D5, D4, D3, D2` | 背光 `A` 串 `220 Ω` 接 `5V`，`K` 接 `GND` |
| **无源蜂鸣器** | `+ (S) / -` | `D10 / GND` | Timer2 `tone()` 驱动（与 LCD 数字口无冲突） |
| **报警指示 LED** | 正极 / 负极 | `D13`（串 `220 Ω`）/ `GND` | 与板载 `L` 灯同步闪烁 |
| **交互按键** | `KEY_MODE / KEY_THR` | `D7 / D6`（对 `GND`） | `INPUT_PULLUP` 内部上拉，低电平有效 |

完整交互式接线图可直接在浏览器打开 [`wiring_diagram.html`](wiring_diagram.html) 查看。

## 硬件实物与实测效果

![硬件实物与LCD界面](photos/hardware_front_lcd.jpg)
![传感器与电位器接线视角](photos/hardware_sensors.jpg)

在线播放页面：<https://xbhx123.github.io/arduino-ultrasonic-ranging/>（原始视频文件 [`photos/demo_alarm.mp4`](photos/demo_alarm.mp4)，展示目标从安全区移入警戒区 1500 Hz 缓鸣、进入近场危险区 2400 Hz 急鸣及移开恢复的全过程）。

### 实测滤波与声速补偿曲线

![滤波抗噪时序对比](figures/fig1_filter_timeseries.png)
![滤波前后抖动收敛直方图](figures/fig2_stability_hist.png)

## 仓库目录结构

- [`ultrasonic_ranging/ultrasonic_ranging.ino`](ultrasonic_ranging/ultrasonic_ranging.ino)：ATmega328P 主控固件完整源码（Flash `13,344 / 32,256 B (41%)`，SRAM `581 / 2,048 B (28%)`）
- [`scripts/collect_and_plot.py`](scripts/collect_and_plot.py)：串口 CSV 数据采集与 300 DPI 实验图表绘制脚本
- [`scripts/ide_upload.ps1`](scripts/ide_upload.ps1)：CH340 端口自动识别与 `arduino-cli` 编译/烧录脚本
- [`data/noise_data.csv`](data/noise_data.csv)：实测 100 帧串口 CSV 原始数据
- [`figures/`](figures/)：实验原理框图、程序流程图与实测数据分析图
- [`photos/`](photos/)：硬件实物实拍图与预警功能演示视频
- [`wiring_diagram.html`](wiring_diagram.html)：交互式硬件接线示意网页
- [`report/experiment_report.tex`](report/experiment_report.tex)：实验报告 LaTeX 源码
- [`sketch.yaml`](sketch.yaml)：Arduino CLI 板卡配置（`arduino:avr:uno`）

## 快速复现

```powershell
# 1. 编译并烧录固件（需安装 arduino-cli 与 LiquidCrystal / DHT 库）
.\scripts\ide_upload.ps1 -Action upload

# 2. 采集 100 帧抗噪对比数据
python scripts/collect_and_plot.py noise --port auto --frames 100

# 3. 绘制时序与直方图
python scripts/collect_and_plot.py plot
```

## 许可证

本项目采用 [MIT + No Capture License (MITNC-1.1)](LICENSE)（source-available，非 OSI 开源）。

- SPDX: `LicenseRef-MITNC-1.1`
- 除 LICENSE 中定义的 Excluded Party 外，任何人可自由使用、复制、修改、分发和商用。
- 第三方代码、素材和依赖保留其各自原有的许可与版权。
