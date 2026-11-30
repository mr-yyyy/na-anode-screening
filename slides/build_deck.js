// 발표 자료 v4 — 본인 연구실 양식(제목 상자 · 검은 부제 라벨 · 하단 검은 띠 쪽번호) + 그림 위주 구성
// 8쪽, 7분 이내: 10 + 20 + 55 + 60 + 50 + 60 + 60 + 50 = 365초 (약 6분, 넘김·숨 고르기 포함 6분 30초 안팎)
// node build_deck.js <deck_data.json> <out.pptx>   (그림: na_anode_screen/s06_figures.py)
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const DATA_PATH = process.argv[2];
const DATA = JSON.parse(fs.readFileSync(DATA_PATH, "utf8"));
const FIG = (n) => path.join(path.dirname(DATA_PATH), n);
const OUT = process.argv[3];
const { applyTheme } = require(path.join(process.env.PPTX_SKILL, "scripts/apply_theme.js"));
const LOGO = process.env.CNU_LOGO;

const THEME = {
  name: "CNU Lab", headFontFace: "Malgun Gothic", bodyFontFace: "Malgun Gothic",
  colors: {
    dk1: "1A1A1A", lt1: "FFFFFF", dk2: "1F3864", lt2: "EDF1F7",
    accent1: "1A4F8B", accent2: "E46C0A", accent3: "5B8FC9", accent4: "BFC8D3",
    accent5: "C00000", accent6: "7F7F7F", hlink: "1A4F8B", folHlink: "5B8FC9",
  },
};
const H = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "MLIP-Based Screening of Sodium-Ion Anodes Beyond Hard Carbon";
const C = pres.SchemeColor;
const RR = pres.shapes.ROUNDED_RECTANGLE;
const f1 = (x) => Number(x).toFixed(1);
const f2 = (x) => Number(x).toFixed(2);

// "TiO{2}" 아래 첨자, "^{-12}" 위 첨자
function rich(str, base = {}) {
  const parts = String(str).split(/(\^\{[^}]+\}|\{[^}]+\})/);
  const runs = [];
  parts.forEach((t) => {
    if (!t) return;
    if (t.startsWith("^{")) runs.push({ text: t.slice(2, -1), options: { ...base, superscript: true } });
    else if (t.startsWith("{")) runs.push({ text: t.slice(1, -1), options: { ...base, subscript: true } });
    else runs.push({ text: t, options: { ...base } });
  });
  return runs;
}
function lines(arr, base = {}) {
  const out = [];
  arr.forEach((l, i) => {
    const o = typeof l === "string" ? { t: l } : l;
    const r = rich(o.t, { ...base, ...(o.o || {}) });
    r[r.length - 1].options.breakLine = i < arr.length - 1;
    out.push(...r);
  });
  return out;
}
function textW(str, pt) {
  let em = 0;
  for (const ch of String(str).replace(/[{}^]/g, "")) em += /[ㄱ-힝]/.test(ch) ? 1.0 : ch === " " ? 0.3 : 0.58;
  return (em * pt) / 72;
}
function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}
function figure(s, file, x, y, w, h, name) {
  const { w: pw, h: ph } = pngSize(file);
  const k = Math.min(w / pw, h / ph);
  s.addImage({ path: file, x: x + (w - pw * k) / 2, y: y + (h - ph * k) / 2, w: pw * k, h: ph * k, altText: name, objectName: name });
}

// ---------- 레이아웃: 본인 양식 ----------
const FOOTER = { rect: { x: 0, y: 5.44, w: 10, h: 0.185, fill: { color: "000000" } } };
const SLIDE_NO = { x: 9.35, y: 5.44, w: 0.6, h: 0.185, color: "FFFFFF", fontFace: "Malgun Gothic",
  fontSize: 9, bold: true, align: "right", valign: "middle" };
