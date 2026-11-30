/**
 * Exam for #436 criterion 1: a fault in the task pane recovers when the data turns valid again.
 *
 * The pane boundary (#430) used to be keyed on the task id and language only, so a fault stayed
 * after a move that brought the SAME task id back with valid data, and after a change of view
 * (open-tasks list, done view, Solution tab). Wanted: once the data is valid the pane shows it,
 * not the fallback alert. Still-bad data keeps showing the alert (the boundary stays).
 *
 * Covered: Restart with valid data (open-tasks list fault and task view fault); a move from the
 * faulted open-tasks list to the done view and to a valid open-tasks list; a move from a faulted
 * task view to a valid open-tasks list; the Solution tab after a task view fault; still-bad data
 * keeping the alert in each of these.
 *
 * Reaching the faults (all by moves, so the terminal iframe exists first):
 *  - open-tasks list: a passed quiz, Next answers 409 no_next_task, GET /tasks lists a task whose
 *    title is null; the list throws while rendering.
 *  - task view: Next returns a hands-on task whose title is null (or a passed quiz whose
 *    options hold a null).
 */
import { fireEvent, render, screen, within } from "@testing-library/react";

import App from "../../src/App";
import en from "../../src/i18n/en.json";

type Reply = { status: number; body?: unknown };
type Handler = Reply | (() => Reply);

const ALERT = "This task could not be displayed.";
const SID = "sess-436";
const API = `/api/sessions/${SID}`;
const ok = (body: unknown): Reply => ({ status: 200, body });
const conflict = (detail: string): Reply => ({ status: 409, body: { detail } });

const QUIZ = {
  id: "01-pwd-ls", index: 1, total: 2, kind: "quiz", state: "passed",
  title: { en: "Which command lists files?", he: "איזו פקודה מציגה קבצים?" },
  question: { en: "Which command lists files?", he: "איזו פקודה מציגה קבצים?" },
  options: [{ en: "pwd", he: "pwd" }, { en: "ls", he: "ls" }],
};
const HANDS = {
  id: "02-make-file", index: 2, total: 2, kind: "hands-on", state: "shown",
  title: { en: "Make a file", he: "יוצרים קובץ" },
  text: { en: "Create a file called notes.txt.", he: "צרו קובץ." },
  checklist: [{ en: "notes.txt exists", he: "הקובץ קיים" }],
  solution_available: true,
};
const HANDS_BAD_TITLE = { ...HANDS, title: null };
const SOLUTION = { en: "EN-solution-prose: run touch notes.txt", he: "HE-solution-prose" };

const listOf = (title: unknown, state = "shown") => ({
  lab_id: "linux-1", current: null,
  tasks: [
    { id: QUIZ.id, index: 1, kind: "quiz", title: QUIZ.title, state: "passed" },
    { id: HANDS.id, index: 2, kind: "hands-on", title, state },
  ],
});

function backend(extra: Record<string, Handler>) {
  const all: Record<string, Handler> = {
    "GET /api/auth/me": ok({ kind: "student", name: "Dana Test" }),
    "GET /api/labs": ok([]),
    "GET /api/sessions/current": ok({
      id: SID, lab_id: "linux-1", status: "running", expires_at: new Date(Date.now() + 45 * 60_000).toISOString(),
    }),
    [`POST ${API}/heartbeat`]: { status: 204 },
    ...extra,
  };
  vi.spyOn(globalThis, "fetch").mockImplementation((async (url: RequestInfo | URL, init?: RequestInit) => {
    const method = (init?.method ?? "GET").toUpperCase();
    const h = all[`${method} ${String(url)}`] ?? { status: 404, body: { detail: "Not Found" } };
    const r = typeof h === "function" ? h() : h;
    return {
      ok: r.status >= 200 && r.status < 300,
      status: r.status,
      headers: { get: () => null },
      json: async () => r.body ?? {},
      text: async () => JSON.stringify(r.body ?? {}),
    } as unknown as Response;
  }) as typeof fetch);
}

const panel = () => screen.getByTestId("task-panel");
const press = (name: string) => fireEvent.click(within(panel()).getByRole("button", { name }));
const alertIn = () => within(panel()).queryByRole("alert");

async function openLab() {
  window.history.replaceState({}, "", "/labs/linux-1");
  window.localStorage.setItem("lf-lang", "en");
  render(<App />);
  await screen.findByTestId("task-panel");
}
/** The quiz is shown as passed, so Next is there. */
async function pressNext() {
  fireEvent.click(await within(panel()).findByRole("button", { name: en["lab.next"] }));
}

beforeEach(() => {
  window.localStorage.clear();
  window.history.replaceState({}, "", "/");
  vi.spyOn(console, "error").mockImplementation(() => {}); // React logs the caught render error
});
afterEach(() => {
  vi.restoreAllMocks();
});

