# /index/ · 红现实全仓库综合发布所（置顶主推 /ferry/）

本目录是 RedRea1ity GitHub Pages 综合发布页的可编辑源文件，同一套模板产出 **4 个站**：`ProjectFerry`（主站 `/index/`，主推 /ferry/ 副推三项目）+ `SCiPNET`、`alison-vs-kiseki`、`bzzip` 三个各自仓库 gh-pages 的分站。视觉与文案统一采用纯正 **4chan × 8chan 地下匿名版**风格（顶部板块导航 + 分部速查表 `.board-dir-table` + 叠层 `File:` / `No.XXXX` OP 串 + `>绿字` / 黑条 `.spoiler` + `Tomorrow` / `Yotsuba` / `Yotsuba B` / `Lain` 配色）；置顶主推仍是 `/ferry/` 摆渡计划，另设 `/scipnet/`、`/alison/`、`/bzzip/` 三个分部。输出为自包含的 `index.html` + `media/` 音轨，无需框架、字体服务或运行时密钥。

- `index.html` 是页面模板：分部导航（主行 `/index/` + 四分部，次行 `/ferry/` 子板）、轮播梗图 Banner、/ferry/ 专属的卡戎马西猫贴纸互动条、置顶发车串、`/index/` 分部总览、版本黑历史图录、可切分部的 GitHub Issues 匿名揭示板、页脚署名（`ferry-icon.png` 上保留多次连击彩蛋）。
- **四个分部各说各的黑话，不复用摆渡的介绍与素材**：`/ferry/` 生肉 / 备份 / 船票 / 卡戎；`/scipnet/` RAISA 档案体（Item #、Object Class、Level 3 权限、`[数据删除]` 黑条）；`/alison/` 轨言轨语谜语人术式（台面下、那个人、报菜名、导力暗金面板、访谈记录 2565-K）；`/bzzip/` SCP-3045 收容档案（TEMPEST 认证、测试日志 3045.1、严禁用于任何直接提及蜜蜂的媒体文件）。**bzzip 与 SCiPNET 完全同属 SCP 基金会宇宙**，卡片与页脚均显式标注。分部贴纸全部改用**网上现捡的素材二次加工**，基金会两摊直接请出中文 SCP 圈的「绿皮邮筒」瞳图，不再复用各仓库自带图标。
- `/alison/` 卡按 **轨 2 : 艾 1** 配比：两张真实轨迹梗图表情包（黎恩 SD 拔刀「没有那个必要」+ 艾丝蒂尔指点「台面下·报菜名」）+ 一张艾莉森线表情包（粉红「被污染」邮筒瞳图）、3 条轨线要点 + 1 条双线要点 + 1 条艾线要点、两个 `kiseki-v*` 提货链接 + 一个 `alison-v*` 链接。作者本人不玩轨，此比例按仓库 README 的双主线结构照抄，不额外编设定。
- `src/depot.css`、`src/dispatch.css`、`src/gallery.css` 定义 4 套即时切换的论坛主题（`8ch Tomorrow`、`4ch Yotsuba`、`4ch Yotsuba B`、`8ch /lain/`）、黑条剧透 `.spoiler`、`>绿字` / `>>楼层` 样式、图录 `/catalog` 网格视图与点击展开缩略图交互。`depot.css` 末尾的「/index/ All-Board Release Dock」与「Per-board voices」两段是综合发布所专用样式，全部复用四套主题共用的 CSS 变量，无新增外部资源。
- `src/depot.js` 负责多主题切换、Banner 轮播、贴纸互动与按项目隔离的本地顶踩/表情回应（`/index/` 中四张分部卡与 `#forum` 切板均各自显示对应项目的卡戎马西猫 / 绿邮筒瞳图 / 轨迹×2565 / 蜂蜜邮筒表情）、隐蔽连击彩蛋、CRT 特效开关、四项目更新链切换（`#archive-boards`，支持每个仓库各自的版本筛选、Changelog 与 Release 跳转）与图录切换、真实版本滚动广播、访问统计（Vercount 纯 JSON 接口），以及支持 `>绿字`/`>>引用`、GitHub 头像与**四分部切换**的 Issues 匿名揭示板；`/alison/` 独立分站另搭载 **SCP-2565 艾莉森·埃卡尔特渐进式收容失效**（随滚动/定时/互动分阶段同化周边正文，严格豁免超链接 `<a>`、`href`、文件名、下载按钮与 `#alison-breach-hud`，并支持 A 级记忆删除一键复原）；`src/player.js` 负责电波播放器与彩蛋音轨。`BOARDS` 常量集中管理四个仓库的 repo/api，切板后发帖、回帖、外链全部跟随所选分部；`#archive` 内嵌四仓库快照并在切换时按需联网同步对应仓库的 Releases 与 README。
- `src/catalog.cjs` 处理公开发行、README 更新日志与版本稳定性标注，生成置顶发车串、Blotter 大字报广播与版本更新链（支持 `/alison/` 的 `kiseki-v*` / `alison-v*` 双线筛选与 `/bzzip/` 仅源码 OP 展示）。
- 联网时 `depot.js` 的 `syncBoards()` 与 `refresh()` 分别刷新跨分部按钮与本站 Releases/README；断网或接口限流时保留 HTML 里内联的快照与 `headConfig`，不会显示空白或串回摆渡默认文案。
- `pack-y2k.mjs` 把 `webp/png/svg/jpg` 内联进单页并替分站注入原生 favicon、RAISA/TEMPEST 分类条或 SCP-2565 收容失效监视器，同时保持 `#ferry-index` 跨站导流卡片不覆写主站链接；`notes` 注释写明网络素材来源与授权；`boards.mjs` 集中登记四个站的 repo/api/Pages URL、主推措辞、跨站导航与原生素材包。`public/` 只存随网站发布的图像和音频，不应放接口密钥、原始截屏或个人信息。
- **分站素材独立，不再复用摆渡视觉**：`make-board-assets.py` 使用 `pick_font()` 避免中文豆腐块、保留 RGBA 透明通道并做像素级重采样，从 `assets-src/`（绿邮筒 `tentacle.jpg` + SCP Wiki 官方 RAISA / ACS SVG 徽记 + 轨迹角色立绘/提妲像素头像/AE 图标 + Twemoji 蜜蜂/蜂蜜/包裹）生成 `public/boards/<board>/` 与 `public/boards/scp/`。每站配有独立 favicon (`icon.png`)、banner、封面、4–5 张互动贴纸、6–7 枚论坛顶踩/表态表情图标（`/scipnet/` 塞满激光眼/墨镜/震惊/黑条/哭泣绿邮筒瞳图；`/bzzip/` 配压扁/蜂蜜/蜜蜂/TEMPEST 绿邮筒；`/alison/` 按 **轨迹 2 : 艾莉森 1** 配齐黎恩/艾丝蒂尔/提妲像素/粉红污染邮筒）、置顶大图、梗图板（4 格独立表情不重复）、贴纸墙与彩蛋图。音频按站配置：`/ferry/` 主电波使用 `jelly-bass.mp3`（彩蛋曲保留 `bonus-jiese.mp3`《揽佬 SKAI ISYOURGOD · 戒色》），基金会两站（`/scipnet/` 与 `/bzzip/`）主电波与彩蛋曲均使用 `zhongfen-song.mp3`（`Roger — 中分之歌`），`/alison/` 轨迹站保留原 8-bit `theme.wav` / `bonus.wav`。
- 主站：在此目录依次运行 `node snapshot.mjs`、`node pack-y2k.mjs`，用 `FERRY_SITE_OUT` 指定输出目录；CI 由 `pages-sync.yml` 自动跑同一条链并推 `gh-pages`。若本机 DNS 解不到 `raw.githubusercontent.com`，可从 `origin/gh-pages:index.html` 里的 `<script id="ferry-snapshot">` 恢复 `src/snapshot.json` 再打包。
- 分站：`FERRY_GITHUB_TOKEN=<token> node boards-snapshot.mjs` 经 contents API 抓三仓库 README + Releases 生成 `src/snapshot-<board>.json`（本机连不上 raw 主机，故不走 raw）；素材有改动时先跑 `python make-board-assets.py`；再 `FERRY_SITE_BOARD=scipnet|alison|bzzip FERRY_SITE_OUT=... node pack-y2k.mjs` 逐个打包。产物推到各仓库发布源分支并开启 legacy Pages 即可，仓库名大小写敏感（如 `redrea1ity.github.io/SCiPNET/`）。**SCiPNET 的发布源是 `pages-site` 分支**（`gh-pages` 作源会卡构建，实测切回 `pages-site` 后正常）；另两站是 `gh-pages`。

