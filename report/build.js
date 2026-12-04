// Builds the Lost'n'Found project report: node build.js -> LostAndFound_Report.docx
const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell,
  WidthType, ShadingType, AlignmentType, LevelFormat, PageBreak, TableOfContents,
  Footer, PageNumber, BorderStyle, ImageRun,
} = require("docx");
const path = require("path");

const NAVY = "1A3A56";
const LIGHT = "EAF2F5";
const TABLE_W = 9026; // A4 width minus 1" margins, in DXA

// ---------- helpers ----------
const p = (text, opts = {}) =>
  new Paragraph({ spacing: { after: 120 }, ...opts, children: runs(text) });

// "**bold** normal" -> TextRuns
function runs(text) {
  return String(text).split(/(\*\*[^*]+\*\*)/).filter(Boolean).map((s) =>
    s.startsWith("**") ? new TextRun({ text: s.slice(2, -2), bold: true }) : new TextRun(s));
}
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: [new TextRun(t)] });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const h3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(t)] });
const bullet = (t, level = 0) => new Paragraph({ numbering: { reference: "bullets", level }, spacing: { after: 60 }, children: runs(t) });
const bullets = (arr) => arr.map((t) => bullet(t));
const todo = (t) => new Paragraph({
  spacing: { after: 120 },
  shading: { type: ShadingType.CLEAR, fill: "FFF4CC" },
  children: [new TextRun({ text: "TEAM TO COMPLETE: ", bold: true, color: "8A6100" }), new TextRun({ text: t, color: "8A6100" })],
});

function table(headers, rows, weights) {
  const total = weights.reduce((a, b) => a + b, 0);
  const widths = weights.map((w) => Math.floor((w / total) * TABLE_W));
  widths[widths.length - 1] += TABLE_W - widths.reduce((a, b) => a + b, 0);
  const cell = (text, i, header, shade) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA },
    shading: header ? { type: ShadingType.CLEAR, fill: NAVY } : shade ? { type: ShadingType.CLEAR, fill: LIGHT } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({ children: header ? [new TextRun({ text, bold: true, color: "FFFFFF" })] : runs(text) })],
  });
  return new Table({
    width: { size: TABLE_W, type: WidthType.DXA },
    columnWidths: widths,
    rows: [
      new TableRow({ tableHeader: true, children: headers.map((h, i) => cell(h, i, true)) }),
      ...rows.map((r, ri) => new TableRow({ children: r.map((c, i) => cell(c, i, false, ri % 2 === 1)) })),
    ],
  });
}
const gap = () => new Paragraph({ spacing: { after: 120 }, children: [] });

// ---------- content ----------
const titlePage = [
  new Paragraph({ spacing: { before: 2400, after: 240 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "CampusFind", bold: true, size: 64, color: NAVY })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 600 },
    children: [new TextRun({ text: "A Campus Lost-and-Found Portal", size: 32, color: "555555" })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 },
    children: [new TextRun({ text: "Software Engineering — Semester Team Project Report", size: 26 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 1200 },
    children: [new TextRun({ text: "CSE305 · Fall 2026 (3rd semester)", size: 24, color: "777777" })] }),
  ...["Rojhat İsmet Kayık — 250113011124", "Mehmet Emre Altıntaş — 250113011128", "AIBIBULA XIALIPAER — 230101011031"].map((t) =>
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [new TextRun({ text: t, size: 24 })] })),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 600 },
    children: [new TextRun({ text: "Instructor: Umay Gülfem Elgün Çiftçioğlu  ·  Presentation: 3 December 2026", size: 22, color: "777777" })] }),
];

const toc = [
  new Paragraph({ children: [new PageBreak()] }),
  new Paragraph({ spacing: { after: 200 }, children: [new TextRun({ text: "Contents", bold: true, size: 32, color: NAVY })] }),
  new TableOfContents("Contents", { hyperlink: true, headingStyleRange: "1-2" }),
  p("(Right-click the table above in Word and choose “Update Field” to refresh page numbers.)", {}),
];

// ===== 1. Problem, idea and scope =====
const s1 = [
  h1("1. Problem, Idea and Scope"),
  h2("1.1 The real-world problem"),
  p("On our campus, lost property is handled informally. A student who finds a wallet, phone, ID card or water bottle either hands it to the nearest security desk, leaves it at a faculty secretary, or posts a photo in a class WhatsApp group. Each security desk keeps its own paper logbook. As a result:"),
  ...bullets([
    "**Owners do not know where to look.** An item may be held at any of several desks, and there is no single searchable record.",
    "**Ownership is hard to verify.** Staff often hand items back to whoever describes them roughly correctly, so false claims are possible, especially for valuable items such as phones and headphones.",
    "**There is no audit trail.** When an owner later asks “who collected my laptop?”, a paper logbook rarely answers that reliably.",
    "**Unclaimed items pile up.** Without dates and a retention rule, the storage cupboard fills with items that nobody will collect.",
  ]),
  p("We checked this by talking to 12 people on campus (Section 2.2). The item they mentioned most often was the student ID card, and it is lost mostly in the cafeteria, the dormitories and the classrooms. These are exactly the places where nobody is responsible for keeping found items."),

  h2("1.2 Intended users"),
  ...bullets([
    "**Campus members** — students and staff who lose or find items.",
    "**Lost-and-Found Officers** — security or student-affairs staff who store found items, check claims and hand items over.",
  ]),

  h2("1.3 Motivation and objectives"),
  p("CampusFind is a web portal that gives the campus one shared, searchable register of found items and a controlled process for returning them to their real owners. Its objectives are:"),
  table(["ID", "Objective", "How we will know it is met"], [
    ["O1", "Make it fast for an owner to find out whether their item has been handed in.", "A member can search by category, date and location and see matching items in under 1 second."],
    ["O2", "Return items only to their genuine owner.", "Every hand-over requires an officer-approved claim that answered a private verification question."],
    ["O3", "Keep a complete history of each item.", "For every collected item the system records who found it, who claimed it, which officer approved it and when it was collected."],
    ["O4", "Keep storage under control.", "Items unclaimed after the retention period are flagged automatically for disposal or donation."],
  ], [1, 5, 6]),
  gap(),
  p("The software is useful because it replaces several disconnected logbooks and chat groups with one source of truth, and because it moves the ownership check from “sounds about right” to a recorded, rule-based decision."),

  h2("1.4 Scope of the first version"),
  h3("Included (version 1)"),
  ...bullets([
    "Account registration and login with two roles: Member and Officer.",
    "Reporting a found item (title, category, description, location found, date found, optional photo) and handing it in to the office.",
    "Public search and filtering of found items. Each item has a private identifying detail that is never shown publicly.",
    "Submitting a claim on a found item, including an answer to the item’s verification question.",
    "Officer review of claims: approve or reject, with a reason.",
    "Recording the physical collection of an item (hand-over), which closes the item.",
    "Automatic expiry of items that stay unclaimed past the retention period.",
    "A personal dashboard showing a member’s reported items and the status of their claims.",
  ]),
  h3("Explicitly outside the scope"),
  ...bullets([
    "Email, SMS or push notifications. Status changes are visible in the dashboard only.",
    "Integration with the university single sign-on or student information system.",
    "Automatic image matching or AI-based suggestions.",
    "Mobile apps. The portal is a responsive web application only.",
    "Several physical offices or campuses. Version 1 assumes one central office.",
    "Shipping items to owners or handling any payments.",
  ]),

  h2("1.5 Assumptions and constraints"),
  h3("Assumptions"),
  ...bullets([
    "Every user has a campus e-mail address, which is used as the login name.",
    "Found items are physically delivered to one Lost-and-Found office, where an officer registers or confirms them.",
    "Owners can show a student or staff ID card when collecting an item.",
    "Officer accounts are created by an existing officer and cannot be self-registered.",
  ]),
  h3("Constraints"),
  ...bullets([
    "A team of three students, one semester, with no budget, so only free and open-source tools are used.",
    "It must run on a normal laptop for the live demonstration, without internet access if necessary.",
    "Python 3 with the Flask framework and an SQLite database, chosen for simplicity and for team familiarity (justified in Section 5).",
  ]),
];

