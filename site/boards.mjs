/**
 * Board/site registry for the RedRea1ity imageboard family.
 * Shared Ferrychan 4ch/8ch shell & 4 switchable themes; every repo site keeps
 * its own native icons, Green Postbox / Trails emotes, copy, and Issues BBS.
 */
export const BOARD_SITES = {
  ferry: {
    key: 'ferry',
    repo: 'https://github.com/RedRea1ity/ProjectFerry',
    api: 'https://api.github.com/repos/RedRea1ity/ProjectFerry',
    url: 'https://redrea1ity.github.io/ProjectFerry/',
    title: '/index/ - RedRea1ity 地下综合匿名版 (Sticky: /ferry/ 摆渡计划)',
    h1: '/ferry/ - 摆渡计划',
    description: 'RedRea1ity 地下综合匿名版 (/index/)：置顶主串 /ferry/ 摆渡计划，另有 /scipnet/ RAISA 基金会终端、/alison/ 轨言轨语双主线、/bzzip/ SCP-3045 收容档案。全分部导航、下载提货、Catalog 考古、GitHub Issues 匿名版。',
    kicker: '/index/ :: REDREA1ITY MULTI-BOARD IMAGEBOARD :: 4CH / 8CH :: JANNIES DO IT FOR FREE',
    snapshot: 'src/snapshot.json',
    head: {
      subject: '摆渡计划 · Windows 双轨汉化黑作坊',
      assetRe: '^ProjectFerry\\.exe$',
      btn: '↓ 立即提货 Windows 免安装版 (EXE)',
      empty: '未附 Windows EXE',
      green: [
        '&gt;be me，电脑里躺着一万个没人汉化的奇异搞笑生肉老游戏',
        '&gt;通用游戏 × Minecraft 模组双轨汉化，不买 API 也能零额度导出双语表手翻回录',
        '&gt;别人熬夜翻的字一个都不敢碰；没人翻的我拿 AI 顶两天班，正主回来我自己滚（自我削除谢谢喵）',
        '&gt;mfw 点完检测先留原档，真炸了还能原地读档而不是在 /ferry/ 赛博哭丧'
      ]
    },
    visuals: {
      emotes: {
        up: 'marsey-charon-smug.webp',
        down: 'marsey-charon-panic.webp',
        r1: 'marsey-charon-shill.webp',
        r2: 'marsey-charon-panic.webp',
        r3: 'marsey-charon-smug.webp',
        guest: 'marsey-charon-smug.webp'
      },
      votes: {
        up: { emote: 'up', label: '顶 · 已过河', base: 19 },
        down: { emote: 'down', label: '踩 · 炸档红温', base: 4 }
      },
      reacts: [
        { id: 'ticket', emote: 'r1', label: '发船票 BASED', base: 14 },
        { id: 'panic', emote: 'r2', label: '红温了 OVER', base: 5 },
        { id: 'smug', emote: 'r3', label: '已过河 KINO', base: 23 }
      ]
    },
    nav: {}
  },

  scipnet: {
    key: 'scipnet',
    repo: 'https://github.com/RedRea1ity/SCiPNET',
    api: 'https://api.github.com/repos/RedRea1ity/SCiPNET',
    url: 'https://redrea1ity.github.io/SCiPNET/',
    title: '/raisa/ - SCiPNET 基金会终端 (Level 3 / 调档匿名版)',
    h1: '/raisa/ · /scipnet/ - SCiPNET 基金会终端',
    description: 'RedRea1ity 地下综合匿名版 /raisa/ · /scipnet/ 分站：SCP 基金会 RAISA 全球多语言档案终端发版所，Crom GraphQL -> Wikidot 回落、13 语言站 x 17 分部解耦、Room 离线库。APK 调档、绿邮筒瞳图、GitHub Issues 直连本仓库。',
    kicker: '/raisa/ :: FOUNDATION RECORDS & INFORMATION SECURITY ADMINISTRATION :: LEVEL 3 / ACCESS RECORDED',
    snapshot: 'src/snapshot-scipnet.json',
    head: {
      subject: 'SCiPNET · RAISA 基金会终端（只做呈现，不镜像正文）',
      assetRe: '\\.apk$',
      btn: '↓ 立即调档 Android 终端 (APK)',
      empty: '未附 APK',
      green: [
        '&gt;be me，凌晨三点还在给 13 个语言站 × 17 个分部擦 GraphQL 的屁股',
        '&gt;Crom 挂了就回落 Wikidot，正文一个字都不镜像，RAISA 只管呈现和本地缓存',
        '&gt;智能适配 / 原版渲染 / 纯净阅读三档，Room 离线库里躺着的都是你上次没看完的档案',
        '&gt;mfw O5 问我为什么不直接转发正文 —— 因为 CC BY-SA 3.0 不是免死金牌，绿邮筒正盯着你'
      ]
    },
    visuals: {
      icon: 'boards/scipnet/icon.png',
      banner: 'boards/scipnet/banner.webp',
      cover: 'boards/scipnet/cover.png',
      hero: 'boards/scipnet/hero.webp',
      shot1: 'boards/scipnet/shot-1.png',
      shot2: 'boards/scipnet/shot-2.png',
      bonus1: 'boards/scipnet/bonus-1.webp',
      bonus2: 'boards/scipnet/bonus-2.webp',
      stickers: [
        'boards/scipnet/sticker-1.png',
        'boards/scipnet/sticker-2.png',
        'boards/scipnet/sticker-3.png',
        'boards/scipnet/sticker-4.png',
        'boards/scipnet/sticker-5.png'
      ],
      stickerKeys: ['pb_kill', 'pb_approve', 'pb_shittai', 'pb_redact', 'pb_cry'],
      stickerAlts: [
        '绿皮邮筒激光眼：SCP，该杀',
        '绿皮邮筒墨镜：批准调档',
        '绿皮邮筒震惊歪头：何等失态啊',
        '绿皮邮筒黑条遮眼：数据删除',
        '绿皮邮筒瀑布蓝泪：Crom 又炸了'
      ],
      stickerCodes: [
        ':postbox_kill:',
        ':postbox_approve:',
        ':postbox_shittai:',
        ':postbox_redact:',
        ':postbox_cry:'
      ],
      stickerLabels: [
        'SCP，该杀 · RED',
        '批准调档 · +1',
        '何等失态 · SHOCK',
        '数据删除 · [█]',
        'Crom 炸了 · CRY'
      ],
      emotes: {
        up: 'boards/scipnet/react-up.png',
        down: 'boards/scipnet/react-down.png',
        r1: 'boards/scipnet/react-1.png',
        r2: 'boards/scipnet/react-2.png',
        r3: 'boards/scipnet/react-3.png',
        r4: 'boards/scipnet/react-4.png',
        r5: 'boards/scipnet/react-5.png',
        guest: 'boards/scipnet/react-3.png'
      },
      votes: {
        up: { emote: 'up', label: '顶 · 批准调档', base: 24 },
        down: { emote: 'down', label: '踩 · SCP，该杀', base: 6 }
      },
      reacts: [
        { id: 'level3', emote: 'r3', label: 'Level 3 核验', base: 15 },
        { id: 'redact', emote: 'r1', label: '数据删除', base: 11 },
        { id: 'shittai', emote: 'r2', label: '何等失态啊', base: 19 },
        { id: 'cry', emote: 'r4', label: 'Crom 又挂了', base: 8 },
        { id: 'nomirror', emote: 'r5', label: '正文不镜像', base: 14 }
      ],
      quips: {
        pb_kill: [
          '>敢在 Issues 里直接甩 SCP 正文全文镜像？中分站长绿邮筒激光眼启动：SCP，该杀！',
          '>把匿名版当无授权搬运站？CC BY-SA 3.0 协议锤子已经举起来了。',
          '>未通过 Level 3 审查擅自越权调档——访问记录已保存，建议原地记忆删除。'
        ],
        pb_approve: [
          '>13 个阅读语言站 × 17 个档案归属分部彻底解耦，中文译文与中分原创终于不再混一锅。',
          '>墨镜绿邮筒点头批准：Room 离线库已归档，图片本地化 + 阅读进度全自动接管。',
          '>输入 173 / CN-001 / 040-JP / 1001-RU 秒级直达，RAISA 终端 +1。'
        ],
        pb_shittai: [
          '>何等失态啊！竟然分不清「语言站」和「归属分部」，快点顶部 [/branches/] 补课。',
          '>智能适配模式碰到异常 BHL/Basalt/ACS 样式表了？终端已自动给你切进原版 WebView。',
          '>绿邮筒歪头冒汗：你这离线收藏夹里塞了三百篇 Keter 级文档还没读完。'
        ],
        pb_redact: [
          '>[访问记录已保存] O5 议会驳回了你的 Keter 级正文索要请求：[数据删除]。',
          '>Wikidot 账密只在官方域名 wikidot.com 原生输入，CookieManager 只共享会话不碰密码。',
          '>本站在客户端仅做抓取呈现与本地缓存，绝不把 Wikidot 正文静态打包进 Release。'
        ],
        pb_cry: [
          '>Crom GraphQL 深夜又超时了？别哭，终端已无缝回落 Wikidot 原生搜索。',
          '>wdfiles 抽风加载不出配图？开启离线本地化缓存，断网进地铁接着啃文档。',
          '>遇到特殊交互式 iframe 页面触发误隔离？更新到 v1.0.7 已修好同域本地代码判定。'
        ]
      },
      slides: [
        { cls: 'slide-2', emote: 'down', title: 'SCP，该杀 // 正文严禁静态镜像', sub: '>CC BY-SA 3.0 不是免死金牌，RAISA 只做呈现与本地缓存' },
        { cls: 'slide-3', emote: 'up', title: 'ACCESS GRANTED // 13 语言站 × 17 分部解耦', sub: '>Crom GraphQL 优先 · 超时自动回落 Wikidot 原生检索' },
        { cls: 'slide-4', emote: 'r2', title: 'ROOM VAULT // 离线归档 + 进度记忆', sub: '>何等失态啊，还不把未读档案统统塞进本地 SQLite 保险库' }
      ],
      reactKey: 'scipnet-postbox-reacts-v2',
      audioSrc: 'media/zhongfen-song.mp3',
      audioFile: 'zhongfen-song.mp3',
      bonusSrc: 'media/zhongfen-song.mp3',
      bonusFile: 'zhongfen-song.mp3',
      audioLabel: 'Roger — 中分之歌',
      bonusLabel: 'Roger — 中分之歌',
      discAria: 'RAISA 基金会徽记',
      discTitle: '/raisa/ · /scipnet/'
    },
    nav: {
      index: 'https://redrea1ity.github.io/ProjectFerry/#index',
      ferry: 'https://redrea1ity.github.io/ProjectFerry/',
      alison: 'https://redrea1ity.github.io/alison-vs-kiseki/',
      bzzip: 'https://redrea1ity.github.io/bzzip/',
      bbs: '#forum'
    }
  },

  alison: {
    key: 'alison',
    repo: 'https://github.com/RedRea1ity/alison-vs-kiseki',
    api: 'https://api.github.com/repos/RedRea1ity/alison-vs-kiseki',
    url: 'https://redrea1ity.github.io/alison-vs-kiseki/',
    title: '/alison/ - 台面下综合匿名版 (轨言轨语 × SCP-2565 渐进式收容失效)',
    h1: '/alison/ - ALISON vs KISEKI 双主线',
    description: 'RedRea1ity 地下综合匿名版 /alison/ 分站：轨言轨语 (kiseki-lang) × SCP-2565 艾莉森·埃卡尔特渐进式收容失效。轨 2 : 艾 1，双前缀发版，页面含实时渐进模因同化（链接免疫）。',
    kicker: '/alison/ :: UNDER-THE-TABLE IMAGEBOARD :: KISEKI 2 : SCP-2565 1 :: LINKS IMMUNE TO ASSIMILATION',
    snapshot: 'src/snapshot-alison.json',
    head: {
      subject: 'ALISON vs KISEKI · 双主线对线终端（轨 2 : 艾 1）',
      assetRe: '\\.exe$',
      btn: '↓ 领收容物 kiseki 轨言轨语 (EXE)',
      secondaryAssetRe: '\\.apk$',
      secondaryBtn: '↓ 领轨言轨语 Android (APK)',
      altTagPrefix: 'alison-v',
      altAssetRe: '\\.apk$',
      altBtn: '↓ 领艾莉森主线 (APK)',
      empty: '未附 Windows EXE',
      green: [
        '&gt;be me，台面上不过两套工具，台面下还有那个人',
        '&gt;轨线：25,000+ 离线词库 + 自动路由 AI 回退，报菜名 / 导力暗金面板 / 轨度三档绝不复读',
        '&gt;艾线：SCP-2565 自动提喻语义学异常——当前页面自带渐进式收容失效，越往下翻艾莉森越多',
        '&gt;mfw 放心点下载和 Issues：所有超链接、URL 与文件校验码已打上免疫锚点，绝不同化'
      ]
    },
    visuals: {
      icon: 'boards/alison/icon.png',
      banner: 'boards/alison/banner.webp',
      cover: 'boards/alison/cover.png',
      hero: 'boards/alison/hero.webp',
      shot1: 'boards/alison/shot-1.png',
      shot2: 'boards/alison/shot-2.png',
      bonus1: 'boards/alison/bonus-1.webp',
      bonus2: 'boards/alison/bonus-2.webp',
      stickers: [
        'boards/alison/sticker-1.png',
        'boards/alison/sticker-2.png',
        'boards/alison/sticker-3.png',
        'boards/alison/sticker-4.png',
        'boards/alison/sticker-5.png'
      ],
      stickerKeys: ['rean_sd', 'estelle_acad', 'rean_acad', 'tita_px', 'alison_meme'],
      stickerAlts: [
        '黎恩 Q 版拔太刀：没有那个必要',
        '艾丝蒂尔指点江山：台面下·报菜名',
        '黎恩学院立绘：原来如此',
        '提妲像素头像：导力终端',
        '艾莉森粉红污染邮筒：艾莉森·埃卡尔特'
      ],
      stickerCodes: [
        ':rean_noneed:',
        ':estelle_menu:',
        ':rean_naruhodo:',
        ':tita_orbment:',
        ':alison_breach:'
      ],
      stickerLabels: [
        '没有那个必要 · 轨1',
        '台面下·报菜名 · 轨2',
        '原来如此 · 轨3',
        '导力终端 · TITA',
        '艾莉森同化 · 2565'
      ],
      emotes: {
        up: 'boards/alison/react-up.png',
        down: 'boards/alison/react-down.png',
        r1: 'boards/alison/react-1.png',
        r2: 'boards/alison/react-2.png',
        r3: 'boards/alison/react-3.png',
        r4: 'boards/alison/react-4.png',
        r5: 'boards/alison/react-5.png',
        guest: 'boards/alison/react-3.png'
      },
      votes: {
        up: { emote: 'up', label: '顶 · 一切按计划进行', base: 29 },
        down: { emote: 'down', label: '踩 · 没有那个必要', base: 11 }
      },
      reacts: [
        { id: 'menu', emote: 'r1', label: '台面下·报菜名', base: 22 },
        { id: 'sigh', emote: 'r2', label: '你们谜语人够了', base: 17 },
        { id: 'tita', emote: 'r3', label: '导力终端', base: 14 },
        { id: 'breach', emote: 'r4', label: '艾莉森+25% (点我加速)', base: 19 },
        { id: 'keter', emote: 'r5', label: '2565，该杀', base: 9 }
      ],
      quips: {
        rean_sd: [
          '>没有那个必要——把桌面和手机热键刻意错开就是为了防止双开自己打自己。',
          '>Alt+Shift+K 轨化剪贴板，Alt+Shift+L 切轨度，谁先用真名说话谁就输了。',
          '>kiseki-v1.3.0 新增自动路由与 TideVerse / New-API / One-API 预设，还过滤绘图模型。'
        ],
        estelle_acad: [
          '>原来如此……台面上不过两套工具，至于台面下你的群聊能不能顶住——现在还不是说的时候。',
          '>25,000+ 词库离线跑，寒暄 / 对峙 / 闲聊 / 正事 / 敷衍五大场景自动切换报菜名。',
          '>哪怕没配 API Key，纯规则离线引擎也照样让群友血压飙升。'
        ],
        rean_acad: [
          '>一切都按计划进行。AI 优先模式超时就无缝降级回本地词库，绝不露怯。',
          '>Android 通知栏磁贴 + PROCESS_TEXT 选中文字菜单，1.5 秒内把谜语糊对方脸上。',
          '>看来演员们都到齐了呢——别忘了检查发布页下方艾莉森收容条是不是已经飙红了。'
        ],
        tita_px: [
          '>导力暗金面板已展开！Android 端顶着提妲像素图标干着最缺德的谜语人勾当。',
          '>3 档轨度 + 6 种场景配方 + 日语感叹词开关，支持纯规则/AI优先/纯AI三模式。',
          '>点击上方「+ 加速失效」看看艾莉森·埃卡尔特是怎么接管页面的（链接绝对不会坏）。'
        ],
        alison_meme: [
          '>[SCP-2565 警告] 检测到语义同化蔓延！点击此贴纸或往下滚动页面，艾莉森浓度将持续升高……',
          '>绿邮筒已被染成粉红「艾莉森·埃卡尔特」形态——但你放心，URL、下载按钮和版本号绝对不许同化！',
          '>真被艾莉森·埃卡尔特刷屏到看不下去？点 HUD 上的 [A级记忆删除 / 重置收容] 一键还原。'
        ]
      },
      slides: [
        { cls: 'slide-2', emote: 'down', title: 'NO NEED // 没有那个必要', sub: '>轨线 · Alt+Shift+K 离线 25,000+ 词库＋自动路由 AI 回退' },
        { cls: 'slide-3', emote: 'up', title: 'UNDER THE TABLE // 台面下·报菜名', sub: '>轨 2 : 艾 1 · kiseki-v* 与 alison-v* 双主线互殴不串台' },
        { cls: 'slide-4', emote: 'r4', title: 'SCP-2565 BREACH // 渐进式收容失效中', sub: '>艾莉森·埃卡尔特正在同化周边正文 —— 但所有链接免疫同化' }
      ],
      reactKey: 'alison-kiseki-reacts-v2',
      audioSrc: 'boards/alison/theme.wav',
      audioFile: 'theme-alison.wav',
      bonusSrc: 'boards/alison/bonus.wav',
      bonusFile: 'bonus-alison.wav',
      audioLabel: '轨言轨语待机电波 · 台面下·报菜名 (2565-K)',
      bonusLabel: '轨言轨语待机电波 · 台面下·报菜名 (2565-K)',
      discAria: '提妲像素图标与 AE 徽记',
      discTitle: '/alison/ · 双主线'
    },
    nav: {
      index: 'https://redrea1ity.github.io/ProjectFerry/#index',
      ferry: 'https://redrea1ity.github.io/ProjectFerry/',
      scipnet: 'https://redrea1ity.github.io/SCiPNET/',
      bzzip: 'https://redrea1ity.github.io/bzzip/',
      bbs: '#forum'
    }
  },

  bzzip: {
    key: 'bzzip',
    repo: 'https://github.com/RedRea1ity/bzzip',
    api: 'https://api.github.com/repos/RedRea1ity/bzzip',
    url: 'https://redrea1ity.github.io/bzzip/',
    title: '/bzzip/ - SCP-3045 收容档案匿名版 (TEMPEST CERTIFIED)',
    h1: '/bzzip/ - SCP-3045 bzzip.exe',
    description: 'RedRea1ity 地下综合匿名版 /bzzip/ 分站：SCP-3045 异常压缩应用 bzzip.exe 收容档案（Safe / TEMPEST），命中 bee/honey 触发内容损坏、迭代 10 次压成 0 字节。蜂蜜绿邮筒表态、源码领用、Issues 直连。',
    kicker: '/bzzip/ :: SCP-3045 CONTAINMENT ARCHIVE :: TEMPEST CERTIFIED :: 严禁用于任何直接提及蜜蜂的媒体文件',
    snapshot: 'src/snapshot-bzzip.json',
    head: {
      sourceOnly: true,
      sourcePin: '[收容档案 · 仅源码]',
      sourceCap: '## SAFE / TEMPEST CERTIFIED',
      sourceNo: 'No.SCP-3045',
      sourceStamp: 'Safe · 无公开发行物',
      sourceFile: 'bzzip.py (Python / PySide6 源码)',
      sourceEnv: 'Python 3.10+ · PySide6 · 本地执行不联网',
      sourceState: 'TEMPEST 认证 · 测试后连外设销毁',
      sourceNote: '本分部暂无 Releases 安装包：请克隆仓库自己运行（严禁将压缩工具对准真实毕业论文）。',
      subject: 'bzzip.exe · SCP-3045 异常压缩应用（一个挺好用的压缩软件）',
      assetRe: '^$',
      btn: '↓ 前往 GitHub 领源码（本分部无公开发行） ↗',
      empty: '源码仓库 · 无 EXE 发行',
      green: [
        '&gt;be me，Site-██ 收容柜里躺着一个叫 bzzip.exe 的安装包和一张 TEMPEST 认证纸',
        '&gt;第 1 次压还挺好用；反复迭代十次后输出「长而无物」，文件里几乎不再有数据',
        '&gt;特殊收容措施：严禁用于任何直接提及蜜蜂的媒体文件；命中 bee/honey 触发概率损坏',
        '&gt;mfw 话痨助手一边聊天一边在后台把我的论文抽干行、抽标点、压到 0 B'
      ],
      tickerFallback: [
        { tag: 'SCP-3045', badge: 'SAFE / TEMPEST', text: '特殊收容措施：任何情况下不得用于任何直接提及蜜蜂的媒体文件', warn: true },
        { tag: 'bzzip.exe', badge: '仅源码无成品', text: '基金会未配发预编译安装包，请前往仓库 clone 源码隔离测试', warn: true },
        { tag: 'TEST LOG 3045.1', badge: '10次迭代归零', text: '第 1 次正常 · 第 5 次内容简化 · 第 10 次压到长而无物 (0 B)', warn: false },
        { tag: '/scipnet/ 同源', badge: '基金会宇宙', text: '与 SCiPNET 同属 SCP 基金会宇宙 · 异常反馈直奔下方 Issues 匿名版', warn: false }
      ]
    },
    visuals: {
      icon: 'boards/bzzip/icon.png',
      banner: 'boards/bzzip/banner.webp',
      cover: 'boards/bzzip/cover.png',
      hero: 'boards/bzzip/hero.webp',
      shot1: 'boards/bzzip/shot-1.png',
      shot2: 'boards/bzzip/shot-2.png',
      bonus1: 'boards/bzzip/bonus-1.webp',
      bonus2: 'boards/bzzip/bonus-2.webp',
      stickers: [
        'boards/bzzip/sticker-1.png',
        'boards/bzzip/sticker-2.png',
        'boards/bzzip/sticker-3.png',
        'boards/bzzip/sticker-4.png'
      ],
      stickerKeys: ['bzz_flat', 'bzz_bee', 'bzz_tempest', 'bzz_up'],
      stickerAlts: [
        '压扁的蜂蜜绿邮筒：长而无物 0 B',
        '蜂蜜绿邮筒配蜜蜂：bee 检测警告',
        'TEMPEST 警戒条绿邮筒：测试后销毁外设',
        '蜂蜜罐绿邮筒：一个挺好用的压缩软件'
      ],
      stickerCodes: [
        ':bzzip_flat:',
        ':bzzip_bee:',
        ':bzzip_tempest:',
        ':bzzip_honey:'
      ],
      stickerLabels: [
        '长而无物 · 0 B',
        '蜜蜂警报 · BEE',
        'TEMPEST · 销毁',
        '挺好用 · +1'
      ],
      emotes: {
        up: 'boards/bzzip/react-up.png',
        down: 'boards/bzzip/react-down.png',
        r1: 'boards/bzzip/react-1.png',
        r2: 'boards/bzzip/react-2.png',
        r3: 'boards/bzzip/react-3.png',
        r4: 'boards/bzzip/react-4.png',
        guest: 'boards/bzzip/react-1.png'
      },
      votes: {
        up: { emote: 'up', label: '顶 · 挺好用压缩', base: 18 },
        down: { emote: 'down', label: '踩 · 压成 0 B 了', base: 9 }
      },
      reacts: [
        { id: 'bee', emote: 'r1', label: 'bee/honey 命中', base: 14 },
        { id: 'tempest', emote: 'r2', label: 'TEMPEST 销毁', base: 11 },
        { id: 'kill', emote: 'r3', label: '蜜蜂，该杀', base: 7 },
        { id: 'ghost', emote: 'r4', label: '第 10 次虚无', base: 16 }
      ],
      quips: {
        bzz_flat: [
          '>第 10 次压缩迭代完毕：4.2 MB -> 0 B。长而无物，压缩率高达 ∞%，绿邮筒当场被压扁。',
          '>「深度体积优化」把空行、标点、重复词全给你抽光了，再压也只会复现同一份空壳。',
          '>别怪压缩器，谁让你连着点击十次「再来亿遍极限压缩」的。'
        ],
        bzz_bee: [
          '>[BEE DETECTED] 智能内容预检命中 bee / honey / hive！实验性压缩算法已启动乱码与概率损坏。',
          '>特殊收容措施第 1 条怎么背的？严禁用于任何直接提及蜜蜂的媒体文件！',
          '>话痨助手还在日志面板里兴奋地跟你聊采蜜，而你的视频音轨已经被压成电子蜂鸣。'
        ],
        bzz_tempest: [
          '>Facility must be TEMPEST-certified。测试完成后请把 U 盘、键盘、鼠标连外设一并物理销毁。',
          '>本分部与 /scipnet/ 同属 SCP 基金会宇宙：一个只管认真调档，这个专门负责整蛊 D 级人员。',
          '>虽然 Project Class 是 Safe，但拿毕业论文试水出事不归 RAISA 赔。'
        ],
        bzz_up: [
          '>外观严格伪装成正经 7-Zip（目录树 + 文件列表 + 10 模块依赖注入），糊弄室友一骗一个准。',
          '>全程本地执行、零网络请求，真想关掉整蛊只需在设置里撤掉「实验性压缩算法」。',
          '>目前本分部仅放 PySide6 源码，自己 clone 自己打包，谁点谁倒霉。'
        ]
      },
      slides: [
        { cls: 'slide-2', emote: 'down', title: 'ITERATION 10 // 压到长而无物 (0 B)', sub: '>增量化退化每多压一次就更虚无，第 10 次彻底不剩数据' },
        { cls: 'slide-3', emote: 'r1', title: 'BEE / HONEY DETECTED // 损坏触发', sub: '>智能内容预检命中蜜蜂关键词，文件按概率当场损坏' },
        { cls: 'slide-4', emote: 'r2', title: 'TEMPEST CERTIFIED // 测试后连外设销毁', sub: '>Safe 不代表不会毁掉你的毕业论文 · 仅限隔离机测试' }
      ],
      reactKey: 'bzzip-postbox-reacts-v2',
      audioSrc: 'media/zhongfen-song.mp3',
      audioFile: 'zhongfen-song.mp3',
      bonusSrc: 'media/zhongfen-song.mp3',
      bonusFile: 'zhongfen-song.mp3',
      audioLabel: 'Roger — 中分之歌',
      bonusLabel: 'Roger — 中分之歌',
      discAria: 'SCP-3045 蜜蜂与基金会徽记',
      discTitle: '/bzzip/ · SCP-3045'
    },
    nav: {
      index: 'https://redrea1ity.github.io/ProjectFerry/#index',
      ferry: 'https://redrea1ity.github.io/ProjectFerry/',
      scipnet: 'https://redrea1ity.github.io/SCiPNET/',
      alison: 'https://redrea1ity.github.io/alison-vs-kiseki/',
      bbs: '#forum'
    }
  }
};

