---
name: generate-profile-intro
description: >-
  Generate a ≤20s intro GIF/MP4 of this GitHub profile with Python: rasterize
  real SVGs, zoom in and out, and caption what the profile does, how to config,
  and how GitHub metrics auto-generate. Use when the user asks for a profile
  intro video, GIF, demo recording, or to regenerate assets/intro/.
---

# Generate profile intro

用 Python 把本仓库已经生成的 SVG 做成介绍片。画面必须来自真实 SVG / `config.yml`，不要用生成式视频模型。

视频生成代码也用python，使用SKILL的方式，使用输入和输出比较清晰的方式进行编写SKILL

## Inputs

| 输入 | 默认值 | 含义 |
| --- | --- | --- |
| `--repo` | 当前仓库根目录 | 含 `config.yml` 和 `assets/generated/` |
| `--storyboard` | 本 skill 的 `storyboard.json` | 时长、镜头、字幕、plate 列表 |
| `--svg-dir` | `<repo>/assets/generated` | 已生成的 SVG |
| `--config` | `<repo>/config.yml` | 配置镜头要展示的文件 |
| `--out` | `<repo>/assets/intro/profile-intro.gif` | 主输出路径 |
| `--format` | `gif` | `gif` / `mp4` / `both` |
| `--duration` | storyboard 的 `duration_s` | 成片秒数，必须 `<= 20` |
| `--fps` | storyboard 的 `fps` | 帧率 |
| `--width` `--height` | `960` `540` | 画幅 |
| `--work-dir` | `<repo>/.intro-work` | 中间 HTML / PNG / 帧 |
| `--chrome` | 本机 Chrome 路径 | SVG 栅格化 |
| `--ffmpeg` | `ffmpeg` | 编码 GIF / MP4 |

运行前确认：

1. `assets/generated/innate-header-light.svg`、`contrib-3d-light.svg`、`tech-stack-light.svg`、`projects-constellation-light.svg` 存在
2. 本机有 Chrome（或 Chromium）和 `ffmpeg`
3. 用带 Pillow 的 Python：`uv run --with pillow --with pyyaml`

## Outputs

脚本结束时向 stdout 打印一份 JSON，字段固定为：

| 输出 | 含义 |
| --- | --- |
| `ok` | `true` 表示成片可用 |
| `gif` | GIF 路径；未生成则为 `null` |
| `mp4` | MP4 路径；未生成则为 `null` |
| `report` | 同目录 `profile-intro.json` |
| `duration_s` | 实际时长，必须 `<= 20` |
| `fps` | 实际帧率 |
| `frames` | 帧数 |
| `width` `height` | 画幅 |
| `plates` | 用到的 SVG 文件名 |
| `shots` | 镜头 id 列表：`what` / `config` / `metrics` / `close` |

同时写出：

- `assets/intro/profile-intro.gif`（默认主交付）
- `assets/intro/profile-intro.json`（输入摘要 + 输出校验）
- `--format both` 时另写 `assets/intro/profile-intro.mp4`

## Run

在仓库根目录执行：

```bash
uv run --with pillow --with pyyaml python \
  .cursor/skills/generate-profile-intro/scripts/generate_intro.py \
  --repo . \
  --storyboard .cursor/skills/generate-profile-intro/storyboard.json \
  --out assets/intro/profile-intro.gif \
  --format both
```

只改镜头或字幕时，编辑 [storyboard.json](storyboard.json) 后重跑同一条命令。

## Validate

```bash
uv run --with pillow python \
  .cursor/skills/generate-profile-intro/scripts/validate_intro.py \
  --report assets/intro/profile-intro.json
```

通过条件：

- 时长 `<= 20`
- GIF 能打开，宽高与 storyboard 一致
- 抽查帧里能看到真实 plate，而不是空白或被裁切的字形
- 四段字幕覆盖：主页做什么、如何配置、指标如何自动生成

失败时先看 `.intro-work/png/`。若短板顶部被裁，或出现巨大灰色字形，不要改 SVG，先修栅格化 CSS：禁止用 `transform: none` 覆盖 SVG 的 `transform` 属性。

## Do not

- 不要调用生成式视频模型来“拍”这个介绍
- 不要把安装说明写进根目录 `README.md`
- 不要提交 `.intro-work/`