// ===== 2. Requirements engineering =====
const s2 = [
  h1("2. Requirements Engineering"),
  h2("2.1 Stakeholders and user roles"),
  table(["Stakeholder", "Interest in the system", "Role in system?"], [
    ["Students and staff (owners)", "Recover lost items quickly; privacy of their details.", "Yes — Member"],
    ["Students and staff (finders)", "Hand in an item easily and know it reached its owner.", "Yes — Member"],
    ["Lost-and-Found Officer", "Fewer disputes, an organised storage room, a clear record of every hand-over.", "Yes — Officer"],
    ["Campus Security management", "Accountability and fewer complaints about lost valuables.", "No (reads reports)"],
    ["University IT department", "Hosts the system; cares about security and maintenance.", "No"],
    ["Course instructor", "Assesses the engineering process.", "No"],
  ], [3, 6, 2]),
  gap(),
  p("**Member** — any registered student or staff member. A Member can report found items, search, submit claims and follow their own claims."),
  p("**Officer** — Lost-and-Found staff. An Officer can do everything a Member can, and can also confirm items handed in at the office, review claims, record collections and manage expired items."),

  h2("2.2 How the requirements were derived"),
  p("We combined three techniques:"),
  ...bullets([
    "**Scenario analysis.** We wrote out end-to-end stories such as “Ayşe loses her AirPods in the library” and “Mehmet finds a wallet in the cafeteria”, and listed every step and decision in them.",
    "**Short interviews.** We talked to 12 people on campus about what they had lost or found, where, and how they tried to get it back. Student ID cards lost in the cafeteria, the dormitories and classrooms were the most common case, so we used them in our scenarios and in the demo data.",
    "**Analysis of existing practice.** We looked at how class WhatsApp groups and the paper logbook are used, and which problems they cause (Section 1.1).",
  ]),

  h2("2.3 Functional requirements"),
  p("Priorities use MoSCoW: **M** = Must, **S** = Should, **C** = Could."),
  table(["ID", "Requirement", "Role", "Priority"], [
    ["FR1", "The system shall allow a visitor to register with a campus e-mail address and a password, and to log in and log out.", "Member", "M"],
    ["FR2", "The system shall allow a Member to report a found item with title, category, description, location, date found and an optional photo.", "Member", "M"],
    ["FR3", "When reporting an item, the finder shall enter a private identifying detail (e.g., “sticker on the back”, “initials engraved”). This detail is visible only to Officers.", "Member", "M"],
    ["FR4", "The system shall allow an Officer to confirm that a reported item has been physically received at the office, which makes it Available.", "Officer", "M"],
    ["FR5", "The system shall allow anyone logged in to search Available items by keyword and to filter by category, location and date range.", "Member", "M"],
    ["FR6", "The system shall allow a Member to submit a claim on an Available item, including a free-text description of a private identifying detail.", "Member", "M"],
    ["FR7", "The system shall allow an Officer to view pending claims, compare each claim with the item’s private detail, and approve or reject the claim with a reason.", "Officer", "M"],
    ["FR8", "The system shall allow an Officer to record the collection of an item whose claim is approved, after checking the claimant’s ID card.", "Officer", "M"],
    ["FR9", "The system shall show each Member a dashboard with the items they reported and the status of their claims.", "Member", "M"],
    ["FR10", "The system shall mark items as Expired once they have been Available for longer than the retention period, and list them for the Officer.", "Officer", "S"],
    ["FR11", "The system shall keep a history of status changes for each item (who, what, when).", "Officer", "S"],
    ["FR12", "The system shall allow an Officer to create other Officer accounts.", "Officer", "C"],
  ], [1, 8, 1.6, 1.3]),

  h2("2.4 Non-functional requirements"),
  table(["ID", "Quality", "Measurable requirement"], [
    ["NFR1", "Performance", "A search over 5,000 stored items returns results in under 1 second on a standard laptop."],
    ["NFR2", "Security", "Passwords are stored only as salted hashes (never in plain text). 100% of Officer-only pages return HTTP 403 to Members, verified by automated tests."],
    ["NFR3", "Privacy", "The private identifying detail of an item is never present in any page or response served to a non-Officer user."],
    ["NFR4", "Usability", "A first-time user can report a found item in under 3 minutes without help (checked with at least 3 test users)."],
    ["NFR5", "Reliability / integrity", "No item can ever reach the Collected state without exactly one Approved claim (enforced in code and checked by tests)."],
    ["NFR6", "Maintainability", "Automated tests cover at least 70% of the business-logic (service) layer."],
    ["NFR7", "Portability", "The application runs on Windows, macOS and Linux with Python 3.10+ and needs no external server."],
  ], [1.2, 2.2, 8]),

  h2("2.5 User stories and acceptance criteria"),
  p("The central feature of CampusFind is claiming an item and getting it back. We wrote two user stories for it."),
  h3("US1 — Claim a found item"),
  p("**As a** Member who lost something, **I want** to claim an item I recognise in the portal **so that** I can get it back without visiting every security desk."),
  p("**Acceptance criteria:**"),
  ...bullets([
    "**Given** I am logged in and an item is Available, **when** I submit a claim with a description of at least 10 characters, **then** a claim with status Pending is created and the item shows as “Claim pending”.",
    "**Given** I already have a Pending or Rejected claim on this item, **when** I try to claim it again, **then** the claim is refused with the message “You have already claimed this item”.",
    "**Given** I reported this item myself, **when** I try to claim it, **then** the claim is refused.",
    "**Given** I already have 3 Pending claims, **when** I submit a fourth, **then** it is refused until one of them is decided.",
  ]),
  h3("US2 — Verify a claim and hand the item over"),
  p("**As an** Officer, **I want** to compare a claim with the item’s private detail before releasing it **so that** items only go back to their real owners."),
  p("**Acceptance criteria:**"),
  ...bullets([
    "**Given** an item has several Pending claims, **when** I approve one of them, **then** that claim becomes Approved, all other Pending claims on the item become Rejected automatically, and the item becomes Awaiting pickup.",
    "**Given** I reject a claim, **then** I must enter a reason, and the claimant sees that reason on their dashboard.",
    "**Given** an item is Awaiting pickup, **when** I record its collection, **then** the item becomes Collected, and the collection date and approving Officer are stored.",
    "**Given** an approved claim has not been collected within 7 days, **then** the approval lapses and the item becomes Available again.",
  ]),

  h2("2.6 Business rules"),
  table(["ID", "Rule"], [
    ["BR1", "An item can have **at most one** Approved claim at any time. Approving a claim automatically rejects all other Pending claims for that item."],
    ["BR2", "A Member cannot claim an item that they reported themselves."],
    ["BR3", "A Member may submit only one claim per item. After a rejection they cannot claim the same item again."],
    ["BR4", "A Member may have at most 3 Pending claims at the same time (prevents “claim everything” abuse)."],
    ["BR5", "An item stays Available for at most 30 days. After that it becomes Expired and can no longer be claimed. The 30-day period restarts whenever an item returns to Available (after all claims are rejected or an approval lapses), so a later owner still has a fair chance to find it."],
    ["BR6", "An Approved claim must be collected within 7 days. Otherwise it lapses and the item becomes Available again."],
    ["BR7", "Only an Officer may approve claims or record collections, and the claimant must show a campus ID card at collection."],
    ["BR8", "The date found cannot be in the future."],
    ["BR9", "An Officer cannot decide (approve or reject) their own claim; another Officer must do it. This separation of duties was added during Increment 2 when we noticed that Officers are also Members."],
  ], [1, 11]),
  gap(),
  p("**Item lifecycle:** Reported → Available → Claim pending → Awaiting pickup → Collected. An item can also go from Available (or Claim pending with no approved claim) to Expired. This lifecycle is modelled as a state attribute in the class diagram (Section 4) and drives most business rules."),

  h2("2.7 Alternate and exceptional flows"),
  p("The main success flow for **UC “Claim item”** is: the Member searches → opens an item → submits a claim → the Officer approves → the Member collects. The alternate and exceptional flows are:"),
  table(["ID", "Situation", "System behaviour"], [
    ["A1", "Officer rejects the claim (the detail does not match).", "Claim becomes Rejected with a reason. The item returns to Available if it has no other Pending claims. The claimant is blocked from re-claiming (BR3)."],
    ["A2", "Two Members claim the same item.", "Both claims stay Pending. When the Officer approves one, the other is rejected automatically (BR1)."],
    ["E1", "Member tries to claim their own reported item, or claims twice.", "Request rejected with an error message. No claim is stored (BR2, BR3)."],
    ["E2", "Item expires while a claim is Pending.", "Expiry is skipped for items with Pending claims until the Officer decides them, so the claimant is not penalised by the retention rule."],
    ["E3", "Claimant does not show up within 7 days.", "Approval lapses, the claim becomes Lapsed, and the item becomes Available again (BR6)."],
    ["E4", "Claimant arrives but cannot show a valid ID.", "The Officer does not record collection. The item stays Awaiting pickup until the 7-day limit."],
  ], [1, 4, 7]),
];


