# /ferry/ · 摆渡计划地下匿名版发布所

本目录是摆渡计划 GitHub Pages 发布页的可编辑源文件（4chan × 8chan 地下匿名版风格，内含橙白简笔画卡戎版马西猫 Marsey-Charon 贴纸与 4 套即时配色切换）。网站输出自包含的 `index.html` 与 `media/` 音轨目录，无需框架、字体服务或运行时密钥。

- `index.html` 是页面模板，包含板块导航栏、轮播梗图 Banner、卡戎马西猫贴纸互动条、置顶下载串、版本黑历史图录、GitHub Issues 匿名揭示板与页脚署名（`ferry-icon.png` 上保留了隐蔽的多次点击彩蛋）。
- `src/depot.css`、`src/dispatch.css`、`src/gallery.css` 定义 4 套即时切换的论坛主题（`8ch Tomorrow`、`4ch Yotsuba`、`4ch Yotsuba B`、`8ch /lain/`）、黑条剧透 `.spoiler`、`>绿字` / `>>楼层` 样式、图录 `/catalog` 网格视图与点击展开缩略图交互。
- `src/depot.js` 负责多主题切换、Banner 轮播、卡戎马西猫互动与本地表情回应、隐蔽连击彩蛋、CRT 特效开关、版本筛选与图录切换、真实版本滚动广播、底部状态栏访问统计（Vercount 纯 JSON 接口）以及支持 `>绿字`/`>>引用` 与 GitHub 头像/用户名的 Issues 匿名揭示板；`src/player.js` 负责电波播放器与彩蛋音轨控制。
- `src/catalog.cjs` 处理公开发行、README 的更新日志与版本稳定性标注，生成置顶发车串、Blotter 大字报广播与版本更新链。
- 在此目录依次运行 `node snapshot.mjs`、`node pack-y2k.mjs`；`FERRY_SITE_OUT` 指定输出目录。`public/` 只存随网站发布的图像（含 `marsey-charon-*.webp` 与卡戎立绘）和音频，不应将接口密钥、原始截屏或个人信息放入此目录。
- 更新主分支的 README、网站、公开发行或成功完成发版构建时，`pages-sync.yml` 生成静态目录并请求发布到 `gh-pages`。
