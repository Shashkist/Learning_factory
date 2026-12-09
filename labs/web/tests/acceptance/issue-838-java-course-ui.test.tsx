/**
 * Exam for #838 (P1-P3 of the Java course, #831): the web app shows the course, the sign-in kind,
 * theory and hints, in English and Hebrew. Vitest + Testing Library with a mocked fetch, like the
 * other web exams. Every name, id, username and text below is made up.
 *
 * The API this UI consumes was shipped by #832 (course per class and per lab), #833 (username
 * sign-in) and #834 (theory and hints):
 *   POST /api/auth/login {id, password}        the field keeps its name `id` and carries an ID or a
 *                                              username; the server decides by shape and normalizes
 *   GET/POST /api/admin/cohorts                cohort bodies carry `course` and `signin`; POST takes
 *                                              optional `course` (multi-engineering | java) and
 *                                              `signin` (id | username)
 *   POST /api/admin/cohorts/<id>/import        username class: lines "username, display name"; an
 *                                              error row has code `invalid_username`
 *   POST /api/admin/students/<key>/username {username}   200 + the student page body; 422
 *                                              {detail: "invalid_username"}; 409 {detail:
 *                                              "username_taken"} or "not_a_username_class"
 *   GET /api/admin/class[.csv], GET /api/admin/live   take ?course= (default multi-engineering)
 *   GET /api/admin/students/<key>              task entries carry `hint_viewed_at` (ISO | null)
 *   GET /api/sessions/<sid>/theory             200 {theory: {en, he}} (Markdown) or 404 no_theory
 *   GET /api/sessions/<sid>/tasks              entries carry `has_hint` (the task detail does not)
 *   POST /api/sessions/<sid>/tasks/<id>/hint   200 {hint: {en, he}} (Markdown)
 *
 * CONTRACT the implementation must honour (names chosen by the exam; the exam does not care how the
 * components are built, only what the user sees and what is sent)
 *
 * Login
 *   - the one field is found by the label login.id: "ID or username" / "ת״ז או שם משתמש". It stays
 *     dir="ltr" and its inputMode is no longer "numeric" (a username has letters).
 *   - an ID is sent as typed: {id, password}; a username is sent in the same `id` field (typed text,
 *     or trimmed and lower-cased: the server accepts both spellings). No other body key.
 * Class create form (page /admin)
 *   - a <select> labelled admin.cohorts.course with options of value multi-engineering and java
 *     (default multi-engineering) and a <select> labelled admin.cohorts.signin with options of
 *     value id and username (default id). The create POST carries both choices as `course` and
 *     `signin` (a default may also be left out of the body).
 *   - the import textarea is labelled admin.import.text for the selected class when its `signin` is
 *     "id" (or missing), and admin.import.text.username when it is "username"; it follows the
 *     class chosen in the import select. A row error code invalid_username shows
 *     admin.import.error.invalid_username.
 * Student page (/admin/students/<key>)
 *   - a text input labelled admin.student.rename.label and a button admin.student.rename ("Assign
 *     new username"). The body does not say the kind of the class, so the control is there for
 *     every student; the server refuses an ID student with 409 not_a_username_class.
 *   - click sends ONE POST /api/admin/students/<key>/username {"username": <typed>}. 200: the input
 *     is empty again and there is no role=alert. 422 invalid_username, 409 username_taken and 409
 *     not_a_username_class each show a role=alert with admin.student.rename.error.<detail>; the
 *     input keeps what was typed.
 *   - the cell data-testid="student-hint-<lab>-<task>" (next to student-solution-...) shows
 *     admin.student.hint_viewed and the stamp when hint_viewed_at is set, else
 *     admin.student.hint_not_viewed.
 * Course switch (class table /admin/class and live sessions /admin/live)
 *   - a <select> labelled admin.course.switch with options of value multi-engineering and java.
 *     Nothing chosen yet: the requests carry no `course` (the manager's default; the older live
 *     exam pins the bare URL). Choosing java sends GET ...?course=java (class table, its CSV link
 *     too, and live sessions). The choice is kept in localStorage: a new page load starts with it
 *     chosen, and it is shared by both pages. Choosing multi-engineering again no longer asks
 *     for java.
 * Lab screen (/labs/<lab>)
 *   - when GET theory answers 200 there is a tab (role=tab) lab.theory.tab ("Theory") next to the
 *     existing lab.task.tab. On a fresh lab (first task) the theory shows before the task: the
 *     Theory tab is the selected one and the task text is not visible. One click on the Task tab
 *     shows the task, one click on the Theory tab shows the theory again. A 404 no_theory shows no
 *     Theory tab, the task at once and no alert.
 *   - the theory and the hint are rendered as Markdown in the screen's language only. Hebrew
 *     prose reads right to left; code (inline and fenced) is inside an element with dir="ltr",
 *     in both languages.
 *   - a button lab.hint.button ("Hint") for the current task only when the task list says
 *     `has_hint: true` for it. Nothing is requested until the click; the click sends ONE POST
 *     .../tasks/<id>/hint and shows the hint text.
 *
 * i18n keys (flat, both files, same key set, Hebrew in he, not equal to the English text, each
 * English text unique among all English texts)
 *   login.id (existing, new wording), admin.cohorts.course, admin.cohorts.signin,
 *   admin.course.switch, admin.import.text.username, admin.import.error.invalid_username,
 *   admin.student.rename, admin.student.rename.label, admin.student.rename.error.invalid_username,
 *   admin.student.rename.error.username_taken, admin.student.rename.error.not_a_username_class,
 *   admin.student.hint_viewed, admin.student.hint_not_viewed, lab.theory.tab, lab.hint.button
 */
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

