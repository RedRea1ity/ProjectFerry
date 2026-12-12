# /index/ · 红现实全仓库综合发布所（置顶主推 /ferry/）

本目录是 RedRea1ity GitHub Pages 综合发布页的可编辑源文件，同一套模板产出 **4 个站**：`ProjectFerry`（主站 `/index/`，主推 /ferry/ 副推三项目）+ `SCiPNET`、`alison-vs-kiseki`、`bzzip` 三个各自仓库 gh-pages 的分站。视觉与文案统一采用纯正 **4chan × 8chan 地下匿名版**风格（顶部板块导航 + 分部速查表 `.board-dir-table` + 叠层 `File:` / `No.XXXX` OP 串 + `>绿字` / 黑条 `.spoiler` + `Tomorrow` / `Yotsuba` / `Yotsuba B` / `Lain` 配色）；置顶主推仍是 `/ferry/` 摆渡计划，另设 `/scipnet/`、`/alison/`、`/bzzip/` 三个分部。输出为自包含的 `index.html` + `media/` 音轨，无需框架、字体服务或运行时密钥。

- `index.html` 是页面模板：分部导航（主行 `/index/` + 四分部，次行 `/ferry/` 子板）、轮播梗图 Banner、/ferry/ 专属的卡戎马西猫贴纸互动条、置顶发车串、`/index/` 分部总览、版本黑历史图录、可切分部的 GitHub Issues 匿名揭示板、页脚署名（`ferry-icon.png` 上保留多次连击彩蛋）。
- **四个分部各说各的黑话，不复用摆渡的介绍与素材**：`/ferry/` 生肉 / 备份 / 船票 / 卡戎；`/scipnet/` RAISA 档案体（Item #、Object Class、Level 3 权限、`[数据删除]` 黑条）；`/alison/` 轨言轨语谜语人术式（台面下、那个人、报菜名、导力暗金面板、访谈记录 2565-K）；`/bzzip/` SCP-3045 收容档案（TEMPEST 认证、测试日志 3045.1、严禁用于任何直接提及蜜蜂的媒体文件）。**bzzip 与 SCiPNET 完全同属 SCP 基金会宇宙**，卡片与页脚均显式标注。分部贴纸全部改用**网上现捡的素材二次加工**，基金会两摊直接请出中文 SCP 圈的「绿皮邮筒」瞳图，不再复用各仓库自带图标。
- `/alison/` 卡按 **轨 2 : 艾 1** 配比：两张真实轨迹梗图表情包（黎恩 SD 拔刀「没有那个必要」+ 艾丝蒂尔指点「台面下·报菜名」）+ 一张艾莉森线表情包（粉红「被污染」邮筒瞳图）、3 条轨线要点 + 1 条双线要点 + 1 条艾线要点、两个 `kiseki-v*` 提货链接 + 一个 `alison-v*` 链接。作者本人不玩轨，此比例按仓库 README 的双主线结构照抄，不额外编设定。
- `src/depot.css`、`src/dispatch.css`、`src/gallery.css` 定义 4 套即时切换的论坛主题（`8ch Tomorrow`、`4ch Yotsuba`、`4ch Yotsuba B`、`8ch /lain/`）、黑条剧透 `.spoiler`、`>绿字` / `>>楼层` 样式、图录 `/catalog` 网格视图与点击展开缩略图交互。`depot.css` 末尾的「/index/ All-Board Release Dock」与「Per-board voices」两段是综合发布所专用样式，全部复用四套主题共用的 CSS 变量，无新增外部资源。
- `src/depot.js` 负责多主题切换、Banner 轮播、马西猫互动与本地表情回应、隐蔽连击彩蛋、CRT 特效开关、版本筛选与图录切换、真实版本滚动广播、访问统计（Vercount 纯 JSON 接口），以及支持 `>绿字`/`>>引用`、GitHub 头像与**四分部切换**的 Issues 匿名揭示板；`src/player.js` 负责电波播放器与彩蛋音轨。`BOARDS` 常量集中管理四个仓库的 repo/api，切板后发帖、回帖、外链全部跟随所选分部；`/ferry/catalog` 发行档案固定拉 ProjectFerry 的 Releases。
- `src/catalog.cjs` 处理公开发行、README 更新日志与版本稳定性标注，生成置顶发车串、Blotter 大字报广播与版本更新链。
- 联网时 `depot.js` 的 `syncBoards()` 按 `data-release` / `data-prefix` / `data-asset` 刷新版本号、附件名与下载 URL；`verb` 映射让刷新后的按钮仍保持各分部动词（调档 / 领收容物 / 领源码）。断网或接口限流时保留 HTML 里写死的快照，不会显示空白。
- `pack-y2k.mjs` 把 `webp/png/svg/jpg` 内联进单页，`notes` 注释写明网络素材来源与授权；`boards.mjs` 集中登记四个站的 repo/api/Pages URL、主推措辞、跨站导航、各分站文案与 `visuals` 素材包，`applyBoardSkin()` / `applyBoardVisuals()` 据此派生分站皮肤。`public/` 只存随网站发布的图像和音频，不应放接口密钥、原始截屏或个人信息。
- **分站素材独立，不再复用摆渡视觉**：`make-board-assets.py` 从 `assets-src/`（绿邮筒原图 + Twemoji 蜜蜂/蜂蜜/压缩包）与已有轨迹贴纸生成 `public/boards/<board>/` 每站 12 个素材（banner / cover / 3 张贴纸 / hero / 2 张 notebook / 2 张 bonus / 2 首原创芯片音轨）。`/alison/` 严格 **轨迹 2 : 基金会 1**：黎恩、艾丝蒂尔各一张，粉红绿邮筒一张；基金会两站则塞满绿邮筒瞳图。分站的 banner、封面、互动贴纸、置顶大图、设定档、彩蛋图和音频全部换成项目素材；只有综合页 `/index/` 卡片里的 `/ferry/` 主推卡仍保留摆渡素材（用于指回主站）。
- 主站：在此目录依次运行 `node snapshot.mjs`、`node pack-y2k.mjs`，用 `FERRY_SITE_OUT` 指定输出目录；CI 由 `pages-sync.yml` 自动跑同一条链并推 `gh-pages`。若本机 DNS 解不到 `raw.githubusercontent.com`，可从 `origin/gh-pages:index.html` 里的 `<script id="ferry-snapshot">` 恢复 `src/snapshot.json` 再打包。
- 分站：`FERRY_GITHUB_TOKEN=<token> node boards-snapshot.mjs` 经 contents API 抓三仓库 README + Releases 生成 `src/snapshot-<board>.json`（本机连不上 raw 主机，故不走 raw）；素材有改动时先跑 `python make-board-assets.py`；再 `FERRY_SITE_BOARD=scipnet|alison|bzzip FERRY_SITE_OUT=... node pack-y2k.mjs` 逐个打包。产物推到各仓库发布源分支并开启 legacy Pages 即可，仓库名大小写敏感（如 `redrea1ity.github.io/SCiPNET/`）。**SCiPNET 的发布源是 `pages-site` 分支**（`gh-pages` 作源会卡构建，实测切回 `pages-site` 后正常）；另两站是 `gh-pages`。

