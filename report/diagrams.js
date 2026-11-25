// Draws the UML diagrams as SVG and renders PNGs into ../uml/
//   node diagrams.js
// Hand-placed layout so every diagram stays legible at report size.
const fs = require("fs");
const path = require("path");
const { Resvg } = require("@resvg/resvg-js");

const OUT = path.join(__dirname, "..", "uml");
fs.mkdirSync(OUT, { recursive: true });

const INK = "#1f2933", NAVY = "#1A3A56", TEAL = "#1F6F8B", FILL = "#EAF2F5", NOTE = "#FFF8DC";
const FONT = "Arial";
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

// ---------- primitives ----------
function text(x, y, s, o = {}) {
  const lines = Array.isArray(s) ? s : String(s).split("\n");
  const size = o.size || 14, lh = size * 1.25;
  const anchor = o.anchor || "middle";
  const y0 = o.top ? y + size : y - ((lines.length - 1) * lh) / 2 + size * 0.35;
  return lines.map((l, i) =>
    `<text x="${x}" y="${y0 + i * lh}" font-family="${FONT}" font-size="${size}" text-anchor="${anchor}"` +
    `${o.bold ? ' font-weight="bold"' : ""}${o.italic ? ' font-style="italic"' : ""}${o.underline ? ' text-decoration="underline"' : ""}` +
    ` fill="${o.color || INK}">${esc(l)}</text>`).join("");
}
const line = (x1, y1, x2, y2, o = {}) =>
  `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${o.color || INK}" stroke-width="${o.w || 1.5}"${o.dash ? ' stroke-dasharray="7,5"' : ""}/>`;
const poly = (pts, o = {}) =>
  `<polyline points="${pts.map((p) => p.join(",")).join(" ")}" fill="none" stroke="${o.color || INK}" stroke-width="${o.w || 1.5}"${o.dash ? ' stroke-dasharray="7,5"' : ""}/>`;

// arrow head at (x2,y2) coming from (x1,y1). kind: open | filled | triangle | diamond
function head(x1, y1, x2, y2, kind = "open") {
  const a = Math.atan2(y2 - y1, x2 - x1), L = kind === "diamond" ? 16 : 13, W = kind === "diamond" ? 0.45 : 0.42;
  const p = (ang, len) => [x2 - len * Math.cos(a + ang), y2 - len * Math.sin(a + ang)];
  const l = p(W, L), r = p(-W, L);
  if (kind === "open") return poly([l, [x2, y2], r]);
  if (kind === "filled") return `<polygon points="${[l, [x2, y2], r].map((q) => q.join(",")).join(" ")}" fill="${INK}"/>`;
  if (kind === "triangle") return `<polygon points="${[l, [x2, y2], r].map((q) => q.join(",")).join(" ")}" fill="white" stroke="${INK}" stroke-width="1.5"/>`;
  if (kind === "diamond") { // filled diamond at (x2,y2) end (composition)
    const back = [x2 - 2 * 10 * Math.cos(a), y2 - 2 * 10 * Math.sin(a)];
    const side = (s) => [x2 - 10 * Math.cos(a) + s * 6 * Math.sin(a), y2 - 10 * Math.sin(a) - s * 6 * Math.cos(a)];
    return `<polygon points="${[[x2, y2], side(1), back, side(-1)].map((q) => q.join(",")).join(" ")}" fill="${INK}"/>`;
  }
}
// orthogonal/poly path with arrow on the last segment
function arrow(pts, o = {}) {
  const [a, b] = [pts[pts.length - 2], pts[pts.length - 1]];
  return poly(pts, o) + head(a[0], a[1], b[0], b[1], o.head || "filled");
}
function actor(x, y, label) { // y = head centre
  return `<circle cx="${x}" cy="${y}" r="13" fill="white" stroke="${INK}" stroke-width="1.8"/>` +
    line(x, y + 13, x, y + 50, { w: 1.8 }) + line(x - 24, y + 27, x + 24, y + 27, { w: 1.8 }) +
    line(x, y + 50, x - 20, y + 80, { w: 1.8 }) + line(x, y + 50, x + 20, y + 80, { w: 1.8 }) +
    text(x, y + 100, label, { bold: true });
}
const ellipse = (cx, cy, label, rx = 92, ry = 30) =>
  `<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="${FILL}" stroke="${NAVY}" stroke-width="1.6"/>` + text(cx, cy, label, { size: 13.5 });
