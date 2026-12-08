# 欧莱雅 `1P-02` 通用大刊影棚花絮 Skill（v4.0）

巴黎欧莱雅 2027 互动玩法模板 `1P-02` 的完整自包含白盒 AI 视频 Skill：**单黄金节奏骨架 × 横向镜头语言变体库 × 100% 无字 AI 直出 × Python 中轴对称两拍真实机械重快门硬切官方 LOGO 与代言人署名**。

## 核心文档与入口
- [SKILL.md](SKILL.md)：完整架构、10 种沉淀镜头语言、单骨架横向变体表与一键命令
- [docs/HANDOFF_AND_TUNING.md](docs/HANDOFF_AND_TUNING.md)：工程红线沉淀与下一阶段微调路线图（人物一致性优化、镜头库扩容）
- [config/cinematography_library.json](config/cinematography_library.json)：锁定单黄金骨架（8 镜 / 10s）× 各镜位横向变体池 × 3 套高定曲风
- [config/wardrobe_library.json](config/wardrobe_library.json)：原创高定服装库（年轻女 4 套 / 男 3 套巴黎时装周廓形 / 成熟女性 2 套真丝礼服）
- [assets/studios/studio_red_clean_notext.png](assets/studios/studio_red_clean_notext.png)：固定 100% 无字光滑深正红影棚参考底图（`[图2]`）
- [assets/brand/loreal_official_logo.png](assets/brand/loreal_official_logo.png)：100% 像素级官方透明香槟金 LOGO（`L'ORÉAL PARiS 巴黎欧莱雅`）
- [assets/sfx/](assets/sfx/)：真实 CC0 商用免版权机械重快门 WAV 资产（`hit1_shutter_slam.wav` / `hit2_shutter_lock.wav`）
- [scripts/run_1p02.py](scripts/run_1p02.py)：通用 4 步一键总入口
- [scripts/render_brand_outro.py](scripts/render_brand_outro.py)：独立的中轴对称两拍零特效硬切渲染器

## 快速开始
```powershell
pip install -r requirements.txt
Copy-Item .env.example .env  # 填入你的 TOKENDANCE_API_KEY
python scripts/run_1p02.py --photo path/to/portrait.jpg --signature "林小雅" --step all --resolution 720p
```
