# 何切

离线立直麻将何切与战术练习应用，基于 React + TypeScript + Vite 构建。手机上安装 Android APK，电脑上克隆本仓库后双击 `何切.html`。

## 主要特性

- **牌效率引擎**：内置纯 TypeScript 向听数与进张分析引擎，支持赤五、副露、暗杠 / 加杠、七对子、国士无双与多面听计算。
- **多种练习模式**：支持传统何切切牌、课程与多页图文对照阅读（14 本书的日文原页配有逐页中文译文）、听牌枚举、自评问答、押引判断（可切换局收支 / 半庄收支 / 段位分指标）。
- **间隔重复（SRS）**：按书独立保存学习进度，支持每日新题上限、错题回流、深浅色主题切换及 JSON 进度导出 / 导入。
- **电脑版**：左边原页、右边译文，做题、翻页都有快捷键；本地打开，不联网，`git pull` 增量更新。
- **原创学习指南**：内置 [日麻知识体系梳理指南](docs/riichi-guide/README.md)（7 篇分章教程 + 术语速查与练习衔接）。

## 收录书籍与题库（22 套）

当前书架共收录 **21 本经典日麻何切与战术书（932 节课程、2,630 道练习题）+ 1 套押引模拟题库（15,974 局去重条件）**，按 App 首页书架的 7 个分组整理如下：

### 入门与手役

| 封面 | 书架名称 | 原书 / 来源 | 题量 | 简介 |
| :---: | --- | --- | --- | --- |
| <img src="docs/covers/hajime.jpg" width="90" alt="麻将第一本书"> | **麻将第一本书** | G・ウザク《ウザク式麻雀学習 はじめの書》 | 16 节 · 126 题 | 8 节核心入门理论（5 块、2 雀头、打点与安全牌）+ 8 节实战连续牌局与算分自评。 |
| <img src="docs/covers/yaku.jpg" width="90" alt="麻将手役大全"> | **麻将手役大全** | ZERO《麻雀手役大全》 | 40 节 · 211 题 | 按番数系统梳理全部手役、出现率与常用麻将术语，含听牌、鸣牌与杠练习。 |
| <img src="docs/covers/pk.jpg" width="90" alt="牌効率"> | **牌効率** | G・ウザク《ウザク式麻雀学習 牌効率》 | 88 节 · 168 题 | 系统教科书，涵盖块、雀头、搭子、复合形、清一色找听牌、技巧与鸣牌效率，支持中日对照。 |

### 何切与押引

| 封面 | 书架名称 | 原书 / 来源 | 题量 | 简介 |
| :---: | --- | --- | --- | --- |
| <img src="docs/covers/300.jpg" width="90" alt="何切300"> | **何切300** | G・ウザク《麻雀 傑作「何切る」300選》 | 300 题 | 经典何切题库，提供中日对照讲解与向听 / 进张实时对比分析。 |
| <img src="docs/covers/301.jpg" width="90" alt="何切301"> | **何切301** | G・ウザク《麻雀 定石「何切る」301選》 | 301 题 | 定石何切精选，中文讲解，适合夯实常规牌效率与手役平衡。 |
| <img src="docs/covers/365.jpg" width="90" alt="何切365"> | **何切365** | 馬場裕一《バビィの究極! 麻雀何切る365》 | 365 题 | 365 道覆盖全场景的切牌练习，提供中日对照讲解与进张分析。 |
| （数据模拟） | **押引判断** | 牌局模拟数据集（去重条件） | 15,974 局 | 立直 / 一向听押引与鸣牌判断训练，支持在局收支、半庄收支与段位分之间切换评判标准。 |

### 何切专项