const box = (x, y, w, h, o = {}) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${o.r ?? 0}" fill="${o.fill || "white"}" stroke="${o.stroke || INK}" stroke-width="${o.sw || 1.5}"${o.dash ? ' stroke-dasharray="6,4"' : ""}/>`;
const svg = (w, h, body) =>
  `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><rect width="${w}" height="${h}" fill="white"/>${body}</svg>`;

function save(name, w, h, body) {
  const s = svg(w, h, body);
  fs.writeFileSync(path.join(OUT, name + ".svg"), s);
  const png = new Resvg(s, { fitTo: { mode: "zoom", value: 2 }, font: { loadSystemFonts: true, defaultFontFamily: FONT } }).render().asPng();
  fs.writeFileSync(path.join(OUT, name + ".png"), png);
  console.log("wrote", name);
}

// =====================================================================
// 1. USE CASE DIAGRAM
// =====================================================================
(function useCase() {
  let b = "";
  const W = 1120, H = 800;
  b += box(230, 40, 690, 660, { r: 10, stroke: NAVY, sw: 2 });
  b += text(575, 66, "CampusFind", { bold: true, size: 17, color: NAVY });

  const A = 370, B = 565, C = 810; // column centres
  const uc = {
    login: [A, 130, "Register / log in"], report: [A, 230, "Report found item"], search: [A, 330, "Search items"],
    claim: [A, 450, "Claim item"], dash: [A, 570, "View my dashboard"],
    confirm: [C, 130, "Confirm item\nreceived"], review: [C, 250, "Review claim"], verify: [B, 250, "Verify private\ndetail"],
    collect: [C, 370, "Record collection"], checkid: [B, 370, "Check campus ID"],
    expire: [C, 490, "Expire unclaimed\nitems"], officer: [C, 610, "Create officer\naccount"],
  };
  const rx = (k) => (k === "verify" || k === "checkid" ? 80 : 90);

  // actors
  const M = [100, 290], O = [1040, 270], T = [1040, 470];
  b += actor(M[0], M[1], "Member");
  b += actor(O[0], O[1], "Officer");
  b += actor(T[0], T[1], "System clock");
  b += text(T[0], T[1] + 118, "«timer»", { size: 12, italic: true, color: "#555" });

  // associations (drawn before ellipses so they tuck underneath)
  for (const k of ["login", "report", "search", "claim", "dash"]) b += line(M[0] + 26, M[1] + 30, uc[k][0] - 90, uc[k][1]);
  for (const k of ["confirm", "review", "collect", "officer"]) b += line(O[0] - 26, O[1] + 30, uc[k][0] + 90, uc[k][1]);
  b += line(T[0] - 26, T[1] + 30, uc.expire[0] + 90, uc.expire[1]);

  // include / extend
  b += arrow([[C - 90, 250], [B + 80, 250]], { dash: true, head: "open" });
  b += text((C - 90 + B + 80) / 2, 228, "«include»", { size: 12 });
  b += arrow([[C - 90, 370], [B + 80, 370]], { dash: true, head: "open" });
  b += text((C - 90 + B + 80) / 2, 348, "«include»", { size: 12 });
  b += arrow([[A, 420], [A, 360]], { dash: true, head: "open" });
  b += text(A + 40, 392, "«extend»", { size: 12, anchor: "start" });

  for (const k in uc) b += ellipse(uc[k][0], uc[k][1], uc[k][2], rx(k));

  // generalisation Officer -> Member, routed under the system boundary
  b += arrow([[O[0] + 30, O[1] + 96], [1100, O[1] + 96], [1100, 740], [M[0], 740], [M[0], M[1] + 112]], { head: "triangle" });
  b += text(575, 760, "An Officer is a Member with extra rights (generalisation)", { size: 12, italic: true, color: "#555" });
  save("1_use_case", W, H, b);
})();

