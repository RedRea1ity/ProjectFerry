# /index/ · 红现实全仓库综合发布所（置顶主推 /ferry/）

本目录是 RedRea1ity GitHub Pages 综合发布页的可编辑源文件。视觉是 4chan × 8ch 匿名版皮，文案走中文贴吧粪坑风（8u / 典孝急乐绷麻 / 插眼 / 加精 / 吧务已撤 / 对线 / 伸手党）；置顶主推仍是 /ferry/ 摆渡计划，另设 /scipnet/、/alison/、/bzzip/ 三个分部。输出为自包含的 `index.html` + `media/` 音轨，无需框架、字体服务或运行时密钥。

- `index.html` 是页面模板：分部导航（主行 `/index/` + 四分部，次行 `/ferry/` 子板）、轮播梗图 Banner、/ferry/ 专属的卡戎马西猫贴纸互动条、置顶发车串、`/index/` 分部总览、版本黑历史图录、可切分部的 GitHub Issues 匿名揭示板、页脚署名（`ferry-icon.png` 上保留多次连击彩蛋）。
- **四个分部各说各的黑话，不复用摆渡的介绍与素材**：`/ferry/` 生肉 / 备份 / 船票 / 卡戎；`/scipnet/` RAISA 档案体（Item #、Object Class、Level 3 权限、`[数据删除]` 黑条）；`/alison/` 轨言轨语谜语人术式（台面下、那个人、报菜名、导力暗金面板、访谈记录 2565-K）；`/bzzip/` SCP-3045 收容档案（TEMPEST 认证、测试日志 3045.1、严禁用于任何直接提及蜜蜂的媒体文件）。**bzzip 与 SCiPNET 完全同属 SCP 基金会宇宙**，卡片与页脚均显式标注。
- `/alison/` 卡按 **轨 2 : 艾 1** 配比：两张轨线提妲像素图标 + 一张艾莉森线 AE 圆环图标、3 条轨线要点 + 1 条双线要点 + 1 条艾线要点、两个 `kiseki-v*` 提货链接 + 一个 `alison-v*` 链接。作者本人不玩轨，此比例按仓库 README 的双主线结构照抄，不额外编设定。
- `src/depot.css`、`src/dispatch.css`、`src/gallery.css` 定义 4 套即时切换的论坛主题（`8ch Tomorrow`、`4ch Yotsuba`、`4ch Yotsuba B`、`8ch /lain/`）、黑条剧透 `.spoiler`、`>绿字` / `>>楼层` 样式、图录 `/catalog` 网格视图与点击展开缩略图交互。`depot.css` 末尾的「/index/ All-Board Release Dock」与「Per-board voices」两段是综合发布所专用样式，全部复用四套主题共用的 CSS 变量，无新增外部资源。
- `src/depot.js` 负责多主题切换、Banner 轮播、马西猫互动与本地表情回应、隐蔽连击彩蛋、CRT 特效开关、版本筛选与图录切换、真实版本滚动广播、访问统计（Vercount 纯 JSON 接口），以及支持 `>绿字`/`>>引用`、GitHub 头像与**四分部切换**的 Issues 匿名揭示板；`src/player.js` 负责电波播放器与彩蛋音轨。`BOARDS` 常量集中管理四个仓库的 repo/api，切板后发帖、回帖、外链全部跟随所选分部；`/ferry/catalog` 发行档案固定拉 ProjectFerry 的 Releases。
- `src/catalog.cjs` 处理公开发行、README 更新日志与版本稳定性标注，生成置顶发车串、Blotter 大字报广播与版本更新链。
- 联网时 `depot.js` 的 `syncBoards()` 按 `data-release` / `data-prefix` / `data-asset` 刷新版本号、附件名与下载 URL；`verb` 映射让刷新后的按钮仍保持各分部动词（调档 / 领收容物 / 领源码）。断网或接口限流时保留 HTML 里写死的快照，不会显示空白。
- `pack-y2k.mjs` 把 `webp/png/svg/jpg` 内联进单页，`notes` 注释写明图标来源与授权；`public/` 只存随网站发布的图像（含摆渡自有插画、各分部图标）和音频，不应放接口密钥、原始截屏或个人信息。
- 在此目录依次运行 `node snapshot.mjs`、`node pack-y2k.mjs`，用 `FERRY_SITE_OUT` 指定输出目录。若本机 DNS 解不到 `raw.githubusercontent.com`，可从 `origin/gh-pages:index.html` 里的 `<script id="ferry-snapshot">` 恢复 `src/snapshot.json` 再打包。更新主分支的 README、网站或发版时，`pages-sync.yml` 生成静态目录并发布到 `gh-pages`。

## 综合发布所（/index/）

- 四个公开仓库：`/ferry/` 摆渡计划（主推）、`/scipnet/` SCiPNET 基金会档案终端（Kotlin / Android）、`/alison/` ALISON vs KISEKI 双主线对线终端（Python / PC + Android）、`/bzzip/` SCP-3045（Python / PySide6，无公开发行）。
- 卡片文案按各仓库真实 README 与 Release 抄录，提货链接指向对应附件；基金会条目设定与 SCP-3045 原文可在 [scp-wiki.wikidot.com/scp-3045](https://scp-wiki.wikidot.com/scp-3045) 复核。
- 分部卡、大字报、BBS、页脚均已标「综合发布所」，但置顶发车串、版本黑历史、主推戳记仍全部归 /ferry/；页面寄居在 ProjectFerry 仓库的 gh-pages，不新建仓库、不改部署工作流。

## 贴图来源与授权

| 文件 | 来源 | 说明 |
|---|---|---|
| `ferry-icon.png`、`ferry-*.webp`、`marsey-charon-*.webp`、`workbench.png` | ProjectFerry 自有 | 摆渡计划插画 / 图标，MIT，见 `project-license.txt` |
| `board-scipnet.png` | SCiPNET `app/src/main/res/drawable-nodpi/ic_scp_emblem.png` | SCP 基金会三箭头徽记（白色线稿透明底，`sticker-scp` 给固定深底以兼容浅色主题） |
| `board-kiseki-pc.png`、`board-kiseki.png` | alison-vs-kiseki `assets/app.png`、`android/kiseki_app/.../ic_launcher.png` | 轨言轨语线「提妲像素图标」PC / Android 两版 |
| `board-alison.png` | alison-vs-kiseki `android/alison_app/.../ic_launcher.png` | 艾莉森线 SCP 暗绿 AE 圆环图标 |
| `board-bzzip.svg` | bzzip 仓库根目录 `bzzip.svg` | 蜜蜂 + 压缩包图标 |

- SCP Foundation、SCP-2565（Alison Eckhart）、SCP-3045 概念及基金会徽记：CC BY-SA 3.0，来源 SCP 基金会 Wiki；SCiPNET 仓库另附 `LICENSE-SCP-CC-BY-SA-3.0.md`。
- 轨言轨语（`kiseki-lang`）规则与场景配方：Apache-2.0，改编自 [Vincent-the-gamer/skills](https://github.com/Vincent-the-gamer/skills)。
- 四个仓库均为 RedRea1ity 自有；本页只做索引与提货，**不镜像、不分发**任何 SCP 条目正文。