// ===== 4. UML models =====
// Embeds a PNG from ../uml scaled to `widthPx` (page text width ~600px).
function figure(file, caption, widthPx = 600) {
  const buf = fs.readFileSync(path.join(__dirname, "..", "uml", file));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true,
      children: [new ImageRun({ type: "png", data: buf, transformation: { width: widthPx, height: Math.round((h / w) * widthPx) } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 },
      children: [new TextRun({ text: caption, italics: true, size: 20, color: "555555" })] }),
  ];
}
const s4 = [
  h1("4. UML Models"),
  p("The four diagrams below were drawn from the requirements in Section 2 and use the same names: the use cases match the functional requirements (FR1–FR12), the activity and sequence diagrams follow user stories US1 and US2, and the business rules (BR1–BR8) appear as decisions and constraints. All diagrams are produced from one script (report/diagrams.js), so a change in the requirements is updated in every diagram the same way."),

  h2("4.1 Use case diagram"),
  ...figure("1_use_case.png", "Figure 4.1 — Use case diagram of CampusFind"),
  p("The diagram shows the system boundary and three actors. A Member reports, searches and claims items. An Officer is a Member with extra rights (shown with generalisation) and handles the physical side of the process. The System clock is a timer actor that triggers the 30-day expiry (BR5). “Claim item” extends “Search items” because a claim always starts from a search result, but searching does not always lead to a claim. “Review claim” and “Record collection” always include a check (the private detail, and the campus ID), so these checks cannot be skipped."),

  h2("4.2 Activity diagram — claiming and collecting an item"),
  ...figure("2_activity_claim.png", "Figure 4.2 — Activity diagram for the “Claim item” workflow (US1 + US2)", 520),
  p("This is the most important workflow, from a Member’s claim to the item being handed over. Swimlanes show who is responsible for each step. The diagram includes four decisions, and each one is an alternative or exception flow from Section 2.7: a business-rule violation (E1), a mismatch with the private detail (A1), a claimant who does not come within 7 days (E3, BR6), and a claimant without valid ID (E4). It also shows that approving one claim automatically rejects the others (BR1, flow A2)."),

  h2("4.3 Class diagram"),
  ...figure("3_class.png", "Figure 4.3 — Class diagram (domain model and service)"),
  p("The domain has four persistent classes. A User reports Items and submits Claims, and an Officer decides Claims. Each ItemEvent is performed by at most one User (0..1), because the daily maintenance job also changes statuses as the system. Item and Claim are linked by composition because a claim cannot exist without its item, and the same is true for ItemEvent, which records the status history needed by FR11. The status of an item and a claim is an enumeration, so the lifecycle from Section 2.6 is explicit. Constraints in braces show rules such as {≤ today} for BR8 and {officers only} for NFR3. ClaimService is not a database table. It holds the business rules in one place (see Section 5) and uses Item and Claim."),

  h2("4.4 Sequence diagram — an Officer approves a claim"),
  ...figure("4_sequence_approve.png", "Figure 4.4 — Sequence diagram for “Approve claim” (US2)"),
  p("The sequence diagram follows one central use case through the layers of the implementation: browser, Flask route, service and database. The first alt fragment shows the access check (NFR2): a non-Officer receives HTTP 403. The second shows the business-rule check: if the claim is no longer Pending, for example because another Officer already decided it, an error is shown and nothing changes. In the normal path, steps 6–9 run in one database transaction, so the claim approval, the automatic rejection of competing claims (BR1) and the item status change are saved together or not at all."),
];