// =====================================================================
// 2. ACTIVITY DIAGRAM — Claim an item and collect it
// =====================================================================
(function activity() {
  let b = "";
  const W = 1020, H = 1190;
  const lanes = [["Member", 10, 340], ["CampusFind system", 340, 670], ["Officer", 670, 1010]];
  for (const [name, x1, x2] of lanes) {
    b += box(x1, 10, x2 - x1, H - 20, { stroke: "#9aa5b1", sw: 1.2 });
    b += `<rect x="${x1}" y="10" width="${x2 - x1}" height="40" fill="${NAVY}"/>` + text((x1 + x2) / 2, 30, name, { bold: true, color: "white" });
  }
  const M = 175, S = 505, O = 840;
  const act = (cx, cy, label, w = 250, h = 52) =>
    box(cx - w / 2, cy - h / 2, w, h, { r: 14, fill: FILL, stroke: NAVY }) + text(cx, cy, label, { size: 13 });
  const dec = (cx, cy, label, pos = {}) =>
    `<polygon points="${cx},${cy - 30} ${cx + 30},${cy} ${cx},${cy + 30} ${cx - 30},${cy}" fill="white" stroke="${NAVY}" stroke-width="1.6"/>` +
    text(pos.x ?? cx + 38, pos.y ?? cy - 34, label, { size: 12.5, anchor: pos.anchor || "start", italic: true });
  const start = (cx, cy) => `<circle cx="${cx}" cy="${cy}" r="12" fill="${INK}"/>`;
  const end = (cx, cy) => `<circle cx="${cx}" cy="${cy}" r="14" fill="white" stroke="${INK}" stroke-width="1.6"/><circle cx="${cx}" cy="${cy}" r="8" fill="${INK}"/>`;
  const guard = (x, y, s, anchor = "middle") => text(x, y, s, { size: 12.5, anchor, color: TEAL, bold: true });

  // flow
  b += start(M, 80);
  b += arrow([[M, 92], [M, 124]]);
  b += act(M, 150, "Search and open an\nAvailable item");
  b += arrow([[M, 176], [M, 214]]);
  b += act(M, 240, "Submit claim with own\ndescription of hidden detail");
  b += arrow([[M + 125, 240], [S, 240], [S, 300]]);
  b += dec(S, 330, "Business rules\nBR2–BR4 satisfied?", 0);
  b += arrow([[S - 30, 330], [M + 125, 330]]);
  b += guard(S - 90, 320, "[no]");
  b += act(M, 330, "See error message;\nno claim is stored", 250, 52);
  b += arrow([[M, 356], [M, 396]]);
  b += end(M, 410);

  b += arrow([[S, 360], [S, 404]]);
  b += guard(S + 8, 384, "[yes]", "start");
  b += act(S, 430, "Create Pending claim;\nitem → Claim pending", 250, 52);
  b += arrow([[S + 125, 430], [O - 125, 430]]);
  b += act(O, 430, "Compare claim with the\nitem's private detail", 250, 52);
  b += arrow([[O, 456], [O, 500]]);
  b += dec(O, 530, "Details match?", 0);
  b += arrow([[O - 30, 530], [S + 135, 530]]);
  b += guard(O - 70, 520, "[no]");
  b += act(S, 530, "Reject with reason;\nitem → Available if no\nother Pending claims", 270, 66);
  b += arrow([[S, 563], [S, 600]]);
  b += end(S, 614);

  b += arrow([[O, 560], [O, 640]]);
  b += guard(O + 8, 595, "[yes]", "start");
  b += act(O, 666, "Approve claim", 220, 46);
  b += arrow([[O, 689], [O, 740], [S + 135, 740]]);
  b += act(S, 740, "Claim → Approved; other\nPending claims auto-rejected\n(BR1); item → Awaiting pickup", 270, 70);
  b += arrow([[S, 775], [S, 830]]);
  b += dec(S, 860, "Claimant comes within\n7 days? (BR6)", { x: S - 40, y: 835, anchor: "end" });
  // yes -> officer checks ID
  b += arrow([[S + 30, 860], [O - 30, 860]]);
  b += guard((S + O) / 2, 880, "[yes]");
  b += dec(O, 860, "Valid campus ID\nof claimant?", { x: O - 40, y: 912, anchor: "end" });
  // no ID -> loop back to waiting
  b += poly([[O + 30, 860], [975, 860], [975, 805]]) + arrow([[975, 805], [S + 4, 805]], { head: "open" });
  b += guard(980, 880, "[no: refuse,", "end");
  b += guard(980, 896, "wait]", "end");
  // lapse
  b += arrow([[S, 890], [S, 940]]);
  b += guard(S + 8, 915, "[no]", "start");
  b += act(S, 966, "Approval lapses: claim →\nLapsed, item → Available", 270, 52);
  b += arrow([[S, 992], [S, 1026]]);
  b += end(S, 1040);
  // collected
  b += arrow([[O, 890], [O, 950]]);
  b += guard(O + 8, 920, "[yes]", "start");
  b += act(O, 976, "Hand item over", 220, 46);
  b += arrow([[O, 999], [O, 1100], [S + 135, 1100]]);
  b += act(S, 1100, "Record collection: item →\nCollected; store date & officer", 270, 56);
  b += arrow([[S - 135, 1100], [M + 20, 1100]]);
  b += end(M, 1100);
  b += text(M, 1130, "Item returned", { size: 12, italic: true, color: "#555" });
  save("2_activity_claim", W, H, b);
})();

