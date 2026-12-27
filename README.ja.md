<p align="center"><a href="README.md">English</a>&nbsp; · &nbsp;<a href="README.zh-CN.md">简体中文</a>&nbsp; · &nbsp;<strong>日本語</strong>&nbsp; · &nbsp;<a href="README.ko.md">한국어</a></p>

<p align="center"><a href="https://heywanrong.github.io/get-translated-pdf/ja.html"><img src="assets/logo.svg" width="88" height="88" alt="get-translated-pdf"></a></p>
<h1 align="center">get-translated-pdf</h1>

Codex で論文 PDF を **160 以上の言語に直接翻訳**。ページ番号や図表の位置を保ち、参考文献は原文のまま残します。

[プロジェクトページ](https://heywanrong.github.io/get-translated-pdf/ja.html)  ·  **[スキルをダウンロード](https://github.com/heywanrong/get-translated-pdf/releases/latest/download/get-translated-pdf.zip)**  ·  [インストールと使い方](#install)  ·  [プロジェクトのライセンス · MITNC-1.0](LICENSE)

## 同じ論文の 1 ページ目を 3 言語で比較

Hartjes らの論文の冒頭を中国語、日本語、韓国語に翻訳しました。英語では 2 行にわたる表題が、いずれの訳でも 1 行に収まっています。著者名の位置や要旨の灰色の枠、本文の 2 段組にも注目してください。

### 英語 → 日本語

[![Hartjes らの論文の 1 ページ目。左が英語原文、右が日本語訳。表題、要旨、2 段組の配置を比較できます。](docs/assets/hartjes-page-1-ja.png)](https://heywanrong.github.io/get-translated-pdf/assets/hartjes-page-1-ja.png)

### 英語 → 中国語

[![Hartjes らの論文の 1 ページ目。左が英語原文、右が中国語訳。表題、要旨、2 段組の配置を比較できます。](docs/assets/hartjes-page-1.png)](https://heywanrong.github.io/get-translated-pdf/assets/hartjes-page-1.png)

### 英語 → 韓国語

[![Hartjes らの論文の 1 ページ目。左が英語原文、右が韓国語訳。表題、要旨、2 段組の配置を比較できます。](docs/assets/hartjes-page-1-ko.png)](https://heywanrong.github.io/get-translated-pdf/assets/hartjes-page-1-ko.png)

> Hartjes MG, Bakkum MJ, Richir MC, van Agtmael MA, Tichelaar J. [Evaluating the Educational Value of Artificial Intelligence in Pharmacotherapy Education](https://doi.org/10.1002/prp2.70266). *Pharmacology Research & Perspectives*, 2026, 14, e70266.<br>
> **原論文** · © 2026 The Authors. ライセンスは [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/) です。各言語の非公式訳はレイアウトの比較用です。論文の全文は収録していません。

<a id="install"></a>
## インストールと使い方

1. [スキルの ZIP ファイル](https://github.com/heywanrong/get-translated-pdf/releases/latest/download/get-translated-pdf.zip) を展開し、`get-translated-pdf` フォルダーごと `~/.codex/skills/` に移動します。`CODEX_HOME` を設定済みの場合は `$CODEX_HOME/skills/` に配置します。
2. Codex が使用する Python 3.9 以降の環境に依存パッケージをインストールします。

   ```bash
   python3 -m pip install 'PyMuPDF>=1.24.2' 'reportlab>=4'
   ```

3. Codex の新しいチャットに PDF を添付するか、ファイルのパスを指定し、翻訳先の言語を伝えます。

   ```text
   $get-translated-pdf この論文を日本語に直接翻訳してください。レイアウトを維持し、参考文献は原文のまま残してください。
   ```

論文ごと、言語ごとに検索可能な PDF が `output/pdf/` に保存されます。元の PDF は変更されません。作業フォルダーを残しておくと途中から再開できます。

## 翻訳の範囲とチェック項目

- エージェントが原文から指定の言語へ直接翻訳し、スクリプトが文字の抽出、組版、検査を行います。翻訳先は一度に複数指定できます。
- 既定では表題、要旨、キーワード、本文、図の説明、表内の文字、本文に関連する付録を翻訳します。著者名、所属、出版情報、参考文献は原文のままです。
- 翻訳漏れ、行の重複、数値の変化、参考文献の保護領域への変更を確認します。スキャン画像、数式、複雑な表、図中の文字は原稿と見比べてください。

<a id="fonts"></a>
## 対応言語、フォント、プライバシー

[160 以上の言語](scripts/languages.json) から言語名またはコードで翻訳先を指定できます。訳の品質はエージェントと言語の組み合わせに左右されます。上記 3 言語のレイアウトを確認しています。右から左に書く言語などでは、フォントの変更や手作業での調整が必要になる場合があります。

`PDF_FONT` には、翻訳先の文字を収録した埋め込み可能な TrueType フォントのパスを設定できます。`.ttf` や `font.ttc#0` などが使えます。自動選択されるフォントは実行環境によって異なります。

スクリプトは PDF をローカルで処理し、外部の翻訳 API を呼び出しません。抽出した文章はエージェントに渡されます。機密文書を扱う前にデータの取り扱いに関する設定をご確認ください。

[スキルの手順](SKILL.md) · [レイアウト調整ガイド](references/layout.md)

## プロジェクトのライセンス

本プロジェクトのコードと独自に作成した文書には [MIT + NO CLAUDE ライセンス（MITNC-1.0）](LICENSE) を適用します。第 2 条は Anthropic と同条に定める関係者を許諾対象から除外します。Anthropic の利益のために稼働する Claude システムも含まれます。独立した利用者は、第 2 条 (c) に従い、自らの目的のために使用するツールを選択できます。

Hartjes らの論文と比較画像に含まれる第三者の著作物は本ライセンスの対象外です。原論文のライセンスは比較画像の下に記載しています。