import App from "../../src/App";
import en from "../../src/i18n/en.json";
import he from "../../src/i18n/he.json";

type Dict = Record<string, string>;
const EN = en as Dict;
const HE = he as Dict;
// A missing key fails the test with its name instead of searching for the text "undefined".
const strict = (dict: Dict, lang: string): Dict =>
  new Proxy(dict, {
    get(target, key) {
      const value = typeof key === "string" ? target[key] : undefined;
      if (typeof key === "string" && value === undefined) throw new Error(`i18n key ${key} is missing in ${lang}.json`);
      return value;
    },
  });
const DICTS: Record<"en" | "he", Dict> = { en: strict(EN, "en"), he: strict(HE, "he") };
const LANGS = ["en", "he"] as const;
type Lang = (typeof LANGS)[number];

type Reply = { status: number; body?: unknown } | "network";
type Call = { url: string; method: string; path: string; query: URLSearchParams; body?: string };
type Handler = (c: Call) => Reply | undefined;

const ok = (body: unknown): Reply => ({ status: 200, body });
const ADMIN = ok({ kind: "admin", name: "fake-admin" });

/** A fake manager: `handler` answers first, then `base`; anything else is a 404. */
function backend(base: Record<string, Reply>, handler?: Handler): Call[] {
  const calls: Call[] = [];
  vi.spyOn(globalThis, "fetch").mockImplementation((async (url: RequestInfo | URL, init?: RequestInit) => {
    const u = new URL(String(url), "http://localhost");
    const method = (init?.method ?? "GET").toUpperCase();
    const call: Call = {
      url: String(url), method, path: u.pathname, query: u.searchParams,
      body: typeof init?.body === "string" ? init.body : undefined,
    };
    calls.push(call);
    let r: Reply | undefined = handler?.(call) ?? base[`${method} ${u.pathname}`];
    if (r === undefined) r = { status: 404, body: { detail: "Not Found" } };
    if (r === "network") throw new TypeError("offline");
    return {
      ok: r.status >= 200 && r.status < 300,
      status: r.status,
      headers: { get: () => null },
      json: async () => r.body ?? {},
      text: async () => JSON.stringify(r.body ?? {}),
    } as unknown as Response;
  }) as typeof fetch);
  return calls;
}

function at(lang: Lang, path: string) {
  window.history.replaceState({}, "", path);
  window.localStorage.setItem("lf-lang", lang);
  return render(<App />);
}

const HEBREW = /[֐-׿]/;
const visible = (el: Element): boolean => !el.closest("[hidden]") && !el.closest("[style*='display: none']");
const shown = (text: string): boolean => screen.queryAllByText(text, { exact: false }).some(visible);
const bodyOf = (c: Call | undefined): Record<string, unknown> => JSON.parse(c?.body ?? "{}") as Record<string, unknown>;
const optionValues = (select: HTMLElement): string[] =>
  Array.from((select as HTMLSelectElement).options).map((o) => o.value).sort();

beforeEach(() => {
  window.localStorage.clear();
  window.history.replaceState({}, "", "/");
});
afterEach(() => {
  vi.restoreAllMocks();
});

// ------------------------------------------------------------------ i18n files