// ===== 3. Process choice and project planning =====
const s3 = [
  h1("3. Process Choice and Project Planning"),
  h2("3.1 Development approach: incremental delivery with short iterations"),
  p("We chose an **incremental** process. The core requirements are agreed at the start (Section 2), and the software is built in three increments of about two weeks each. Every increment ends with a working version that we can demonstrate. Inside each increment we work in a lightweight agile way: a short weekly team meeting, a shared task board, and code review before merging."),
  p("We chose this approach for reasons specific to our project, not because it is fashionable:"),
  ...bullets([
    "**The deadline is fixed and the demo is graded.** Each increment produces a working product, so if time runs out we still have something to show. A plan-driven (waterfall) process would only give us a working system at the very end, which is the riskiest point.",
    "**The core requirements are stable, but the details are not.** The lost-and-found process (report → claim → verify → collect) is well understood, so we could fix it early. Screen layouts, search filters and messages are easier to decide once we see a working version, and the increments allow that.",
    "**The modelling is graded.** We wrote requirements and UML before coding (a small up-front design), and each increment is checked against these models. Pure Scrum, with requirements emerging sprint by sprint, would make it hard to keep the models consistent with the code.",
    "**Full Scrum is too heavy for three students.** We have no product owner, and daily stand-ups are not realistic around other courses. We kept only the useful practices: an iteration goal, a task board, review and a short retrospective.",
  ]),

  h2("3.2 Work breakdown"),
  table(["WP", "Work package", "Main tasks", "Lead", "Support"], [
    ["WP1", "Requirements & scope", "Problem analysis, stakeholders, FRs/NFRs, user stories, business rules", "Rojhat İsmet Kayık", "Mehmet Emre Altıntaş"],
    ["WP2", "Architecture & design", "Architecture, data model, design patterns, UML diagrams", "Rojhat İsmet Kayık", "AIBIBULA XIALIPAER"],
    ["WP3", "Implementation", "Accounts, items, claims and officer workflows; services, state machine, automated tests and CI", "Rojhat İsmet Kayık", "—"],
    ["WP4", "Requirements validation", "Stakeholder interviews, acceptance checks against the user stories, usability test (T18)", "Mehmet Emre Altıntaş", "AIBIBULA XIALIPAER"],
    ["WP5", "System testing & evaluation", "Manual system test run, test-case table, defect log, quality evaluation", "AIBIBULA XIALIPAER", "Rojhat İsmet Kayık"],
    ["WP6", "Report & presentation", "Report editing and consistency, slides, demo script and rehearsal", "Mehmet Emre Altıntaş", "AIBIBULA XIALIPAER"],
  ], [1, 2.6, 5.4, 1.9, 1.9]),
  gap(),

  h2("3.3 Timeline and milestones"),
  table(["Weeks", "Iteration", "Content", "Milestone"], [
    ["1–4", "Set-up", "Team formed, topic chosen, project registered with the instructor", "M0 Registered"],
    ["5–6", "Iteration 0", "Requirements, UML first draft, Git repository and project skeleton", "M1 Requirements baseline"],
    ["7–8", "Increment 1", "Accounts and roles, reporting found items, search", "M2 First demo"],
    ["9–10", "Increment 2", "Claims, officer review, approval rules BR1–BR4", "M3 Core workflow works"],
    ["11–12", "Increment 3", "Collection, expiry and lapse, item history, automated tests", "M4 Feature freeze"],
    ["13", "Finish", "Final testing, report completed, presentation rehearsal", "M5 Report submitted"],
    ["14", "—", "Final presentation and live demonstration", "M6 Presentation"],
  ], [1.2, 2, 6, 3]),
  gap(),
  p("Section 3.5 compares this plan with the dates the work actually reached our repository."),

  h2("3.4 Responsibilities"),
  table(["Member", "Main responsibilities", "Presentation part"], [
    ["Rojhat İsmet Kayık", "WP1–WP3: requirements, architecture and design patterns, implementation of all features, automated test suite and CI.", "Implementation, live demo, testing"],
    ["Mehmet Emre Altıntaş", "WP4, WP6: interviews and requirements validation, usability test, report editing and consistency.", "Problem, requirements, process and plan"],
    ["AIBIBULA XIALIPAER", "WP5, WP6: system test run, test-case table and defect log, quality evaluation, slides and demo script.", "UML, architecture, design patterns"],
  ], [2, 6.5, 3.5]),
  gap(),
  p("We worked together in the school’s computer lab on almost every day that had free lab hours, so every member saw how each part was built and can explain the whole system during questions, as the guidelines require."),

  h2("3.5 Planned versus actual"),
  table(["Milestone", "Planned", "Actual", "Comment"], [
    ["M1 Requirements baseline", "Week 6", "25 Nov 2026", "Later than planned: see below. Report sections 1–5 and the UML diagrams were the first commit."],
    ["M2 First demo", "Week 8", "25 Nov 2026", "Increment 1 committed the same day as the requirements."],
    ["M3 Core workflow works", "Week 10", "25 Nov 2026", "Increments 2 and 3 committed; the full report-to-collection workflow works."],
    ["M4 Feature freeze", "Week 12", "3 Dec 2026", "Later than planned: five improvements (30 Nov) and the Settings page (3 Dec) were added after Increment 3."],
    ["M5 Report submitted", "Week 13", "4 Dec 2026", "After the presentation instead of before it."],
    ["M6 Presentation", "Week 14", "3 Dec 2026", "As scheduled by the instructor."],
  ], [3.5, 2, 2, 5]),
  gap(),
  p("**What took longer than planned.** Planning took more time than we expected. Finding a real problem worth solving, agreeing on the requirements, and choosing the framework (Flask) and the database (SQLite with SQLAlchemy) each needed several discussions before we could start Iteration 0. To keep the final dates, we kept the increments small and moved extra ideas, such as e-mail notifications, out of scope."),
  p("The actual dates come from the Git history. The repository was created on 25 November, so M1 to M3 all carry that date: the planning and requirements work before it was done in our lab sessions and is not visible in Git. The main lesson is that the plan was too optimistic about the start, while the increments themselves went quickly once the decisions were made."),

  h2("3.6 Risks"),
  table(["ID", "Risk (type)", "Impact", "Mitigation", "Contingency if it happens"], [
    ["R1", "A member is unavailable for a period (exams, illness). (Project)", "High: a work package stalls and that member cannot present their part.", "Work is split by package with a clear lead; weekly reviews mean a second person always knows each part.", "Reassign the package to the reviewer and drop a Could-priority feature (FR12)."],
    ["R2", "Scope creep, e.g. e-mail notifications or image matching. (Project)", "Medium: core features unfinished at the demo.", "Out-of-scope list in Section 1.4; MoSCoW priorities; new ideas go to “future work”.", "Freeze features at M4 and move remaining ideas to Section 8."],
    ["R3", "The team is new to Flask and SQLAlchemy. (Project/technical)", "Medium: Increment 1 takes longer than planned.", "Iteration 0 includes a small skeleton app; we keep to standard, documented Flask patterns.", "Simplify, e.g. drop photo upload (optional field), and use the time saved for learning."],
    ["R4", "The private detail leaks to non-Officers, or a fraudulent claim passes. (Product)", "High: defeats the purpose of the system (O2).", "Private detail is only rendered in Officer templates; automated tests check that it never appears in Member responses (NFR3).", "Treat it as a blocking defect: fix before any further feature work."],
    ["R5", "The live demo fails on presentation day. (Project)", "High: lost marks for the demonstration.", "Runs offline on a laptop with SQLite; a seed script creates demo data; rehearse on the actual laptop.", "Show the test run and a pre-recorded screen video of the workflow."],
  ], [0.8, 3, 2.6, 3.4, 3]),
];

