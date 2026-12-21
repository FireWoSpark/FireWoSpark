# USE CASE

这份说明对应该仓库的实际用法。GitHub 个人主页只显示根目录 [`README.md`](../README.md)。项目说明放在 `docs/`。

## 1. 第一次生成本地主页图

适用：刚 clone 仓库，或改过 `config.yml` 之后要立刻看到新图。

```bash
uv sync
profile generate
```

`readme generate` 可以替换上面第二条命令。两者都会：

1. 读取 `config.yml`
2. 向 GitHub 读取公开仓库、贡献和语言
3. 写出 `assets/generated/` 下 16 张 SVG，其中贡献图是 3D 日历
4. 按 `theme.default` 同步 `README.md` 和 `docs/README.profile.md` 的图片回退

没有 `GITHUB_TOKEN` 时走 REST，贡献日历会缺失。本地和 Actions 怎么带 token，见第 8 节。

## 2. 改个人介绍或主题

适用：改名字、标语、配色，但不改生成逻辑。

1. 编辑 [`config.yml`](../config.yml) 的 `profile`、`theme.dark`、`theme.light`、`theme.default`
2. 运行 `profile generate`
3. 查看根目录 `README.md` 和 `assets/generated/`

当前默认主题是 `mint`，`theme.default` 是 `light`。可选配色：`mint`、`raw`、`deep-sky`、`cyanotype`、`ember`、`ink`、`moss`。细节见 [`THEMES.md`](../THEMES.md)。

预览全部配色：

```bash
profile preview
```

预览文件写到 `assets/theme-previews/`。预览同样读取 `config.yml` 和当前账号的 GitHub 数据。

## 3. 让精选项目跟着公开仓库走

适用：不想手写 `solve-it`、`innate-motion` 这类仓库名单。

把 `config.yml` 里的 `projects` 留空，或删掉整个列表，然后运行：

```bash
profile generate
```

生成器会：

- 选取本账号公开仓库，最多 3 个
- 跳过 fork 和资料库 `FireWoSpark/FireWoSpark`
- 用 `innate_vars[].repos` 自动填 `arm`
- 把结果写回 `config.yml`

如果要保留 GitHub 上没有的中文说明，再给对应仓库补 `description`。例如：

```yaml
projects:
- repo: FireWoSpark/innate-motion
  description: "本地 FFmpeg，给 coding agent 用来剪视频"
  arm: 0
```

星标、语言、最近推送时间每次都从 GitHub 读取，不用手写。

## 4. 跑测试

适用：改画面或生成逻辑之后，先确认测试仍然通过。测试使用 `tests/fixtures/` 里的固定快照，不访问 GitHub。

```bash
uv run pytest
```

日常更新主页图请用 `profile generate` 或 `readme generate`，它们读取 `config.yml` 并拉取当前账号的真实数据。

## 5. 交给 GitHub Actions 定期更新

适用：主页图要跟着仓库活动自动变。

工作流文件是 [`.github/workflows/generate-profile.yml`](../.github/workflows/generate-profile.yml)。它会在这些时候运行：

- 每 12 小时
- 手动 `workflow_dispatch`
- `config.yml`、`generator/`、`pyproject.toml`、`uv.lock` 有 push

流程：

1. checkout
2. 删除可能误提交的 `.venv`
3. `uv sync --frozen --no-dev`
4. `uv build`
5. `uv run profile generate`
6. 若 `assets/generated/`、`README.md`、`docs/README.profile.md` 或 `config.yml` 有变化，就提交并推送

本地改完并 push 之后，也可以在 GitHub 的 Actions 页面手动跑一次。

工作流里已经写了：

```yaml
env:
  GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

`secrets.GITHUB_TOKEN` 由 GitHub Actions 自动生成，不用在仓库 Settings 里新建。生成器读取的环境变量名是 `GITHUB_TOKEN`。细节见第 8 节。

## 6. 改个人主页文字

适用：改「正在做」「工作方式」这类给人看的介绍。

只编辑根目录 [`README.md`](../README.md)。不要把安装命令、主题表、USE CASE 写回这个文件，否则它们会出现在 GitHub 个人主页上。

`docs/README.profile.md` 是模板。GitHub 不会把它显示在个人主页上。若要把模板内容用于主页，把其中的图片路径从 `../assets/generated/` 改回 `./assets/generated/`，再复制到根目录 `README.md`。

## 7. 构建命令行工具

适用：希望直接执行 `profile` / `readme`，而不是每次 `uv run`。

```bash
uv sync
uv build
```

构建产物在 `dist/`。安装后即可运行：

```bash
profile generate
readme generate
profile preview
```

## 8. 设置 GITHUB_TOKEN 和 GH_TOKEN

适用：本地生成要带上贡献日历，或要确认 Actions 用的是哪一个 token。

这三个名字容易混：

| 名字 | 谁在用 | 本仓库怎么处理 |
| --- | --- | --- |
| `GITHUB_TOKEN` | 本仓库生成器、多数 GitHub Action | 生成器只读这个环境变量 |
| `GH_TOKEN` | `gh` 命令行 | 生成器不读。只跑 `gh` 时才需要 |
| `secrets.GITHUB_TOKEN` | GitHub Actions | 每次跑 workflow 时自动出现，不用手动创建 |

### 本地生成

先登录 `gh`，再把当前登录 token 放进生成器要读的变量：

```bash
gh auth login
export GITHUB_TOKEN="$(gh auth token)"
profile generate
```

如果本机已经用 `GH_TOKEN` 给 `gh` 登录，也可以：

```bash
export GITHUB_TOKEN="${GH_TOKEN:-$(gh auth token)}"
profile generate
```

不要把 token 写进 `config.yml`、README 或提交记录。

### GitHub Actions

当前工作流 [`.github/workflows/generate-profile.yml`](../.github/workflows/generate-profile.yml) 已经把自动 token 传给生成器：

```yaml
permissions:
  contents: write

