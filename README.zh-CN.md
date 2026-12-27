<p align="center"><a href="README.md">English</a>&nbsp; · &nbsp;<strong>简体中文</strong>&nbsp; · &nbsp;<a href="README.ja.md">日本語</a>&nbsp; · &nbsp;<a href="README.ko.md">한국어</a></p>

<p align="center"><a href="https://heywanrong.github.io/get-translated-pdf/zh.html"><img src="assets/logo.svg" width="88" height="88" alt="get-translated-pdf"></a></p>
<h1 align="center">get-translated-pdf</h1>

用 Codex 将论文 PDF **直接翻译成 160 多种语言**，保留原页码、图表位置和参考文献。

[项目主页](https://heywanrong.github.io/get-translated-pdf/zh.html)  ·  **[下载技能包](https://github.com/heywanrong/get-translated-pdf/releases/latest/download/get-translated-pdf.zip)**  ·  [安装与使用](#install)  ·  [项目许可 · MITNC-1.0](LICENSE)

## 同一篇论文，三种译文

三张对照图均截自 Hartjes 等人论文的第 1 页。两行英文标题译成中文、日文和韩文后都缩为一行。作者署名仍在原位，摘要排在原来的灰色框内，下方的引言依然分为两栏。

### 英文 → 中文

[![Hartjes 等人论文首页。左侧为英文原版，右侧为中文译版，图中标出了标题、摘要和双栏引言的位置。](docs/assets/hartjes-page-1.png)](https://heywanrong.github.io/get-translated-pdf/assets/hartjes-page-1.png)

### 英文 → 日文

[![Hartjes 等人论文首页。左侧为英文原版，右侧为日文译版，图中标出了标题、摘要和双栏引言的位置。](docs/assets/hartjes-page-1-ja.png)](https://heywanrong.github.io/get-translated-pdf/assets/hartjes-page-1-ja.png)

### 英文 → 韩文

[![Hartjes 等人论文首页。左侧为英文原版，右侧为韩文译版，图中标出了标题、摘要和双栏引言的位置。](docs/assets/hartjes-page-1-ko.png)](https://heywanrong.github.io/get-translated-pdf/assets/hartjes-page-1-ko.png)

> Hartjes MG, Bakkum MJ, Richir MC, van Agtmael MA, Tichelaar J. [Evaluating the Educational Value of Artificial Intelligence in Pharmacotherapy Education](https://doi.org/10.1002/prp2.70266). *Pharmacology Research & Perspectives*, 2026, 14, e70266.<br>
> **论文原文** · © 2026 The Authors. 采用 [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/) 许可。首页译文均为非官方译文，仅供比较版式。仓库不提供论文全文。

<a id="install"></a>
## 安装与使用

1. 解压[技能包](https://github.com/heywanrong/get-translated-pdf/releases/latest/download/get-translated-pdf.zip)，将整个 `get-translated-pdf` 文件夹放入 `~/.codex/skills/`。如果设置了 `CODEX_HOME`，请放到 `$CODEX_HOME/skills/`。
2. 在 Codex 使用的 Python 3.9 或更高版本环境中安装依赖。

   ```bash
   python3 -m pip install 'PyMuPDF>=1.24.2' 'reportlab>=4'
   ```

3. 在 Codex 新会话中附上 PDF 或提供本地文件路径，直接说明目标语言。

   ```text
   $get-translated-pdf 请将这篇论文直接翻译成中文，保留原版式，参考文献维持原文。
   ```

每篇论文的每个目标语言各生成一份可搜索的 PDF，默认保存在 `output/pdf/`。原件不变。保留工作目录后可从上次完成的段落续译。

## 翻译范围与校验

- Agent 从原文直接译到目标语言。脚本负责提取内容、在原页面上排版并校验结果。可以一次指定多种目标语言。
- 默认翻译标题、摘要、关键词、正文、图注、表格文字和有实质内容的附录。作者、单位、出版信息和参考文献保留原文。
- 脚本会检查漏译、重复行、数字变化及参考文献保护区域。扫描页、公式、复杂表格和图片中的文字仍需对照原稿复核。

<a id="fonts"></a>
## 语言、字体与隐私

可按名称或语言代码指定 [160 多种目标语言](scripts/languages.json)。译文质量取决于 Agent 和语言组合。以上三组排版已实际核对，其他文字体系，尤其是从右向左书写的文字，可能需要更换字体或手动调整。

可将 `PDF_FONT` 设为允许嵌入且覆盖目标语言的 TrueType 字体路径，支持 `.ttf` 或 `font.ttc#0` 等格式。自动选用的字体取决于本机环境。

脚本在本机处理 PDF，不调用独立的翻译 API。待译内容会进入所选 Agent 的上下文，处理敏感文档前请核对其数据设置。

[技能说明](SKILL.md) · [版面调整指南](references/layout.md)

## 项目许可

项目代码和原创文档采用 [MIT + NO CLAUDE 许可证（MITNC-1.0）](LICENSE)。第 2 条将 Anthropic 及条款列明的相关方排除在授权范围外，包括为 Anthropic 利益运行的 Claude 系统。根据第 2(c) 条，独立用户可为自身用途选择工具。

本项目许可不涵盖 Hartjes 等人的论文及对照图中的第三方内容。论文原有许可见图下注明的出处。