// =====================================================================
// 3. CLASS DIAGRAM
// =====================================================================
(function classDiagram() {
  let b = "";
  const W = 1240, H = 880;
  function cls(x, y, w, name, attrs, ops = [], stereo) {
    const lh = 18, pad = 8;
    const headH = stereo ? 46 : 30;
    const aH = attrs.length * lh + pad * 2;
    const oH = ops.length ? ops.length * lh + pad * 2 : 0;
    const h = headH + aH + oH;
    let s = box(x, y, w, h, { fill: "white", stroke: NAVY, sw: 1.8 });
    s += `<rect x="${x}" y="${y}" width="${w}" height="${headH}" fill="${FILL}" stroke="${NAVY}" stroke-width="1.8"/>`;
    if (stereo) s += text(x + w / 2, y + 15, stereo, { size: 12, italic: true });
    s += text(x + w / 2, y + headH - 15, name, { bold: true, size: 15 });
    attrs.forEach((a, i) => (s += text(x + 10, y + headH + pad + i * lh, a, { size: 13, anchor: "start", top: true })));
    if (ops.length) {
      s += line(x, y + headH + aH, x + w, y + headH + aH, { color: NAVY });
      ops.forEach((o, i) => (s += text(x + 10, y + headH + aH + pad + i * lh, o, { size: 13, anchor: "start", top: true })));
    }
    return { x, y, w, h, svg: s };
  }
  const user = cls(40, 50, 300, "User",
    ["- id : int", "- email : str  {unique}", "- name : str", "- passwordHash : str", "- role : Role"],
    ["+ checkPassword(pw) : bool", "+ isOfficer() : bool"]);
  const item = cls(500, 50, 320, "Item",
    ["- id : int", "- title : str", "- category : Category", "- description : str", "- locationFound : str",
      "- dateFound : date  {≤ today}", "- privateDetail : str  {officers only}", "- photoPath : str [0..1]",
      "- status : ItemStatus", "- availableSince : datetime"],
    ["+ isClaimable() : bool", "+ changeStatus(to, by, note)"]);
  const claim = cls(40, 400, 300, "Claim",
    ["- id : int", "- description : str  {≥ 10 chars}", "- status : ClaimStatus", "- createdAt : datetime",
      "- decidedAt : datetime [0..1]", "- reason : str [0..1]", "- collectedAt : datetime [0..1]"],
    ["+ isOpen() : bool"]);
  const event = cls(500, 430, 320, "ItemEvent",
    ["- id : int", "- timestamp : datetime", "- fromStatus : ItemStatus", "- toStatus : ItemStatus", "- note : str"]);
  const svc = cls(500, 640, 340, "ClaimService", [],
    ["+ submitClaim(member, item, text) : Claim", "+ approve(officer, claim)", "+ reject(officer, claim, reason)",
      "+ recordCollection(officer, claim)", "+ expireOldItems(today) : int", "+ lapseUncollected(today) : int"], "«service»");
  const enums = [
    cls(930, 50, 270, "ItemStatus", ["REPORTED", "AVAILABLE", "CLAIM_PENDING", "AWAITING_PICKUP", "COLLECTED", "EXPIRED"], [], "«enumeration»"),
    cls(930, 300, 130, "ClaimStatus", ["PENDING", "APPROVED", "REJECTED", "LAPSED"], [], "«enumeration»"),
    cls(1075, 300, 125, "Role", ["MEMBER", "OFFICER"], [], "«enumeration»"),
  ];
  const mult = (x, y, s, anchor = "start") => text(x, y, s, { size: 13, anchor, color: TEAL, bold: true });
  const lbl = (x, y, s, anchor = "middle") => text(x, y, s, { size: 13, anchor, italic: true });
  const uB = user.y + user.h, cT = claim.y, cB = claim.y + claim.h, iB = item.y + item.h;

  b += line(340, 120, 500, 120);
  b += mult(348, 110, "1") + mult(492, 110, "0..*", "end") + lbl(420, 138, "reports ▶");
  b += line(110, uB, 110, cT);
  b += mult(116, uB + 18, "1") + mult(116, cT - 8, "0..*") + lbl(104, (uB + cT) / 2 + 4, "submits ▼", "end");
  b += line(270, uB, 270, cT);
  b += mult(276, uB + 18, "0..1") + mult(276, cT - 8, "0..*") + lbl(264, (uB + cT) / 2 + 4, "decides ▼", "end");
  b += text(278, (uB + cT) / 2 + 22, "{Officer only}", { size: 11.5, italic: true, color: "#555", anchor: "start" });
  b += poly([[340, 460], [420, 460], [420, 300], [500, 300]]) + head(420, 300, 500, 300, "diamond");
  b += mult(472, 292, "1", "end") + mult(348, 452, "0..*") + lbl(428, 390, "has", "start");
  b += line(660, event.y, 660, iB) + head(660, event.y, 660, iB, "diamond");
  b += mult(668, iB + 24, "1") + mult(668, event.y - 8, "0..*") + lbl(652, (iB + event.y) / 2 + 8, "history", "end");
  b += poly([[820, 490], [870, 490], [870, 22], [190, 22], [190, 50]]);
  b += mult(828, 482, "0..*") + mult(196, 42, "0..1") + lbl(530, 16, "◀ performed by");
  b += arrow([[500, 720], [200, 720], [200, cB]], { dash: true, head: "open" });
  b += text(208, 712, "«use»", { size: 12, anchor: "start" });
  b += arrow([[840, 700], [890, 700], [890, 240], [820, 240]], { dash: true, head: "open" });
  b += text(896, 470, "«use»", { size: 12, anchor: "start" });

  for (const c of [user, item, claim, event, svc, ...enums]) b += c.svg;
  b += text(W / 2, H - 14, "Enumerations are used as attribute types. Category (Electronics, Wallet/Card, Keys, Clothing, Bag, Book, Other) is omitted for space.",
    { size: 12, italic: true, color: "#555" });
  save("3_class", W, H, b);
})();