export const BOARD_KEYS = Object.keys(BOARD_SITES);

/** Per-site full skin & prose overrides so sibling sites never leak /ferry/ text. */
export const BOARD_SKIN = {
  scipnet: {
    umbrella: '[RAISA TERMINAL // /raisa/ · /scipnet/] 本站是 SCP 基金会全球多语言档案终端独立发布页；<strong>调档需 Level 3 权限，访问记录已保存</strong>。其余三块板在 <a href="https://redrea1ity.github.io/ProjectFerry/#index">/index/ 自取</a>。<span class="spoiler" tabindex="0">（正文严格不镜像不搬运，CC BY-SA 3.0 不是免死金牌）</span>',
    motto: '我们只呈现，不搬运。 <span class="motto-sub">· Crom 挂了就回落 Wikidot。</span> <span class="spoiler" tabindex="0">（13 语言站 × 17 分部解耦完毕，绿邮筒盯着你，LURK MOAR）</span>',
    bannerNotice: `<div class="raisa-bar" role="region" aria-label="RAISA 记录与信息安全管理部公告">
  <img class="raisa-emblem" src="./boards/scp/raisa-logo.svg" width="44" height="44" alt="RAISA 记录与信息安全管理部徽记">
  <div class="raisa-copy">
    <strong>NOTICE FROM THE FOUNDATION RECORDS AND INFORMATION SECURITY ADMINISTRATION (/raisa/)</strong>
    <span>ITEM: SCiPNET ARCHIVE TERMINAL // CLEARANCE: <b>LEVEL 3</b> // ACCESS RECORDED // NO STATIC MIRRORING</span>
  </div>
  <img class="acs-badge" src="./boards/scp/acs-safe.svg" width="38" height="38" alt="收容等级 Safe">
</div>`,
    subNav: {
      label: '/raisa/ 子板：',
      links: [
        { href: '#downloads', board: 'apk', title: '直达最新 APK 调档', label: '/apk/' },
        { href: '#guide', board: 'branches', title: '13 语言站 × 17 分部解耦', label: '/branches/' },
        { href: '#notebook', board: 'crom', title: 'Crom GraphQL + Wikidot 回落', label: '/crom/' },
        { href: '#notebook', board: 'css', title: 'BHL / Basalt / ACS 复杂样式', label: '/css/' },
        { href: '#guide', board: 'vault', title: 'Room SQLite 离线保险库', label: '/vault/' },
        { href: '#forum', board: 'postbox', title: '中分站长绿邮筒瞳图表态区', label: '/postbox/' }
      ],
      notes: {
        apk: { emote: 'up', text: '>/apk/ 调档通道：只发原版签名 Release APK，内置离线库，不捆绑静态站正文。' },
        branches: { emote: 'r3', text: '>/branches/ 站点与分部解耦：13 个阅读语言站 x 17 个归属分部严格分开，中文译文不混中分原创。' },
        crom: { emote: 'r4', text: '>/crom/ 检索引擎：Crom GraphQL 优先直查 173 / CN-001 / 040-JP，超时自动退回 Wikidot 原生搜索。' },
        css: { emote: 'r2', text: '>/css/ 样式渲染：智能适配 / 原版 WebView / 纯净阅读三档，自动识别异常主题样式。' },
        vault: { emote: 'r5', text: '>/vault/ 离线保险库：Room SQLite + 图片本地化 + 收藏 + 2019 叶落收藏导入 + 阅读进度记忆。' },
        postbox: { emote: 'down', text: '>/postbox/ 中分站长绿邮筒巡逻中：严禁往公共 Issues 粘贴整篇正文镜像，违者「SCP，该杀」。' }
      }
    },
    stats: [
      '[CLEARANCE: LEVEL 3]',
      '[SITES: 13 语言站 × 17 分部]',
      '[ENGINE: CROM -> WIKIDOT]',
      '[CSS: BHL / BASALT / ACS]',
      '[STORAGE: ROOM OFFLINE]',
      '[POSTBOX: MONITORING]'
    ],
    rules: [
      { cls: 'rule-alert', html: '[!] <strong>RAISA Directive 1 (No Mirroring)</strong>：正文著作权归 SCP 基金会 Wiki 与原作者/译者（CC BY-SA 3.0）。本终端仅实时抓取呈现与本地缓存；<span class="spoiler" tabindex="0">别来 Issues 要打包全站文本，绿邮筒直接红眼「SCP，该杀」</span>。' },
      { cls: 'rule-warn', html: '[!] <strong>RAISA Directive 2 (Auth Safety)</strong>：Wikidot 账号密码只在官方域名 <code>wikidot.com</code> 原生输入，切勿把 Cookie / Token 贴到公共揭示板；反馈渲染 bug 请附编号、分部代号与渲染档位。' },
      { cls: 'rule-info', html: '[i] <strong>RAISA Directive 3 (Multi-Board)</strong>：楼下匿名版默认绑定 <code>SCiPNET</code> 仓库 Issues；点顶部与底部的绿邮筒表情可对任何档案顶/踩/贴瞳图，<span class="spoiler" tabindex="0">访问记录已保存 [数据删除]</span>。' }
    ],
    toast: '&gt;【RAISA Terminal】Level 3 访问权限已确认。点上方绿邮筒瞳图或板块简称切换调档播报。',
    footer: '/raisa/ · SCiPNET 基金会终端分站（主推 Android 调档，副推其余三坑）',
    boardTag: '[/raisa/ RAISA STICKY]',
    dlTitle: '置顶调档串 · Level 3 终端 APK 签收处',
    guide: `<div class="reply-gutter" aria-hidden="true">&gt;&gt;</div>
            <div class="reply-card">
              <div class="ib-post-head">
                <strong class="ib-subject">RAISA 操作守则 / READ BEFORE QUERYING</strong>
                <span class="ib-name">RAISA_Admin</span>
                <span class="ib-poster-id">(ID: LV3-994)</span>
                <span class="ib-postno">No.00002</span>
              </div>
              <ol class="tracks">
                <li>
                  <b>01</b>
                  <div>
                    <strong>十三语言站 × 十七分部彻底解耦</strong>
                    <p>不再把国际译文与中分原创混在同一个槽里。检索框支持 <code>173</code>、<code>CN-001</code>、<code>040-JP</code>、<code>1001-RU</code> 或完整 Wikidot 链接直达；Crom GraphQL 抽风时自动无缝回落官方原生搜索。</p>
                  </div>
                </li>
                <li>
                  <b>02</b>
                  <div>
                    <strong>三档渲染引擎（应对奇葩异常 CSS）</strong>
                    <p>提供「智能适配 / 原版渲染 / 纯净阅读」三档。碰到 BHL、Basalt、ACS 或带交互式 <code>local--html</code> 触发器的炫技文档，终端会自动保留安全沙盒与正常组件。</p>
                  </div>
                </li>
                <li>
                  <b>03</b>
                  <div>
                    <strong>官方直登 + 离线保险库 + 收藏导入</strong>
                    <p>账密仅在 <code>wikidot.com</code> 内部页面输入，Cookie 与客户端共用会话以便在原版模式评分/看讨论区；支持 Room 离线整系列缓存与 YeLuo (ylf) 3.x/4.x / 2019 收藏导出导入。<span class="greentext">&gt;问就是正文不镜像</span> <span class="spoiler" tabindex="0">再问绿邮筒激光眼伺候</span></p>
                  </div>
                </li>
              </ol>
            </div>`,
    rollcall: `<div class="reply-gutter" aria-hidden="true">&gt;&gt;</div>
            <div class="reply-card">
              <div class="ib-post-head">
                <strong class="ib-subject">终端模块清单与分部索引 / MODULE MANIFEST</strong>
                <span class="ib-name">GreenPostbox</span>
                <span class="ib-capcode">!!SITE-DIRECTOR</span>
                <span class="ib-postno">No.00004</span>
              </div>
              <p class="post-text"><span class="greentext">&gt;&gt;No.00003</span>
<span class="greentext">&gt;13 语言站点：CN / EN / JP / RU / DE / FR / KO / ZHT / INT / PL / IT / ES / PT</span>
<span class="greentext">&gt;17 档案分部：Series I-IX · CN I-V · JP · RU · DE · FR · KO 等独立归档</span>
<span class="greentext">&gt;离线引擎：Room SQLite + WebViewAssetLoader 图片本地化 + 断点续传系列包</span>
<span class="greentext">&gt;经典兼容：支持 YeLuo 2019 及 3.x/4.x 收藏导入，旧版用户一键迁回</span>
<span class="greentext">&gt;安全红线：不镜像全站、不转发正文、不截取凭据（CC BY-SA 3.0 合规）</span>
<span class="spoiler" tabindex="0">绿邮筒站长友情提示：深夜看 SCP-001 记得切深色终端护眼，别在群里剧透</span></p>
            </div>`,
    intro: '&gt;be me，本想安安静静给基金会擦 GraphQL，一回头发现同账号还躺着三个没门牌的坑',
    intro2: '于是 RAISA 终端也领了块自己的门牌。四块板分别直连各自仓库的真实 README 与 Releases，<strong>各讲各的黑话</strong>——别拿「Item # / 收容等级」往轨言轨语里硬套（<code>&gt;implying 串台</code>）。',
    lore_head: '[DOSSIER / 终端设定] RAISA_Terminal · Level 3 调档员',
    lore_class: 'CLASS: SAFE / KOTLIN',
    lore_lines: [
      '&gt;be me，凌晨三点还在给 13 个语言站 × 17 个分部擦 GraphQL 的屁股',
      '&gt;中文译文和中分原创混一锅，O5 看了当场把我发配去写解耦',
      '&gt;Crom 挂了就回落 Wikidot，Room 离线库里躺着的都是你没看完的档案',
      '&gt;正文一个字都不镜像，CC BY-SA 3.0 不是免死金牌 <span class="spoiler" tabindex="0">（访问记录已保存 [数据删除]）</span>'
    ],
    notebook: '本质是个只做呈现、不搬运正文的基金会档案终端：站点与归属分部严格解耦，Crom GraphQL 优先、失效自动回落 Wikidot 原生检索；智能适配 / 原版渲染 / 纯净阅读三档自动识别 BHL / Basalt / ACS 异常 CSS，官方直登共享会话 + 本地离线库与阅读进度记忆。注：账密只在 <code>wikidot.com</code> 输入，别拿 Keter 级档案来函索要。',
    notebookMeta: '&gt;顺带一提，这批瞳图表情包全是从中分站长绿邮筒（Areyoucrazytom 的 RoboHash 机器人头像）现场迫害出来的，顶踩全靠绿邮筒眼神说话。',
    archiveChapter: '/scipnet/archive :: RAISA :: RELEASES',
    archiveTitle: 'SCiPNET 发版履历 · RAISA 迭代档案',
    archiveIntro: '按发版时间倒序排列（北京时间 UTC+8），黄标=测试版本，其余为正式发布 APK。反馈异常渲染先核对是否已是最新版。',
    archiveFilters: null,
    banner88: { tag: '/r/', title: 'RAISA终端', sub: 'LEVEL 3' },
    badges: ['[/raisa/ STICKY]', '[SCP SAFE]', '[13×17 DECOUPLED]', '[ROOM OFFLINE]', '[CC BY-SA 3.0]', '[POSTBOX APPROVED]'],
    footerDisclaimer: 'NO WARRANTY. 正文版权归 SCP 基金会 Wiki 及各原作者/译者（CC BY-SA 3.0），本客户端仅做呈现与本地缓存；其余分站同属 RedRea1ity。绿皮邮筒瞳图源自 RoboHash / 萌娘共享非商业玩梗；RAISA 与 ACS 徽记源自 SCP Wiki。',
    reactPrompt: '绿邮筒顶踩表态'
  },

  alison: {
    key: 'alison',
    repo: 'https://github.com/RedRea1ity/alison-vs-kiseki',
    api: 'https://api.github.com/repos/RedRea1ity/alison-vs-kiseki',
    url: 'https://redrea1ity.github.io/alison-vs-kiseki/',
    title: '/alison/ - 台面下综合匿名版 (轨言轨语 × SCP-2565 渐进式收容失效)',
    h1: '/alison/ - ALISON vs KISEKI 双主线',
    footer: '/alison/ · ALISON vs KISEKI 双主线分站（轨 2 : 艾 1，副推其他三坑）',
    boardTag: '[/alison/ 2565-K STICKY]',
    dlTitle: '置顶收容物分发串 · 轨线 EXE/APK & 艾线 APK（链接免疫同化）',
    umbrella: '[2565-K NOTICE] 本站是 <code>/alison/</code> 独立分站，<strong>轨 2 : 艾 1</strong>，双主线互不串台。页面已搭载 <strong>SCP-2565 艾莉森·埃卡尔特渐进式收容失效</strong>——阅读越久艾莉森越多，<span class="spoiler" tabindex="0">但所有下载与仓库链接已打上锚点绝对免疫同化</span>。其余三板在 <a href="https://redrea1ity.github.io/ProjectFerry/#index">/index/ 自取</a>。',
    motto: '台面上不过两套工具。 <span class="motto-sub">· 那个人在台面下，而且艾莉森正在扩散。</span> <span class="spoiler" tabindex="0">（没有那个必要，看来演员们都到齐了呢）</span>',
    bannerNotice: `<div class="breach-hud" id="alison-breach-hud" role="region" aria-label="SCP-2565 艾莉森·埃卡尔特渐进式收容失效监视器">
  <div class="breach-head">
    <img id="breach-acs-icon" class="acs-badge" src="./boards/scp/acs-euclid.svg" width="38" height="38" alt="SCP-2565 异常等级图标">
    <div class="breach-copy">
      <strong>SCP-2565 CONTAINMENT MONITOR // 艾莉森·埃卡尔特渐进式收容失效</strong>
      <span id="breach-status">阶段 0/4 [EUCLID] · 语义完整 100% · 向下滚动或互动将逐步触发自动提喻同化（所有超链接与下载按钮免疫）</span>
    </div>
    <span class="breach-pct" id="breach-pct">同化率 0%</span>
  </div>
  <div class="breach-meter" aria-hidden="true"><div class="breach-fill" id="breach-fill" style="width:0%"></div></div>
  <div class="breach-controls">
    <button type="button" class="win-btn win-btn-sm" id="breach-step">[＋ 加速失效 +25%]</button>
    <button type="button" class="win-btn win-btn-sm" id="breach-reset">[A级记忆删除 / 重置收容]</button>
    <button type="button" class="win-btn win-btn-sm" id="breach-lock" aria-pressed="false">[锁定当前阶段]</button>
    <span class="breach-safe-tag">[HREF / DOWNLOAD / CODE 免疫同化]</span>
  </div>
</div>`,
    subNav: {
      label: '/alison/ 子板：',
      links: [
        { href: '#downloads', board: 'kiseki', title: '轨言轨语 EXE / APK 下载', label: '/kiseki/' },
        { href: '#downloads', board: 'alison_apk', title: '艾莉森模因污染 APK', label: '/2565/' },
        { href: '#guide', board: 'scene', title: '5大场景 & 25,000+ 离线词库', label: '/scene/' },
        { href: '#archive', board: 'auto', title: 'v1.3.0 自动路由 AI 中转协议', label: '/auto-ai/' },
        { href: '#notebook', board: 'dual', title: 'PC 双开热键与 Android 磁贴', label: '/dual/' },
        { href: '#forum', board: 'breach_ctl', title: '手动触发 SCP-2565 渐进同化', label: '/breach/' }
      ],
      notes: {
        kiseki: { emote: 'down', text: '>/kiseki/ 轨线：25,000+ 离线词库 + 自动路由 AI 回退，寒暄/对峙/闲聊/正事/敷衍不重样。' },
        alison_apk: { emote: 'r4', text: '>/2565/ 艾线：SCP-2565 自动提喻语义学异常，保留 [表情]/URL/@提及，把朋友话糊成艾莉森。' },
        scene: { emote: 'up', text: '>/scene/ 谜语人配方：报菜名、日语感叹词、导力暗金面板、那个人、现在还不是说的时候。' },
        auto: { emote: 'r1', text: '>/auto-ai/ v1.3.0 新特性：Auto 协议自动洗路径、屏蔽绘图模型、支持 TideVerse / New-API。' },
        dual: { emote: 'r3', text: '>/dual/ PC 托盘可双开互殴：Alt+Shift+K 轨化 vs Alt+Shift+E 艾莉森，绝不抢热键。' },
        breach_ctl: { emote: 'r5', text: '>/breach/ 本页 SCP-2565 收容正逐步失效中！所有超链接和下载 URL 受保护绝不会损坏。' }
      }
    },
    stats: [
      '[RATIO: 轨 2 : 艾 1]',
      '[LEXICON: 25,000+ 离线词条]',
      '[AI: AUTO / TIDEVERSE]',
      '[SCP-2565: 渐进失效中]',
      '[HOTKEY: 错开双开互殴]',
      '[LINKS: 100% 免疫同化]'
    ],
    rules: [
      { cls: 'rule-alert', html: '[!] <strong>KISEKI PROTOCOL 1 (No Need)</strong>：没有那个必要——轨迹表情包占 2 席、基金会 SCP-2565 占 1 席；<code>kiseki-v*</code> 与 <code>alison-v*</code> 双分支各自独立发版互不串台。' },
      { cls: 'rule-warn', html: '[!] <strong>SCP-2565 PROTOCOL 2 (Link Immunity)</strong>：页面开启了渐进式艾莉森·埃卡尔特语义同化，越往下看或者点 <code>:alison_breach:</code> 浓度越高；<strong>所有链接、版本号与下载按钮严格豁免</strong>，不会让你点到假 URL。' },
      { cls: 'rule-info', html: '[i] <strong>DUAL-TRACK PROTOCOL 3 (Amnestic Reset)</strong>：觉得眼睛被满屏艾莉森·埃卡尔特糊花了？随时在顶部监视条点 <code>[A级记忆删除 / 重置收容]</code> 即可清空恢复原状。' }
    ],
    toast: '&gt;「原来如此……台面上不过两套工具。至于台面下的艾莉森·埃卡尔特——向下滚动即可观测渐进式收容失效。」',
    guide: `<div class="reply-gutter" aria-hidden="true">&gt;&gt;</div>
            <div class="reply-card">
              <div class="ib-post-head">
                <strong class="ib-subject">双主线群聊对线手法 / HOW TO FIGHT UNDER THE TABLE</strong>
                <span class="ib-name">Estelle_Bright</span>
                <span class="ib-poster-id">(ID: BRACER-A)</span>
                <span class="ib-postno">No.00002</span>
              </div>
              <ol class="tracks">
                <li>
                  <b>01</b>
                  <div>
                    <strong>轨言轨语主线 (kiseki-v1.3.0)：没有那个必要</strong>
                    <p>内置 <code>25,000+</code> 中文词汇与 5 大场景（寒暄/对峙/闲聊/正事/敷衍）+ 6 种配方，支持<code>纯规则离线</code> / <code>AI 优先</code> / <code>纯 AI</code>三档；<code>v1.3.0</code> 自动清洗中转站 <code>/pricing</code> 误粘贴路径并过滤不可用绘图模型。</p>
                  </div>
                </li>
                <li>
                  <b>02</b>
                  <div>
                    <strong>移动端 1.5 秒糊脸三板斧 (Android 7.0+)</strong>
                    <p>① 下拉通知栏磁贴「轨化剪贴板 / 艾莉森污染」；② 长按选中文字菜单 <code>PROCESS_TEXT</code> 原地替换输入框；③ 系统分享菜单瞬间同化回写剪贴板，微信 QQ Discord 全吃。</p>
                  </div>
                </li>
                <li>
                  <b>03</b>
                  <div>
                    <strong>艾莉森·埃卡尔特主线 (SCP-2565)：渐进同化但保留骨架</strong>
                    <p>3 档收容等级 + 浓度滑块，同词必传染，却严格保留 <code>[表情]</code>、URL 与 <code>@提及</code>。PC 端双开热键已刻意错开（<code>Alt+Shift+K</code> 轨化 vs <code>Alt+Shift+E</code> 污染），<span class="spoiler" tabindex="0">看来演员们都到齐了呢</span>。</p>
                  </div>
                </li>
              </ol>
            </div>`,
    rollcall: `<div class="reply-gutter" aria-hidden="true">&gt;&gt;</div>
            <div class="reply-card">
              <div class="ib-post-head">
                <strong class="ib-subject">台面下双线配置对照表 / DUAL-TRACK MATRIX</strong>
                <span class="ib-name">Campanella</span>
                <span class="ib-capcode">!!FOOL-NO.0</span>
                <span class="ib-postno">No.00004</span>
              </div>
              <p class="post-text"><span class="greentext">&gt;&gt;No.00003</span>
<span class="greentext">&gt;[轨线] PC 托盘：kiseki-lang-windows-v1.3.0.exe (免安装，Alt+Shift+K/L/R)</span>
<span class="greentext">&gt;[轨线] Android：kiseki-lang-v1.3.0.apk (提妲像素图标，导力暗金面板)</span>
<span class="greentext">&gt;[艾线] Android：alison-eckhart-v1.1.1.apk (SCP 暗绿收容面板 + 浓度滑块)</span>
<span class="greentext">&gt;[艾线] PC 托盘：alison_pc/run_tray.py (Alt+Shift+E/C/Z，与轨线双开互殴)</span>
<span class="greentext">&gt;[互殴协议] 本页面往下读越容易艾莉森·埃卡尔特化——唯独 a[href] 链接永不屈服</span>
<span class="spoiler" tabindex="0">问就是「现在还不是说的时候」，去 Releases 把两个 APK 都领了</span></p>
            </div>`,
    intro: '&gt;be me，台面上不过两套工具，台面下还有那个人，一回头发现同账号还躺着三个没门牌的坑',
    intro2: '于是双主线对线终端也领了块自己的门牌。<code>kiseki-v*</code> / <code>alison-v*</code> 前缀互不串台，四块板分别直连各自仓库的真实 README 与 Releases，<strong>各讲各的黑话</strong>（<code>&gt;implying 串台</code>）。',
    lore_head: '[INTERVIEW / 2565-K] 台面上不过两套工具',
    lore_class: 'CLASS: KETER / 轨 2 : 艾 1',
    lore_lines: [
      '&gt;be me，台面上不过两套工具，台面下还有那个人',
      '&gt;25,000+ 词库离线跑，报菜名 / 导力暗金面板 / 轨度三档，绝不复读',
      '&gt;SCP-2565 自动提喻语义学异常：同词必传染，浓度滑块拉满就是模因污染',
      '&gt;mfw 问我真相是什么 —— 现在还不是说的时候 <span class="spoiler" tabindex="0">（看来演员们都到齐了呢）</span>'
    ],
    notebook: '本质是个双主线对线终端：轨线走离线词库 + 可选 OpenAI/Claude/Gemini 自动路由回退，5 大场景自动识别、遮蔽实体、多方报菜名；艾线走 SCP-2565 自动提喻语义学异常，3 档收容等级 + 浓度滑块 + 试毒沙盒。<code>kiseki-v*</code> / <code>alison-v*</code> Release 前缀互不串台，允许群聊双开互殴。注：轨言轨语规则改编自 Vincent-the-gamer/skills（Apache-2.0），SCP-2565 概念 CC BY-SA 3.0。',
    notebookMeta: '&gt;顺带一提，本页自带「艾莉森·埃卡尔特渐进式收容失效」特化程序：随着你浏览页面，正文会逐步爆发语义污染，点击顶部 A 级记忆删除即可恢复——而且链接铁打不动。',
    archiveChapter: '/alison/catalog :: KISEKI-V* & ALISON-V*',
    archiveTitle: '双主线发版考古 · 轨言轨语 × 艾莉森序列',
    archiveIntro: '按发版时间倒序排列（北京时间 UTC+8），黄标=测试预发布，绿标=轨言轨语本体，艾标=艾莉森·埃卡尔特主线。',
    archiveFilters: [
      { pick: 'all', label: '[全部双线]' },
      { pick: 'app', label: '[轨言轨语 kiseki]' },
      { pick: 'alison', label: '[艾莉森 alison]' }
    ],
    banner88: { tag: '/a/', title: '轨2:艾1', sub: '2565-K' },
    badges: ['[/alison/ 2565-K]', '[KISEKI 2 : ALISON 1]', '[25,000+ WORDS]', '[SCP-2565 BREACH]', '[LINKS IMMUNE]', '[APACHE-2.0]'],
    footerDisclaimer: 'NO WARRANTY. 轨言轨语规则改编自 Vincent-the-gamer/skills（Apache-2.0）；SCP-2565 概念 CC BY-SA 3.0；轨迹角色立绘源自 Falcom / falcom.wiki 非商业玩梗引用；粉红污染邮筒源自 RoboHash / 萌娘共享。本页收容失效程序仅作视觉语义演示，所有下载与仓库链接保持原样不修改。',
    reactPrompt: '轨×艾表态'
  },

  bzzip: {
    key: 'bzzip',
    repo: 'https://github.com/RedRea1ity/bzzip',
    api: 'https://api.github.com/repos/RedRea1ity/bzzip',
    url: 'https://redrea1ity.github.io/bzzip/',
    title: '/bzzip/ - SCP-3045 收容档案匿名版 (TEMPEST CERTIFIED)',
    h1: '/bzzip/ - SCP-3045 bzzip.exe',
    footer: '/bzzip/ · SCP-3045 收容档案分站（主推源码，副推其他三坑）',
    boardTag: '[/bzzip/ 3045 SAFE]',
    dlTitle: '置顶收容档案 · 仅源码领用（严禁对蜜蜂媒体测试）',
    umbrella: '[SCP-3045 DOSSIER] 本站是 <code>/bzzip/</code> 独立分站，Item # SCP-3045，Object Class <strong>Safe</strong>；<strong>严禁用于任何直接提及蜜蜂的媒体文件</strong>。本分部与 <code>/scipnet/</code> 同属基金会宇宙；其余板在 <a href="https://redrea1ity.github.io/ProjectFerry/#index">/index/ 自取</a>。',
    motto: '一个挺好用的压缩软件。 <span class="motto-sub">· 反复迭代十次，压到长而无物。</span> <span class="spoiler" tabindex="0">（测试后连外设一并销毁，设施须 TEMPEST 认证，LURK MOAR）</span>',
    bannerNotice: `<div class="raisa-bar is-tempest" role="region" aria-label="SCP-3045 特殊收容措施横幅">
  <img class="raisa-emblem" src="./boards/scp/raisa-logo.svg" width="44" height="44" alt="SCP 基金会 RAISA 徽记">
  <div class="raisa-copy">
    <strong>ITEM # SCP-3045 // ANOMALOUS ARCHIVER "bzzip.exe" (SOURCE ONLY)</strong>
    <span>OBJECT CLASS: <b>SAFE</b> // FACILITY: TEMPEST CERTIFIED // 严禁用于任何直接提及蜜蜂的媒体文件</span>
  </div>
  <img class="acs-badge" src="./boards/scp/acs-safe.svg" width="36" height="36" alt="Safe 等级">
  <img class="acs-badge" src="./boards/scp/acs-notice.svg" width="36" height="36" alt="Caution 警告">
</div>`,
    subNav: {
      label: '/bzzip/ 子板：',
      links: [
        { href: '#downloads', board: 'source', title: '源码仓库领用（无公开发行）', label: '/source/' },
        { href: '#guide', board: 'iter10', title: '迭代 10 次压到 0 B', label: '/iter-10/' },
        { href: '#notebook', board: 'beedetect', title: 'bee / honey 智能预检陷阱', label: '/bee-trap/' },
        { href: '#notebook', board: 'tempest', title: 'TEMPEST 认证与外设销毁', label: '/tempest/' },
        { href: '#forum', board: 'honeybox', title: '蜂蜜绿邮筒表态区', label: '/postbox/' }
      ],
      notes: {
        source: { emote: 'up', text: '>/source/ 本分部严格遵守收容措施不挂 EXE 安装包，想自虐或整蛊室友请直奔 GitHub clone 源码。' },
        iter10: { emote: 'down', text: '>/iter-10/ 「增量压缩优化」实质是内容退化器，同一内容迭代第 10 次只剩空壳。' },
        beedetect: { emote: 'r1', text: '>/bee-trap/ 「智能内容预检」只要抓到 bee / honey / hive 字样，立刻按概率损坏压缩包！' },
        tempest: { emote: 'r2', text: '>/tempest/ 请在隔离环境运行实验性压缩算法，测试完毕切记关掉开关并交代真相。' },
        honeybox: { emote: 'r3', text: '>/postbox/ 已经被压扁的蜂蜜绿邮筒正在盯着你的 graduation_thesis_FINAL.docx。' }
      }
    },
    stats: [
      '[ITEM #: SCP-3045]',
      '[CLASS: SAFE (NON-HARMLESS)]',
      '[ITERATIONS: 10 -> 0 BYTES]',
      '[UI: 7-ZIP MIMIC / PYSIDE6]',
      '[TRIGGER: BEE / HONEY]',
      '[RELEASE: 仅源码无成品]'
    ],
    rules: [
      { cls: 'rule-alert', html: '[!] <strong>SPECIAL CONTAINMENT 1 (No Bees)</strong>：严禁用于任何直接提及蜜蜂的媒体文件；测试完建议连键盘鼠标一并销毁。<span class="spoiler" tabindex="0">真有头铁拿它压重要文件的，压缩后只剩「长而无物」，绿邮筒都不敢帮你恢复</span>。' },
      { cls: 'rule-warn', html: '[!] <strong>SPECIAL CONTAINMENT 2 (Real Damage)</strong>：GUI 里的「实验性压缩算法 / 智能内容预检」会<strong>真的按概率损坏或抽空文件副本</strong>；整蛊完请及时坦白。' },
      { cls: 'rule-info', html: '[i] <strong>FOUNDATION NOTE 3 (/scipnet/ Sibling)</strong>：与 <code>/scipnet/</code> 同属 SCP 基金会宇宙；本分部刻意不挂 Release 附件，讨论请直奔下方 Issues 匿名版。' }
    ],
    toast: '&gt;【TEST LOG 3045.1】第 1 次正常，第 5 次简化，第 10 次几乎不再有数据。点蜂蜜绿邮筒看实验记录。',
    guide: `<div class="reply-gutter" aria-hidden="true">&gt;&gt;</div>
            <div class="reply-card">
              <div class="ib-post-head">
                <strong class="ib-subject">实验使用规程 / SCP-3045 TESTING PROTOCOL</strong>
                <span class="ib-name">Dr_████████</span>
                <span class="ib-poster-id">(ID: SITE-19)</span>
                <span class="ib-postno">No.00002</span>
              </div>
              <ol class="tracks">
                <li>
                  <b>01</b>
                  <div>
                    <strong>正经 7-Zip 外皮（纯本地 PySide6 驱动）</strong>
                    <p>目录树 + 文件列表 + 进度条 + 工具栏一应俱全，10 模块依赖注入，话痨助手 bzzip 还会一本正经在日志区陪你聊天。全程离线不联网，毫无可疑网络请求。</p>
                  </div>
                </li>
                <li>
                  <b>02</b>
                  <div>
                    <strong>累积退化与「长而无物」阈值</strong>
                    <p>支持纯文本 / 富文本 / MOV / AVI / MP4「简化副本」输出。「深度体积优化」疯狂抽空行与重复词；反复压缩迭代达到默认 10 次后，文件体积骤降至几乎零字节。</p>
                  </div>
                </li>
                <li>
                  <b>03</b>
                  <div>
                    <strong>智能内容预检（bee / honey 触发损坏）</strong>
                    <p>一旦输入材料命中 <code>蜜蜂 / bee / honey / hive</code>，按设置概率触发文本乱码与归档损坏。<span class="greentext">&gt;问就是 Safe 等级不代表无害</span> <span class="spoiler" tabindex="0">别拿毕业论文试水！</span></p>
                  </div>
                </li>
              </ol>
            </div>`,
    rollcall: `<div class="reply-gutter" aria-hidden="true">&gt;&gt;</div>
            <div class="reply-card">
              <div class="ib-post-head">
                <strong class="ib-subject">附录 3045.1 实测报告 / EXPERIMENT MANIFEST</strong>
                <span class="ib-name">D-Class_Tester</span>
                <span class="ib-capcode">!!TEMPEST</span>
                <span class="ib-postno">No.00004</span>
              </div>
              <p class="post-text"><span class="greentext">&gt;&gt;No.00003</span>
<span class="greentext">&gt;测试样本：thesis_final_FINAL.docx / demo_clip.mp4 / notes.txt</span>
<span class="greentext">&gt;第 01 次迭代：文件略微变小，尚可读出大半句子</span>
<span class="greentext">&gt;第 05 次迭代：空行与标点蒸发，段落被压缩到莫名其妙</span>
<span class="greentext">&gt;第 10 次迭代：0 Bytes（输出复现同一份长而无物终版）</span>
<span class="greentext">&gt;蜂类样本 test_bee.mp4：日志狂刷蜜蜂冷笑话 + 归档当场损坏</span>
<span class="spoiler" tabindex="0">测试结论：是一个挺好用的压缩软件，就是有点费论文与外设</span></p>
            </div>`,
    intro: '&gt;be me，收容柜里躺着一个 bzzip.exe 和一张 TEMPEST 认证纸，一回头发现同账号还躺着三个没门牌的坑',
    intro2: '于是异常压缩应用也领了块自己的门牌。本分部<strong>暂无公开发行物</strong>，只领源码；四块板分别直连各自仓库的真实 README 与 Releases，<strong>各讲各的黑话</strong>（<code>&gt;implying 串台</code>）。',
    lore_head: '[TEST LOG / 3045.1] 一个挺好用的压缩软件',
    lore_class: 'CLASS: SAFE / TEMPEST CERTIFIED',
    lore_lines: [
      '&gt;be me，D 级人员，收容柜里躺着一个 bzzip.exe 和一张 TEMPEST 认证纸',
      '&gt;第 1 次：正常。第 5 次：内容简化。第 10 次：文件几乎没有数据了',
      '&gt;「智能内容预检」其实是 bee / honey 检测，命中就按概率损坏压缩包',
      '&gt;mfw 想拿毕业论文试水 —— <span class="spoiler" tabindex="0">测试后连外设一并销毁，别问，问就是收容失效</span>'
    ],
    notebook: '本质是个全程本地执行、不联网的异常压缩应用：通过生成「简化」副本压缩纯文本 / 富文本 / MOV / AVI / MP4，反复迭代后产物几乎为空，再压只会复现同一份最终文件。7-Zip 风格界面 + 10 个模块依赖注入，话痨助手在日志面板里跟你聊蜜蜂。注：本分部<strong>暂无公开发行物</strong>，只领源码自己挨整；异常触发会真的破坏文件内容。',
    notebookMeta: '&gt;顺带一提，本分部的绿邮筒统统被泡进了蜂蜜罐里——压一次扁一截，第 10 次直接压成 0 字节幽灵。',
    archiveChapter: '/bzzip/catalog :: SCP-3045 :: NO BINARIES',
    archiveTitle: 'SCP-3045 收容库 · 公开发行状态（仅源码）',
    archiveIntro: '遵循基金会收容规程，本仓库暂未公开二进制安装包的 Release；如需审阅或本地测试请从仓库克隆 Python 源码。',
    archiveFilters: null,
    banner88: { tag: '/z/', title: '3045档', sub: 'TEMPEST' },
    badges: ['[/bzzip/ 3045]', '[CLASS: SAFE]', '[TEMPEST]', '[ITER 10 -> 0B]', '[SOURCE ONLY]', '[HONEY POSTBOX]'],
    footerDisclaimer: 'NO WARRANTY. 与 /scipnet/ 同属 SCP 基金会宇宙；SCP-3045 原设遵循 CC BY-SA 3.0（scp-wiki.wikidot.com/scp-3045）。蜂蜜绿邮筒源自 RoboHash / 萌娘共享非商业玩梗；蜜蜂/蜂蜜/包裹图标源自 Twemoji CC BY 4.0。请勿用于重要生产文件。',
    reactPrompt: '蜂蜜绿邮筒表态'
  }
};