// ===== 5. Architecture and design decisions =====
const s5 = [
  h1("5. Architecture and Design Decisions"),
  h2("5.1 High-level architecture"),
  ...figure("5_architecture.png", "Figure 5.1 — CampusFind architecture: a layered, server-rendered web application", 560),
  p("Both kinds of user work in a normal web browser. All requests go to one Flask application, which is organised in three layers. The **presentation layer** has one Flask blueprint per area (auth, items, claims, officer). It renders HTML with Jinja2 templates, validates form input and checks the user’s role. The **business layer** contains ClaimService and ItemService, where every business rule is enforced. The **data access layer** maps the classes of Figure 4.3 to tables using SQLAlchemy and manages transactions. Data is stored in one SQLite file, and photos are stored as files in an uploads folder. A command-line maintenance job, run once a day, applies the expiry and lapse rules. It plays the role of the «timer» actor from the use case diagram. Version 1 uses no external services. E-mail is shown as a future extension (Section 8)."),

  h2("5.2 Architectural approach and justification"),
  p("**Selected approach: a layered (n-tier) monolith with server-side rendering.** Each layer only calls the layer directly below it."),
  ...bullets([
    "**It fits the project.** CampusFind is mostly forms, lists and rules about status changes. Server-rendered pages handle this well without a separate front-end application.",
    "**It fits the team size.** With three people and one semester, one codebase and one deployable unit is realistic. A single-page app (e.g. React) plus a REST API would mean two codebases, an API contract and token-based authentication, which is effort spent on plumbing instead of the graded engineering.",
    "**Quality attribute: maintainability and testability.** All business rules live in the business layer, which does not depend on HTTP. We can therefore unit-test BR1–BR8 by calling the services directly (Section 7), and change a page without touching the rules.",
    "**Quality attribute: security.** Role checks happen in one place (the @officer_required decorator in the presentation layer), and private details are only passed to Officer templates. This makes NFR2 and NFR3 easy to verify.",
  ]),
  p("**Alternatives considered:** a single-page application with a REST API (rejected for the effort reasons above), and microservices (rejected: no independent scaling needs and far too much operational work for one office)."),
  p("**Trade-off.** We accept a less dynamic user interface, since most actions reload the page, and SQLite’s limit of one writer at a time. Both are acceptable for one Lost-and-Found office with a few officers. Because data access goes through SQLAlchemy, moving to PostgreSQL later is mainly a configuration change, not a redesign."),

  h2("5.3 Design patterns"),
  p("We applied two patterns, each because it solved a concrete problem we found while modelling."),
  h3("Pattern 1 — Service Layer"),
  p("**Problem.** Some rules touch several objects at once. Approving a claim (BR1) must change the claim, reject the other pending claims, change the item status and write a history entry, all in one transaction. The same rules are needed by the web routes, the maintenance job and the tests. If this logic lived inside the Flask routes, it would be duplicated and could only be tested through HTTP."),
  p("**Solution.** One service class per area, with one method per use case. Routes become thin: they read the form, call the service, and show the result or the error."),
  table(["Class", "Responsibilities"], [
    ["ClaimService", "submitClaim (checks BR2–BR4), approve (BR1, in one transaction), reject (reason required), recordCollection (BR7), lapseUncollected (BR6)"],
    ["ItemService", "reportItem (BR8: date not in future), confirmReceipt, search, expireOldItems (BR5, skips items with pending claims)"],
    ["BusinessRuleError", "Raised by services when a rule is broken. Routes turn it into a user-friendly message."],
  ], [3, 9]),
  gap(),
  p("**Benefit.** Every rule exists exactly once, runs inside one transaction, and can be unit-tested without a browser. The sequence diagram (Figure 4.4) shows this structure."),
  p("**Trade-off.** It adds an extra layer of indirection for simple operations such as listing items, and there is a risk that the model classes become plain data holders while all logic moves into services."),

  h3("Pattern 2 — State (table-driven state machine) for the item lifecycle"),
  p("**Problem.** An item has six states, and only some transitions are legal. For example, an item must never jump from Available straight to Collected (NFR5). If every route and service checked “if status == …” separately, the checks would be scattered and one missing check could break the integrity rule. FR11 also requires every change to be recorded."),
  p("**Solution.** The allowed transitions are kept in one table, and the only way to change the status is Item.changeStatus(to, by, note). This method rejects any transition not in the table and writes an ItemEvent automatically."),
  table(["From state", "Allowed next states", "Triggered by"], [
    ["REPORTED", "AVAILABLE", "Officer confirms receipt"],
    ["AVAILABLE", "CLAIM_PENDING, EXPIRED", "First claim submitted / 30 days passed (BR5)"],
    ["CLAIM_PENDING", "AWAITING_PICKUP, AVAILABLE", "A claim approved / all claims rejected"],
    ["AWAITING_PICKUP", "COLLECTED, AVAILABLE", "Hand-over recorded / 7 days passed (BR6)"],
    ["COLLECTED, EXPIRED", "— (final)", "—"],
  ], [3, 4, 5]),
  gap(),
  p("This is a lightweight form of the GoF State pattern. Instead of one class per state, we use a transition table, because our states differ only in which transitions they allow, not in behaviour."),
  p("**Benefit.** Illegal status changes are impossible by construction, the history (FR11) cannot be forgotten, and the whole lifecycle can be tested with a few table-driven unit tests."),
  p("**Trade-off.** If states later need genuinely different behaviour (for example, different notification rules per state), the table would have to be replaced by full State classes. The table is also simpler to read than to extend with conditions, such as “expire only if there are no pending claims”, which still lives in the service."),
];


