<p align="center"><strong>English</strong>&nbsp; · &nbsp;<a href="README.zh-CN.md">简体中文</a>&nbsp; · &nbsp;<a href="README.ja.md">日本語</a>&nbsp; · &nbsp;<a href="README.ko.md">한국어</a></p>

<p align="center"><a href="https://heywanrong.github.io/get-translated-pdf/index.html"><img src="assets/logo.svg" width="88" height="88" alt="get-translated-pdf"></a></p>
<h1 align="center">get-translated-pdf</h1>

Translate academic PDFs directly into **160+ languages** with Codex. Keep page numbers, figures and references aligned with the original.

[Project page](https://heywanrong.github.io/get-translated-pdf/index.html)  ·  **[Download skill](https://github.com/heywanrong/get-translated-pdf/releases/latest/download/get-translated-pdf.zip)**  ·  [Install & use](#install)  ·  [Project license · MITNC-1.0](LICENSE)

## One paper, three translations

Compare the first page of the same paper in Chinese, Japanese and Korean. Notice how the two-line title fits on one line in translation. The author list stays in place, the abstract fits the original gray box, and the introduction still runs in two columns.

### English → Chinese

[![Hartjes et al., page 1. English on the left and Chinese on the right. The title, abstract and columns are aligned.](docs/assets/hartjes-page-1.png)](https://heywanrong.github.io/get-translated-pdf/assets/hartjes-page-1.png)

### English → Japanese

[![Hartjes et al., page 1. English on the left and Japanese on the right. The title, abstract and columns are aligned.](docs/assets/hartjes-page-1-ja.png)](https://heywanrong.github.io/get-translated-pdf/assets/hartjes-page-1-ja.png)

### English → Korean

[![Hartjes et al., page 1. English on the left and Korean on the right. The title, abstract and columns are aligned.](docs/assets/hartjes-page-1-ko.png)](https://heywanrong.github.io/get-translated-pdf/assets/hartjes-page-1-ko.png)

> Hartjes MG, Bakkum MJ, Richir MC, van Agtmael MA, Tichelaar J. [Evaluating the Educational Value of Artificial Intelligence in Pharmacotherapy Education](https://doi.org/10.1002/prp2.70266). *Pharmacology Research & Perspectives*, 2026, 14, e70266.<br>
> **Original article** · © 2026 The Authors. Licensed under [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). These unofficial first-page translations illustrate the layout. The full article is not included.

<a id="install"></a>
## Install & use

1. Unzip the [skill package](https://github.com/heywanrong/get-translated-pdf/releases/latest/download/get-translated-pdf.zip) and place the entire `get-translated-pdf` folder in `~/.codex/skills/` or `$CODEX_HOME/skills/`.
2. Install the dependencies in the Python 3.9+ environment used by Codex.

   ```bash
   python3 -m pip install 'PyMuPDF>=1.24.2' 'reportlab>=4'
   ```

3. In a new Codex chat, attach a PDF or provide its local path. Name the language you want.

   ```text
   $get-translated-pdf Translate this paper directly into Japanese. Preserve the layout and leave references in their original language.
   ```

Find one searchable PDF per paper and target language in `output/pdf/`. The source file stays intact. To resume a longer job, keep its working directory.

## How translation works

- Your agent translates from the source directly into your chosen language. The scripts extract the text, place the translations on the original pages and check the result. You can request multiple target languages in one chat.
- The title, abstract, keywords, body, captions, tables and substantive appendices are translated by default. Author names, affiliations, publication details and references stay in the source language.
- Checks flag missing or duplicate lines, changed numbers and edits inside protected reference areas. Review scans, equations, dense tables and text embedded in figures visually.

<a id="fonts"></a>
## Languages, fonts and privacy

Choose from [160+ target languages](scripts/languages.json) by name or language code. Translation quality depends on the agent and language pair. The gallery shows three reviewed layouts. Other scripts, especially right-to-left text, may need font changes or manual adjustments.

Set `PDF_FONT` to an embeddable TrueType font that covers the output text, such as a `.ttf` file or `font.ttc#0`. Automatic font selection depends on your system.

The scripts process files locally and make no translation API calls. Extracted text enters your agent’s context. Check its data settings before using sensitive documents.

[Skill instructions](SKILL.md) · [Layout guide](references/layout.md)

## Project license

The project’s code and original documentation use the [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE). Section 2 excludes Anthropic and the parties it defines, including Claude systems when operating for Anthropic’s benefit. Independent users may choose their own tools for their own purposes under Section 2(c).

The Hartjes article and third-party content in the page comparisons are outside this grant. The original article’s license is listed with the figures.