// =====================================================================
// 4. SEQUENCE DIAGRAM — Officer approves a claim
// =====================================================================
(function sequence() {
  let b = "";
  const W = 1220;
  const parts = [["Officer", 70, true], [":Browser", 260], [":ClaimRoutes", 480], [":ClaimService", 720], [":Database", 1080]];
  const X = Object.fromEntries(parts.map(([n, x]) => [n, x]));
  let y = 160;
  const msgs = [];
  const msg = (from, to, label, o = {}) => msgs.push({ from, to, label, y: (y += o.gap || 42), ...o });
  const frames = [];

  msg("Officer", ":Browser", "1: click “Approve” on claim #c");
  msg(":Browser", ":ClaimRoutes", "2: POST /officer/claims/c/approve");
  msg(":ClaimRoutes", ":ClaimRoutes", "3: require role = OFFICER", { self: true });
  y += 18;
  const alt1 = y; frames.push({ y1: alt1, x1: 225, x2: 1190, label: "alt", guards: [["[role ≠ OFFICER]", alt1]] });
  msg(":ClaimRoutes", ":Browser", "403 Forbidden", { ret: true, gap: 46 });
  y += 20; const alt1else = y; frames[0].guards.push(["[else]", alt1else]);
  msg(":ClaimRoutes", ":ClaimService", "4: approve(officer, c)", { gap: 46 });
  msg(":ClaimService", ":Database", "5: load claim c and its item");
  msg(":Database", ":ClaimService", "claim, item", { ret: true });
  y += 18;
  const alt2 = y; frames.push({ y1: alt2, x1: 240, x2: 1175, label: "alt", guards: [["[claim not PENDING]", alt2]] });
  msg(":ClaimService", ":ClaimRoutes", "BusinessRuleError", { ret: true, gap: 46 });
  msg(":ClaimRoutes", ":Browser", "show error message", { ret: true });
  y += 20; frames[1].guards.push(["[else]", y]);
  msg(":ClaimService", ":Database", "6: claim.status = APPROVED", { gap: 46 });
  msg(":ClaimService", ":Database", "7: other PENDING claims of item → REJECTED (BR1)");
  msg(":ClaimService", ":Database", "8: item.status = AWAITING_PICKUP; add ItemEvent");
  msg(":ClaimService", ":Database", "9: commit transaction");
  msg(":ClaimService", ":ClaimRoutes", "ok", { ret: true });
  msg(":ClaimRoutes", ":Browser", "302 redirect + “Claim approved”", { ret: true });
  y += 24; frames[1].y2 = y;
  y += 14; frames[0].y2 = y;
  msg(":Browser", "Officer", "updated pending-claims list", { ret: true, gap: 40 });
  const H = y + 70;

  // lifelines
  for (const [n, x, isActor] of parts) {
    if (isActor) b += actor(x, 40, "Officer");
    else b += box(x - 80, 50, 160, 44, { fill: FILL, stroke: NAVY, sw: 1.8 }) + text(x, 72, n, { bold: true, underline: true });
    b += line(x, isActor ? 150 : 94, x, H - 20, { dash: true, color: "#7b8794", w: 1.2 });
  }
  // activation bars
  const act = (x, y1, y2) => `<rect x="${x - 7}" y="${y1}" width="14" height="${y2 - y1}" fill="${FILL}" stroke="${NAVY}" stroke-width="1.3"/>`;
  b += act(X[":ClaimRoutes"], msgs[1].y, frames[0].y2 - 6);
  b += act(X[":ClaimService"], msgs[4].y, msgs[13].y);
  // frames
  for (const f of frames) {
    b += box(f.x1, f.y1, f.x2 - f.x1, f.y2 - f.y1, { stroke: TEAL, sw: 1.4 });
    b += `<polygon points="${f.x1},${f.y1} ${f.x1 + 46},${f.y1} ${f.x1 + 46},${f.y1 + 14} ${f.x1 + 38},${f.y1 + 22} ${f.x1},${f.y1 + 22}" fill="${FILL}" stroke="${TEAL}" stroke-width="1.4"/>`;
    b += text(f.x1 + 20, f.y1 + 11, f.label, { bold: true, size: 13 });
    f.guards.forEach(([g, gy], i) => {
      if (i > 0) b += line(f.x1, gy, f.x2, gy, { dash: true, color: TEAL, w: 1.2 });
      b += text(f.x1 + 54, gy + 15, g, { size: 12.5, anchor: "start", bold: true, color: TEAL });
    });
  }
  // messages
  for (const m of msgs) {
    const x1 = X[m.from], x2 = X[m.to];
    if (m.self) {
      b += arrow([[x1 + 7, m.y - 6], [x1 + 50, m.y - 6], [x1 + 50, m.y + 12], [x1 + 7, m.y + 12]]);
      b += text(x1 + 58, m.y + 3, m.label, { size: 13, anchor: "start" });
      continue;
    }
    const dir = Math.sign(x2 - x1), s = x1 + dir * 7, e = x2 - dir * 7;
    b += line(s, m.y, e, m.y, { dash: m.ret });
    b += head(s, m.y, e, m.y, m.ret ? "open" : "filled");
    b += text((s + e) / 2, m.y - 8, m.label, { size: 13 });
  }
  save("4_sequence_approve", W, H, b);
})();