// ===== 6. Implementation and collaboration =====
const s6 = [
  h1("6. Implementation and Collaboration"),
  h2("6.1 Technologies and why we chose them"),
  table(["Technology", "Used for", "Reason"], [
    ["Python 3 + Flask 3", "Web application, routing, sessions", "Small and explicit: the request → route → service flow in the sequence diagram is visible in the code, which makes it easy to explain in the live demo. The team already knew Python."],
    ["Jinja2 templates", "Server-rendered HTML pages", "Comes with Flask. It escapes output automatically, which protects against injected HTML/JavaScript."],
    ["SQLAlchemy 2 (Flask-SQLAlchemy)", "Data access layer, ORM", "The classes in Figure 4.3 map directly to Python classes. Queries are parameterised (no SQL injection), and changing the database later only needs a different connection string."],
    ["SQLite", "Persistent storage", "One file, no server to install, and it runs offline on a laptop for the demo (constraint in Section 1.5)."],
    ["Werkzeug security", "Password hashing", "Salted hashes, as required by NFR2, without extra dependencies."],
    ["pytest + pytest-cov", "Automated unit and integration tests, coverage", "Flask’s test client lets us test whole HTTP requests without a browser."],
    ["Playwright", "Browser (system) tests", "Drives a real Chromium browser through the demo workflow, with the real forms and CSRF protection switched on."],
    ["GitHub Actions", "Continuous integration", "Runs every test, including the browser tests, on each push, so a broken change is noticed at once."],
    ["Git + GitHub (private repository)", "Version control and sharing", "History of every change, small commits per feature, issues and milestones for planning, and a remote backup (risk R5)."],
  ], [3, 3.2, 6]),

  h2("6.2 Implemented modules"),
  p("The code follows the three layers of Figure 5.1. The whole application is about 1,400 lines of Python, plus 15 HTML templates and about 1,100 lines of tests."),
  table(["Layer", "Module", "Responsibility"], [
    ["Presentation", "auth.py", "Register, log in, log out, change password; @login_required and @officer_required decorators (NFR2)"],
    ["Presentation", "items.py", "Paged search with filters, report a found item with optional photo, item page, member dashboard"],
    ["Presentation", "claims.py", "Submit a claim; Officer pages for reviewing claims and the hand-over desk"],
    ["Presentation", "officer.py", "Officer desk, confirming receipt, officer accounts (FR12) and deactivation, password resets, “run maintenance now”"],
    ["Business", "services/item_service.py", "ItemService: report (BR8), confirm receipt, search, expiry (BR5)"],
    ["Business", "services/claim_service.py", "ClaimService: submit (BR2–BR4), approve (BR1), reject, record collection (BR7), lapse (BR6); BR9"],
    ["Business", "services/user_service.py", "Registration and login; officer deactivation; password change and office reset"],
    ["Business", "services/maintenance.py", "MaintenanceService: runs lapse (BR6) then expiry (BR5); runs by itself once a day"],
    ["Data access", "models.py", "User, Item, Claim, ItemEvent; enumerations; transition table and Item.change_status()"],
    ["Tools", "cli.py", "flask seed (demo data) and flask maintenance (the daily «timer» job, also run automatically)"],
  ], [2.2, 3.6, 7]),
  gap(),
  p("**Key technical decisions:**"),
  ...bullets([
    "**Rules only in services.** Routes never change a status directly. They call a service method and show either the result or the BusinessRuleError message. This is the Service Layer pattern from Section 5.3, and it is why the tests can check every rule without a browser.",
    "**Status changes only through Item.change_status().** It checks the transition table and writes the history row in the same step, so FR11 cannot be forgotten.",
    "**Double approval is prevented in the database.** Approve uses a conditional update (“set APPROVED where id = c and status = PENDING”) and checks that exactly one row changed. If two officers approve competing claims at the same moment, the second one gets an error instead of a second approval.",
    "**Security basics.** Passwords are hashed. Every form carries a per-session token (protection against cross-site request forgery). Uploaded photos get random file names and are only served to logged-in users. The private detail is only passed to Officer templates.",
    "**Configurable rule parameters.** The retention period (30 days), pickup period (7 days) and pending-claim limit (3) are configuration values, so the university can change them without code changes.",
  ]),

  h2("6.3 Collaboration and version control"),
  p("The project lives in a private GitHub repository (github.com/manyahdam/campusfind). The repository contains the application, the scripts that generate this report and the UML diagrams, and the tests. Each increment from Section 3.3 was committed as one milestone commit; the later improvements were committed one feature at a time. All commits were made from Rojhat İsmet Kayık’s account, who led the implementation (Section 9.3)."),
  p("Work is tracked with GitHub issues: one issue per user story, feature or defect, using templates that ask for acceptance criteria and the related requirement numbers. Issues are grouped into milestones that match the iterations (Iteration 0, Increments 1–3, Improvements, Final delivery), and labelled by type, area and MoSCoW priority. GitHub Actions runs the full test suite on every push. The final updates to the report, slides and demo data were made on branches and merged through pull requests that name the issues they close."),
  p("Most of the work happened in person. On almost every day with free lab hours, the three of us met in the school’s computer lab and worked on the project side by side. Decisions such as the scope, the business rules and the choice of Flask and SQLite were discussed there directly, and each member worked on their own work packages (Section 3.2) while the others could see and question the result."),

  h2("6.4 Implementation status"),
  table(["Feature", "Requirement", "Status"], [
    ["Register, log in, log out, two roles", "FR1", "Completed"],
    ["Report a found item with private detail and photo", "FR2, FR3", "Completed"],
    ["Officer confirms receipt", "FR4", "Completed"],
    ["Search and filters", "FR5", "Completed"],
    ["Submit claim with rules BR2–BR4", "FR6", "Completed"],
    ["Review claims: approve (BR1) / reject with reason", "FR7", "Completed"],
    ["Hand-over with ID check (BR7)", "FR8", "Completed"],
    ["Member dashboard (reported items, claims, deadlines)", "FR9", "Completed"],
    ["Expiry (BR5) and pickup lapse (BR6)", "FR10", "Completed — runs automatically once a day, by command, or from the Officer desk"],
    ["Item status history", "FR11", "Completed"],
    ["Officers create officer accounts", "FR12", "Completed, including deactivating and reactivating officer accounts"],
    ["Paged search results", "FR5", "Completed (added after Increment 3)"],
    ["Change password; reset at the office desk", "FR1, NFR2", "Completed (added after Increment 3)"],
    ["Usability check with 3 test users", "NFR4", "Not yet done"],
    ["E-mail notifications, SSO, image matching, mobile app", "—", "Not implemented (out of scope, Section 1.4)"],
  ], [5.5, 1.8, 5]),
];

