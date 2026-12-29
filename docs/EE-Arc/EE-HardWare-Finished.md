---
title: 电子信息工程与硬件学习路线总整合
date: 2026-12-29
tags:
  - 电子信息工程
  - 硬件
  - PCB
  - 嵌入式
  - 一生一芯
  - 学习路线
  - 资源
---

# EE-硬件部分

## 一、方向与技术路线

### 1.1 主流发展方向

| Direction | Core | Degree | Feature |
| :---: | :---: | :---: | :---: |
| **嵌入式 / AIoT** | MCU、RTOS、Linux 驱动、端侧 AI | 本科 | 广、性价比高，读研反而没用 |
| **硬件 / PCB** | 原理图、高速 PCB、电源、EMC、射频 | 本科 | 重实操经验、老资历=吃香，读研反而没用 |
| **FPGA / IC** | FPGA、数字前端/验证、模拟 IC | FPGA 本科 / <span class="ee-badge-grad">IC 读研</span> | 上限高、门槛高 |
| **通信 / 信号** | 5G 基带、无线射频、雷达/音频 DSP | <span class="ee-badge-grad">读研</span> | 数学理论、大厂/研究所 |
| **机器人 / 智驾** | 电控（FOC）、SLAM、传感器融合、CV | 电控本科 / <span class="ee-badge-grad">算法读研</span> | 控制论、算法 |
| **光电 / 器件** | 显示、光伏、光电传感、器件工艺 | <span class="ee-badge-grad">读研</span> | 材料、物理实验 |
| 音视频 / 软件 | 音视频（FFmpeg/WebRTC）、C++、后端/测开 | 本科 | 找死 |

<div class="ee-callout" markdown>
其中先排除掉软件，有两个与其他硬件画风最不同的：

- 通信/信号：更算法、数学、研究、协议，和纯硬件交道更少
- 光电/器件：更物理、材料，与实验室与科研更近

剩余方向就很“硬件”刻板影响了
</div>

### 1.2 三大主流技术路线

<div class="ee-track-stack">
  <div class="ee-track-card">
    <p class="ee-track-card__title">嵌软</p>
    <div class="ee-track-flow">
      <div class="ee-step">
        <span class="ee-step__label ee-step__label--noob">Noob</span>
        <span class="ee-step__text">C + MCU 常用外设</span>
      </div>
      <div class="ee-track-arrow">→</div>
      <div class="ee-step">
        <span class="ee-step__label ee-step__label--mid">Mid</span>
        <span class="ee-step__text">RTOS + 无线 / MQTT</span>
      </div>
      <div class="ee-track-arrow">→</div>
      <div class="ee-step">
        <span class="ee-step__label ee-step__label--adv">Adv</span>
        <span class="ee-step__text">嵌入式 Linux 驱动 + 端侧 AI</span>
      </div>
    </div>
  </div>

  <div class="ee-track-card">
    <p class="ee-track-card__title">硬件工程</p>
    <div class="ee-track-flow">
      <div class="ee-step">
        <span class="ee-step__label ee-step__label--noob">Noob</span>
        <span class="ee-step__text">模数电 + 2 层板与焊接</span>
      </div>
      <div class="ee-track-arrow">→</div>
      <div class="ee-step">
        <span class="ee-step__label ee-step__label--mid">Mid</span>
        <span class="ee-step__text">4 层板、电源与保护电路</span>
      </div>
      <div class="ee-track-arrow">→</div>
      <div class="ee-step">
        <span class="ee-step__label ee-step__label--adv">Adv</span>
        <span class="ee-step__text">高速 SI/PI、阻抗匹配、EMC</span>
      </div>
    </div>
  </div>

  <div class="ee-track-card">
    <p class="ee-track-card__title">FPGA / 数字 IC</p>
    <div class="ee-track-flow">
      <div class="ee-step">
        <span class="ee-step__label ee-step__label--noob">Noob</span>
        <span class="ee-step__text">数字逻辑 + Verilog 仿真</span>
      </div>
      <div class="ee-track-arrow">→</div>
      <div class="ee-step">
        <span class="ee-step__label ee-step__label--mid">Mid</span>
        <span class="ee-step__text">常用接口 + STA / CDC</span>
      </div>
      <div class="ee-track-arrow">→</div>
      <div class="ee-step">
        <span class="ee-step__label ee-step__label--adv">Adv</span>
        <span class="ee-step__text">Zynq / 高速接口；SV + UVM</span>
      </div>
    </div>
  </div>