- name: Generate SVGs
  env:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
  run: uv run profile generate
```

因此：

1. 打开仓库 `Settings` → `Actions` → `General`
2. 确认 Workflow permissions 允许读写，或至少允许 workflow 使用上面的 `contents: write`
3. 不需要新建名叫 `GITHUB_TOKEN` 或 `GH_TOKEN` 的 secret

GitHub 规定：用户自己创建的 secret 名字不能以 `GITHUB_` 开头。所以不能手动建一个叫 `GITHUB_TOKEN` 的仓库 secret。

如果以后要统计私有仓库活动，再单独建一个 PAT，secret 用别的名字，例如 `PROFILE_PAT`，然后把工作流改成：

```yaml
env:
  GITHUB_TOKEN: ${{ secrets.PROFILE_PAT }}
```

公开主页通常用默认的 `secrets.GITHUB_TOKEN` 就够。

参考：

- [Use GITHUB_TOKEN for authentication in workflows](https://docs.github.com/en/actions/security-for-github-actions/security-guides/automatic-token-authentication)
- [Using secrets in GitHub Actions](https://docs.github.com/en/actions/how-tos/security-for-github-actions/security-guides/using-secrets-in-github-actions)

## 9. 生成 3D 贡献图

适用：更新个人主页里原来的 commit / 贡献统计图。现在这一块已经换成 3D 贡献日历，不再使用外部 Action。

实现来自 [yoshi389111/github-profile-3d-contrib](https://github.com/yoshi389111/github-profile-3d-contrib) 的 Python 移植，代码在 `generator/contrib3d/`。全部在本仓库完成。

本地只重画 3D 图：

```bash
export GITHUB_TOKEN="$(gh auth token)"
profile contrib3d
```

`profile generate` 和 `readme generate` 也会一起生成这 4 张图：

- `assets/generated/contrib-3d.svg`
- `assets/generated/contrib-3d-light.svg`
- `assets/generated/contrib-3d-mobile.svg`
- `assets/generated/contrib-3d-mobile-light.svg`

根目录 [`README.md`](../README.md) 已经引用这些文件。GitHub Actions 仍跑现有的 [`.github/workflows/generate-profile.yml`](../.github/workflows/generate-profile.yml)，`uv run profile generate` 会同时更新 3D 贡献图并提交。

3D 图需要贡献日历，所以本地和 Actions 都要有 `GITHUB_TOKEN`。没有 token 时，这块会显示没有贡献数据。

## 10. 生成仓库状态页

适用：在 GitHub Pages 上按仓库查看 Issue、PR，以及本周的 Issue、PR、Release、Commit。

```bash
export GITHUB_TOKEN="$(gh auth token)"
profile pages
```

页面写到 `site/index.html`。左侧是仓库，右侧上方是本周统计，下方是卡片清单。默认只显示打开的内容，可以按状态、类型和标签过滤。

线上地址是 [https://firewospark.github.io/FireWoSpark/](https://firewospark.github.io/FireWoSpark/)。工作流 [`.github/workflows/pages.yml`](../.github/workflows/pages.yml) 每 12 小时重新生成并发布。Pages 的发布方式需要保持为 GitHub Actions。

## 11. 生成介绍 GIF

适用：需要一段不超过 20 秒的介绍，说明主页做什么、有哪些配色、指标如何自动生成。镜头会对生成的 SVG 拉近拉远，并依次展示 `mint`、`raw`、`deep-sky`、`cyanotype`、`ember`、`ink`、`moss` 的浅色和深色预览。

先保证 `assets/generated/` 里已有浅色 SVG，且 `assets/theme-previews/` 已由 `profile preview` 写出，再在仓库根目录运行：

```bash
uv run --with pillow python \
  .cursor/skills/generate-profile-intro/scripts/generate_intro.py \
  --repo . \
  --storyboard .cursor/skills/generate-profile-intro/storyboard.json \
  --out assets/intro/profile-intro.gif \
  --format both
```

输入、输出和校验命令见 [`.cursor/skills/generate-profile-intro/SKILL.md`](../.cursor/skills/generate-profile-intro/SKILL.md)。成片写到 `assets/intro/profile-intro.gif`。

参考：

- [github-profile-3d-contrib](https://github.com/yoshi389111/github-profile-3d-contrib)
- [中文说明](https://github.com/yoshi389111/github-profile-3d-contrib/blob/main/docs/README.zh-CN.md)
