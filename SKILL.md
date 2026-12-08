---
name: loreal-1p02-bts-universal
description: >-
  L'Oreal Paris 2027 1P-02 universal high-fashion behind-the-scenes (BTS)
  10-second video Skill (v4.0, white-box). Locks ONE golden 8-shot / 10s rhythm
  skeleton with a rich horizontal per-shot camera language & audio-style library.
  Takes ANY single user portrait, auto-analyzes via qwen3-vl-plus, washes into a
  16:9 3-view couture sheet via seedream-5.5, pairs with the permanent text-free
  smooth crimson studio set via seedance-2.5, and stamps Beat 1 (official gold
  LOGO) + Beat 2 ("欧莱雅新春代言人：{signature}") dead-center with zero animation
  and real CC0 giant mechanical shutter slam WAV SFX.
---

# 欧莱雅 `1P-02` 通用大刊影棚花絮 Skill（v4.0 · 单黄金骨架 × 横向镜头语言库 × 两拍真实机械重快门硬切）

本 Skill 面向产研落地与持续质量微调封装：**锁死 1 套经实测验证的黄金节奏骨架（8 镜 / 10.0s）+ 横向按镜位扩容的 10 种电影镜头语言与 3 种高定曲风库 + AI 全程零文字 + Python 中轴对称零特效两拍硬切官方烫金 LOGO 与代言人署名**。

---

## 一、核心 4 步通用链路（仅需 1 个 TokenDance API Key）

```text
任意用户 1 张照片（男/女/银发长辈、暗光/歪角/乱背景均可）+ 用户名 --signature
   │
   ▼ Step 1｜视觉读图自动适配（qwen3-vl-plus，~1秒）
     按生理骨相与年龄段拆分识别 gender + age_group → 自动分流（female / male / mature_female），
     提取原生发型与需保留特征（胡须/光学眼镜），自动清除渔夫帽、墨镜、杂乱背景与水印
   │
   ▼ Step 2｜高定三视角洗底（seedream-5.5，仅生 1 张 16:9 定妆卡！）
     从 wardrobe_library.json 抽取原创高定造型，将原图洗为 [图1] 16:9 浅灰影棚三视角定妆卡
     （正面近景锁脸 + 45°侧颜 + 全身礼服比例，表情自动归一为轻闭双唇的沉稳大片神态）
   │
   ▼ Step 3｜单骨架 × 横向镜头语言无字直出（seedance-2.5，10s，9:16，原生音频）
     固定喂入：[图1 专属高定三视角] + [图2 永久复用 100% 无字光滑深正红影棚]
     + 锁定 1 套黄金节奏骨架（8 镜 / 最多 2 黑白 / 4.1s 抽真空睁眼 / 5.0s 4倍 Drop / 7.1–10.0s 一镜到底对称全景），
       每镜按 mode 从 cinematography_library.json 的横向 variants 池与 3 套曲风中自由组合
     → 输出干净无字的 10s 原生有声 MP4（raw_10s_...mp4）
   │
   ▼ Step 4｜Python 中轴对称两拍零特效硬切官方 LOGO + 代言人署名（render_brand_outro.py，~1.5秒）
     不拼额外尾板，整片严格 10.0s；强制中轴居中（cx=0.50）并沿中轴自动找头顶纯红幕净空高度：
       · 第一拍（~8.15s，真实 CC0 巨型机械快门＋冷峻金属撞击 hit1_shutter_slam.wav）：零特效硬切居中直出像素级官方香槟金 LOGO
       · 第二拍（间隔 0.85s，真实 CC0 机械快门＋低频金属锁定 hit2_shutter_lock.wav）：零特效硬切居中直出「欧莱雅新春代言人：{signature}」
     → 输出最终交付成片（final_10s_..._logo.mp4，总长 10.0s）！
```

---

## 二、已沉淀的 10 种镜头语言与单骨架横向结构

详见白盒配置 [config/cinematography_library.json](config/cinematography_library.json)：

