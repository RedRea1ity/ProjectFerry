# /index/ · 红现实全仓库综合发布所（置顶主推 /ferry/）

本目录是 RedRea1ity GitHub Pages 综合发布页的可编辑源文件（4chan × 8chan 地下匿名版风格，内含橙白简笔画卡戎版马西猫 Marsey-Charon 贴纸与 4 套即时配色切换）。网站输出自包含的 `index.html` 与 `media/` 音轨目录，无需框架、字体服务或运行时密钥。置顶主推仍是 /ferry/ 摆渡计划，另设 /scipnet/、/alison/、/bzzip/ 三个分部。

- `index.html` 是页面模板，包含分部导航栏（主行 `/index/` + 四分部，次行 `/ferry/` 子板筛选）、轮播梗图 Banner、卡戎马西猫贴纸互动条、置顶下载串、`/index/` 全仓库分部总览、版本黑历史图录、可切换分部的 GitHub Issues 匿名揭示板与页脚署名（`ferry-icon.png` 上保留了隐蔽的多次点击彩蛋）。
- `src/depot.css`、`src/dispatch.css`、`src/gallery.css` 定义 4 套即时切换的论坛主题（`8ch Tomorrow`、`4ch Yotsuba`、`4ch Yotsuba B`、`8ch /lain/`）、黑条剧透 `.spoiler`、`>绿字` / `>>楼层` 样式、图录 `/catalog` 网格视图与点击展开缩略图交互；`depot.css` 末尾的「/index/ All-Board Release Dock」段是综合发布所专用样式，全部复用四套主题共用的 CSS 变量，无新增外部资源。
- `src/depot.js` 负责多主题切换、Banner 轮播、卡戎马西猫互动与本地表情回应、隐蔽连击彩蛋、CRT 特效开关、版本筛选与图录切换、真实版本滚动广播、底部状态栏访问统计（Vercount 纯 JSON 接口），以及支持 `>绿字`/`>>引用`、GitHub 头像/用户名与**四分部切换**的 Issues 匿名揭示板；`src/player.js` 负责电波播放器与彩蛋音轨控制。`BOARDS` 常量集中管理四个仓库的 repo/api，切换后发帖、回帖、外链全部跟随所选分部，`/ferry/catalog` 发行档案则固定拉 ProjectFerry 的 Releases。
- `src/catalog.cjs` 处理公开发行、README 的更新日志与版本稳定性标注，生成置顶发车串、Blotter 大字报广播与版本更新链。
- 在此目录依次运行 `node snapshot.mjs`、`node pack-y2k.mjs`；`FERRY_SITE_OUT` 指定输出目录。`public/` 只存随网站发布的图像（含 `marsey-charon-*.webp` 与卡戎立绘）和音频，不应将接口密钥、原始截屏或个人信息放入此目录。
- 更新主分支的 README、网站、公开发行或成功完成发版构建时，`pages-sync.yml` 生成静态目录并请求发布到 `gh-pages`。

## 综合发布所（/index/）

- 本页同时是四个公开仓库的综合发布页：`/ferry/` 摆渡计划（主推）、`/scipnet/` SCiPNET 基金会档案终端（Kotlin / Android）、`/alison/` 艾莉森模因污染 × 轨言轨语双主线（Python / PC + Android）、`/bzzip/` 蜜蜂主题整蛊压缩器（Python / PySide6，无公开发行）。
- 卡片文案按各仓库真实 README 抄录，提货链接指向对应 Release 附件。联网时 `depot.js` 的 `syncBoards()` 会按 `data-release` / `data-prefix` / `data-asset` 自动刷新版本号、附件名与下载 URL；断网或接口限流时保留 HTML 里写死的快照，不会显示空白。
- 分部卡、大字报、页脚均已标注「综合发布所」，但置顶发车串、版本黑历史、主推戳记仍全部归 /ferry/；页面寄居在 ProjectFerry 仓库的 gh-pages，不新建仓库、不改部署工作流。