pres.defineSlideMaster({
  title: "TITLE", background: { color: H.lt1 },
  objects: [
    { rect: { x: 0.15, y: 0.15, w: 9.7, h: 0.77, fill: { color: H.lt1 }, line: { color: H.dk2, width: 2 } } },
    ...(LOGO ? [{ image: { x: 0.27, y: 0.3, w: 2.06, h: 0.47, path: LOGO } }] : []),
    FOOTER,
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.5, w: 8.8, h: 2.4, fontSize: 28, bold: true,
        color: C.accent1, valign: "middle", align: "center", margin: 0 }, text: "" } },
  ],
  slideNumber: SLIDE_NO,
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: H.lt1 },
  objects: [
    { rect: { x: 0.15, y: 0.15, w: 9.7, h: 0.47, fill: { color: H.lt1 }, line: { color: H.dk2, width: 2 } } },
    FOOTER,
    { placeholder: { options: { name: "title", type: "title", x: 0.25, y: 0.15, w: 9.4, h: 0.47, fontSize: 24, bold: true,
        color: C.accent1, valign: "middle", align: "left", margin: 0 }, text: "" } },
  ],
  slideNumber: SLIDE_NO,
});

function content(title, sub) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: title });
  s.addText(title, { placeholder: "title" });
  const w = Math.min(9.55, textW(sub, 15) + 0.4);
  s.addText(rich(sub), { x: 0.22, y: 0.6, w, h: 0.44, fill: { color: "000000" }, color: "FFFFFF", fontSize: 15,
    bold: true, valign: "middle", align: "left", margin: 7, isTextBox: true, objectName: "message label" });
  return s;
}
// 남색 테두리 틀 + 위 경계에 걸친 파란 이름표 (본인 양식)
function frame(s, x, y, w, h, title, opt = {}) {
  s.addShape(opt.round ? RR : "rect", { x, y, w, h, rectRadius: 0.1, fill: { color: H.lt1 },
    line: { color: H.dk2, width: 1 }, objectName: `frame ${title || ""}` });
  if (title) {
    const tw = Math.min(w - 0.2, textW(title, 11) + 0.4);
    s.addText(rich(title), { x: x + (w - tw) / 2, y: y - 0.135, w: tw, h: 0.27, fill: { color: "4472C4" },
      color: "FFFFFF", fontSize: 11, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: `tab ${title}` });
  }
}
// 구조 그림 위 작은 이름표
function label(s, cx, y, text) {
  const tw = textW(text, 10.5) + 0.35;
  s.addText(rich(text), { x: cx - tw / 2, y, w: tw, h: 0.24, fill: { color: "4472C4" }, color: "FFFFFF", fontSize: 10.5,
    bold: true, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: `label ${text}` });
}
function structBox(s, x, y, w, h, title, file, name, atoms) {
  s.addShape("rect", { x, y, w, h, fill: { color: H.lt1 }, line: { color: H.dk2, width: 1 }, objectName: `struct box ${name}` });
  const tw = w * 0.72;
  s.addText(rich(title), { x: x + (w - tw) / 2, y, w: tw, h: 0.3, fill: { color: "4472C4" },
    color: "FFFFFF", fontSize: 12, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: `struct title ${name}` });
  figure(s, file, x + 0.12, y + 0.4, w - 0.24, h - (atoms ? 0.72 : 0.5), name);
  if (atoms) {
    const AC = { Ti: "BFC2C7", O: "FF0D0D", Na: "AB5CF2", Li: "CC80FF" };
    const runs = [];
    atoms.forEach((e, i) => {
      runs.push({ text: "●", options: { color: AC[e], fontSize: 11 } });
      runs.push({ text: ` ${e}${i < atoms.length - 1 ? "    " : ""}`, options: { color: "404040", fontSize: 9 } });
    });
    s.addText(runs, { x, y: y + h - 0.3, w, h: 0.24, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: `atoms ${name}` });
  }
}
function arrowR(s, x, y, w = 0.5, h = 0.5) {
  s.addShape(pres.shapes.RIGHT_ARROW, { x, y, w, h, fill: { color: H.dk2 }, line: { color: H.dk2, width: 0 }, objectName: "arrow" });
}
// 하단 요약 상자 (흰 바탕 · 검은 테두리 · 글머리표 1~2줄)
function bullets(s, items) {
  const h = 0.16 + 0.22 * items.length;
  const y = 5.32 - h;
  const runs = [];
  items.forEach((t, i) => {
    const r = rich(t, { fontSize: 11 });
    r[0].options = { ...r[0].options, bullet: { indent: 12 } };
    r[r.length - 1].options.breakLine = i < items.length - 1;
    runs.push(...r);
  });
  s.addText(runs, { x: 0.5, y, w: 9.0, h, line: { color: "000000", width: 0.75 }, fill: { color: H.lt1 }, color: C.text1,
    valign: "middle", margin: [3, 8, 3, 8], isTextBox: true, objectName: "summary box" });
}
function chip(s, x, y, w, h, text, fill) {
  s.addText(lines(Array.isArray(text) ? text : [text], { fontSize: 12, bold: true, color: "FFFFFF" }),
    { x, y, w, h, shape: RR, rectRadius: 0.06, fill: { color: fill }, align: "center", valign: "middle", margin: 2,
      isTextBox: true, objectName: `chip ${Array.isArray(text) ? text[0].t || text[0] : text}` });
}

