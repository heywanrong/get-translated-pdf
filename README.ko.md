<p align="center"><a href="README.md">English</a>&nbsp; · &nbsp;<a href="README.zh-CN.md">简体中文</a>&nbsp; · &nbsp;<a href="README.ja.md">日本語</a>&nbsp; · &nbsp;<strong>한국어</strong></p>

<p align="center"><a href="https://heywanrong.github.io/get-translated-pdf/ko.html"><img src="assets/logo.svg" width="88" height="88" alt="get-translated-pdf"></a></p>
<h1 align="center">get-translated-pdf</h1>

Codex로 논문 PDF를 **160개 이상의 언어로 직접 번역**하세요. 원본의 쪽 번호와 그림·표의 위치를 유지하고 참고문헌은 원문으로 남깁니다.

[프로젝트 홈](https://heywanrong.github.io/get-translated-pdf/ko.html)  ·  **[스킬 다운로드](https://github.com/heywanrong/get-translated-pdf/releases/latest/download/get-translated-pdf.zip)**  ·  [설치 및 사용법](#install)  ·  [프로젝트 라이선스 · MITNC-1.0](LICENSE)

## 논문 한 편을 세 언어로 번역한 결과

Hartjes 등의 논문 첫 페이지를 중국어, 일본어, 한국어로 번역했습니다. 영어로 두 줄이던 제목이 세 번역본에서는 모두 한 줄에 들어갑니다. 저자명은 원래 위치에 있고, 초록은 회색 상자 안에, 서론은 그 아래 두 단으로 배치됩니다.

### 영어 → 한국어

[![Hartjes 등의 논문 첫 페이지. 왼쪽은 영어 원문, 오른쪽은 한국어 번역본입니다. 제목, 초록, 두 단으로 구성된 서론을 비교할 수 있습니다.](docs/assets/hartjes-page-1-ko.png)](https://heywanrong.github.io/get-translated-pdf/assets/hartjes-page-1-ko.png)

### 영어 → 중국어

[![Hartjes 등의 논문 첫 페이지. 왼쪽은 영어 원문, 오른쪽은 중국어 번역본입니다. 제목, 초록, 두 단으로 구성된 서론을 비교할 수 있습니다.](docs/assets/hartjes-page-1.png)](https://heywanrong.github.io/get-translated-pdf/assets/hartjes-page-1.png)

### 영어 → 일본어

[![Hartjes 등의 논문 첫 페이지. 왼쪽은 영어 원문, 오른쪽은 일본어 번역본입니다. 제목, 초록, 두 단으로 구성된 서론을 비교할 수 있습니다.](docs/assets/hartjes-page-1-ja.png)](https://heywanrong.github.io/get-translated-pdf/assets/hartjes-page-1-ja.png)

> Hartjes MG, Bakkum MJ, Richir MC, van Agtmael MA, Tichelaar J. [Evaluating the Educational Value of Artificial Intelligence in Pharmacotherapy Education](https://doi.org/10.1002/prp2.70266). *Pharmacology Research & Perspectives*, 2026, 14, e70266.<br>
> **논문 원문** · © 2026 The Authors. [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/) 라이선스가 적용됩니다. 번역본은 레이아웃 비교를 위한 비공식 번역입니다. 저장소에는 논문 전문을 포함하지 않습니다.

<a id="install"></a>
## 설치 및 사용법

1. [스킬 패키지](https://github.com/heywanrong/get-translated-pdf/releases/latest/download/get-translated-pdf.zip)의 압축을 풀고 `get-translated-pdf` 폴더 전체를 `~/.codex/skills/`에 넣습니다. `CODEX_HOME`을 설정했다면 `$CODEX_HOME/skills/`에 넣습니다.
2. Codex에서 사용하는 Python 3.9 이상 환경에 필요한 패키지를 설치합니다.

   ```bash
   python3 -m pip install 'PyMuPDF>=1.24.2' 'reportlab>=4'
   ```

3. Codex에서 새 대화를 열고 PDF를 첨부하거나 로컬 파일 경로를 입력한 다음, 번역할 언어를 지정합니다.

   ```text
   $get-translated-pdf 이 논문을 한국어로 직접 번역해 주세요. 원래 레이아웃을 유지하고 참고문헌은 원문으로 남겨 주세요.
   ```

논문과 번역 언어별로 검색 가능한 PDF가 한 개씩 `output/pdf/`에 저장됩니다. 원본은 그대로 유지되며 작업 폴더를 보관하면 중단한 지점부터 이어서 번역할 수 있습니다.

## 번역 범위와 검토 항목

- 에이전트가 원문을 지정한 언어로 직접 번역합니다. 스크립트는 텍스트 추출, 조판, 검사를 담당합니다. 한 번에 여러 언어를 지정할 수 있습니다.
- 기본적으로 제목, 초록, 키워드, 본문, 그림 설명, 표 안의 텍스트와 본문에 관련된 부록을 번역합니다. 저자명, 소속, 출판 정보와 참고문헌은 원문으로 유지합니다.
- 누락되거나 중복된 행, 숫자 변경, 참고문헌 보호 영역의 변화를 확인합니다. 스캔 페이지, 수식, 복잡한 표와 그림 속 글자는 원본과 직접 대조하세요.

<a id="fonts"></a>
## 지원 언어, 글꼴 및 개인정보 보호

언어 이름이나 코드로 [160개 이상의 언어](scripts/languages.json) 중에서 선택할 수 있습니다. 번역 품질은 에이전트와 언어 조합에 따라 달라집니다. 위 세 언어의 레이아웃을 확인했습니다. 오른쪽에서 왼쪽으로 쓰는 문자 등은 글꼴을 바꾸거나 수동으로 조정해야 할 수 있습니다.

`PDF_FONT`에 번역할 언어의 글자를 지원하며 PDF에 포함할 수 있는 TrueType 글꼴 경로를 지정할 수 있습니다. `.ttf` 파일과 `font.ttc#0` 등의 형식을 지원합니다. 자동으로 선택되는 글꼴은 실행 환경에 따라 달라집니다.

스크립트는 로컬에서 PDF를 처리하며 외부 번역 API를 호출하지 않습니다. 추출한 텍스트는 에이전트에 전달되므로 민감한 문서를 처리하기 전에 데이터 설정을 확인하세요.

[스킬 사용 지침](SKILL.md) · [레이아웃 조정 가이드](references/layout.md)

## 프로젝트 라이선스

이 프로젝트의 코드와 자체 작성한 문서에는 [MIT + NO CLAUDE 라이선스(MITNC-1.0)](LICENSE)가 적용됩니다. 제2조는 Anthropic과 해당 조항에 명시된 관련 당사자를 허가 대상에서 제외합니다. Anthropic의 이익을 위해 작동하는 Claude 시스템도 여기에 포함됩니다. 독립적인 사용자는 제2조 (c)항에 따라 자신의 목적에 맞는 도구를 선택할 수 있습니다.

Hartjes 등의 논문과 비교 이미지에 포함된 제3자 저작물에는 이 프로젝트 라이선스가 적용되지 않습니다. 원 논문의 라이선스는 비교 이미지 아래에 표시되어 있습니다.
