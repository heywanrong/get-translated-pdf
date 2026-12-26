<p align="center">
  <a href="https://heywanrong.github.io/get-translated-pdf/"><img src="assets/logo.svg" width="90" height="90" alt="get-translated-pdf"></a>
</p>
<h1 align="center">get-translated-pdf</h1>

<p align="center">把英文论文译成可搜索的中文 PDF，方便你按原页码对照阅读。</p>

<p align="center">
  <a href="https://heywanrong.github.io/get-translated-pdf/">项目主页</a>　·　
  <a href="https://github.com/heywanrong/get-translated-pdf/releases/latest/download/get-translated-pdf.zip"><b>下载技能包</b></a>　·　
  <a href="#install">安装与使用</a>
</p>

## 同一篇论文，翻译前后

下图分别截自 Hartjes 等人 2026 年论文的英文原版和用本技能生成的中文译版。两份 PDF 都是 **14 页**，这里对比第 1 页。

[![左侧为英文原版首页，右侧为中文译版首页。中间的标记依次指向论文标题、灰底摘要和双栏引言。](docs/assets/hartjes-page-1.png)](https://heywanrong.github.io/get-translated-pdf/assets/hartjes-page-1.png)

英文标题占两行，译成中文后缩为一行，作者和单位仍在原位。中间的灰色摘要框保持原来的高度，下方的引言继续分两栏排版。对照阅读时，可以用同一页上的小标题和引文编号定位段落。

> Hartjes MG, Bakkum MJ, Richir MC, van Agtmael MA, Tichelaar J. [Evaluating the Educational Value of Artificial Intelligence in Pharmacotherapy Education](https://doi.org/10.1002/prp2.70266). *Pharmacology Research & Perspectives*, 2026, 14, e70266.<br>
> © 2026 The Authors. 原文采用 [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/) 许可。右侧为非官方中文译版。截图仅用于比较版式，仓库不提供论文全文。

<a id="install"></a>
## 安装与使用

1. [下载技能包](https://github.com/heywanrong/get-translated-pdf/releases/latest/download/get-translated-pdf.zip) 并解压。把整个 `get-translated-pdf` 文件夹放到 `~/.codex/skills/`。设置过 `CODEX_HOME` 的用户请放到该目录下的 `skills/`。
2. 在运行技能的 Python 3.9 或更高版本环境中安装依赖。macOS 会自动查找系统中文字体，其他系统请先[指定字体](#fonts)。

   ```bash
   python3 -m pip install 'PyMuPDF>=1.24.2' 'reportlab>=4'
   ```

3. 在 Codex 新会话中附上 PDF 或提供本地文件路径，然后发送

   ```text
   $get-translated-pdf 把这篇论文译成中文，保留原版式和英文参考文献。
   ```

译稿默认保存到工作区的 `output/pdf/`。一次提供多份论文时，每篇都会生成独立的 PDF，原文件不会被覆盖。

## 翻译范围与校验

- **翻译内容**　标题、摘要、关键词、正文、表格文字、图注和有实质内容的附录。作者、单位、出版信息和参考文献默认保留原文。
- **排版**　脚本提取每页的文字和坐标，Agent 按段落翻译，再由脚本按原版面排入中文。保留工作目录后，长文可以从未完成的段落续译。
- **检查**　脚本会检查漏译、重复行、数字变化和参考文献区域。扫描页、复杂表格、公式和图内文字仍需对照原稿复核。

<a id="fonts"></a>
## 环境与隐私

可通过环境变量 `PDF_ZH_FONT` 指定允许嵌入、覆盖所需中文字符的 TrueType 字体。使用 `.ttf` 文件路径，或给 `.ttc` 路径加上字体序号，如 `/path/to/font.ttc#0`。CFF 轮廓字体不适用。

脚本在本机处理 PDF，不调用独立翻译 API。待译内容会进入所选 Agent 的上下文，处理敏感文件前请确认使用权限。

[技能说明](SKILL.md) · [版面调整与异常处理](references/layout.md)