describe("a fault in the open-tasks list", () => {
  const faulty = (restart: Handler, extra: Record<string, Handler> = {}) =>
    backend({
      [`GET ${API}/tasks/current`]: ok(QUIZ),
      [`POST ${API}/tasks/current/next`]: conflict("no_next_task"),
      [`GET ${API}/tasks`]: ok(listOf(null)),
      [`POST ${API}/tasks/current/restart`]: restart,
      ...extra,
    });

  test("the fault shows the fallback alert (setup of the recovery cases)", async () => {
    faulty(ok(QUIZ));
    await openLab();
    await pressNext();
    const alert = await within(panel()).findByRole("alert");
    expect(alert.textContent).toBe(ALERT);
  });

  test("Restart returning the same task id with valid data shows the task, not the alert", async () => {
    faulty(ok(QUIZ));
    await openLab();
    await pressNext();
    await within(panel()).findByRole("alert");
    press(en["lab.restart"]);
    expect(await within(panel()).findByRole("heading", { name: QUIZ.title.en })).toBeTruthy();
    expect(alertIn(), "no fallback alert any more").toBeNull();
    expect(screen.queryAllByRole("alert")).toHaveLength(0);
  });

  test("Restart that returns still-bad data keeps showing the fallback alert", async () => {
    faulty(ok({ ...QUIZ, title: null, options: [null] }));
    await openLab();
    await pressNext();
    await within(panel()).findByRole("alert");
    press(en["lab.restart"]);
    await screen.findByRole("button", { name: en["lab.restart"] });
    const alert = await within(panel()).findByRole("alert");
    expect(alert.textContent).toBe(ALERT);
    expect(screen.getAllByRole("alert"), "exactly one alert").toHaveLength(1);
  });

  test("a view change to the done view (Skip, every task now passed) shows the done view, not the alert", async () => {
    let reads = 0;
    faulty(ok(QUIZ), {
      [`POST ${API}/tasks/current/skip`]: conflict("no_next_task"),
      [`GET ${API}/tasks`]: () => ok(listOf(++reads === 1 ? null : HANDS.title, reads === 1 ? "shown" : "passed")),
    });
    await openLab();
    await pressNext();
    await within(panel()).findByRole("alert");
    press(en["lab.skip"]);
    expect(await screen.findByText(en["lab.complete"], { exact: false })).toBeTruthy();
    expect(alertIn(), "no fallback alert in the done view").toBeNull();
  });

  test("a view change to a valid open-tasks list (Skip, same task still open, now valid) shows the list, not the alert", async () => {
    let reads = 0;
    faulty(ok(QUIZ), {
      [`POST ${API}/tasks/current/skip`]: conflict("no_next_task"),
      [`GET ${API}/tasks`]: () => ok(listOf(++reads === 1 ? null : HANDS.title)),
    });
    await openLab();
    await pressNext();
    await within(panel()).findByRole("alert");
    press(en["lab.skip"]);
    expect(await within(panel()).findByText(HANDS.title.en)).toBeTruthy();
    expect(alertIn(), "no fallback alert over the valid list").toBeNull();
    expect(screen.queryAllByRole("alert")).toHaveLength(0);
  });

  test("a view change that keeps the bad list (Skip, task still open) keeps the fallback alert", async () => {
    faulty(ok(QUIZ), { [`POST ${API}/tasks/current/skip`]: conflict("no_next_task") });
    await openLab();
    await pressNext();
    await within(panel()).findByRole("alert");
    press(en["lab.skip"]);
    await screen.findByRole("button", { name: en["lab.skip"] });
    expect((await within(panel()).findByRole("alert")).textContent).toBe(ALERT);
  });
});

describe("a fault in the task view", () => {
  const faulty = (restart: Reply) =>
    backend({
      [`GET ${API}/tasks/current`]: ok(QUIZ),
      [`POST ${API}/tasks/current/next`]: ok(HANDS_BAD_TITLE),
      [`POST ${API}/tasks/${HANDS.id}/solution`]: ok({ solution: SOLUTION }),
      [`POST ${API}/tasks/current/restart`]: restart,
    });

  test("Restart returning the same task id with valid data shows the task, not the alert", async () => {
    faulty(ok(HANDS));
    await openLab();
    await pressNext();
    expect((await within(panel()).findByRole("alert")).textContent).toBe(ALERT);
    press(en["lab.restart"]);
    expect(await within(panel()).findByRole("heading", { name: HANDS.title.en })).toBeTruthy();
    expect(alertIn()).toBeNull();
  });

  test("switching to the Solution tab after the fault shows the solution, not the alert", async () => {
    faulty(ok(HANDS));
    await openLab();
    await pressNext();
    await within(panel()).findByRole("alert");
    fireEvent.click(within(panel()).getByRole("tab", { name: en["lab.solution.tab"] }));
    expect(await within(panel()).findByText(/EN-solution-prose/)).toBeTruthy();
    expect(alertIn()).toBeNull();
  });

  test("with the data still bad, Restart keeps showing the fallback alert", async () => {
    faulty(ok(HANDS_BAD_TITLE));
    await openLab();
    await pressNext();
    await within(panel()).findByRole("alert");
    press(en["lab.restart"]);
    await screen.findByRole("button", { name: en["lab.restart"] });
    expect((await within(panel()).findByRole("alert")).textContent).toBe(ALERT);
    expect(screen.getAllByRole("alert")).toHaveLength(1);
  });

  test("a move into a valid open-tasks list (Next answers no_next_task) shows the list, not the alert", async () => {
    const BAD_QUIZ = { ...QUIZ, options: [null] };
    let nexts = 0;
    backend({
      [`GET ${API}/tasks/current`]: ok(QUIZ),
      [`POST ${API}/tasks/current/next`]: () => (++nexts === 1 ? ok(BAD_QUIZ) : conflict("no_next_task")),
      [`GET ${API}/tasks`]: ok(listOf(HANDS.title)),
    });
    await openLab();
    await pressNext();
    expect((await within(panel()).findByRole("alert")).textContent).toBe(ALERT);
    await pressNext();
    expect(await within(panel()).findByText(HANDS.title.en)).toBeTruthy();
    expect(alertIn(), "no fallback alert over the valid list").toBeNull();
    expect(screen.queryAllByRole("alert")).toHaveLength(0);
  });
});