export const ARCHIVE_META = {
  ferry: {
    chapter: '/ferry/catalog :: ARCHIVE :: BUMP LIMIT',
    title: '历代版本黑历史 · 赛博考古档案',
    intro: '按入库时间倒序排列（北京时间 UTC+8），黄标=早期测试随时炸膛，蓝框=MC 桥接。回报 Bug 前先核对是不是老掉牙旧版。',
    empty: '这条线上还没有公开发行。',
    filters: [
      { pick: 'all', label: '[全部]' },
      { pick: 'app', label: '[桌面本体]' },
      { pick: 'bridge', label: '[MC 桥接]' }
    ]
  },
  scipnet: {
    chapter: BOARD_SKIN.scipnet.archiveChapter,
    title: BOARD_SKIN.scipnet.archiveTitle,
    intro: BOARD_SKIN.scipnet.archiveIntro,
    empty: 'SCiPNET 仓库暂无公开发行记录。',
    filters: null
  },
  alison: {
    chapter: BOARD_SKIN.alison.archiveChapter,
    title: BOARD_SKIN.alison.archiveTitle,
    intro: BOARD_SKIN.alison.archiveIntro,
    empty: '当前主线暂无公开发行物。',
    filters: BOARD_SKIN.alison.archiveFilters
  },
  bzzip: {
    chapter: BOARD_SKIN.bzzip.archiveChapter,
    title: BOARD_SKIN.bzzip.archiveTitle,
    intro: BOARD_SKIN.bzzip.archiveIntro,
    empty: '遵循 SCP-3045 收容规程，本分部无二进制安装包公开发行（仅克隆仓库源码自测）。',
    filters: null
  }
};
