# realistic-ugc-video

基于 **9 场景矩阵框架 + 5 步转化公式** 与 **去 AI 味写实规范** 的 9:16 竖屏手机随手拍纪实带货短视频 Skill（适配叠号 Muse 等视频生成流程）。

## 核心特性

- **9 套高转化带货场景模板（`T1`–`T9`）**：覆盖居家厨房实操测评、后备箱闺蜜对话长版、停车场开后备箱闺蜜惊呼直给、后备箱精简复用、老板办公室辟谣、源头工厂仓库打包直发、直播间双人捧哏阶梯加赠、**`T8` 宽阔大广场集装箱大货车疯抢·背后跟跑 1 秒即拦·中段 24 秒纯手部实物快切·同轴边跑边喊方案 A 结尾**（支持大娘/大爷人设轮换），以及 **`T9` 40 秒室外大货车抢购冲镜喊话·100% 女主全程画内原生原声·1.2 倍快语速零空白版**。
- **去 AI 味写实规范 + 千川广告过审双红线 + 多音字排雷 + 分段响度拉平**：锁定素颜普通素人、真实烟火气自然光、iPhone 手持原生直出、零花字、零字幕、零塑料 BGM、物理动作防穿帮清单与易错多音字排雷；**永久禁用 `原价/发完涨价/市场价/亏本卖` 等价格违禁词，以及 `只有一百单/限量XX单/最后几十单` 等虚假限单数量词**。
- **快节奏零空白与自动化核序拼接质检**：40 秒快节奏版（含 `T3`/`T6`/`T9`）严控 `185–192` 字（无声空白不超过 0.25–0.3 秒），50 秒舒缓版严控 `185–195` 字，`T8` 50 秒剧情+高密种草主力版严控 `200–212` 字，成片默认自动归档至 `<产品目录>\T{X}模版视频\` 子文件夹；内置 [merge_and_qa.py](scripts/merge_and_qa.py) 支持分段抽帧核序（防乱序落盘）、FFmpeg 零重编码无损拼接，以及 5×5 视觉拼图 + MP3 听音双维质检与分段响度核查。

## 目录结构

```text
realistic-ugc-video/
├── SKILL.md                          # 技能主入口与执行流
├── references/
│   ├── 7-scene-framework.md          # 9 场景矩阵框架（T1–T9）与 5 步转化公式
│   └── prompt-template.md            # 去 AI 味写实提示词母版（含 T3/T8/T9 完整模板）与防穿帮清单
└── scripts/
    └── merge_and_qa.py               # 分段核序、无损拼接与 QA 抽帧抽音脚本
```

## 快速安装

克隆到全局 Agent Skills 目录即可跨工作区直接使用：

```bash
# Windows (PowerShell)
git clone https://github.com/1243824756aa-cmyk/realistic-ugc-video.git "$env:USERPROFILE\.agents\skills\realistic-ugc-video"

# macOS / Linux
git clone https://github.com/1243824756aa-cmyk/realistic-ugc-video.git ~/.agents/skills/realistic-ugc-video
```

### Python 依赖（用于参考图裁剪与分段无损拼接验收）

```bash
pip install opencv-python imageio-ffmpeg pillow
```

## 使用示例

在任意工作区对话中直接调用：

- `用 realistic-ugc-video 给 <产品目录> 出一条 50 秒写实带货视频`（默认 `T1` 居家实操测评版）
- `用 realistic-ugc-video 的 T6 仓库直发模板，给 <产品目录> 出一条写实视频`
- `用 realistic-ugc-video 的 T8 模板给 <产品目录> 出一条 50 秒视频`（大广场货车疯抢 + 背后跟跑 1 秒即拦 + 24 秒纯手部实物快切 + 边跑边喊方案 A，大娘/大爷随机轮换）
- `用 realistic-ugc-video 的 T9 模板给 <产品目录> 出一条 40 秒视频`（开头大货车抢购抱货冲镜“快快快！”喊话 + 100% 女主全程出镜原声 1.2 倍快语速零空白版）
- `用 realistic-ugc-video 按 T1 + T8 + T9 给 <产品目录> 出三条矩阵视频`