| 封面 | 书架名称 | 原书 / 来源 | 题量 | 简介 |
| :---: | --- | --- | --- | --- |
| <img src="docs/covers/agari.jpg" width="90" alt="和牌率提升 5% 何切"> | **和牌率提升 5% 何切** | 竹内隆之《アガリ率５％アップ何切る》 | 117 题 | 第 1 章多面听与最多听牌枚数专训，复算全部听口与枚数并附原书解答图。 |
| <img src="docs/covers/tesuji.jpg" width="90" alt="麻将基本手筋合集"> | **麻将基本手筋合集** | 日本プロ麻雀連盟《「何切る」で覚える 麻雀基本手筋コレクション》 | 50 节 · 150 题 | 覆盖门清牌效率、鸣牌手筋、宝牌取舍与手役选择，含 14 道吃碰与 1 道暗杠题，逐题裁切原题与解答。 |
| <img src="docs/covers/hitome.jpg" width="90" alt="二阶堂·一目何切"> | **二阶堂·一目何切** | 二階堂亜樹《誰でもすぐ上達！ 二階堂亜樹のひと目の何切る》 | 51 节 · 51 题 | 按牌效率、序盘、中盘与终盘划分，终盘题展开牌河与点数，配多页原书解答。 |

### 多井隆晴

| 封面 | 书架名称 | 原书 / 来源 | 题量 | 简介 |
| :---: | --- | --- | --- | --- |
| <img src="docs/covers/gundo.jpg" width="90" alt="多井与郡道的何切"> | **多井与郡道的何切** | 多井隆晴 & 郡道美玲《初心者からぐんぐん強くなる麻雀何切る》 | 17 节 · 84 题 | 对话式入门何切与吃碰立直决策，配有章节实战题与专栏。 |
| <img src="docs/covers/jissen.jpg" width="90" alt="实战对局问题集"> | **实战对局问题集** | 多井隆晴《必勝！麻雀実戦対局問題集》 | 30 节 · 48 题 | 30 个实战牌局主题与 18 道附练，提供中文要点、题面牌桌与可缩放原页解析。 |
| <img src="docs/covers/muteki.jpg" width="90" alt="无敌的麻将"> | **无敌的麻将** | 多井隆晴《無敵の麻雀》 | 26 节 · 30 题 | 26 个战术主题问答与 4 道附练，支持多页日文原图翻阅与按页对照译文。 |
| <img src="docs/covers/muhai.jpg" width="90" alt="麻将无败的手筋"> | **麻将无败的手筋** | 多井隆晴《麻雀無敗の手筋》 | 22 节 · 29 题 | 22 个战术手筋问答与 7 道附练，支持多页日文原图翻阅与按页对照译文。 |

### 清一色与实战判断

| 封面 | 书架名称 | 原书 / 来源 | 题量 | 简介 |
| :---: | --- | --- | --- | --- |
| <img src="docs/covers/chin.jpg" width="90" alt="清一色何切"> | **清一色何切** | 馬場裕一《バビィのメンチン何切る》 | 87 节 · 87 题 | 79 道清一色切牌题 + 8 道吃碰题，预计算进张分析并附中文要点与日文解答图。 |
| <img src="docs/covers/two.jpg" width="90" alt="麻将二选一"> | **麻将二选一** | 梶本琢程 & みーにん《知るだけで強くなる麻雀の２択》 | 65 节 · 65 题 | 基于统计数据的实战二选一，涵盖立直、防守、七对子与押引，保留原书数据图。 |
| <img src="docs/covers/naki.jpg" width="90" alt="鸣牌读牌训练"> | **鸣牌读牌训练** | 平澤元気《通せる牌が倍増！ 麻雀鳴き読みドリル》 | 80 节 · 80 题 | 专攻副露读牌，保留完整原题牌桌与手切 / 摸切 / 鸣牌时点信息。 |

### 读牌专题

| 封面 | 书架名称 | 原书 / 来源 | 题量 | 简介 |
| :---: | --- | --- | --- | --- |
| <img src="docs/covers/majin.jpg" width="90" alt="魔神的读牌"> | **魔神的读牌** | 渋川難波《麻雀 魔神の読み》 | 45 节 · 45 题 | 25 节方法课、15 局实战复盘及 5 道穿插何切，附中文导读、自测与可缩放离线原页。 |
| <img src="docs/covers/digital.jpg" width="90" alt="数字化读牌"> | **数字化读牌** | 平澤元気《デジタルに読む麻雀》 | 74 节 · 74 题 | 30 节理论课与 44 道练习，系统覆盖牌形组合、立直听口、场况与副露读牌。 |