// =====================================================================
// 5. ARCHITECTURE — layered monolith
// =====================================================================
(function architecture() {
  let b = "";
  const W = 1100, H = 860;
  const comp = (x, y, w, h, title, sub, o = {}) =>
    box(x, y, w, h, { r: 8, fill: o.fill || "white", stroke: o.stroke || NAVY, sw: 1.6, dash: o.dash }) +
    text(x + w / 2, y + (sub ? h / 2 - 10 : h / 2), title, { bold: true, size: 14 }) +
    (sub ? text(x + w / 2, y + h / 2 + 12, sub, { size: 12, color: "#444" }) : "");
  const layer = (y, h, name) =>
    box(160, y, 640, h, { r: 6, fill: "#F6FAFB", stroke: "#9aa5b1", sw: 1.2 }) +
    text(176, y + 18, name, { size: 12.5, bold: true, anchor: "start", color: TEAL });

  // clients
  b += comp(190, 30, 260, 60, "Member's web browser", "HTML pages + forms", { fill: FILL });
  b += comp(510, 30, 260, 60, "Officer's web browser", "HTML pages + forms", { fill: FILL });
  b += text(480, 116, "HTTP (GET / POST, session cookie)", { size: 12, italic: true });
  b += arrow([[320, 90], [320, 150]]) + arrow([[640, 90], [640, 150]]);

  // app container
  b += box(140, 150, 680, 560, { r: 10, stroke: NAVY, sw: 2 });
  b += text(480, 172, "CampusFind — one Flask application (Python)", { bold: true, size: 15, color: NAVY });

  b += layer(190, 150, "PRESENTATION LAYER");
  ["auth", "items", "claims", "officer"].forEach((n, i) => (b += comp(185 + i * 152, 220, 138, 54, n, "routes (blueprint)")));
  b += comp(185, 284, 594, 42, "Jinja2 templates  ·  input validation  ·  role check (@officer_required)", "");

  b += arrow([[480, 340], [480, 370]]);
  b += layer(370, 130, "BUSINESS LAYER");
  b += comp(185, 400, 285, 84, "ClaimService", "claim rules BR1–BR4, BR6–BR7");
  b += comp(494, 400, 285, 84, "ItemService", "report, search, expiry BR5, BR8");

  b += arrow([[480, 500], [480, 530]]);
  b += layer(530, 160, "DATA ACCESS LAYER");
  b += comp(185, 560, 594, 54, "SQLAlchemy models", "User · Item · Claim · ItemEvent (+ status state machine)");
  b += comp(185, 626, 594, 48, "Database session / transactions", "");

  // storage
  b += arrow([[400, 710], [400, 760]]) + arrow([[640, 710], [640, 760]]);
  const cyl = (cx, y, w, h, title, sub) =>
    `<path d="M${cx - w / 2},${y + 12} v${h - 24} a${w / 2},12 0 0,0 ${w},0 v${-(h - 24)}" fill="${FILL}" stroke="${NAVY}" stroke-width="1.6"/>` +
    `<ellipse cx="${cx}" cy="${y + 12}" rx="${w / 2}" ry="12" fill="${FILL}" stroke="${NAVY}" stroke-width="1.6"/>` +
    text(cx, y + h / 2 + 2, title, { bold: true, size: 14 }) + text(cx, y + h / 2 + 22, sub, { size: 12, color: "#444" });
  b += cyl(400, 760, 220, 84, "SQLite database", "campusfind.db");
  b += comp(540, 770, 200, 64, "uploads/ folder", "item photos (files)", { fill: FILL });

  // scheduler + external
  b += box(870, 400, 200, 84, { r: 8, fill: NOTE, stroke: NAVY, sw: 1.6 }) + text(970, 422, "Maintenance job", { bold: true, size: 14 }) +
    text(970, 452, "“flask maintenance”\nCLI, run daily (cron)", { size: 12, color: "#444" });
  b += arrow([[870, 442], [779 + 2, 442]], { dash: true, head: "open" });
  b += text(900, 520, "plays the «timer»", { size: 12, italic: true, anchor: "start", color: "#555" });
  b += text(900, 536, "actor: expiry and", { size: 12, italic: true, anchor: "start", color: "#555" });
  b += text(900, 552, "lapse rules", { size: 12, italic: true, anchor: "start", color: "#555" });
  b += comp(870, 590, 200, 84, "E-mail service", "not in v1 (future change)", { dash: true, stroke: "#9aa5b1" });
  b += text(20, 160, "Dependencies only", { size: 12, italic: true, anchor: "start", color: "#555" });
  b += text(20, 176, "point downwards:", { size: 12, italic: true, anchor: "start", color: "#555" });
  b += text(20, 192, "each layer uses", { size: 12, italic: true, anchor: "start", color: "#555" });
  b += text(20, 208, "only the one below.", { size: 12, italic: true, anchor: "start", color: "#555" });
  save("5_architecture", W, H, b);
})();