// 데이터
const F = DATA.final;
const fn = DATA.funnel;
const summ = Object.fromEntries(DATA.md_summary.map((r) => [r.id, r]));
const TI = summ["sub_TiO2_mp-390_mp-38280"], SB = summ["Na-Sb"];
const exp10 = (x) => { const e = Math.floor(Math.log10(x)); return `${f1(x / 10 ** e)}×10^{${e}}`; };
const L_um = Math.sqrt(TI.D300_cm2_s * 3600) * 1e4;
const ratio = SB.D300_cm2_s / TI.D300_cm2_s;
const srcNa = Object.values(DATA.sources.na_electrodes);
const srcLi = Object.values(DATA.sources.li_to_na);
const nNa = srcNa[srcNa.length - 1], nLi = srcLi[srcLi.length - 1];
const FY = 1.25, FHF = 3.95, FH1 = 3.55; // 본문 틀: 요약 상자 없음 / 1줄

// ======================================================================
// 1 표지  [10초]
// ======================================================================
pres.addSection({ title: "Title" });
{
  const s = pres.addSlide({ masterName: "TITLE", sectionTitle: "Title" });
  s.addText("MLIP-Based Screening of Sodium-Ion Anodes\nBeyond Hard Carbon for Grid-Scale ESS", { placeholder: "title" });
  s.addNotes("[10초] ESS용 소듐이온전지에서 hard carbon을 대체할 음극을 머신러닝 포텐셜로 찾은 연구를 발표하겠습니다.");
}