const KEYS = [
  "login.id", "admin.cohorts.course", "admin.cohorts.signin", "admin.course.switch",
  "admin.import.text.username", "admin.import.error.invalid_username", "admin.student.rename",
  "admin.student.rename.label", "admin.student.rename.error.invalid_username",
  "admin.student.rename.error.username_taken", "admin.student.rename.error.not_a_username_class",
  "admin.student.hint_viewed", "admin.student.hint_not_viewed", "lab.theory.tab", "lab.hint.button",
];

test("both language files have the Java course keys, non-empty, with the same key set", () => {
  expect(Object.keys(HE).sort()).toEqual(Object.keys(EN).sort());
  for (const d of [EN, HE])
    for (const k of KEYS) {
      expect(typeof d[k], k).toBe("string");
      expect(d[k].trim().length, k).toBeGreaterThan(0);
    }
});

test("the Hebrew Java course texts are Hebrew and differ from the English ones", () => {
  for (const k of KEYS) {
    expect(HE[k], k).toMatch(HEBREW);
    expect(HE[k], k).not.toBe(EN[k]);
  }
});

test("every English Java course text is unique among all English texts", () => {
  for (const k of KEYS) {
    const same = Object.keys(EN).filter((o) => o !== k && EN[o] === EN[k]);
    expect(same, k).toEqual([]);
  }
});

test("the pinned texts: the login field, rename, theory and hint", () => {
  expect(EN["login.id"]).toBe("ID or username");
  expect(HE["login.id"]).toBe("ת״ז או שם משתמש");
  expect(EN["admin.student.rename"]).toBe("Assign new username");
  expect(EN["lab.theory.tab"]).toBe("Theory");
  expect(EN["lab.hint.button"]).toBe("Hint");
  expect(EN["admin.import.text.username"]).toContain("username, display name");
  expect(EN["admin.import.text"]).toContain("ID, name");
});

// ------------------------------------------------------------------ login

const STUDENT = ok({ kind: "student", name: "Dana Test" });

async function signIn(lang: Lang, who: string, pw = "class-pass-1") {
  const d = DICTS[lang];
  fireEvent.change(await screen.findByLabelText(d["login.id"]), { target: { value: who } });
  fireEvent.change(screen.getByLabelText(d["login.password"]), { target: { value: pw } });
  fireEvent.click(screen.getByRole("button", { name: d["login.submit"] }));
}
const loginPosts = (calls: Call[]) => calls.filter((c) => c.method === "POST" && c.path === "/api/auth/login");

for (const lang of LANGS) {
  const name = lang === "en" ? "English" : "Hebrew";

  test(`${name}: the login field is labelled "ID or username", stays left to right and has no numeric keypad`, async () => {
    backend({ "GET /api/auth/me": { status: 401, body: { detail: "not_authenticated" } } });
    at(lang, "/");
    const field = (await screen.findByLabelText(DICTS[lang]["login.id"])) as HTMLInputElement;
    expect(field.getAttribute("dir")).toBe("ltr");
    expect(field.getAttribute("inputmode")).not.toBe("numeric");
  });

  test(`${name}: an ID is sent to the login API as typed`, async () => {
    const calls = backend({
      "GET /api/auth/me": { status: 401, body: { detail: "not_authenticated" } },
      "POST /api/auth/login": STUDENT,
    });
    at(lang, "/");
    await signIn(lang, "123456782");
    await waitFor(() => expect(loginPosts(calls)).toHaveLength(1));
    expect(bodyOf(loginPosts(calls)[0])).toEqual({ id: "123456782", password: "class-pass-1" });
  });

  test(`${name}: a username is sent in the same field, in the spelling the server normalizes`, async () => {
    const calls = backend({
      "GET /api/auth/me": { status: 401, body: { detail: "not_authenticated" } },
      "POST /api/auth/login": STUDENT,
    });
    at(lang, "/");
    await signIn(lang, "Dana.K ");
    await waitFor(() => expect(loginPosts(calls)).toHaveLength(1));
    const sent = bodyOf(loginPosts(calls)[0]);
    expect(Object.keys(sent).sort()).toEqual(["id", "password"]);
    expect(String(sent.id).trim().toLowerCase()).toBe("dana.k");
    expect(sent.password).toBe("class-pass-1");
  });

  test(`${name}: a refused sign-in shows the one generic message, whichever kind was typed`, async () => {
    backend({
      "GET /api/auth/me": { status: 401, body: { detail: "not_authenticated" } },
      "POST /api/auth/login": { status: 401, body: { detail: "invalid_credentials" } },
    });
    at(lang, "/");
    await signIn(lang, "dana.k");
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain(DICTS[lang]["login.error.invalid_credentials"]);
  });
}

