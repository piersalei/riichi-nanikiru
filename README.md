# 何切

离线立直麻将何切与战术练习应用，基于 React + TypeScript + Vite 构建，并通过 Capacitor 打包为 Android APK。

## 主要特性

- **牌效率引擎**：内置纯 TypeScript 向听数与进张分析引擎，支持赤五、副露、暗杠 / 加杠、七对子、国士无双与多面听计算。
- **多种练习模式**：支持传统何切切牌、课程与多页图文对照阅读、听牌枚举、自评问答、押引判断（可切换局收支 / 半庄收支 / 段位分指标）。
- **间隔重复（SRS）**：按书独立保存学习进度，支持每日新题上限、错题回流、深浅色主题切换及 JSON 进度导出 / 导入。
- **原创学习指南**：内置 [日麻知识体系梳理指南](docs/riichi-guide/README.md)（7 篇分章教程 + 术语速查与练习衔接）。

## 目录结构

- `app/`：前端应用、牌效率引擎、SRS 学习逻辑、CC0 牌面 SVG 与 Capacitor Android 工程。
- `app/public/reader/`：部分书目使用的离线原页 WebP 切图。
- `books/`：14 本题库 / 课程 / 押引 JSON 数据、校对文本及 `books/revisions/` 按页勘误。
- `docs/riichi-guide/`：原创简体中文立直麻将知识体系指南。
- `tools/`：题库核对、译文解析与提取重建脚本。

> 原始 PDF / ZIP、`work/` 中间产物、`tools/extract/*.npz` 识别模板与构建出的 APK 等体积较大或仅本地使用的文件已在 `.gitignore` 中忽略，不会进入版本管理。

## 快速开始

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

前四本使用 `ja.txt`、`zh.txt` 及 `work` 中的题目数据。多井的三本实战与战术书使用 `study.txt`、`extra.txt` 和原页，《实战对局问题集》另有 `hands.txt` 与 `situations.txt`。两本战术书的正文译文来自 `work` 下的 `paragraphs.json`，按页勘误放在 `books/revisions/` 子目录，不要将勘误 JSON 直接放入 `books/` 根目录，以免被当成书。`tai_text.py` 依赖本地翻译服务，仅重新提取和翻译时才需要。

## 牌面素材与开源协议

- **牌面素材**：`app/src/tiles/` 来自 [FluffyStuff/riichi-mahjong-tiles](https://github.com/FluffyStuff/riichi-mahjong-tiles)（CC0 1.0，公有领域）。四周白边的宽窄由 `app/src/ui/Tile.tsx` 里的 `RIM` 控制：1 是没有白边，数字越小白边越宽。
- **开源协议**：本项目代码及原创文档（`docs/riichi-guide/`）基于 [MIT License](LICENSE) 开源。
- **题库与原页说明**：`books/` 与 `app/public/reader/` 中的题库数据、译文与原书切图仅供个人学习交流使用，其著作权归原作者及出版社所有。