### 攻防与鸣牌

| 封面 | 书架名称 | 原书 / 来源 | 题量 | 简介 |
| :---: | --- | --- | --- | --- |
| <img src="docs/covers/weak.jpg" width="90" alt="麻将弱点克服训练"> | **麻将弱点克服训练** | 平澤元気《麻雀 弱点克服ドリル》 | 84 节 · 147 题 | 手组、弃和、押引、状况判断与综合力五章，题目按初级到高级分级，便于找出自己的弱项。 |
| <img src="docs/covers/menzen.jpg" width="90" alt="制胜门清训练"> | **制胜门清训练** | リツミサン《打点と守備力がアップする！ 麻雀・勝つためのメンゼンドリル》 | 105 节 · 100 题 | 从打点与守备力出发，练习鸣牌判断、中盘战、押引与点况判断，末章为应用题。 |
| <img src="docs/covers/call.jpg" width="90" alt="鸣牌教科书"> | **鸣牌教科书** | 平澤元気《麻雀 鳴きの教科書》 | 52 节 · 52 题 | 32 节理论课讲清何时该鸣、何时放过，各配一道自测，书末另有 20 道练习。 |

## 目录结构

- `app/`：前端应用、牌效率引擎、SRS 学习逻辑、CC0 牌面 SVG 与 Capacitor Android 工程。
- `app/public/reader/`：部分书目使用的离线原页 WebP 切图。
- `何切.html`、`更新.bat`、`desktop/`：电脑版的入口、Windows 更新脚本和打包好的程序。`desktop/` 由构建生成，不要手改。
- `books/`：22 套题库 / 课程 / 押引 JSON 数据、校对文本及 `books/revisions/` 按页勘误。
- `docs/covers/`：书籍封面缩略图，供 README 展示。
- `docs/riichi-guide/`：原创简体中文立直麻将知识体系指南。
- `tools/`：题库核对、译文解析与提取重建脚本。

> 原始 PDF / ZIP、`work/` 中间产物、`tools/extract/*.npz` 识别模板与构建出的 APK 等体积较大或仅本地使用的文件已在 `.gitignore` 中忽略，不会进入版本管理。

## 快速开始

### 电脑版（Windows / Mac）