// ------------------------------------------------------------------ classes: create form and import

type Cohort = { id: number; name: string; access_until: string; students: number; course: string; signin: string };
const FUTURE = new Date(Date.now() + 30 * 86_400_000).toISOString().slice(0, 10);
const COHORTS: Cohort[] = [
  { id: 7, name: "Fake ID class", access_until: FUTURE, students: 1, course: "multi-engineering", signin: "id" },
  { id: 9, name: "Fake Java class", access_until: FUTURE, students: 2, course: "java", signin: "username" },
];

function cohortsBackend(extra: Record<string, Reply> = {}): Call[] {
  return backend({
    "GET /api/auth/me": ADMIN,
    "GET /api/admin/cohorts": ok(COHORTS),
    "POST /api/admin/cohorts": { status: 201, body: { ...COHORTS[1], id: 11 } },
    ...extra,
  });
}
const cohortPosts = (calls: Call[]) => calls.filter((c) => c.method === "POST" && c.path === "/api/admin/cohorts");

async function fillCreate(lang: Lang, choose?: { course: string; signin: string }) {
  const d = DICTS[lang];
  fireEvent.change(await screen.findByLabelText(d["admin.cohorts.name"]), { target: { value: "Fake new class" } });
  fireEvent.change(screen.getByLabelText(d["admin.cohorts.password"]), { target: { value: "class-pass-2" } });
  fireEvent.change(screen.getByLabelText(d["admin.cohorts.access"]), { target: { value: FUTURE } });
  if (choose) {
    fireEvent.change(screen.getByLabelText(d["admin.cohorts.course"]), { target: { value: choose.course } });
    fireEvent.change(screen.getByLabelText(d["admin.cohorts.signin"]), { target: { value: choose.signin } });
  }
  fireEvent.click(screen.getByRole("button", { name: d["admin.cohorts.create"] }));
}

for (const lang of LANGS) {
  const name = lang === "en" ? "English" : "Hebrew";
  const d = DICTS[lang];

  test(`${name}: the class create form offers the two courses and the two sign-in kinds, with today's defaults`, async () => {
    cohortsBackend();
    at(lang, "/admin");
    const course = (await screen.findByLabelText(d["admin.cohorts.course"])) as HTMLSelectElement;
    const signin = screen.getByLabelText(d["admin.cohorts.signin"]) as HTMLSelectElement;
    expect(optionValues(course)).toEqual(["java", "multi-engineering"]);
    expect(optionValues(signin)).toEqual(["id", "username"]);
    expect(course.value).toBe("multi-engineering");
    expect(signin.value).toBe("id");
  });

  test(`${name}: creating a class without touching the choices makes a multi-engineering ID class`, async () => {
    const calls = cohortsBackend();
    at(lang, "/admin");
    await fillCreate(lang);
    await waitFor(() => expect(cohortPosts(calls)).toHaveLength(1));
    const sent = bodyOf(cohortPosts(calls)[0]);
    expect(sent.name).toBe("Fake new class");
    expect(sent.course ?? "multi-engineering").toBe("multi-engineering");
    expect(sent.signin ?? "id").toBe("id");
  });

  test(`${name}: creating a Java class with username sign-in sends both choices`, async () => {
    const calls = cohortsBackend();
    at(lang, "/admin");
    await fillCreate(lang, { course: "java", signin: "username" });
    await waitFor(() => expect(cohortPosts(calls)).toHaveLength(1));
    const sent = bodyOf(cohortPosts(calls)[0]);
    expect(sent.course).toBe("java");
    expect(sent.signin).toBe("username");
    expect(sent.name).toBe("Fake new class");
    expect(sent.access_until).toBe(FUTURE);
  });

  test(`${name}: the import help matches the kind of the chosen class`, async () => {
    cohortsBackend();
    at(lang, "/admin");
    // the first class is an ID class
    expect(await screen.findByLabelText(d["admin.import.text"])).toBeTruthy();
    expect(screen.queryByLabelText(d["admin.import.text.username"])).toBeNull();
    // the Java class takes "username, display name"
    fireEvent.change(screen.getByLabelText(d["admin.import.cohort"]), { target: { value: "9" } });
    expect(await screen.findByLabelText(d["admin.import.text.username"])).toBeTruthy();
    expect(screen.queryByLabelText(d["admin.import.text"])).toBeNull();
    // and back
    fireEvent.change(screen.getByLabelText(d["admin.import.cohort"]), { target: { value: "7" } });
    expect(await screen.findByLabelText(d["admin.import.text"])).toBeTruthy();
  });

  test(`${name}: importing into a username class posts the lines and shows an invalid-username row`, async () => {
    const calls = cohortsBackend({
      "POST /api/admin/cohorts/9/import": ok({
        added: 1,
        rows: [
          { line: 1, status: "added" },
          { line: 2, status: "error", code: "invalid_username" },
        ],
      }),
    });
    at(lang, "/admin");
    await screen.findByLabelText(d["admin.import.text"]);
    fireEvent.change(screen.getByLabelText(d["admin.import.cohort"]), { target: { value: "9" } });
    const text = await screen.findByLabelText(d["admin.import.text.username"]);
    fireEvent.change(text, { target: { value: "dana.k, Dana Fake\n9bad, Bad Fake" } });
    fireEvent.click(screen.getByRole("button", { name: d["admin.import.submit"] }));
    const row = await screen.findByTestId("import-row-2");
    expect(row.textContent).toContain(d["admin.import.error.invalid_username"]);
    expect(screen.getByTestId("import-row-1").textContent).toContain(d["admin.import.row_added"]);
    const post = calls.find((c) => c.method === "POST" && c.path === "/api/admin/cohorts/9/import");
    expect(bodyOf(post).text).toBe("dana.k, Dana Fake\n9bad, Bad Fake");
  });
}