</div>

---

## 二、核心主线：一生一芯（YSYX）

[一生一芯官方](https://ysyx.oscc.cc/docs/)

<div class="ee-ysyx-bar">
  <div class="ee-ysyx-seg ee-ysyx-seg--f">F · 39h</div>
  <div class="ee-ysyx-seg ee-ysyx-seg--e">E · 80h</div>
  <div class="ee-ysyx-seg ee-ysyx-seg--d">D · 74h</div>
  <div class="ee-ysyx-seg ee-ysyx-seg--c">C · 54h</div>
  <div class="ee-ysyx-seg ee-ysyx-seg--b">B · 60h</div>
</div>

| Stage | Hours | Cumulative | Note |
| :---: | :---: | :---: | :---: |
| **F** | 39h | 39h | 预学习与基础工具链 |
| **E** | 80h | 119h | 核心基础实验 |
| **D** | 74h | 193h | 处理器与系统进阶 |
| **C** | 54h | 247h | 系统完善与验证 |
| **B** | 60h | **307h** | F–B 合计 307h（零基础按官方估时约 **2–3×**） |
| **A / S** | — | — | 高阶优化与流片阶段，工时另计 |

OS 支线，感兴趣可以做，有保障的众多王炸课程，质量极高😭

<div class="ee-branch-rail">
  <div class="ee-branch-item">
    <a class="ee-branch-item__link" href="https://hdlbits.01xz.net/wiki/Main_Page">HDLBits</a>
    <span class="ee-branch-item__desc">Verilog 组合/时序/状态机仿真</span>
  </div>
  <div class="ee-branch-item">
    <a class="ee-branch-item__link" href="https://nju-projectn.github.io/ics-pa-gitbook/">南大 ICS-PA</a>
    <span class="ee-branch-item__desc">计算机系统基础实验</span>
  </div>
  <div class="ee-branch-item">
    <a class="ee-branch-item__link" href="https://pdos.csail.mit.edu/6.S081/2026/schedule.html">MIT 6.1810 (xv6)</a>
    <span class="ee-branch-item__desc">操作系统课程与 xv6-riscv 实验</span>
  </div>
</div>

---

## 三、课程与开源材料

=== "电路 · 硬件 · PCB"

    | Topic | Resource |
    | :---: | :---: |
    | **电路分析** | [电路分析](https://www.bilibili.com/video/BV1ULYazMEcw/) |
    | **模电** | [郑益慧](https://www.bilibili.com/video/BV1Gt411b7Zq/) ｜ [华成英](https://www.bilibili.com/video/BV1WDzCYKEew/) |
    | **数电** | [苏大-数电](https://www.bilibili.com/video/BV1oLRfYuEUo/) |
    | **PCB** | [多层 PCB](https://www.bilibili.com/video/av113130277509718/) |
    | **立创** | [Expert 入门/强化](https://www.bilibili.com/video/BV1At421h7Ui/) ｜ [Expert 大师](https://www.bilibili.com/video/BV1fFAfeZEBE/) ｜ [电赛/智能车板实战](https://www.bilibili.com/video/BV1Uo61BGEUv/) |
    | **UP** | [孙老师](https://space.bilibili.com/43584648) ｜ [醒工硬件](https://space.bilibili.com/15026852) |

=== "单片机开发"

    | Platform | Resource | Note |
    | :---: | :---: | :---: |
    | **Arduino** | [太极创客 零基础入门](https://www.bilibili.com/video/BV164411J7GE/) | 快速上手 |
    | **STM32** | [江科大（标准库）](https://www.bilibili.com/video/BV1th411z7sn/) ｜ [keysking（HAL 库）](https://www.bilibili.com/video/BV12v4y1y7uV/) | 主流视频教程 |
    | **STM32 官方** | [STM32 MOOCs](https://www.st.com/content/st_com/en/support/learning/stm32-moocs.html) ｜ [Online Training](https://www.st.com/content/st_com/en/support/learning/stm32-online-training.html) ｜ [CubeIDE basics](https://www.st.com/content/st_com/en/support/learning/stm32-moocs/STM32CubeIDE_basics_MOOC.html) | 原厂免费课，按外设查 |
    | **MSP432** | [MSP432P4 电赛速成](https://www.bilibili.com/video/BV1Rb4y1z7KJ/) ｜ [cloud 入门教程](https://www.bilibili.com/video/BV1z4411u76P/) | 面向电赛 |
    | **ESP 系列** | [太极创客 ESP8266](https://www.bilibili.com/video/BV1xr4y117Lh/) ｜ [乐鑫 ESP32 ESP-IDF](https://www.bilibili.com/video/BV1hM411k7zz/) | 推荐 ESP8266 / ESP32 |

=== "嵌入式系统与实战"

    | Topic | Resource | Note |
    | :---: | :---: | :---: |
    | **RTOS** | [孤独的二进制 ESP32 FreeRTOS](https://www.bilibili.com/video/BV1q54y1Z7ca/) ｜ [正点原子 FreeRTOS](https://www.bilibili.com/video/BV19g411p7UT/) | FreeRTOS / μC/OS / RT-Thread 选一深入 |
    | **嵌入式 Linux** | 正点原子《手把手教你学 Linux》：[一期](https://www.bilibili.com/video/BV1vE411h7Fi/) / [二期](https://www.bilibili.com/video/BV1yE411h7uQ/) / [三期](https://www.bilibili.com/video/BV12E411h71h/) / [四期](https://www.bilibili.com/video/BV1fJ411i7PB/) | 系统移植与驱动 |
    | **Linux 实战** | [油炸鸡：嵌入式 Linux 做 AI 桌面机器人](https://www.bilibili.com/video/BV1685qztEec/) | 综合项目实战 |
    | **Qt 跨平台** | [正点原子 嵌入式 Qt5 C++](https://www.bilibili.com/video/BV1sF411L7cz/) | 嵌入式 GUI 与跨平台 |
    | **ROS** | [ROS 1 快速入门](https://www.bilibili.com/video/BV1BP4y1o7pw/) ｜ [ROS 2 从入门到实践](https://www.bilibili.com/video/BV1GW42197Ck/) | 机器人 |
    | **LVGL** | [正点原子 手把手教你学 LVGL](https://www.bilibili.com/video/BV1CG4y157Px/) | 轻量级嵌入式图形库 |
    | **SimpleFOC** | [教你写一个比 SimpleFOC 更好的电机库](https://www.bilibili.com/video/BV1cj411M7Xu/) | 开源无刷电机驱动（结合稚晖君博客） |
    | **三维建模** | [SOLIDWORKS 2021 教学教程](https://www.bilibili.com/video/BV1iw411Z7HZ/) | 结构设计入门 |

=== "GitHub 开源仓库"

    | Repo | Focus |
    | :---: | :---: |
    | [m3y54m/Embedded-Engineering-Roadmap](https://github.com/m3y54m/Embedded-Engineering-Roadmap) | 14.2k 国际嵌入式分阶段开源路线图（C → MCU → RTOS → Linux） |
    | [nhivp/Awesome-Embedded](https://github.com/nhivp/Awesome-Embedded) | 9.5k 老牌嵌入式开源资源大合集（2017 年起持续维护） |
    | [kitspace/awesome-electronics](https://github.com/kitspace/awesome-electronics) | 8.5k 电子与 PCB 巨型开源索引（2016 年起持续维护） |
    
    <div class="ee-callout" markdown>
    注：仅保留近一年活跃维护、千星以上、无培训班引流的开源社区仓库。在整理资源的过程中，我们见到了太多 AI-Slop，在这个资源爆炸时代，或许应该反向做做减法了。
    </div>

---

## 四、书单与工具

- **测量**：万用表、示波器、逻辑分析仪
- **焊接**：刀头电烙铁、焊锡丝、助焊剂、吸锡器、镊子、热风枪
- **软件**：立创 EDA / KiCad / AD、LTspice、Saturn PCB Toolkit

| Category | Book | Notes |
| :---: | :---: | :---: |
| **电路 / 模电 / 数电** | 邱关源《电路》、华成英《模电》、阎石《数电》、康华光《电子技术基础》 | default |
| **入门综合** | Schwartz & Monk《实用电子元器件与电路基础》（第 4 版） | 可编程逻辑 |
| **模电进阶** | 铃木雅臣《晶体管电路设计》（上下册） | 工程直觉极佳 |
| **硬件工程 / EMC** | 张志伟《硬件系统工程师宝典》、郑军奇《EMC 电磁兼容设计与测试案例分析》 | 覆盖 SI/PI/EMC/DFX |
| **高速与信号完整性** | Eric Bogatin《信号完整性与电源完整性分析》、Howard Johnson《高速数字设计》 | 高速进阶读物 |
| **经典圣经** | Horowitz & Hill《The Art of Electronics》（电子学） | 查阅使用，通读后果自负 |