1. 安装 [Git](https://git-scm.com)，全部用默认选项。
2. 在想存放的文件夹里打开终端（Windows 在空白处点右键，选“在终端中打开”），运行下面这行。约 240 MB，大部分是原页图片。

   ```sh
   git clone --depth 1 https://github.com/piersalei/riichi-nanikiru.git
   ```

3. 打开下载好的文件夹，双击 `何切.html`，用 Edge 或 Chrome 看。以后不用联网。
4. 需要和手机在线同步时，双击 **`何切.command`**（Mac）或 **`何切.bat`**（Windows）打开电脑版（需已安装 Node.js）。关闭所有网页标签页 10 秒后，本地服务会自动退出，不常驻后台。在电脑版「设置 → 局域网同步」点击「开始对接」，再在手机同一 Wi-Fi 下输入对接号即可双向合并或单向覆盖。

更新时双击 `更新.bat`（Mac 在文件夹里运行 `git pull`），再刷新网页，只会下载改动的部分。连 GitHub 太慢的话，可以把别人克隆好的整个文件夹拷到自己硬盘上，之后一样能更新。

学习进度存在浏览器里，更新不影响；换浏览器、换电脑或清除浏览器数据之前，先在“设置”里导出。第一次从 `何切.html` 切换到 `何切.command` / `何切.bat` 时，浏览器会把它视作独立空间，先从手机同步一次或用导出、导入搬一次即可。

| 按键 | 作用 |
| --- | --- |
| `Enter` | 右下角的主按钮：确认、下一页、下一题 |
| `←` `→` | 翻页；轮到切牌时选牌 |
| `1`–`9` | 选选项 |
| `Z` 或点图片 | 放大、还原原页，放大后可拖动 |
| `↑` `↓` 空格 | 滚动译文；原页放大时滚动原页 |

### 手机版下载安装

Android 用户（Android 8.0 / API 26 及以上）可前往 [Releases](https://github.com/piersalei/riichi-nanikiru/releases) 下载最新 APK 直接安装离线使用。

### Web 本地预览

```sh
cd app && npm install && npm run dev
```

### 测试、检查与构建

```sh
cd app && npx vitest run && npm run lint && npm run build
```

### Android APK 打包

需要 JDK 21 与 Android SDK：

```sh
cd app && npm install && npm run build && npx cap sync android
cd android && ./gradlew assembleDebug
```

macOS Homebrew JDK 21 示例：

```sh
cd app/android && JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home ./gradlew assembleDebug
```

生成的 APK 位于 `app/android/app/build/outputs/apk/debug/app-debug.apk`。

`npm run build` 会同时更新手机版的 `app/dist/` 和电脑版的 `desktop/`。改完题库或代码后运行一次，把 `desktop/` 一起提交，电脑版才会更新。只打电脑版用 `npm run build:desktop`，源码在 `app/src/desktop/`。

## 题库结构与工具脚本

- 每本书对应 `books/<id>.json`，数据格式见 `app/src/book.ts`。放进新文件并重新构建后，首页会自动加载该书。
- 改错题：在 `work/<id>.fixes.json` 写 `{"题号": {"set": {"answer": "5p"}}}`，然后运行 `node tools/verify.ts <id>`。
- 改译文：日文书的中文讲解在 `books/<id>.zh.txt`，一题一行，`5m` 会显示成牌，`{A}`、`{B}` 是原文里的第几组牌型，`⏎` 是换行。改完运行 `node tools/verify.ts <id>`，牌、牌型或数字与原文不一致会列出来。
- 重新提取：`tools/extract/book301.py 何切301.pdf work`、`tools/extract/book300.py work/img300 work`，需要 PaddleOCR 3.8、scipy、pymupdf。

### 牌効率（`books/pk.json`）

教科书，88 节课文、168 道例题。改译文或原文：编辑 `books/pk.zh.txt`、`books/pk.ja.txt`（牌写成 `5m`，牌组写成 `[234p]`，`<A>` 是例题位置，`!!` 是要点，`|` 是表格），然后运行：

```sh
python3 tools/extract/pk_build.py && node tools/verify_pk.ts
```

`verify_pk.ts` 用向听引擎核对答案和书里写的“几种几枚”。它会列出 5 处已知差异：主题 77 书里扣了宝牌指示牌，主题 82 的枚数包含吃碰。例题数据来自 `tools/extract/pk.py work`（需要 `work/imgpk/` 的页面图片），`pk_text.py` 只生成原文初稿，不要拿它覆盖改好的 `books/pk.ja.txt`。

### 押引判断（`books/oshihiki.json`）

来自本地数据包解压后的目录，运行 `python3 tools/extract/oshihiki.py <解压目录>`。24,010 局里条件完全相同的只留一局，剩 15,974 局。结果只取决于条件（听牌形、番数、危险度、庄闲、巡目、局况），手牌是示意。判断标准和“两可”的界线在 `app/src/study/push.ts`。

### 原页译文（1.8.0）

`agari`、`tesuji`、`hitome`、`chin`、`two`、`naki`、`majin`、`digital`、`jissen`、`muteki`、`muhai` 的日文原页都配了中文译文，显示在原页图片下方，点图片上方的“译文 ↓”可以直接跳到。除《清一色何切》为人工译写外，其余是本地模型的机器译文，牌、数字、向听数和座位已逐段与原文核对。

译文在 `books/pages/<id>.txt`：`#12` 是图片编号（`app/public/reader/<id>/12.webp`），下面一行一段，牌写成 `5m`，牌组写成 `[234p]`。跨页的句子放在它开始的那一页。改完运行：

```sh
python3.11 tools/extract/attach_pages.py
```

任何重新生成 `books/<id>.json` 的脚本之后也要运行它，否则译文会丢。从原页重新识别和翻译的步骤（macOS，全部离线）：

```sh
swiftc -O tools/extract/vision.swift -o work/tl/vision
python tools/extract/page_text.py <id>…              # 横排：Vision 读字，模板认牌，PP-OCR 补漏并复核数字
python tools/extract/page_vertical.py cut            # 多井三本的竖排：按列切开
python tools/extract/vlm_read.py work/columns work/columns.read.json   # PaddleOCR-VL（mlx-vlm 环境）
python tools/extract/page_vertical.py join
python tools/extract/page_translate.py --todo <id>…
MT_CACHE=mt_pages.json python tools/extract/mt_batch.py               # mlx-lm 环境
MT_CACHE=mt_pages.json python tools/extract/page_translate.py <id>…   # 已有的页不会覆盖，加 --again 才重写
```

识别错字的逐页勘误在 `books/revisions/pages.json`，段落整理规则在 `tools/extract/page_para.py`。

### 攻防与鸣牌（1.9.0）

三门课共 299 题，日文原页都有中文译文。题目、选项和要点是按原书改编的中文练习，作答或跳过后可看原书解答。

- 《麻将弱点克服训练》147 题，同一页的几道题已逐题裁开。以防守为目的的切牌题不显示进张分析。
- 《制胜门清训练》100 题，每题一节，另有 5 节各章开头的讲解。
- 《鸣牌教科书》前 32 题按书中例题改编，后 20 题是书末练习。

译文由本地模型翻译，再对照原文手工改过约 750 处，仍可能有错。直接改 `books/pages/{weak,menzen,call}.txt`，不要对这三本运行 `page_translate.py --again`，否则手工修改会被覆盖。

题目在 `books/{weak,menzen,call}.study.txt`，手牌在 `books/{weak,menzen}.hands.txt`，格式见各文件开头。修改后运行：

```sh
python3.11 tools/extract/fourth_books.py
python3.11 tools/extract/attach_pages.py
cd app && npx vitest run && npm run build
```

原页图片用 `python3.11 tools/extract/fourth_pages.py` 从本地 PDF 重建。

### 读牌专题（1.7.0）

- 《魔神的读牌》含 25 节方法课、15 局复盘及 5 道穿插其间的原书何切。
- 《数字化读牌》含 30 课和前四章的 44 道练习。第一章第 2 题的图中南是①，原书解答标为②，按牌名判分。
- 每节方法课、复盘或理论课附中文导读及一道另编的读后自测。原题改编为中文选择题，配有中文简析，作答或跳过后可查看原书解答。日文原页可离线放大、前后翻阅，未收录全部专栏和附录。

修改 `books/{majin,digital}.study.txt` 或相应的 `.drills.txt` 后运行 `python3.11 tools/extract/reading_books.py`。要从本地 PDF 重建 WebP 原图，再加 `--pages` 参数。文本首列是从 1 开始的 PDF 页序，界面显示原书印刷页码。

### 清一色与实战判断（1.6.0）

书架末尾新增三门课，共 232 题。每节一题，可以按章学习，也可从例题列表单独练习。做题后显示中文要点和日文解答图。选项是按原书情境整理的中文练习，统计结论只针对图中条件。

- 《清一色何切》有 79 道切牌题和 8 道吃碰题。切牌题支持进张对比，手役也会影响原书首选。第 73 题补算了原书漏掉的三筒，打三筒或七筒均判对。
- 《麻将二选一》有 65 道题，保留牌面和数据图，涵盖立直、防守、七对子和押引。
- 《鸣牌读牌训练》有 80 道题，保留原题牌桌。按原书约定，未特别标注时为东一局，背面朝上的牌不参与推断。手切、摸切和鸣牌时点以每题提供的信息为准。

从项目根目录用 Node 24、Python 3.11 和本地的三份原书 PDF 重建。脚本使用 Pillow、PyMuPDF、NumPy 和 SciPy。

```sh
node tools/extract/chin_analysis.mts
python3.11 tools/extract/third_books.py
python3.11 tools/extract/third_pages.py
cd app && npx vitest run && npm run build
```

清一色手牌按花色、13 张数字、摸牌和解答录在 `books/chin.hands.txt`，`books/chin.calls.txt` 的第一栏为手牌和上家打出的牌。其他两本的 `study.txt` 每行依次写标题、问题、正确选项、另一选项和讲解。编译时固定随机种子安排选项。第 N 题使用各自目录下的 `1000+N.webp` 题图和 `N.webp` 解答图。仅改讲解时可复用既有牌效分析和图片。

### 何切专项（1.5.0）

三本专项练习（`agari`、`tesuji`、`hitome`）可用本地校对稿、原书 PDF 及 `work/b2` 识别记录重建：

```sh
node tools/agari.mts
python3.11 tools/extract/second_books.py
python3.11 tools/extract/second_pages.py
cd app && npx vitest run && npm run build
```

`hands.txt` 各列为题号、含封面的 PDF 题面页、手牌、摸牌或他家打出的牌、解答、宝牌和可选的副露组，横杠表示无独立摸牌。`agari` 只用前五列，斜杠分隔原书允许的多个答案；其 `study.txt` 记录并列时的取舍，另两本按节记录标题与要点。`tesuji` 的图片编号 1001–1150 对应单题题面，解答用 PDF 页码；`hitome` 的图片使用印刷页码，比 PDF 页码小 2；`agari` 用练习编号匹配解答。

### 多页阅读（1.4.1）

《无敌的麻将》《麻将无败的手筋》《实战对局问题集》的多页讲解共用翻页栏。上方标原书页码，下方显示当前讲解的相对页码。末页仍可回翻，点正文末尾的“学完本节”才记录完成。课后练习在讲解末页下方，回翻时会保留当前作答。自由练习和复习中，翻页不影响答题结果，可下滑到讲解后面返回列表或进入下一题。

### 扩展书架（1.4.0）

扩展书架包含 7 本书、893 张练习卡（`365`、`hajime`、`yaku`、`gundo`、`jissen`、`muteki`、`muhai`）。书架按内容分组，首页沿用原题库 ID 和本地进度。课程从目录进入可以收藏和练习，例题列表是自由练习，算分题翻开答案后自评。

使用已校对的文本、牌面数据、本地 `work/b1` 原图与识别中间件重新生成题库和离线原页时，从项目根目录运行：

```sh
python3.11 tools/extract/batch_books.py
python3.11 tools/extract/reader_pages.py
python3.11 tools/extract/match_books.py
cd app && npx vitest run && npm run build
```

前四本使用 `ja.txt`、`zh.txt` 及 `work` 中的题目数据。多井的三本实战与战术书使用 `study.txt`、`extra.txt` 和原页，《实战对局问题集》另有 `hands.txt` 与 `situations.txt`。`books/revisions/` 里的勘误 JSON 不要放进 `books/` 根目录，以免被当成书。

## 牌面素材与开源协议

- **牌面素材**：`app/src/tiles/` 来自 [FluffyStuff/riichi-mahjong-tiles](https://github.com/FluffyStuff/riichi-mahjong-tiles)（CC0 1.0，公有领域）。四周白边的宽窄由 `app/src/ui/Tile.tsx` 里的 `RIM` 控制：1 是没有白边，数字越小白边越宽。
- **开源协议**：本项目代码及原创文档（`docs/riichi-guide/`）基于 [MIT License](LICENSE) 开源。
- **题库与原页说明**：`books/` 与 `app/public/reader/` 中的题库数据、译文与原书切图仅供个人学习交流使用，其著作权归原作者及出版社所有。
