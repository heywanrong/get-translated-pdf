const demos = {
  chart: ["城市树荫与夏日温度", "对照两条温度曲线，查看图例、坐标轴和图注的中文译文。"],
  columns: ["潮汐与海岸声景", "沿左右两栏阅读译文，比较段落、栏间距和小标题的位置。"],
  appendix: ["夜空亮度测量", "表格和附录译成中文，中间的参考文献保留英文。"]
};

function choose(group, change) {
  const buttons = document.querySelectorAll(group + " button");
  buttons.forEach(button => button.addEventListener("click", () => {
    buttons.forEach(b => b.setAttribute("aria-pressed", String(b === button)));
    change(button.dataset);
  }));
}

const sheets = document.querySelectorAll(".sheet");
choose(".choices", ({id}) => {
  for (const sheet of sheets) {
    const src = "examples/" + id + "-" + sheet.dataset.lang;
    const img = sheet.querySelector("img");
    img.src = src + ".png";
    img.alt = demos[id][0] + "，" + sheet.querySelector("span").textContent.trim();
    sheet.href = src + ".pdf";
  }
  document.getElementById("caption").textContent = demos[id][1];
});

choose(".swap", ({side}) => {
  sheets.forEach(s => s.classList.toggle("visible", s.dataset.lang === side));
});

for (const button of document.querySelectorAll(".copy")) {
  button.addEventListener("click", async () => {
    const code = button.previousElementSibling;
    const label = button.querySelector("span");
    try {
      await navigator.clipboard.writeText(code.textContent);
      label.textContent = "已复制";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      window.getSelection().removeAllRanges();
      window.getSelection().addRange(range);
      label.textContent = "请手动复制";
    }
    setTimeout(() => { label.textContent = "复制"; }, 2200);
  });
}