## 四站一体与 Issues 绑定

- GitHub 规则：一个账号只有 1 个用户站，但**项目站按仓库各 1 个、不限数量**，四个仓库因此各有自己的 gh-pages 门牌；主站仍是唯一「综合发布所」，卡片上新增 `[发布页 ↗]` 跳到对应分站，分站导航反向跳回主站 `/index/` 与其他分站。
- 分站由 `<body data-home-board="...">` 指定默认 BBS 板；`depot.js` 的 `C` 代理让 `repo`/`api` 跟随 `activeBoard`，因此发帖、回帖、串列表、外链全部落到所选分部的 Issues。切板记忆按站隔离（`ferry-bbs-board-<board>`），主站选的板不会串到分站。
- 分站皮肤替换只作用于快照脚本之前的 HTML 与文案；内联 JS 里的 `BOARDS` 映射保留 `/ferry/` 指向主站，所以在分站仍可切板去主站的 Issues 对线。

## 综合发布所（/index/）

- 四个公开仓库：`/ferry/` 摆渡计划（主推）、`/scipnet/` SCiPNET 基金会档案终端（Kotlin / Android）、`/alison/` ALISON vs KISEKI 双主线对线终端（Python / PC + Android）、`/bzzip/` SCP-3045（Python / PySide6，无公开发行）。
- 卡片文案按各仓库真实 README 与 Release 抄录，提货链接指向对应附件；基金会条目设定与 SCP-3045 原文可在 [scp-wiki.wikidot.com/scp-3045](https://scp-wiki.wikidot.com/scp-3045) 复核。
- 分部卡、大字报、BBS、页脚均已标「综合发布所」，但置顶发车串、版本黑历史、主推戳记仍全部归 /ferry/；主站寄居在 ProjectFerry 仓库的 gh-pages，另外三个仓库各自开 legacy Pages 分站，主站部署工作流 `pages-sync.yml` 一字未改。

## 贴图来源与授权

分部贴纸是**从网上找素材后本地合成的「表情包」**，不是各仓库自带图标，也不复用摆渡插画。统一版式：220×220 方块、自带深色底与黑条配字（Pillow 合成），因此四套论坛主题下都能看清；`.sticker-meme` 统一控制显示尺寸。

| 文件 | 来源 | 说明 |
|---|---|---|
| `ferry-icon.png`、`ferry-*.webp`、`marsey-charon-*.webp`、`workbench.png` | ProjectFerry 自有 | 摆渡计划插画 / 图标，MIT，见 `project-license.txt`（仅站点 favicon、封面 CD 与页头互动条使用） |
| `stamp-scipnet.png`、`stamp-bzzip.png` | 「绿皮邮筒」＝ SCP 基金会中国分部站长 Areyoucrazytom（午夜红瞳）的头像，由 [RoboHash](https://robohash.org/) 生成；本页取萌娘共享 `Tentacle.jpg` | 中文 SCP 圈「瞳图」表情包本体。两张分别配「SCP，该杀」「长而无物」；bzzip 版将邮筒染成蜂蜜色，呼应 SCP-3045 蜜蜂主题与「压到空文件」 |
| `stamp-kiseki-1.png`、`stamp-kiseki-2.png` | Falcom《轨迹》系列角色素材（`Rean_Schwarzer_SD_(Hajimari).png` 与 `Estelle_Bright_(Falcom_Academy).png`，取自 [falcom.wiki](https://falcom.wiki)） | 220×220 本地合成表情包：黎恩拔刀配「没有那个必要」（`/alison/ 轨线·黎急疯`）与艾丝蒂尔指点配「台面下·报菜名」（`/alison/ 轨线·谜语人`），非商业玩梗引用 |
| `stamp-alison.png` | 同 `stamp-scipnet.png` 的「绿皮邮筒」瞳图，本地色相偏移成粉红「被污染」版 | `/alison/` 艾莉森线「模因污染」，与基金会两摊共用邮筒形象 |
| `public/boards/<board>/*` | 绿邮筒原图取自萌娘共享 `Tentacle.jpg`（RoboHash 素材集，CC BY，作者 Zikri Kader 等；萌娘页面标注不可商用）；Twemoji 蜜蜂/蜂蜜/压缩包 CC BY 4.0；轨迹角色沿用上表 Falcom 素材 | `make-board-assets.py` 本地合成：每站 banner、封面、三连贴纸、匿名版绿字附件、梗图板、贴纸墙、彩蛋与原创 8-bit WAV。三站 banner 使用同一版式坐标，不伪造软件界面；差异只来自 IP 角色、梗和口号。分站不再使用摆渡插画；非商业个人玩梗引用，显式署名 |
| `stamp-ferry.png` | [Twemoji](https://github.com/twitter/twemoji) 帆船 ⛵，CC BY 4.0 | 备用，`/ferry/` 分部卡主贴图实际使用 `marsey-charon-smug.webp` |

- 绿皮邮筒形象源头为 RoboHash 的机器人素材集（CC BY，作者 Zikri Kader 等）；`Tentacle.jpg` 取自萌娘共享，萌娘百科页面标注「内容不可商用」。本页为**非商业个人玩梗发布页**，仅作低分辨率引用并显式署名；**未使用**橘猫照片（权利人已声明其不适用 CC 协议）。
- SCP Foundation、SCP-2565（Alison Eckhart）、SCP-3045 概念：CC BY-SA 3.0，来源 SCP 基金会 Wiki；SCiPNET 仓库另附 `LICENSE-SCP-CC-BY-SA-3.0.md`。
- 轨言轨语（`kiseki-lang`）规则与场景配方：Apache-2.0，改编自 [Vincent-the-gamer/skills](https://github.com/Vincent-the-gamer/skills)。
- 四个仓库均为 RedRea1ity 自有；本页只做索引与提货，**不镜像、不分发**任何 SCP 条目正文。
