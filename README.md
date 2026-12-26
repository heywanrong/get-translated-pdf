<p align="center">
  <a href="https://heywanrong.github.io/get-translated-pdf/"><img src="assets/logo.svg" width="96" height="96" alt="get-translated-pdf logo"></a>
</p>
<h1 align="center">get-translated-pdf</h1>

<p align="center">
  把英文论文译成可搜索的中文 PDF，尽量保留原版式、图表和英文参考文献。<br>
  A Codex skill for translating academic PDFs into Chinese while preserving their layout.
</p>
<p align="center">
  <a href="https://heywanrong.github.io/get-translated-pdf/"><b>在线对照</b></a>　·　
  <a href="https://github.com/heywanrong/get-translated-pdf/releases/latest/download/get-translated-pdf.zip"><b>下载技能包</b></a>　·　
  <a href="#install"><b>安装与使用</b></a>
</p>

<p align="center">
  <a href="docs/examples/chart-en.pdf"><img src="docs/examples/chart-en.png" width="48%" alt="英文原稿，夏季两条城市步道的气温曲线"></a>
  <a href="docs/examples/chart-zh.pdf"><img src="docs/examples/chart-zh.png" width="48%" alt="中文译稿，曲线位置和刻度保持不变"></a>
</p>

<a id="install"></a>
## 安装与使用

1. [下载 ZIP](https://github.com/heywanrong/get-translated-pdf/releases/latest/download/get-translated-pdf.zip) 并解压。将整个 `get-translated-pdf` 文件夹放入 `~/.codex/skills/`。如果设置过 `CODEX_HOME`，请使用该目录下的 `skills/`。确保 `get-translated-pdf/SKILL.md` 可直接找到。
2. 在运行技能的 Python 3.9+ 环境中安装依赖。macOS 会尝试使用系统中文字体。其他系统请先[指定字体](#fonts)。

   ```bash
   python3 -m pip install 'PyMuPDF>=1.24.2' 'reportlab>=4'
   ```

3. 在 Codex 新会话中附上 PDF 或提供文件路径，然后输入

   ```text
   $get-translated-pdf 把这些论文译成中文，保留原版式和英文参考文献，每篇单独输出。
   ```

默认输出到工作区的 `output/pdf/`。原件不变，已有的同名文件不会被覆盖。长文可以分段翻译，在同一个工作目录中续做。

<a id="examples"></a>
## 三组对照样稿

这些单页样稿使用模拟数据和虚构引文，专门用于展示排版。点击 [在线示例](https://heywanrong.github.io/get-translated-pdf/#examples) 切换，也可以直接打开 PDF。

| 样稿 | 对照重点 | 英文 | 中文 | 分段译文 |
| --- | --- | --- | --- | --- |
| 城市树荫与夏日温度 | 图例、图注和温度刻度 | [原稿](docs/examples/chart-en.pdf) | [译稿](docs/examples/chart-zh.pdf) | [chart.zh](docs/examples/chart.zh) |
| 潮汐与海岸声景 | 双栏正文、小标题和波形 | [原稿](docs/examples/columns-en.pdf) | [译稿](docs/examples/columns-zh.pdf) | [columns.zh](docs/examples/columns.zh) |
| 夜空亮度测量 | 表格、英文参考文献和文后附录 | [原稿](docs/examples/appendix-en.pdf) | [译稿](docs/examples/appendix-zh.pdf) | [appendix.zh](docs/examples/appendix.zh) |

<details>
<summary>在仓库根目录复现样稿，无需再次翻译</summary>

使用 macOS 或 Linux 终端。将 `chart` 换成 `columns` 或 `appendix` 可切换样稿。

```bash
demo=chart
work=$(mktemp -d)
python3 scripts/paper.py prepare "docs/examples/$demo-en.pdf" -w "$work"
cp "docs/examples/$demo.zh" "$work/translation.zh"
python3 scripts/paper.py audit "$work"
python3 scripts/paper.py build "$work"
```

确认工作目录中的 `preview.pdf` 和 `qc.json` 后再输出。

```bash
python3 scripts/paper.py publish "$work" -o "output/pdf/$demo-zh.pdf"
```

</details>

<a id="fonts"></a>
## 字体与处理范围

- **字体**　可用环境变量 `PDF_ZH_FONT` 指定允许嵌入、包含所需字符的 TrueType 中文字体，例如 `export PDF_ZH_FONT='/path/to/font.ttc#0'`。也可直接提供 `.ttf` 文件路径。CFF 轮廓字体不适用。
- **翻译**　Agent 根据提取的段落翻译标题、摘要、正文、表格、图注和实质性附录。脚本在本机提取内容、重新排版和检查，不调用独立翻译 API。论文内容会进入所选 Agent 的上下文，处理敏感文件前请确认使用权限。
- **校验**　脚本检查遗漏、重复、数字变化和参考文献区域。自动识别可能有误，尤其在扫描页、旋转文字、复杂表格和图内标签上。交付前仍需对照原文检查。

更多细节见 [技能说明](SKILL.md) 和 [版面调整与异常处理](references/layout.md)。