// ======================================================================
// 2 Overview  [20초] — 발표 흐름
// ======================================================================
pres.addSection({ title: "Overview" });
{
  const s = content("Overview", "발표 흐름");
  s.addText(lines([{ t: `Q. ESS에서 hard carbon을 대체할 Na 음극은?`, o: { bold: true } }], { fontSize: 16, color: C.text2 }),
    { x: 1.5, y: 1.45, w: 7.0, h: 0.6, shape: RR, rectRadius: 0.08, line: { color: H.dk2, width: 1.25 }, align: "center",
      valign: "middle", margin: 4, isTextBox: true, objectName: "question" });
  const steps = [["Background", "Hard carbon 한계"], ["Workflow", "M3GNet + MD"], ["Database", "Li→Na 치환"],
    ["Calculation", "검증 · 확산"], ["Conclusion", "Anatase TiO{2}"]];
  const w = 1.6, g = 0.25, y = 2.6, h = 1.75;
  steps.forEach(([a, b], i) => {
    const x = 0.5 + i * (w + g);
    frame(s, x, y, w, h, a);
    s.addShape(pres.shapes.OVAL, { x: x + w / 2 - 0.3, y: y + 0.3, w: 0.6, h: 0.6, fill: { color: i === 4 ? H.accent2 : H.dk2 },
      line: { color: i === 4 ? H.accent2 : H.dk2, width: 0 }, objectName: `step no ${i + 1}` });
    s.addText(`${i + 1}`, { x: x + w / 2 - 0.3, y: y + 0.3, w: 0.6, h: 0.6, fontSize: 18, bold: true, color: "FFFFFF",
      align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText(rich(b, { bold: true, fontSize: 12, color: C.text2 }),
      { x: x + 0.05, y: y + 1.05, w: w - 0.1, h: 0.5, align: "center", valign: "middle", margin: 0, isTextBox: true });
    if (i < 4) arrowR(s, x + w + 0.04, y + h / 2 - 0.15, 0.17, 0.3);
  });
  s.addNotes("[20초] 질문은 3.1 V NFPP 양극을 쓰는 ESS에서 hard carbon을 대체할 Na 음극이 있는가입니다. hard carbon의 한계, M3GNet과 MD 계산 순서, Li→Na 치환 후보, 검증과 확산, 결론 TiO2 순서로 말씀드리겠습니다.");
}

// ======================================================================
// 3 Background  [55초]
// ======================================================================
pres.addSection({ title: "Background" });
{
  const s = content("Background", "Why not hard carbon?");
  frame(s, 0.5, FY, 4.4, FH1, "Anode voltage profile");
  figure(s, FIG("fig_voltage_profile.png"), 0.6, 1.45, 4.2, 3.25, "voltage profile");
  frame(s, 5.1, FY, 4.4, FH1, `Anode design space (vs ${DATA.cathode.name} ${DATA.cathode.voltage} V)`);
  figure(s, FIG("fig_energy_map.png"), 5.2, 1.45, 4.2, 3.25, "anode design space");
  bullets(s, ["Hard carbon은 0 V 근처에서 작동 → Na 석출 위험 → 0.05~1.0 V 음극 탐색"]);
  s.addNotes("[55초] 왼쪽 회색 점선은 hard carbon의 전형적인 전압 곡선을 그린 개략도로, 용량 대부분이 0 V 근처 평탄 구간에서 나옵니다. 빨간 띠인 0.05 V 아래에서는 빠른 충전 시 Na 금속이 석출될 수 있습니다. 주황 선은 TiO2 계산 결과로 0.89 V에서 평탄합니다. 오른쪽은 NFPP 양극과 짝지은 셀 에너지를 hard carbon 대비 배수로 그린 지도입니다. 점선은 0.6배에서 1.2배 등고선이고, hard carbon은 1배 위에 있습니다. 1 V를 넘는 회색 영역은 전압 손실이 커서 제외합니다. TiO2는 약 0.6배, 합금들은 대부분 1배 이상입니다. 그래서 0.05에서 1 V 사이에서 대안을 찾았습니다.");
}

// ======================================================================
// 4 Workflow  [60초]
// ======================================================================
pres.addSection({ title: "Workflow" });
{
  const s = content("Workflow", "High-throughput screening schema");
  const xs = [0.5, 2.78, 5.06, 7.34], w = 2.16, y = FY, h = 2.25;
  ["① Database", "② M3GNet relax", "③ Voltage", "④ MD (ASE)"].forEach((t, i) => {
    frame(s, xs[i], y, w, h, t);
    if (i < 3) arrowR(s, xs[i] + w, y + h / 2 - 0.15, 0.12, 0.3);
  });
  [[nNa, "MP Na", H.accent3], [DATA.sources.alloy_systems, "alloy", H.accent3], [nLi, "Li→Na", H.accent2]].forEach(([n, a, c], i) =>
    chip(s, xs[0] + 0.15, y + 0.28 + i * 0.52, w - 0.3, 0.44, [{ t: `${n}  ${a}`, o: { fontSize: 12 } }], c));
  s.addText(`= ${fn[0].n}`, { x: xs[0], y: y + 1.85, w, h: 0.32, fontSize: 15, bold: true, color: C.text2, align: "center", margin: 0, isTextBox: true });
  figure(s, FIG("fig_struct_TiO2.png"), xs[1] + 0.15, y + 0.28, w - 0.3, 1.5, "relaxed structure");
  s.addText(`${DATA.sources.n_structures} structures`, { x: xs[1], y: y + 1.85, w, h: 0.32, fontSize: 12, bold: true, color: C.text2, align: "center", margin: 0, isTextBox: true });
  s.addText(lines([{ t: "V = −ΔE / Δx", o: { fontSize: 16, bold: true, color: C.text2 } }, { t: "ΔE = E(Na{x}Host) − E(Host) − xμ{Na}", o: { fontSize: 8.5 } }]),
    { x: xs[2] + 0.06, y: y + 0.62, w: w - 0.12, h: 1.0, shape: RR, rectRadius: 0.08, line: { color: "000000", width: 1 },
      align: "center", valign: "middle", margin: 2, isTextBox: true, objectName: "voltage formula" });
  figure(s, FIG("fig_md_thumb.png"), xs[3] + 0.15, y + 0.28, w - 0.3, 1.5, "md thumbnail");
  s.addText("600–1300 K", { x: xs[3], y: y + 1.85, w, h: 0.32, fontSize: 12, bold: true, color: C.text2, align: "center", margin: 0, isTextBox: true });
  const flt = [["N1", "0.05–1.0 V"], ["N2", "step > 0 V"], ["N3", "≥ 150 mAh/g"], ["N4", "ΔV ≤ 30 %"], ["N5", "no +U oxide"]];
  flt.forEach(([a, b], i) => {
    const x = 0.5 + i * 1.84;
    chip(s, x, 3.7, 1.55, 0.6, [{ t: a, o: { fontSize: 10 } }, { t: b, o: { fontSize: 11.5 } }], i === 4 ? H.accent2 : H.accent3);
    if (i < 4) arrowR(s, x + 1.57, 3.87, 0.25, 0.26);
    s.addText(`${fn[i + 1].n}`, { x, y: 4.36, w: 1.55, h: 0.35, fontSize: 15, bold: true, align: "center",
      color: i === 4 ? H.accent2 : C.text2, margin: 0, isTextBox: true });
  });
  bullets(s, [`${fn[0].n}개 전극계 → 조건 5개 → anatase TiO{2} 1개`]);
  s.addNotes("[60초] 계산은 네 단계입니다. 첫째, Materials Project의 Na 전극 19개와 합금계 10개에, Li 전극 104개를 Na로 바꾼 후보를 더해 133개를 만들었습니다. 둘째, 구조 476개를 M3GNet으로 최적화했습니다. 셋째, Na가 들어간 구조와 빠진 구조의 에너지 차이에서 Na 금속 에너지를 빼 전압을 구했습니다. 넷째, ASE로 600에서 1300 K MD를 돌려 Na 확산을 봤습니다. 아래 다섯 조건은 평균 전압 0.05에서 1 V, 모든 전압 단계 0 V 초과, 용량 150 mAh/g 이상, 부피 변화 30 % 이하, +U 산화물 제외이고, 후보는 50, 50, 16, 5개를 거쳐 1개가 남았습니다.");
}

// ======================================================================
// 5 Database  [50초]
// ======================================================================
pres.addSection({ title: "Database" });
{
  const s = content("Database", "Li→Na substitution design");
  structBox(s, 0.5, FY, 2.2, 2.6, "Li template (MP)", FIG("fig_struct_LiTi2O4.png"), "Li template", ["Li", "Ti", "O"]);
  arrowR(s, 2.82, 2.3, 0.56, 0.45);
  s.addText("Li → Na", { x: 2.7, y: 2.8, w: 0.8, h: 0.3, fontSize: 10.5, bold: true, color: C.text2, align: "center", margin: 0, isTextBox: true });
  structBox(s, 3.5, FY, 2.2, 2.6, "Na candidate", FIG("fig_struct_NaTi2O4.png"), "Na candidate", ["Na", "Ti", "O"]);
  [[nNa, "MP Na", H.accent3], [DATA.sources.alloy_systems, "alloy", H.accent3], [nLi, "Li→Na", H.accent2]]
    .forEach(([n, a, c], i) => chip(s, 0.7 + i * 1.25, 4.0, 1.15, 0.6, [{ t: `${n}`, o: { fontSize: 15 } }, { t: a, o: { fontSize: 9.5, bold: false } }], c));
  s.addText(`= ${fn[0].n}`, { x: 4.5, y: 4.0, w: 1.0, h: 0.6, fontSize: 18, bold: true, color: C.text2, valign: "middle", margin: 0, isTextBox: true });
  frame(s, 5.9, FY, 3.6, FH1, "Candidates: voltage vs capacity");
  figure(s, FIG("fig_candidate_map.png"), 5.95, 1.45, 3.5, 3.3, "candidate map");
  bullets(s, [`Li→Na 치환으로 후보 ${nNa}개 → ${fn[0].n}개, 최종 TiO{2}도 치환 후보`]);
  s.addNotes("[50초] MP의 Na 전극은 19개뿐이라 Li 전극을 활용했습니다. 왼쪽 MP의 LiTi2O4에서 연보라색 Li를 Na로 바꾸고, Na가 더 크므로 격자를 늘려 최적화한 것이 오른쪽입니다. 이렇게 104개를 더해 Na 전극 19개, 합금 10개와 함께 133개가 됐고, 최종 TiO2도 이 치환 후보에서 나왔습니다. 오른쪽 그래프는 계산을 마친 115개의 전압과 용량입니다. 초록 영역이 전압 조건, 세로 점선 오른쪽이 용량 조건이고, 색은 출처, 빨간 점은 뒤에서 뺄 +U 산화물, 주황 점이 최종 TiO2입니다.");
}

// ======================================================================
// 6 Calculation 1  [65초]
// ======================================================================
pres.addSection({ title: "Calculation" });
{
  const s = content("Calculation", "Validation · energy–volume trade-off");
  frame(s, 0.5, FY, 4.4, FH1, "M3GNet vs MP-DFT voltage");
  figure(s, FIG("fig_parity.png"), 0.6, 1.45, 4.2, 3.25, "parity");
  frame(s, 5.1, FY, 4.4, FH1, "Energy vs volume change");
  figure(s, FIG("fig_tradeoff.png"), 5.2, 1.45, 4.2, 3.25, "trade-off");
  bullets(s, ["Hard carbon보다 에너지가 큰 소재는 모두 alloy(부피 2.3~5배) → ΔV ≤ 30 % 중 최선은 TiO{2}"]);
  s.addNotes("[60초] 먼저 M3GNet 전압을 DFT 전압 19개와 비교했습니다. 평균 오차는 0.34 V이고 회색 띠가 ±0.3 V입니다. Ti 산화물은 0.40 V, 나머지는 0.12 V 높게 나왔지만, Mn·V가 든 +U 산화물은 0.85 V 낮게 나와 후보에서 제외했습니다. DFT의 +U 보정이 M3GNet 학습 데이터와 맞지 않기 때문입니다. 오른쪽은 hard carbon 대비 셀 에너지와 부피 변화로, 하늘색은 삽입형, 남색은 합금, 회색이 hard carbon입니다. hard carbon보다 에너지가 큰 것은 빨간 상자 안의 합금뿐이었고 부피가 2.3에서 5배 늘어납니다. 초록 띠인 30 % 이내에서 가장 나은 후보가 TiO2입니다.");
}

// ======================================================================
// 7 Calculation 2  [60초]
// ======================================================================
{
  const s = content("Calculation", "Na diffusion by MD");
  frame(s, 0.5, FY, 4.4, FH1, "Arrhenius plot");
  figure(s, FIG("fig_arrhenius.png"), 0.6, 1.45, 4.2, 3.25, "arrhenius");
  frame(s, 5.1, FY, 4.4, FH1, "Mean squared displacement");
  figure(s, FIG("fig_msd.png"), 5.2, 1.45, 4.2, 3.25, "msd");
  bullets(s, [`TiO{2} E{a} ${f2(TI.Ea_eV)} eV → 1C 충전에는 입자 ≤ ${f1(L_um)} µm 필요`]);
  s.addNotes("[60초] 오른쪽 위는 Na의 평균 제곱 변위로, 기울기가 확산계수입니다. TiO2는 세 온도, Na3Sb는 1000 K이고, 점선은 확산으로 인정하는 최소 변위입니다. 아래는 골격 원자의 변위로, 1 Å²를 넘으면 붕괴로 봤습니다. TiO2와 Na3Sb는 안정했고 Na15Sn4는 800 K에서 무너졌습니다. 왼쪽 Arrhenius 그림의 흐린 점은 이렇게 뺀 점이고, Na3P와 Na15Sn4는 점이 부족해 활성화 에너지를 구하지 못했습니다. 300 K로 외삽하면 TiO2의 활성화 에너지는 0.49 eV, 확산계수는 10의 -12승으로 Na3Sb의 10의 -8승보다 약 2만 배 작습니다. 그래서 1C 충전에는 입자를 0.7 µm 이하로 만들어야 합니다.");
}

// ======================================================================
// 8 Conclusion  [50초]
// ======================================================================
pres.addSection({ title: "Conclusion" });
{
  const s = content("Conclusion", "Anatase TiO{2}: a safe Na anode for ESS");
  structBox(s, 0.5, FY, 2.65, 2.45, "Anatase TiO{2} (charged)", FIG("fig_struct_TiO2.png"), "anatase TiO2", ["Ti", "O"]);
  arrowR(s, 3.25, 2.3, 0.55, 0.45);
  s.addText("+ ½ Na", { x: 3.07, y: 1.95, w: 0.9, h: 0.3, fontSize: 12, bold: true, color: C.text2, align: "center", margin: 0, isTextBox: true });
  structBox(s, 3.9, FY, 2.65, 2.45, "NaTi{2}O{4} (discharged)", FIG("fig_struct_NaTi2O4.png"), "NaTi2O4", ["Na", "Ti", "O"]);
  const kp = [[`${f2(F.avg_V)} V`, "평균 전압"], [`${Math.round(F.capacity_mAh_g)}`, "mAh/g"],
    [`+${Math.round(F.dV_percent)} %`, "부피 변화"], [`${f2(TI.Ea_eV)} eV`, "E{a} (Na 확산)"]];
  kp.forEach(([a, b], i) => chip(s, 0.7 + i * 1.43, 3.85, 1.3, 0.75,
    [{ t: a, o: { fontSize: 15 } }, { t: b, o: { fontSize: 9.5, bold: false } }], i === 2 ? H.accent2 : H.dk2));
  frame(s, 6.7, FY, 2.8, FH1, "Limitation · Next");
  s.addText(lines([
    { t: "Limitation", o: { bold: true, color: H.accent5, fontSize: 13 } },
    { t: "전압 MAE 0.34 V" },
    { t: "고온 MD → 300 K 외삽", o: { paraSpaceAfter: 18 } },
    { t: "Next", o: { bold: true, color: H.accent1, fontSize: 13 } },
    { t: "DFT · NEB로 재확인" },
    { t: "Nano 입자 + carbon 코팅" }], { fontSize: 11.5, color: C.text1 }),
  { x: 6.8, y: 1.5, w: 2.6, h: 2.7, align: "center", valign: "middle", margin: 0, isTextBox: true });
  s.addText("github.com/mr-yyyy/na-anode-screening", { x: 6.75, y: 4.35, w: 2.7, h: 0.3, fontSize: 8.5, color: "7F7F7F", align: "center", margin: 0, isTextBox: true });
  bullets(s, [`석출·부피 팽창 위험이 없는 ESS 음극 — 에너지는 hard carbon의 ${Math.round(F.E_vs_HC * 100)} %`]);
  s.addNotes("[50초] 다섯 조건을 모두 통과한 음극은 anatase TiO2 하나입니다. Ti 두 개당 Na 하나가 들어가 NaTi2O4가 되고, 평균 0.89 V, 168 mAh/g, 부피 변화 20 %, 활성화 에너지 0.49 eV입니다. 에너지는 hard carbon의 63 %지만 석출과 부피 팽창 위험이 없어 ESS 음극에 적합합니다. 한계는 전압 오차 0.34 V와 고온 MD 외삽이므로 DFT와 NEB로 재확인하고, 느린 확산은 나노 입자와 탄소 코팅으로 보완하겠습니다. 코드는 GitHub에 공개했습니다. 감사합니다.");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written", OUT);
})();