// ------------------------------------------------------------------ student page: rename and hint views

const KEY = "bbbbbbbb-0000-4000-8000-000000000001";
const VIEWED = "2026-12-01T10:30:00+00:00";

const studentBody = (note: string | null = null) => ({
  key: KEY, name: "Fake Dana", cohort: "Fake Java class", note, disabled: false,
  access_until: null, cohort_access_until: FUTURE,
  labs: [
    {
      id: "java-1", title: { en: "Variables and types", he: "משתנים וטיפוסים" },
      status: "1/2", tasks_passed: 1, tasks_total: 2, attempts: 3, flags: [],
      tasks: [
        { id: "01-first", passed: true, attempts: 1, seconds: 60, median_seconds: 70, solution_viewed_at: null, hint_viewed_at: VIEWED },
        { id: "02-second", passed: false, attempts: 2, seconds: null, median_seconds: null, solution_viewed_at: null, hint_viewed_at: null },
      ],
    },
  ],
});
const studentBackend = (extra: Record<string, Reply> = {}, handler?: Handler) =>
  backend(
    {
      "GET /api/auth/me": ADMIN,
      [`GET /api/admin/students/${KEY}`]: ok(studentBody()),
      ...extra,
    },
    handler,
  );
const renamePosts = (calls: Call[]) => calls.filter((c) => c.method === "POST" && c.path === `/api/admin/students/${KEY}/username`);

for (const lang of LANGS) {
  const name = lang === "en" ? "English" : "Hebrew";
  const d = DICTS[lang];
  const input = async () => (await screen.findByLabelText(d["admin.student.rename.label"])) as HTMLInputElement;
  const assign = () => screen.getByRole("button", { name: d["admin.student.rename"] });

  test(`${name}: "Assign new username" sends the typed username to the rename route and clears the field`, async () => {
    const calls = studentBackend({ [`POST /api/admin/students/${KEY}/username`]: ok(studentBody()) });
    at(lang, `/admin/students/${KEY}`);
    const field = await input();
    fireEvent.change(field, { target: { value: "dana.k2" } });
    fireEvent.click(assign());
    await waitFor(() => expect(renamePosts(calls)).toHaveLength(1));
    expect(bodyOf(renamePosts(calls)[0])).toEqual({ username: "dana.k2" });
    await waitFor(() => expect(field.value).toBe(""));
    expect(screen.queryAllByRole("alert")).toHaveLength(0);
  });

  for (const [status, detail] of [
    [422, "invalid_username"],
    [409, "username_taken"],
    [409, "not_a_username_class"],
  ] as const) {
    test(`${name}: a ${status} ${detail} answer of the rename route is shown in words, the input keeps its text`, async () => {
      const calls = studentBackend({ [`POST /api/admin/students/${KEY}/username`]: { status, body: { detail } } });
      at(lang, `/admin/students/${KEY}`);
      const field = await input();
      fireEvent.change(field, { target: { value: "x1" } });
      fireEvent.click(assign());
      await waitFor(() => expect(renamePosts(calls)).toHaveLength(1));
      const alert = await screen.findByRole("alert");
      expect(alert.textContent).toContain(d[`admin.student.rename.error.${detail}`]);
      expect(field.value).toBe("x1");
    });
  }

  test(`${name}: the student page shows which tasks had their hint opened`, async () => {
    studentBackend();
    at(lang, `/admin/students/${KEY}`);
    const opened = await screen.findByTestId("student-hint-java-1-01-first");
    expect(opened.textContent).toContain(d["admin.student.hint_viewed"]);
    expect(opened.textContent).toContain("2026-12-01");
    const not = screen.getByTestId("student-hint-java-1-02-second");
    expect(not.textContent).toContain(d["admin.student.hint_not_viewed"]);
    expect(not.textContent).not.toContain(d["admin.student.hint_viewed"] + ":");
  });
}