## 四站一体与 Issues 绑定

- GitHub 规则：一个账号只有 1 个用户站，但**项目站按仓库各 1 个、不限数量**，四个仓库因此各有自己的 gh-pages 门牌；主站仍是唯一「综合发布所」，卡片上新增 `[发布页 ↗]` 跳到对应分站，分站导航反向跳回主站 `/index/` 与其他分站。
- 分站由 `<body data-home-board="...">` 指定默认 BBS 板；`depot.js` 的 `C` 代理让 `repo`/`api` 跟随 `activeBoard`，因此发帖、回帖、串列表、外链全部落到所选分部的 Issues。切板记忆按站隔离（`ferry-bbs-board-<board>`），主站选的板不会串到分站。
- 分站皮肤替换只作用于快照脚本之前的 HTML 与文案；内联 JS 里的 `BOARDS` 映射保留 `/ferry/` 指向主站，所以在分站仍可切板去主站的 Issues 对线。

## 综合发布所（/index/）

- 四个公开仓库：`/ferry/` 摆渡计划（主推）、`/scipnet/` SCiPNET 基金会档案终端（Kotlin / Android）、`/alison/` ALISON vs KISEKI 双主线对线终端（Python / PC + Android）、`/bzzip/` SCP-3045（Python / PySide6，无公开发行）。
- 卡片文案按各仓库真实 README 与 Release 抄录，提货链接指向对应附件；基金会条目设定与 SCP-3045 原文可在 [scp-wiki.wikidot.com/scp-3045](https://scp-wiki.wikidot.com/scp-3045) 复核。
- 分部卡、大字报、BBS、页脚均已标「综合发布所」，但置顶发车串、版本黑历史、主推戳记仍全部归 /ferry/；主站寄居在 ProjectFerry 仓库的 gh-pages，另外三个仓库各自开 legacy Pages 分站，主站部署工作流 `pages-sync.yml` 同步发布 `jelly-bass.mp3` 与 `bonus-jiese.mp3`。

## 贴图来源与授权

分部贴纸是**从网上找素材后本地合成的「表情包」**，不是各仓库自带图标，也不复用摆渡插画。统一版式：220×220 方块、自带深色底与黑条配字（Pillow 合成），因此四套论坛主题下都能看清；`.sticker-meme` 统一控制显示尺寸。

| 文件 | 来源 | 说明 |
|---|---|---|
| `ferry-icon.png`、`ferry-*.webp`、`marsey-charon-*.webp`、`workbench.png` | ProjectFerry 自有 | 摆渡计划插画 / 图标，MIT，见 `project-license.txt`（仅站点 favicon、封面 CD 与页头互动条使用） |
| `stamp-scipnet.png`、`stamp-bzzip.png` | 「绿皮邮筒」＝ SCP 基金会中国分部站长 Areyoucrazytom（午夜红瞳）的头像，由 [RoboHash](https://robohash.org/) 生成；本页取萌娘共享 `Tentacle.jpg` | 中文 SCP 圈「瞳图」表情包本体。两张分别配「SCP，该杀」「长而无物」；bzzip 版将邮筒染成蜂蜜色，呼应 SCP-3045 蜜蜂主题与「压到空文件」 |
| `assets-src/scp/*`、`public/boards/scp/*` | SCP Wiki 官方 `theme:raisa` (`raisa-logo-vs2.svg`)、`component:anomaly-class-bar` (`safe`/`euclid`/`keter`/`notice` SVG) 与 SCiPNET 自带徽记 | CC BY-SA 3.0（scp-wiki.wikidot.com），用于 `/scipnet/` (`/raisa/`) 与 `/bzzip/` 顶部档案分类 bar 及 `/alison/` 收容等级动态切换 |
| `assets-src/kiseki/*`、`stamp-kiseki-1.png`、`stamp-kiseki-2.png` | Falcom《轨迹》角色透明素材（`rean_sd.png`、`rean_academy.png`、`estelle_academy.png`、`estelle_p2/5/7/8.png` 取自 [falcom.wiki](https://falcom.wiki)）与安卓端提妲像素图标/`AE` 图标 | `/alison/` 站 Banner、贴纸与论坛顶踩/表态表情图标（严格维持 轨 2 : 艾 1），非商业个人玩梗引用 |
| `public/boards/<board>/*` | 绿邮筒原图 `Tentacle.jpg`（RoboHash CC BY，萌娘百科标注不可商用）本地二次加工变体 + Twemoji 蜜蜂/蜂蜜/包裹 CC BY 4.0 + 上述 SCP/Falcom 素材 | `make-board-assets.py` 生成：每站独立 favicon (`icon.png`)、banner、封面、4–5 张贴纸、6–7 枚顶踩/表态 `react-*.png` 表情图标、大字报梗图、4 格不重复梗图板、贴纸墙与彩蛋图（`/alison/` 另保留 8-bit `theme.wav` / `bonus.wav`）。分站彻底脱敏，不复用摆渡插画与文案 |
| `stamp-ferry.png` | [Twemoji](https://github.com/twitter/twemoji) 帆船 ⛵，CC BY 4.0 | 备用，`/ferry/` 分部卡主贴图实际使用 `marsey-charon-smug.webp` |

- 绿皮邮筒形象源头为 RoboHash 的机器人素材集（CC BY，作者 Zikri Kader 等）；`Tentacle.jpg` 取自萌娘共享，萌娘百科页面标注「内容不可商用」。本页为**非商业个人玩梗发布页**，仅作低分辨率引用并显式署名；**未使用**橘猫照片（权利人已声明其不适用 CC 协议）。
- SCP Foundation、SCP-2565（Alison Eckhart）、SCP-3045 概念：CC BY-SA 3.0，来源 SCP 基金会 Wiki；SCiPNET 仓库另附 `LICENSE-SCP-CC-BY-SA-3.0.md`。
- 轨言轨语（`kiseki-lang`）规则与场景配方：Apache-2.0，改编自 [Vincent-the-gamer/skills](https://github.com/Vincent-the-gamer/skills)。
- 四个仓库均为 RedRea1ity 自有；本页只做索引与提货，**不镜像、不分发**任何 SCP 条目正文。
