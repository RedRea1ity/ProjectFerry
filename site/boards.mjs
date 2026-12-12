/**
 * Board/site registry for the RedRea1ity imageboard family.
 * One shared template + one shared skin; each GitHub repository gets its own
 * project Pages site. Every board keeps its own BBS wired to its own Issues.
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
    nav: {}
  },

  scipnet: {
    key: 'scipnet',
    repo: 'https://github.com/RedRea1ity/SCiPNET',
    api: 'https://api.github.com/repos/RedRea1ity/SCiPNET',
    url: 'https://redrea1ity.github.io/SCiPNET/',
    title: '/scipnet/ - RAISA 终端综合匿名版 (Sticky: 调档许可 Level 3)',
    h1: '/scipnet/ - SCiPNET 基金会终端',
    description: 'RedRea1ity 地下综合匿名版 /scipnet/ 分站：SCP 基金会 RAISA 终端发版所，Crom GraphQL → Wikidot 回落、13 语言站 × 17 分部解耦、Room 离线库。APK 调档、版本考古、GitHub Issues 匿名版直连本仓库。',
    kicker: '/scipnet/ :: RAISA TERMINAL IMAGEBOARD :: 2CH / 4CH / 8CH :: LEVEL 3 / 需登记访问记录',
    snapshot: 'src/snapshot-scipnet.json',
    head: {
      subject: 'SCiPNET · RAISA 基金会终端（只做呈现，不镜像正文）',
      assetRe: '\\.apk$',
      btn: '↓ 立即调档 Android 终端 (APK)',
      empty: '未附 APK',
      green: [
        '&gt;be me，凌晨三点还在给 13 个语言站 × 17 个分部擦 GraphQL 的屁股',
        '&gt;Crom 挂了就回落 Wikidot，正文一个字都不镜像，RAISA 只管呈现和本地缓存',
        '&gt;三档复杂 CSS 摆在那儿，Room 离线库里躺着的都是你上次没看完的档案',
        '&gt;mfw O5 问我为什么不直接转发正文 —— 因为 CC BY-SA 3.0 不是免死金牌'
      ]
    },
    visuals: {
          "banner": "boards/scipnet/banner.webp",
          "cover": "boards/scipnet/cover.png",
          "stickers": [
                "boards/scipnet/sticker-1.png",
                "boards/scipnet/sticker-2.png",
                "boards/scipnet/sticker-3.png"
          ],
          "hero": "boards/scipnet/hero.webp",
          "shot1": "boards/scipnet/shot-1.png",
          "shot2": "boards/scipnet/shot-2.png",
          "bonus1": "boards/scipnet/bonus-1.webp",
          "bonus2": "boards/scipnet/bonus-2.webp",
          "stickerAlts": [
                "绿皮邮筒：SCP，该杀",
                "绿皮邮筒：调档 Level 3",
                "绿皮邮筒：数据删除"
          ],
          "stickerCodes": [
                ":raisa_archive:",
                ":raisa_level3:",
                ":raisa_redact:"
          ],
          "stickerLabels": [
                "已调档 · ARCHIVED",
                "权限核验 · LEVEL 3",
                "数据删除 · REDACTED"
          ],
          "quips": {
                "smug": [
                      ">13 语言站 × 17 分部解耦完成，中文译文和中分原创终于不再混一锅。",
                      ">Crom GraphQL 挂了自动回落 Wikidot，正文一个字都不镜像。",
                      ">Room 离线库已同步，阅读进度记得比我自己清楚。"
                ],
                "panic": [
                      ">把 SCP 正文直接转发到公共 Issues？CC BY-SA 3.0 不是免死金牌。",
                      ">Crom 超时、Wikidot 也 403，RAISA 终端当场只剩 Loading。",
                      ">O5 问我为什么不镜像正文——访问记录已保存 [数据删除]。"
                ],
                "shill": [
                      ">/scipnet/ 招工：先过 Level 3 权限审查，再进来擦 GraphQL。",
                      ">智能适配 / 原版渲染 / 纯净阅读三档，异常 CSS 自动切原版 WebView。",
                      ">官方直登共享会话，账密只在 wikidot.com 输入，别贴 token。"
                ]
          },
          "slides": [
                {
                      "cls": "slide-2",
                      "marsey": "panic",
                      "title": "ACCESS GRANTED // Level 3 调档终端",
                      "sub": ">13 语言站 × 17 分部 · 正文不镜像"
                },
                {
                      "cls": "slide-3",
                      "marsey": "shill",
                      "title": "CROM DOWN // 自动回落 Wikidot",
                      "sub": ">GraphQL 超时也不慌，原生检索接着干"
                },
                {
                      "cls": "slide-4",
                      "marsey": "smug",
                      "title": "ROOM SYNCED // 离线库已归档",
                      "sub": ">图片本地化 · 收藏 · 阅读进度记忆"
                }
          ],
          "reacts": [
                {
                      "id": "archive",
                      "marsey": "smug",
                      "label": "已调档",
                      "base": 17
                },
                {
                      "id": "redact",
                      "marsey": "panic",
                      "label": "数据删除",
                      "base": 9
                },
                {
                      "id": "level3",
                      "marsey": "shill",
                      "label": "Level 3",
                      "base": 12
                }
          ],
          "reactKey": "scipnet-marsey-reacts-v1",
          "audioLabel": "RAISA 终端待机电波 · 访问记录已保存",
          "discAria": "RAISA 终端图标",
          "discTitle": "/scipnet/"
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
    title: '/alison/ - 台面下综合匿名版 (Sticky: 访谈记录 2565-K)',
    h1: '/alison/ - ALISON vs KISEKI 双主线',
    description: 'RedRea1ity 地下综合匿名版 /alison/ 分站：SCP-2565 艾莉森模因污染 × 轨言轨语双主线对线终端。kiseki-v* / alison-v* 双前缀发版、EXE / APK 领收容物、版本考古、GitHub Issues 匿名版直连本仓库。',
    kicker: '/alison/ :: UNDER-THE-TABLE IMAGEBOARD :: 2CH / 4CH / 8CH :: 现在还不是说的时候',
    snapshot: 'src/snapshot-alison.json',
    head: {
      subject: 'ALISON vs KISEKI · 双主线对线终端（轨 2 : 艾 1）',
      assetRe: '\\.exe$',
      btn: '↓ 领收容物 kiseki 轨言轨语 (EXE)',
      empty: '未附 EXE',
      green: [
        '&gt;be me，台面上不过两套工具，台面下还有那个人',
        '&gt;25,000+ 词库离线跑，报菜名 / 导力暗金面板 / 轨度三档，绝不复读',
        '&gt;SCP-2565 自动提喻语义学异常：同词必传染，浓度滑块拉满就是模因污染',
        '&gt;mfw 问我真相是什么 —— 现在还不是说的时候（访谈记录 2565-K）'
      ]
    },
    visuals: {
          "banner": "boards/alison/banner.webp",
          "cover": "boards/alison/cover.png",
          "stickers": [
                "boards/alison/sticker-1.png",
                "boards/alison/sticker-2.png",
                "boards/alison/sticker-3.png"
          ],
          "hero": "boards/alison/hero.webp",
          "shot1": "boards/alison/shot-1.png",
          "shot2": "boards/alison/shot-2.png",
          "bonus1": "boards/alison/bonus-1.webp",
          "bonus2": "boards/alison/bonus-2.webp",
          "stickerAlts": [
                "黎恩 Q 版表情包：拔太刀＋没有那个必要",
                "艾丝蒂尔表情包：指点江山＋台面下·报菜名",
                "艾莉森线表情包：粉红邮筒＋模因污染"
          ],
          "stickerCodes": [
                ":rean_noneed:",
                ":estelle_menu:",
                ":alison_meme:"
          ],
          "stickerLabels": [
                "没有那个必要 · NO NEED",
                "台面下·报菜名 · UNDER",
                "模因污染 · SCP-2565"
          ],
          "quips": {
                "smug": [
                      ">25,000+ 词库离线跑，报菜名 / 导力暗金面板 / 轨度三档，绝不复读。",
                      ">寒暄 / 对峙 / 闲聊 / 正事 / 敷衍，5 大场景自动识别。",
                      ">AI 超时无缝退回本地引擎，群聊双开互殴不串台。"
                ],
                "panic": [
                      ">把 URL / @提及 / [表情] 骨架也喂给模因污染？恭喜，消息只剩同词复读。",
                      ">浓度滑块拉满，SCP-2565 同词必传染，试毒沙盒都拦不住。",
                      ">kiseki-v* 和 alison-v* 前缀混着领，PC 托盘热键当场打架。"
                ],
                "shill": [
                      ">/alison/ 招工：轨 2 : 艾 1，两个轨迹一个基金会，别把比例领反了。",
                      ">PC Alt+Shift+K 轨化剪贴板，Android 通知栏磁贴 / 分享菜单已就位。",
                      ">台面下那个人现在还不是说的时候，访谈记录 2565-K 已归档。"
                ]
          },
          "slides": [
                {
                      "cls": "slide-2",
                      "marsey": "panic",
                      "title": "NO NEED // 没有那个必要",
                      "sub": ">轨线 · 黎急疯"
                },
                {
                      "cls": "slide-3",
                      "marsey": "shill",
                      "title": "UNDER THE TABLE // 台面下·报菜名",
                      "sub": ">轨线 · 谜语人"
                },
                {
                      "cls": "slide-4",
                      "marsey": "smug",
                      "title": "MEMETIC CONTAMINATION // 同词必传染",
                      "sub": ">SCP-2565 · 浓度滑块拉满"
                }
          ],
          "reacts": [
                {
                      "id": "rean",
                      "marsey": "smug",
                      "label": "没有那个必要",
                      "base": 21
                },
                {
                      "id": "estelle",
                      "marsey": "panic",
                      "label": "报菜名",
                      "base": 14
                },
                {
                      "id": "alison",
                      "marsey": "shill",
                      "label": "模因污染",
                      "base": 18
                }
          ],
          "reactKey": "alison-marsey-reacts-v1",
          "audioLabel": "轨言轨语待机电波 · 台面下·报菜名",
          "discAria": "轨言轨语图标",
          "discTitle": "/alison/"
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
    title: '/bzzip/ - SCP-3045 收容档案匿名版 (Sticky: TEMPEST CERTIFIED)',
    h1: '/bzzip/ - SCP-3045 bzzip.exe',
    description: 'RedRea1ity 地下综合匿名版 /bzzip/ 分站：SCP-3045 异常压缩应用 bzzip.exe 收容档案，命中 bee/honey 触发内容损坏、累积 10 次压到空文件。源码领用、测试日志、GitHub Issues 匿名版直连本仓库。',
    kicker: '/bzzip/ :: TEMPEST CERTIFIED IMAGEBOARD :: 2CH / 4CH / 8CH :: 严禁用于任何直接提及蜜蜂的媒体文件',
    snapshot: 'src/snapshot-bzzip.json',
    head: {
      subject: 'bzzip.exe · SCP-3045 异常压缩应用（Safe）',
      assetRe: '^$',
      btn: '↓ 领源码（本分部无公开发行）',
      empty: '无公开发行物',
      green: [
        '&gt;be me，收容柜里躺着一个叫 bzzip.exe 的安装包和一张 TEMPEST 认证纸',
        '&gt;压一次「简化」一次，反复迭代十次之后文件里几乎不再有数据',
        '&gt;特殊收容措施：安装包存闪存盘锁保险柜，测试后连外设一并销毁',
        '&gt;mfw 有人拿它压了一段直接提及蜜蜂的视频 —— 日志 3045.1 已 [数据删除]'
      ]
    },
    visuals: {
          "banner": "boards/bzzip/banner.webp",
          "cover": "boards/bzzip/cover.png",
          "stickers": [
                "boards/bzzip/sticker-1.png",
                "boards/bzzip/sticker-2.png",
                "boards/bzzip/sticker-3.png"
          ],
          "hero": "boards/bzzip/hero.webp",
          "shot1": "boards/bzzip/shot-1.png",
          "shot2": "boards/bzzip/shot-2.png",
          "bonus1": "boards/bzzip/bonus-1.webp",
          "bonus2": "boards/bzzip/bonus-2.webp",
          "stickerAlts": [
                "蜂蜜色绿邮筒：长而无物",
                "Twemoji 蜜蜂：bee 检测",
                "蜂蜜色绿邮筒：TEMPEST 认证"
          ],
          "stickerCodes": [
                ":bzzip_empty:",
                ":bzzip_bee:",
                ":bzzip_tempest:"
          ],
          "stickerLabels": [
                "长而无物 · EMPTY",
                "bee 检测 · DETECTED",
                "TEMPEST · SAFE"
          ],
          "quips": {
                "smug": [
                      ">第 10 次迭代完成，文件从 4.2 MB 变成 0 B。长而无物。",
                      ">7-Zip 风格界面，话痨助手全程陪你聊蜜蜂。",
                      ">增量压缩优化：同一内容每多压一次失真一点，默认阈值 10 次直接变空。"
                ],
                "panic": [
                      ">智能内容预检命中 bee / honey，压缩包当场按概率损坏。",
                      ">拿毕业论文试水？实验性压缩算法会真的破坏文件内容。",
                      ">测试后连外设一并销毁，设施须 TEMPEST 认证。"
                ],
                "shill": [
                      ">/bzzip/ 暂无公开发行物，只领源码自己挨整。",
                      ">深度体积优化负责抽空行、抽标点、抽重复词。",
                      ">再压一次还是同一份最终文件，异常压缩永不为零。"
                ]
          },
          "slides": [
                {
                      "cls": "slide-2",
                      "marsey": "panic",
                      "title": "ITERATION 10 // 0 BYTES",
                      "sub": ">压到长而无物"
                },
                {
                      "cls": "slide-3",
                      "marsey": "shill",
                      "title": "BEE DETECTED // 智能内容预检",
                      "sub": ">命中即乱码 + 按概率损坏"
                },
                {
                      "cls": "slide-4",
                      "marsey": "smug",
                      "title": "TEMPEST CERTIFIED // 测试后销毁外设",
                      "sub": ">Safe 不等于无害"
                }
          ],
          "reacts": [
                {
                      "id": "empty",
                      "marsey": "smug",
                      "label": "长而无物",
                      "base": 13
                },
                {
                      "id": "bee",
                      "marsey": "panic",
                      "label": "bee 检测",
                      "base": 8
                },
                {
                      "id": "safe",
                      "marsey": "shill",
                      "label": "TEMPEST",
                      "base": 11
                }
          ],
          "reactKey": "bzzip-marsey-reacts-v1",
          "audioLabel": "SCP-3045 收容机电波 · 长而无物",
          "discAria": "SCP-3045 图标",
          "discTitle": "/bzzip/"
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

/** Per-site prose overrides (same skin, different board voice). */
export const BOARD_SKIN = {
  scipnet: {
    umbrella: '[GLOBAL ANNOUNCEMENT] 本站是 <code>/scipnet/</code> 分站，门牌挂在自己仓库底下；<strong>调档需 Level 3 权限，访问记录已保存</strong>。其余三块板在 <a href="https://redrea1ity.github.io/ProjectFerry/#index">/index/ 自取</a>。<code>&gt;implying 发错板了？</code> 没发错，四块板共用一套皮。<span class="spoiler" tabindex="0">（不镜像不分发正文，CC BY-SA 3.0 不是免死金牌）</span>',
    motto: '我们只呈现，不搬运。 <span class="motto-sub">· Crom 挂了就回落 Wikidot。</span> <span class="spoiler" tabindex="0">（说白了 13 语言站 × 17 分部，谁接谁知道，LURK MOAR）</span>',
    footer: '/scipnet/ · RAISA 基金会终端分站（主推调档，副推其他三坑）',
    boardTag: '[/scipnet/ RAISA STICKY]',
    intro: '&gt;be me，本想安安静静给基金会擦 GraphQL，一回头发现同账号还躺着三个没门牌的坑',
    intro2: '于是 RAISA 终端也领了块自己的门牌。四块板分别直连各自仓库的真实 README 与 Releases，<strong>各讲各的黑话</strong>——别拿「Item # / 收容等级」往轨言轨语里硬套（<code>&gt;implying 串台</code>）。',
    lore_head: "[DOSSIER / 终端设定] RAISA_Terminal · Level 3 调档员",
    lore_class: "CLASS: ANDROID / KOTLIN",
    lore_lines: ["&gt;be me，凌晨三点还在给 13 个语言站 × 17 个分部擦 GraphQL 的屁股", "&gt;中文译文和中分原创混一锅，O5 看了当场把我发配去写解耦", "&gt;Crom 挂了就回落 Wikidot，Room 离线库里躺着的都是你没看完的档案", "&gt;正文一个字都不镜像，CC BY-SA 3.0 不是免死金牌 <span class=\"spoiler\" tabindex=\"0\">（访问记录已保存 [数据删除]）</span>"],
    notebook: "本质是个只做呈现、不搬运正文的基金会档案终端：站点与归属分部严格解耦，Crom GraphQL 优先、失效自动回落 Wikidot 原生检索；智能适配 / 原版渲染 / 纯净阅读三档自动识别 BHL / Basalt / ACS 异常 CSS，官方直登共享会话 + 本地离线库与阅读进度记忆。注：账密只在 <code>wikidot.com</code> 输入，别拿 Keter 级档案来函索要。",
  },
  alison: {
    umbrella: '[GLOBAL ANNOUNCEMENT] 本站是 <code>/alison/</code> 分站，轨 2 : 艾 1，双主线互不串台；<strong>台面下那个人，现在还不是说的时候</strong>。其余三块板在 <a href="https://redrea1ity.github.io/ProjectFerry/#index">/index/ 自取</a>。<code>&gt;implying 发错板了？</code> 没发错，四块板共用一套皮。<span class="spoiler" tabindex="0">（访谈记录 2565-K 已归档，别来函索要）</span>',
    motto: '台面上不过两套工具。 <span class="motto-sub">· 那个人在台面下。</span> <span class="spoiler" tabindex="0">（同词必传染，浓度滑块拉满就是模因污染，LURK MOAR）</span>',
    footer: '/alison/ · ALISON vs KISEKI 双主线分站（主推轨 2 : 艾 1，副推其他三坑）',
    boardTag: '[/alison/ 2565-K STICKY]',
    intro: '&gt;be me，台面上不过两套工具，台面下还有那个人，一回头发现同账号还躺着三个没门牌的坑',
    intro2: '于是双主线对线终端也领了块自己的门牌。<code>kiseki-v*</code> / <code>alison-v*</code> 前缀互不串台，四块板分别直连各自仓库的真实 README 与 Releases，<strong>各讲各的黑话</strong>（<code>&gt;implying 串台</code>）。',
    lore_head: "[INTERVIEW / 2565-K] 台面上不过两套工具",
    lore_class: "CLASS: KETER / 模因污染",
    lore_lines: ["&gt;be me，台面上不过两套工具，台面下还有那个人", "&gt;25,000+ 词库离线跑，报菜名 / 导力暗金面板 / 轨度三档，绝不复读", "&gt;SCP-2565 自动提喻语义学异常：同词必传染，浓度滑块拉满就是模因污染", "&gt;mfw 问我真相是什么 —— 现在还不是说的时候 <span class=\"spoiler\" tabindex=\"0\">（看来演员们都到齐了呢）</span>"],
    notebook: "本质是个双主线对线终端：轨线走离线词库 + 可选 OpenAI 兼容回退，5 大场景自动识别、遮蔽实体、多方报菜名；艾线走 SCP-2565 自动提喻语义学异常，3 档收容等级 + 浓度滑块 + 试毒沙盒。<code>kiseki-v*</code> / <code>alison-v*</code> Release 前缀互不串台，允许群聊双开互殴。注：轨言轨语规则改编自 Vincent-the-gamer/skills（Apache-2.0），SCP-2565 概念 CC BY-SA 3.0。",
  },
  bzzip: {
    umbrella: '[GLOBAL ANNOUNCEMENT] 本站是 <code>/bzzip/</code> 分站，Item # SCP-3045，Object Class <strong>Safe</strong>；<strong>严禁用于任何直接提及蜜蜂的媒体文件</strong>。其余三块板在 <a href="https://redrea1ity.github.io/ProjectFerry/#index">/index/ 自取</a>。<code>&gt;implying 发错板了？</code> 没发错，四块板共用一套皮。<span class="spoiler" tabindex="0">（测试后连外设一并销毁，设施须 TEMPEST 认证）</span>',
    motto: '压到长而无物。 <span class="motto-sub">· 反复迭代十次，文件里几乎不再有数据。</span> <span class="spoiler" tabindex="0">（安装包锁保险柜，命中 bee/honey 触发异常，LURK MOAR）</span>',
    footer: '/bzzip/ · SCP-3045 收容档案分站（主推源码，副推其他三坑）',
    boardTag: '[/bzzip/ 3045 SAFE]',
    intro: '&gt;be me，收容柜里躺着一个 bzzip.exe 和一张 TEMPEST 认证纸，一回头发现同账号还躺着三个没门牌的坑',
    intro2: '于是异常压缩应用也领了块自己的门牌。本分部<strong>暂无公开发行物</strong>，只领源码；四块板分别直连各自仓库的真实 README 与 Releases，<strong>各讲各的黑话</strong>（<code>&gt;implying 串台</code>）。',
    lore_head: "[TEST LOG / 3045.1] 一个挺好用的压缩软件",
    lore_class: "CLASS: SAFE / TEMPEST CERTIFIED",
    lore_lines: ["&gt;be me，D 级人员，收容柜里躺着一个 bzzip.exe 和一张 TEMPEST 认证纸", "&gt;第 1 次：正常。第 5 次：内容简化。第 10 次：文件几乎没有数据了", "&gt;「智能内容预检」其实是 bee / honey 检测，命中就按概率损坏压缩包", "&gt;mfw 想拿毕业论文试水 —— <span class=\"spoiler\" tabindex=\"0\">测试后连外设一并销毁，别问，问就是收容失效</span>"],
    notebook: "本质是个全程本地执行、不联网的异常压缩应用：通过生成「简化」副本压缩纯文本 / 富文本 / MOV / AVI / MP4，反复迭代后产物几乎为空，再压只会复现同一份最终文件。7-Zip 风格界面 + 10 个模块依赖注入，话痨助手在日志面板里跟你聊蜜蜂。注：本分部<strong>暂无公开发行物</strong>，只领源码自己挨整；异常触发会真的破坏文件内容。",
  }
};

