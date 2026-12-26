const samples = document.querySelectorAll(".gallery button");
const figure = document.querySelector(".comparison");
const full = document.querySelector(".hint");
for (const button of samples) {
  button.addEventListener("click", () => {
    samples.forEach(b => b.setAttribute("aria-pressed", String(b === button)));
    const {img, alt} = button.dataset;
    figure.href = full.href = img;
    figure.querySelector("img").src = img;
    figure.querySelector("img").alt = alt;
  });
}

const select = document.getElementById("target");
const request = document.getElementById("prompt");
const locale = document.documentElement.lang;
if (typeof languages !== "undefined") {
  const names = typeof Intl.DisplayNames === "function"
    ? new Intl.DisplayNames([locale], {type: "language", fallback: "none"}) : null;
  const entries = Object.entries(languages).map(([code, [name, native]]) => {
    const local = names?.of(code) || name;
    return [code, local, local === native ? local : local + " · " + native];
  });
  entries.sort((a, b) => a[1].localeCompare(b[1], locale));
  for (const [code, local, label] of entries) {
    const option = new Option(label, code);
    option.dataset.local = local;
    select.add(option);
  }
  select.value = select.dataset.default;
  select.parentElement.hidden = false;
  select.addEventListener("change", () => {
    const lang = select.selectedOptions[0].dataset.local + " (" + select.value + ")";
    const prompts = {
      en: "Translate this paper directly into " + lang + ". Preserve the layout and leave references in their original language.",
      "zh-CN": "请将这篇论文直接翻译成" + lang + "。保留原版式，参考文献维持原文。",
      ja: "この論文を" + lang + "に直接翻訳してください。レイアウトを維持し、参考文献は原文のまま残してください。",
      ko: "이 논문의 번역 언어는 " + lang + "입니다. 직접 번역하고 원래 레이아웃과 참고문헌 원문을 유지해 주세요."
    };
    request.textContent = "$get-translated-pdf " + prompts[locale];
  });
}

for (const button of document.querySelectorAll(".copy")) {
  const label = button.querySelector("span");
  const original = label.textContent;
  let timer;
  button.addEventListener("click", async () => {
    const code = button.previousElementSibling;
    try {
      await navigator.clipboard.writeText(code.textContent);
      label.textContent = document.body.dataset.copied;
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      window.getSelection().removeAllRanges();
      window.getSelection().addRange(range);
      label.textContent = document.body.dataset.manual;
    }
    clearTimeout(timer);
    timer = setTimeout(() => { label.textContent = original; }, 2000);
  });
}