// ===== 7. Testing and evaluation =====
const s7 = [
  h1("7. Testing and Evaluation"),
  h2("7.1 Test approach"),
  p("We tested at the three levels that fit a layered web application:"),
  ...bullets([
    "**Unit tests (business and data layers).** These call ItemService, ClaimService and the state machine directly, without HTTP. Most business rules are tested here, because the rules live in the services (Section 5.3). Boundary values are tested on both sides, for example exactly 3 pending claims (allowed) and a 4th (refused).",
    "**Integration tests (all layers through HTTP).** Flask’s test client sends real requests to the routes, with a fresh temporary database for every test. These tests check what unit tests cannot: access control (NFR2), that the private detail never appears in any page a Member can open (NFR3), and complete flows such as claim → approve → dashboard.",
    "**System / acceptance tests (running application).** Browser tests with Playwright start the real server with a fresh database and drive Chromium through the acceptance criteria of US1 and US2 as three users, with CSRF protection on. They also check the office password reset and that members are refused officer pages. We additionally walked through the workflow by hand before the presentation.",
  ]),
  p("In total there are **96 automated tests** (92 unit and integration tests and 4 browser tests), and all of them pass. They cover **94%** of the application code and 91–100% of the service layer, which meets NFR6 (at least 70%). Tests run with: python -m pytest --cov=campusfind. GitHub Actions runs the same command on every push."),

  h2("7.2 Test cases"),
  table(["Test ID / level", "Condition or input", "Expected result", "Actual result", "Status"], [
    ["T01 / unit", "Member reports an item with today’s date (boundary of BR8)", "Item stored with status Reported", "As expected", "Pass"],
    ["T02 / unit", "Date found is tomorrow (invalid, BR8)", "Rejected: “date found cannot be in the future”; nothing stored", "As expected", "Pass"],
    ["T03 / unit", "Every status → every other status (36 combinations)", "Only the 7 transitions in the table succeed; all others raise InvalidTransition (NFR5)", "As expected", "Pass"],
    ["T04 / unit", "Member claims an item they reported (BR2)", "Claim refused", "As expected", "Pass"],
    ["T05 / unit", "Member claims the same item again after a rejection (BR3)", "Refused: “already claimed”", "As expected", "Pass"],
    ["T06 / unit", "Member with 3 pending claims submits a 3rd, then a 4th (BR4 boundary)", "3rd accepted, 4th refused", "As expected", "Pass"],
    ["T07 / unit", "Two pending claims; officer approves one (BR1)", "One Approved, the other Rejected automatically; item Awaiting pickup", "As expected", "Pass"],
    ["T08 / unit", "Officer approves a claim that was already rejected by BR1", "Error “already been decided”; nothing changes", "As expected", "Pass"],
    ["T09 / unit", "Officer approves their own claim (BR9)", "Refused; a second officer can approve it", "As expected", "Pass"],
    ["T10 / unit", "Hand-over without ticking the ID check (BR7, E4)", "Refused; item stays Awaiting pickup", "As expected", "Pass"],
    ["T11 / unit", "Approval 7 days + 1 minute old vs 6 days 23 hours old (BR6 boundary)", "First lapses and the item returns to Available; second unchanged", "As expected", "Pass"],
    ["T12 / unit", "Item available for 31 days vs 29 days; another with a pending claim for 40 days (BR5, E2)", "Only the 31-day item expires", "As expected", "Pass"],
    ["T13 / integration", "Member opens officer pages and posts to approve/confirm URLs (NFR2)", "HTTP 403 on every request", "As expected", "Pass"],
    ["T14 / integration", "Member opens search, item page and dashboard for an item with a private detail (NFR3)", "Private detail not in any response; the officer’s page shows it", "As expected", "Pass"],
    ["T15 / integration", "Full flow: claim → approve → member dashboard", "Dashboard shows Approved and “bring your campus ID”", "As expected", "Pass"],
    ["T16 / system", "Search with all filters over 5,000 items (NFR1)", "Under 1 second", "About 0.14 s, including inserting the items", "Pass"],
    ["T17 / system", "Live server: two members claim one item; officer approves one; hand-over with ID check", "Matches activity diagram Figure 4.2 end to end", "As expected", "Pass"],
    ["T18 / acceptance", "3 first-time users report an item without help (NFR4)", "Each finishes in under 3 minutes", "Not carried out", "Not run"],
    ["T19 / unit", "25 items, 12 per page; page 99 and page −5 requested", "3 pages (12 + 12 + 1); invalid pages fall back to a valid page", "As expected", "Pass"],
    ["T20 / integration", "Officer deactivates another officer who is logged in", "Their next request goes to the login page; login shows “deactivated”", "As expected", "Pass"],
    ["T21 / integration", "Member logs in with a temporary password from the office", "Every page redirects to “change password” until a new one is set", "As expected", "Pass"],
    ["T22 / system", "Browser: three users run the wallet workflow; hand-over without the ID tick", "Item collected; browser refuses to submit without the tick (BR7)", "As expected", "Pass"],
    ["T23 / integration", "Member changes the password on the Settings page; wrong current password", "Back on Settings with a success message; with the wrong password, an error and no change", "As expected", "Pass"],
    ["T24 / unit", "Run “flask seed --reset” on an empty database", "18 items and 7 claims in every status; the two demo members have no claims", "As expected", "Pass"],
  ], [1.9, 3.6, 3.4, 2.1, 1.2]),
  gap(),
  p("T18 was not run: we did not test the system with first-time users before the presentation. The browser test T22 shows that the workflow works, but not how easy it is for someone who has never seen it, so NFR4 remains unverified."),

  h2("7.3 Defects found and limitations"),
  p("**Defect D1 (found by the tests in Increment 1, fixed).** When an Officer reported an item, the system tried to make it Available immediately. But the new item had no status yet, because the database default is only applied when the row is saved. The state machine then failed with an error. The integration test for NFR3 exposed it. We fixed it by setting the Reported status explicitly when the item is created. This is a good example of a test finding a bug that clicking through the user interface as a Member would never have shown."),
  p("**Design gap D2 (found while coding Increment 2, fixed).** Officers are also Members, so an Officer could claim an item and approve their own claim. We added business rule BR9 (separation of duties) and a test for it (T09)."),
  p("**Defect D3 (found while improving the system, fixed).** On the Officer desk, the Administration card (the maintenance button and the link to officer accounts) had been placed inside the template block for the page title. The browser therefore treated it as title text and never showed it. Because no test looked at that page’s content, it went unnoticed. We moved the card and added a regression test."),
  p("**Known limitations:**"),
  ...bullets([
    "The usability test (T18, NFR4) was not carried out, so NFR4 is unverified.",
    "SQLite allows one writer at a time. This is fine for one office, but a larger deployment would move to PostgreSQL (a configuration change, because all access goes through SQLAlchemy).",
    "There is no limit on repeated failed logins, and times are shown in UTC.",
    "No e-mail notifications (out of scope); owners check their dashboard.",
  ]),
];

// ===== 8. Quality, maintenance and future evolution =====
const s8 = [
  h1("8. Quality, Maintenance and Future Evolution"),
  h2("8.1 Two key quality attributes"),
  p("**Security and privacy.** The value of CampusFind depends on returning items only to their real owners (O2), so the private detail must stay secret, and only Officers may decide claims. Design: role checks are in one decorator (@officer_required), the private detail is only rendered in Officer templates, and passwords are hashed. Forms carry an anti-forgery token, and all database access is parameterised. Tests: T13 checks HTTP 403 on every Officer action for Members, and T14 checks that the private detail appears in no page a Member can open. These tests run on every change, so a future template edit cannot leak it without a test failing."),
  p("**Maintainability (including testability).** The course team, or later students, should be able to change rules safely. Design: every business rule exists once, in a service (Service Layer), and the item lifecycle is one table (State pattern). Rule parameters such as 30 days, 7 days and 3 claims are configuration values. Tests: 96 automated tests with 94% coverage, including both sides of every numeric boundary, so changing a rule shows exactly which behaviour changed."),

  h2("8.2 A realistic future change: e-mail notifications"),
  p("The most requested missing feature is that the owner should not have to keep checking the dashboard. The change: “When a claim is approved, rejected or about to lapse, e-mail the claimant. When a new item matches a category the member is watching, e-mail them.”"),
  table(["Affected part", "Expected impact"], [
    ["Requirements", "New FRs (notify on claim decision, reminder 2 days before the pickup deadline, optional “watch a category”). A new NFR on delivery, e.g. sent within 5 minutes, and a privacy rule (no private detail in e-mails)."],
    ["Components", "A new NotificationService in the business layer behind an interface, so tests can use a fake sender. ClaimService calls it after approve, reject and lapse. An external e-mail service appears in the architecture (already shown dashed in Figure 5.1). The maintenance job sends the reminders."],
    ["Data", "A new Notification table (recipient, type, sent_at, status) to avoid sending duplicates and to retry failures; optionally a CategoryWatch table."],
    ["Tests", "Unit tests with the fake sender (right person, right moment, never the private detail); a test that a failing e-mail does not roll back the approval; updated sequence diagram and test-case table."],
  ], [2.5, 9.5]),
  gap(),
  p("Because the rules are already centralised in the services, the change touches about three methods in ClaimService plus the new service. The routes and templates hardly change, which is the benefit we expected from the Service Layer."),

  h2("8.3 Known technical limitation / debt"),
  p("**Single-writer database and UTC times.** SQLite serialises writes. That is acceptable for one Lost-and-Found office, but more offices or heavy use would need PostgreSQL; because all data access goes through SQLAlchemy, this is mainly a change of the connection string plus a proper migration tool instead of our small column-adding step. A second debt item is that datetimes are stored and shown in UTC; showing them in the campus time zone needs a small change in the templates."),
  p("An earlier debt item, that the time-based rules depended on an external scheduler, was paid off after Increment 3: the application now runs the maintenance job itself on the first request after 24 hours, and records when it last ran."),
];