// ------------------------------------------------------------------ teacher views: the course switch

const TABLE_ME = { labs: [{ id: "linux-1", title: { en: "Linux basics", he: "יסודות לינוקס" } }], rows: [] };
const TABLE_JAVA = {
  labs: [{ id: "java-1", title: { en: "Variables and types", he: "משתנים וטיפוסים" } }],
  rows: [
    {
      key: KEY, name: "Fake Dana", cohort: "Fake Java class", last_activity: null,
      cells: { "java-1": { status: "done", flag: false } },
    },
  ],
};
const LIVE_JAVA = {
  sessions: [
    {
      id: "5b1c2f0e-4444-4a6e-9a11-000000000004", key: KEY, name: "Fake Dana", cohort: "Fake Java class",
      lab_id: "java-1", lab_title: { en: "Variables and types", he: "משתנים וטיפוסים" },
      started_at: "2026-12-09T09:15:00+00:00", last_heartbeat: null,
    },
  ],
};

const asked = (c: Call) => c.query.get("course");
const classGets = (calls: Call[]) => calls.filter((c) => c.method === "GET" && c.path === "/api/admin/class");
const liveGets = (calls: Call[]) => calls.filter((c) => c.method === "GET" && c.path === "/api/admin/live");

function teacherBackend(): Call[] {
  return backend(
    { "GET /api/auth/me": ADMIN, "GET /api/admin/cohorts": ok([]) },
    (c) => {
      if (c.method !== "GET") return undefined;
      if (c.path === "/api/admin/class") return ok(asked(c) === "java" ? TABLE_JAVA : TABLE_ME);
      if (c.path === "/api/admin/live") return ok(asked(c) === "java" ? LIVE_JAVA : { sessions: [] });
      return undefined;
    },
  );
}

for (const lang of LANGS) {
  const name = lang === "en" ? "English" : "Hebrew";
  const d = DICTS[lang];
  const sw = async () => (await screen.findByLabelText(d["admin.course.switch"])) as HTMLSelectElement;

  test(`${name}: the class table has a course switch; java asks for the Java course and its CSV`, async () => {
    const calls = teacherBackend();
    at(lang, "/admin/class");
    const select = await sw();
    expect(optionValues(select)).toEqual(["java", "multi-engineering"]);
    expect(select.value).toBe("multi-engineering");
    await waitFor(() => expect(classGets(calls).length).toBeGreaterThan(0));
    expect(asked(classGets(calls)[0]), "nothing chosen: no course asked").toBeNull();
    fireEvent.change(select, { target: { value: "java" } });
    await screen.findByText("Fake Dana");
    expect(asked(classGets(calls).at(-1)!)).toBe("java");
    const csv = screen.getByRole("link", { name: d["admin.class.csv"] });
    expect(csv.getAttribute("href")).toContain("course=java");
    // back to the first course
    fireEvent.change(select, { target: { value: "multi-engineering" } });
    await waitFor(() => expect(screen.queryByText("Fake Dana")).toBeNull());
    expect(asked(classGets(calls).at(-1)!) ?? "multi-engineering").toBe("multi-engineering");
  });

  test(`${name}: the course choice is remembered by the browser`, async () => {
    const calls = teacherBackend();
    const first = at(lang, "/admin/class");
    fireEvent.change(await sw(), { target: { value: "java" } });
    await screen.findByText("Fake Dana");
    first.unmount();
    calls.length = 0;
    // a new page load, same browser storage
    at(lang, "/admin/class");
    const select = await sw();
    expect(select.value).toBe("java");
    await screen.findByText("Fake Dana");
    expect(classGets(calls).length).toBeGreaterThan(0);
    for (const c of classGets(calls)) expect(asked(c)).toBe("java");
  });

  test(`${name}: live sessions have the same switch, and the choice is shared with the class table`, async () => {
    const calls = teacherBackend();
    at(lang, "/admin/class");
    fireEvent.change(await sw(), { target: { value: "java" } });
    await screen.findByText("Fake Dana");
    fireEvent.click(screen.getByRole("link", { name: d["admin.nav.live"] }));
    const select = await sw();
    expect(select.value).toBe("java");
    await screen.findByTestId("live-row-0");
    expect(liveGets(calls).length).toBeGreaterThan(0);
    for (const c of liveGets(calls)) expect(asked(c)).toBe("java");
    // switch back on this page
    fireEvent.change(select, { target: { value: "multi-engineering" } });
    await waitFor(() => expect(screen.queryByTestId("live-row-0")).toBeNull());
    expect(asked(liveGets(calls).at(-1)!) ?? "multi-engineering").toBe("multi-engineering");
  });

  test(`${name}: live sessions of the default course ask for no course`, async () => {
    const calls = teacherBackend();
    at(lang, "/admin/live");
    expect((await sw()).value).toBe("multi-engineering");
    await waitFor(() => expect(liveGets(calls).length).toBeGreaterThan(0));
    expect(asked(liveGets(calls)[0])).toBeNull();
  });
}