| 镜号 | 时长 | 影调 | 锁死骨架职责 | 横向变体池（可继续无限横向扩充） |
| :--- | :--- | :--- | :--- | :--- |
| 镜 1 | `0.0–0.9s` | 黑白 1/2 | 影棚开场起势 | 低仰弧移整衣领 / 高脚凳斜倚急推 / 宽景缓步入场 |
| 镜 2 | `0.9–2.2s` | 彩红 | 红幕强运镜主气场 | 腰线→双眼物理锚点大仰摇＋鼓风机发丝 / 频闪二连拍 / 前景柔光箱视差横移 |
| 镜 3 | `2.2–2.9s` | 彩红 | 0.7s 局部高能闪切 | 高定细节急推闪切 / 频闪微距回眸 / 低机位廓形衣摆横滑 |
| 镜 4 | `2.9–4.1s` | 黑白 2/2 | 强纪实手持微抖幕后 | 贴身手持失焦拉实（散粉刷/整肩/理发） / 前景工作人员过肩偷拍 |
| 镜 5 | `4.1–5.0s` | 彩红 | **永久标志镜：断拍睁眼** | 左→右遮光板擦镜 / 右→左器材擦镜（严格 0.85s 抽真空静音） |
| 镜 6 | `5.0–5.7s` | 彩红 | 0.7s 4倍 Drop 核爆切 | 滑轨视差 45° 侧颜 / 重拍鼓风机仰摇 / 逆光网格柔光箱剪影急转 |
| 镜 7 | `5.7–7.1s` | 彩红 | 手持微抖松弛闭口近景 | 垂眸闭口羞涩浅笑 / 听指令转正酷感浅笑 / 前景遮光板视差拉焦 |
| 镜 8 | `7.1–10.0s` | 彩红 | **一镜到底对称全景留白** | 全景迈两步回眸 / 双闪封面定格 / 3/4 微侧背回眸（8.0s 音乐刹停，留给后期两拍直打） |

- **横向曲风池（共享同一 4 段能量曲线）**：`electronic_runway`（默认电音）/ `french_jazz_funk`（法式爵士铜管 Funk）/ `industrial_editorial`（冷峻工业大鼓）。

---

## 三、白盒目录结构

```text
skill_1p02_bts/
├── SKILL.md                                    # 本 Skill 主说明书（v4.0）
├── README.md                                   # 仓库入口说明
├── requirements.txt                            # Python 依赖
├── .env.example                                # TokenDance 环境变量模板（真实 .env 已加入 .gitignore）
├── docs/
│   └── HANDOFF_AND_TUNING.md                   # 工程红线沉淀与下一阶段微调路线图（如人物一致性优化）
├── assets/
│   ├── brand/
│   │   ├── loreal_official_logo.png            # 像素级官方透明香槟金 LOGO（931×390）
│   │   └── loreal_official_raw.jpg             # 官方原图归档
│   ├── sfx/
│   │   ├── hit1_shutter_slam.wav               # 第一拍真实 CC0 巨型机械快门＋金属撞击
│   │   ├── hit2_shutter_lock.wav               # 第二拍真实 CC0 机械快门＋低频金属锁定
│   │   └── LICENSE_CC0.txt                     # CC0 1.0 免版权商用溯源
│   └── studios/
│       └── studio_red_clean_notext.png         # [图2] 100% 无字光滑深正红无缝影棚
├── config/
│   ├── wardrobe_library.json                   # 原创高定服装库（女4 / 男3 / 成熟女性2）
│   └── cinematography_library.json             # 单黄金骨架 × 10种镜头语言 × 横向分镜变体与3曲风库
└── scripts/
    ├── run_1p02.py                             # 通用 4 步一键总入口（v4.0）
    ├── render_brand_outro.py                   # 独立中轴对称两拍零特效硬切渲染器
    ├── tokendance_client.py                    # TokenDance 统一网关客户端
    ├── gen_studio_clean.py                     # 无字深正红棚 [图2] 生成脚本
    └── check_tokendance.py                     # 网关与可用模型探测工具
```

---

## 四、快速上手与一键运行命令

```powershell
# 0. 安装依赖并配置密钥
pip install -r requirements.txt
Copy-Item .env.example .env  # 填入你的 TOKENDANCE_API_KEY

# 1. 一键全流程（锁定黄金骨架 + 横向随机抽取镜头变体/高定服装/曲风 + 两拍中轴硬切 LOGO 与署名）
python scripts/run_1p02.py `
  --photo inputs/user_portrait.jpg `
  --signature "林小雅" `
  --mode random `
  --step all `
  --resolution 720p `
  --out outputs/demo_run

# 2. 母版确定性模式（固定每镜默认第1变体 + 电音曲风 + 默认高定）
python scripts/run_1p02.py `
  --photo inputs/user_portrait.jpg `
  --signature "林小雅" `
  --mode master `
  --step all --resolution 480p

# 3. 单独给已有无字视频重打两拍机械快门硬切（1.5秒，零 API 消耗）
python scripts/render_brand_outro.py `
  --input outputs/demo_run/raw_10s_electronic_runway_720p.mp4 `
  --output outputs/demo_run/final_custom_name.mp4 `
  --signature "林小雅" `
  --credit-mode stack

# 4. 仅校验组装后的纯中文 Prompt（零消耗 dry-run）
python scripts/run_1p02.py --photo inputs/user_portrait.jpg --step plan --out outputs/plan_check

# 5. 轮询中断防重复扣费续传下载
python scripts/run_1p02.py --query <TASK_ID> --signature "林小雅" --out outputs/demo_run
```