// ===== 9. Conclusion, contributions and references =====
const s9 = [
  h1("9. Conclusion, Contributions and References"),
  h2("9.1 What was achieved"),
  p("We built CampusFind, a working lost-and-found portal that implements all twelve functional requirements and the complete process from reporting a found item to handing it to its verified owner. The requirements, UML models, architecture and code use the same names and rules, and 96 automated tests, including browser tests run on every push, check the business rules, access control and privacy. The two measurable performance and maintainability targets (NFR1, NFR6) are met. After the three increments we also closed the main limitations we had found: automatic daily maintenance, paged search, officer deactivation, password change and reset, browser tests, and a Settings page with a night mode. Still incomplete: the usability test with real users (NFR4) and the items listed as limitations in Section 7.3."),
  h2("9.2 Lessons learned"),
  ...bullets([
    "Writing the business rules as a numbered list before coding made the tests almost write themselves: each rule became one or two test cases with clear boundaries.",
    "Tests found a defect (D1) that manual clicking would not have found, coding revealed a missing rule (BR9), and a page nobody tested hid a bug (D3) until we added a test for it. Models are a starting point, not the final truth, and must be updated when the code teaches us something.",
    "Keeping diagrams in the same repository as the code, generated from a script, made it realistic to keep them consistent after changes (for example the 0..1 multiplicity of ItemEvent’s actor).",
  ]),
  ...bullets([
    "Planning took longer than we expected: choosing the problem, the requirements, the framework and the database. Next time we would set a deadline for each of these decisions, because a working first version teaches more than another discussion.",
  ]),
  h2("9.3 Individual contributions"),
  table(["Member", "Contribution"], [
    ["Rojhat İsmet Kayık", "Requirements and scope (WP1); architecture, data model and both design patterns (WP2); implementation of all three increments and the improvements (WP3); automated unit, integration and browser tests; GitHub repository and CI. Presented Part 3: implementation, live demo and testing."],
    ["Mehmet Emre Altıntaş", "Responsible for requirements validation (WP4) and the report and presentation (WP6), supporting WP1 (Section 3.2). Presented Part 1: problem, requirements, process and plan."],
    ["AIBIBULA XIALIPAER", "Responsible for system testing and evaluation (WP5), supporting the architecture (WP2) and the report and presentation (WP6) (Section 3.2). Presented Part 2: UML models, architecture and design patterns."],
  ], [3, 9]),
  h2("9.4 Use of AI tools"),
  p("In line with the university’s academic-integrity rules, we disclose that we used two AI assistants in this project: Anthropic’s Claude (via Claude Code) and Google’s Gemini."),
  ...bullets([
    "**Coding.** We used Claude and Gemini during long coding sessions to write and change application code and tests faster.",
    "**Report and slides.** We used Claude to help draft, edit and format the report and the slides, and to generate the UML and architecture diagrams from our requirements.",
  ]),
  p("We chose the problem, the requirements and the technologies ourselves. We reviewed, ran and tested everything the assistants produced, and every member can explain the code and the models in their own words."),
  h2("9.5 References"),
  ...bullets([
    "Sommerville, I. (2016). Software Engineering (10th ed.). Pearson. Process models, requirements engineering, testing.",
    "Fowler, M. (2002). Patterns of Enterprise Application Architecture. Addison-Wesley. Service Layer pattern.",
    "Gamma, E., Helm, R., Johnson, R., & Vlissides, J. (1994). Design Patterns: Elements of Reusable Object-Oriented Software. Addison-Wesley. State pattern.",
    "Object Management Group (2017). OMG Unified Modeling Language (UML), Version 2.5.1.",
    "Flask documentation, https://flask.palletsprojects.com/ (version 3.0).",
    "SQLAlchemy documentation, https://docs.sqlalchemy.org/ (version 2.0).",
    "OWASP Foundation. Cross-Site Request Forgery Prevention Cheat Sheet, https://cheatsheetseries.owasp.org/",
    "pytest documentation, https://docs.pytest.org/ ; Playwright for Python documentation, https://playwright.dev/python/",
  ]),
];

// ===== remaining sections — placeholders to be filled as we progress =====
const later = (title, items) => [h1(title), todo("This section will be written after the corresponding work is done."), ...bullets(items)];
const rest = [
];

// ---------- document ----------
const doc = new Document({
  creator: "CampusFind team",
  title: "CampusFind — Project Report",
  styles: {
    default: { document: { run: { font: "Calibri", size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 32, bold: true, color: NAVY }, paragraph: { spacing: { before: 240, after: 200 }, outlineLevel: 0,
          border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: NAVY, space: 4 } } } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 26, bold: true, color: "1F6F8B" }, paragraph: { spacing: { before: 240, after: 120 }, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 23, bold: true, color: "333333" }, paragraph: { spacing: { before: 160, after: 80 }, outlineLevel: 2 } },
    ],
  },
  numbering: { config: [{ reference: "bullets", levels: [
    { level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } },
    { level: 1, format: LevelFormat.BULLET, text: "◦", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 1080, hanging: 270 } } } },
  ] }] },
  features: { updateFields: true },
  sections: [{
    properties: { page: { margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.RIGHT,
      children: [new TextRun({ text: "CampusFind — Project Report  ·  Page ", color: "777777", size: 18 }),
        new TextRun({ children: [PageNumber.CURRENT], color: "777777", size: 18 })] })] }) },
    children: [...titlePage, ...toc, ...s1, ...s2, ...s3, ...s4, ...s5, ...s6, ...s7, ...s8, ...s9, ...rest],
  }],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync("LostAndFound_Report.docx", buf);
  console.log("Wrote LostAndFound_Report.docx");
});