// ------------------------------------------------------------------ lab screen: theory and hints

const SID = "sess-838";
const API = `/api/sessions/${SID}`;

const THEORY = {
  en: "## EN-theory-heading\n\nEN-theory-prose with `int inlinecode` inside.\n\n```java\nint blockcode = 1;\n```\n",
  he: "## HE-theory-heading\n\nHE-theory-prose עם `int inlinecode` בפנים.\n\n```java\nint blockcode = 1;\n```\n",
};
const HINT = {
  en: "EN-hint-prose try `String inlinehint` first.\n\n```java\nString blockhint = \"x\";\n```\n",
  he: "HE-hint-prose נסו `String inlinehint` קודם.\n\n```java\nString blockhint = \"x\";\n```\n",
};

const taskDetail = (id: string, index: number) => ({
  id, index, total: 2, kind: "hands-on", state: "shown", solution_available: false,
  title: { en: `EN-title-${id}`, he: `HE-title-${id}` },
  text: { en: `EN-task-text-${id}\n`, he: `HE-task-text-${id}\n` },
  checklist: [{ en: "The file exists", he: "הקובץ קיים" }],
});
const taskEntry = (id: string, index: number, has_hint: boolean) => ({
  id, index, kind: "hands-on", title: { en: `EN-title-${id}`, he: `HE-title-${id}` }, state: "shown", has_hint,
});

type LabOpts = { theory?: Reply; hints?: [boolean, boolean]; current?: string; hint?: Reply };
function labBackend(o: LabOpts = {}): Call[] {
  const current = o.current ?? "01-first";
  const [h1, h2] = o.hints ?? [true, false];
  return backend({
    "GET /api/auth/me": ok({ kind: "student", name: "Dana Test" }),
    "GET /api/labs": ok([]),
    "GET /api/sessions/current": ok({
      id: SID, lab_id: "java-1", status: "running", expires_at: new Date(Date.now() + 45 * 60_000).toISOString(),
    }),
    [`GET ${API}/tasks/current`]: ok(taskDetail(current, current === "01-first" ? 1 : 2)),
    [`GET ${API}/tasks`]: ok({
      lab_id: "java-1", current,
      tasks: [taskEntry("01-first", 1, h1), taskEntry("02-second", 2, h2)],
    }),
    [`GET ${API}/theory`]: o.theory ?? { status: 404, body: { detail: "no_theory" } },
    [`POST ${API}/tasks/${current}/hint`]: o.hint ?? ok({ hint: HINT }),
    [`POST ${API}/heartbeat`]: { status: 204 },
  });
}
const hintPosts = (calls: Call[]) => calls.filter((c) => c.method === "POST" && c.path.endsWith("/hint"));

async function openLab(lang: Lang) {
  at(lang, "/labs/java-1");
  await screen.findByTestId("task-panel");
}
const tabNamed = (name: string) => screen.queryByRole("tab", { name });
const dirOf = (el: Element) => el.closest("[dir]")?.getAttribute("dir");

