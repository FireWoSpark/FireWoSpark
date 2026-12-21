# FireWoSpark profile

这个仓库是 GitHub 个人主页仓库。GitHub 只会把根目录的 [`README.md`](../README.md) 显示在 [github.com/FireWoSpark](https://github.com/FireWoSpark)。

两份 profile 文件都保留：

| 文件 | 用途 |
| --- | --- |
| [`README.md`](../README.md) | GitHub 个人主页和本仓库首页 |
| [`README.profile.md`](README.profile.md) | profile 模板，图片路径相对 `docs/` |

生成说明、主题和命令不放进个人主页。用法见 [`USE_CASE.md`](USE_CASE.md)，配色见 [`THEMES.md`](../THEMES.md)。

## 本地生成

```bash
uv sync
profile generate
readme generate
profile contrib3d
```

`profile generate` 和 `readme generate` 做同一件事：读取 [`config.yml`](../config.yml)，拉取 GitHub 数据，写出 `assets/generated/` 里的 SVG，并同步 README 里的 `<picture>` 回退图。其中原来的 commit 统计图已经换成 3D 贡献图。`profile contrib3d` 只重画这一张 3D 图。

构建 CLI：

```bash
uv build
```

## 自动更新

GitHub Actions 每 12 小时运行一次，也可以手动触发。它会重新生成 SVG、同步 README 图片，并在 `config.yml` 的精选项目有变化时一起提交。Actions 使用自动提供的 `secrets.GITHUB_TOKEN`，本地生成则把 token 放进环境变量 `GITHUB_TOKEN`。说明见 [`USE_CASE.md`](USE_CASE.md)。

仓库状态页见 [`USE_CASE.md`](USE_CASE.md) 第 10 节。介绍 GIF 的生成命令见第 11 节。

<div align="center">
  <img src="../assets/intro/profile-intro.gif" width="850" alt="介绍：主页画什么、有哪些配色、指标如何自动更新">
</div>