for (const lang of LANGS) {
  const name = lang === "en" ? "English" : "Hebrew";
  const d = DICTS[lang];
  const up = lang.toUpperCase();
  const other = lang === "en" ? "HE" : "EN";

  test(`${name}: the Theory shows before the first task and is one click away from it`, async () => {
    labBackend({ theory: ok({ theory: THEORY }) });
    await openLab(lang);
    const theoryTab = await waitFor(() => {
      const t = tabNamed(d["lab.theory.tab"]);
      expect(t, "a Theory tab").not.toBeNull();
      return t!;
    });
    await waitFor(() => expect(shown(`${up}-theory-prose`)).toBe(true));
    expect(theoryTab.getAttribute("aria-selected")).toBe("true");
    expect(shown(`${up}-task-text-01-first`), "the task waits behind the theory").toBe(false);
    // one click: the task
    fireEvent.click(screen.getByRole("tab", { name: d["lab.task.tab"] }));
    await waitFor(() => expect(shown(`${up}-task-text-01-first`)).toBe(true));
    expect(shown(`${up}-theory-prose`)).toBe(false);
    // one click: the theory again
    fireEvent.click(screen.getByRole("tab", { name: d["lab.theory.tab"] }));
    await waitFor(() => expect(shown(`${up}-theory-prose`)).toBe(true));
    expect(shown(`${up}-task-text-01-first`)).toBe(false);
  });

  test(`${name}: the theory is Markdown in the screen's language; code stays left to right`, async () => {
    labBackend({ theory: ok({ theory: THEORY }) });
    await openLab(lang);
    const heading = await screen.findByText(`${up}-theory-heading`);
    expect(heading.tagName, "a Markdown heading, not the raw ## text").toMatch(/^H[1-6]$/);
    expect(screen.queryByText(`${other}-theory-prose`, { exact: false })).toBeNull();
    const prose = screen.getByText(`${up}-theory-prose`, { exact: false });
    expect(dirOf(prose), "prose follows the language").toBe(lang === "he" ? "rtl" : "ltr");
    const inline = screen.getByText("int inlinecode");
    const block = screen.getByText("int blockcode = 1;");
    expect(block.closest("pre"), "the fenced block is a <pre>").not.toBeNull();
    for (const el of [inline, block]) expect(dirOf(el), "code is dir=ltr").toBe("ltr");
    expect(document.body.textContent).not.toContain("```");
  });

  test(`${name}: a lab without theory shows no Theory tab and the task at once`, async () => {
    labBackend();
    await openLab(lang);
    await waitFor(() => expect(shown(`${up}-task-text-01-first`)).toBe(true));
    expect(tabNamed(d["lab.theory.tab"])).toBeNull();
    expect(screen.queryAllByRole("alert")).toHaveLength(0);
  });

  test(`${name}: the Hint button shows for a task with a hint, asks nothing until clicked, then shows the hint`, async () => {
    const calls = labBackend({ hints: [true, false] });
    await openLab(lang);
    const button = await screen.findByRole("button", { name: d["lab.hint.button"] });
    expect(hintPosts(calls), "nothing is requested before the click").toHaveLength(0);
    expect(shown(`${up}-hint-prose`)).toBe(false);
    fireEvent.click(button);
    await waitFor(() => expect(shown(`${up}-hint-prose`)).toBe(true));
    expect(hintPosts(calls)).toHaveLength(1);
    expect(hintPosts(calls)[0].path).toBe(`${API}/tasks/01-first/hint`);
    expect(screen.queryByText(`${other}-hint-prose`, { exact: false })).toBeNull();
    const prose = screen.getByText(`${up}-hint-prose`, { exact: false });
    expect(dirOf(prose)).toBe(lang === "he" ? "rtl" : "ltr");
    for (const el of [screen.getByText("String inlinehint"), screen.getByText('String blockhint = "x";')])
      expect(dirOf(el), "code is dir=ltr").toBe("ltr");
  });

  test(`${name}: no Hint button for a task whose list entry has no hint`, async () => {
    const calls = labBackend({ hints: [false, true] });
    await openLab(lang);
    await waitFor(() => expect(shown(`${up}-task-text-01-first`)).toBe(true));
    // let the task list arrive before looking for an absent button
    await waitFor(() => expect(calls.some((c) => c.method === "GET" && c.path === `${API}/tasks`)).toBe(true));
    expect(screen.queryByRole("button", { name: d["lab.hint.button"] })).toBeNull();
    expect(hintPosts(calls)).toHaveLength(0);
  });

  test(`${name}: the Hint button follows the current task (the second has a hint, the first has not)`, async () => {
    labBackend({ hints: [false, true], current: "02-second" });
    await openLab(lang);
    await screen.findByRole("button", { name: d["lab.hint.button"] });
    expect(shown(`${up}-task-text-02-second`)).toBe(true);
  });
}
