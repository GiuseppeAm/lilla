import { api } from "../api";
import { clear, field, h, tagInput, toast } from "../dom";
import { t } from "../i18n";
import type {
  NotifyResultOut,
  ScanResultOut,
  ScheduleData,
  ScoringResultOut,
  SearchProfileOut,
} from "../types";

type LastResult = { scan: ScanResultOut; score: ScoringResultOut | null; notify: NotifyResultOut | null } | null;

let schedule: ScheduleData | null = null;
let searchProfile: SearchProfileOut | null = null;
let loaded = false;
let running = false;
let lastResult: LastResult = null;
let host: HTMLElement;

export function scanView(): HTMLElement {
  host = h("div");
  if (!loaded) {
    void load();
    renderLoading();
  } else {
    render();
  }
  return host;
}

async function load(): Promise<void> {
  try {
    [schedule, searchProfile] = await Promise.all([
      api.getSchedule(),
      api.getSearchProfile(),
    ]);
  } catch (e) {
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
  } finally {
    loaded = true;
    render();
  }
}

function renderLoading(): void {
  clear(host);
  const lines = [40, 90, 70].map((w) => h("div", { class: "skeleton sk-line", style: `width:${w}%` }));
  host.append(h("div", { class: "content" }, h("div", { class: "panel" }, ...lines)));
}

async function saveSchedule(data: ScheduleData, btn: HTMLButtonElement): Promise<void> {
  btn.disabled = true;
  const label = btn.textContent;
  btn.replaceChildren(h("span", { class: "spin" }), t("btn.saving"));
  try {
    schedule = await api.saveSchedule(data);
    toast(t("toast.saved"));
    render();
  } catch (e) {
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
  } finally {
    btn.disabled = false;
    btn.textContent = label;
  }
}

function scheduleSection(sched: ScheduleData): HTMLElement {
  const draft: ScheduleData = { days: [...sched.days], time_of_day: sched.time_of_day };
  const dayButtons: HTMLButtonElement[] = [];

  const noteBox = h("div", { class: "schedule-note" });
  const renderNote = () => {
    clear(noteBox);
    noteBox.append(draft.days.length === 0 ? t("schedule.none") : t("schedule.note"));
  };

  for (let d = 0; d < 7; d++) {
    const btn = h(
      "button",
      {
        type: "button",
        "aria-pressed": draft.days.includes(d),
        onclick: () => {
          const i = draft.days.indexOf(d);
          if (i >= 0) draft.days.splice(i, 1);
          else draft.days.push(d);
          btn.setAttribute("aria-pressed", String(draft.days.includes(d)));
          renderNote();
        },
      },
      t(`day.${d}`),
    );
    dayButtons.push(btn);
  }

  const timeInput = h("input", { type: "time", class: "schedule-time", value: draft.time_of_day }) as HTMLInputElement;
  timeInput.addEventListener("input", () => {
    draft.time_of_day = timeInput.value || draft.time_of_day;
  });

  const saveBtn = h("button", { class: "btn btn-secondary", type: "button" }, t("btn.save"));
  saveBtn.addEventListener("click", () => void saveSchedule(draft, saveBtn as HTMLButtonElement));

  renderNote();

  return h(
    "section",
    { class: "section" },
    h(
      "div",
      { class: "panel" },
      h("div", { class: "eyebrow" }, t("schedule.title")),
      h("p", { class: "hint", style: "margin:-0.3rem 0 1rem" }, t("schedule.sub")),
      h("div", { class: "schedule-row" }, h("div", { class: "daypicker" }, ...dayButtons), field(t("schedule.time"), timeInput), saveBtn),
      noteBox,
      lastAutoRunBlock(sched),
    ),
  );
}

function lastAutoRunBlock(sched: ScheduleData): HTMLElement {
  if (!sched.last_run_at) {
    return h("div", { class: "hint", style: "margin-top:0.8rem" }, `${t("schedule.lastAuto")}: ${t("schedule.lastAutoNever")}`);
  }
  const date = new Date(sched.last_run_at).toLocaleString(undefined, {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
  const s = sched.last_run_summary;
  const summary = t("schedule.lastAutoSummary")
    .replace("{date}", date)
    .replace("{new}", String(s?.new_opportunities ?? 0))
    .replace("{scored}", String(s?.scored ?? 0))
    .replace("{notified}", String(s?.notified ?? 0));
  const body: HTMLElement[] = [h("p", { class: "hint", style: "margin:0.8rem 0 0" }, `${t("schedule.lastAuto")}: ${summary}`)];
  const err = errorsList(s?.errors ?? []);
  if (err) body.push(err);
  return h("div", {}, ...body);
}

async function saveProfile(draft: SearchProfileOut, btn: HTMLButtonElement): Promise<void> {
  btn.disabled = true;
  const label = btn.textContent;
  btn.replaceChildren(h("span", { class: "spin" }), t("btn.saving"));
  try {
    searchProfile = await api.saveSearchProfile({
      target_titles: draft.target_titles,
      function_terms: draft.function_terms,
      sector_terms: draft.sector_terms,
      exclusion_terms: draft.exclusion_terms,
    });
    toast(t("toast.saved"));
    render();
  } catch (e) {
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
    btn.disabled = false;
    btn.textContent = label;
  }
}

async function rebuildProfile(btn: HTMLButtonElement): Promise<void> {
  btn.disabled = true;
  const label = btn.textContent;
  btn.replaceChildren(h("span", { class: "spin" }), t("profile.rebuilding"));
  try {
    searchProfile = await api.rebuildSearchProfile();
    toast(t("searchProfile.rebuilt"));
    render();
  } catch (e) {
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
    btn.disabled = false;
    btn.textContent = label;
  }
}

function searchProfileSection(): HTMLElement {
  const panel = h("div", { class: "panel" });
  panel.append(
    h("div", { class: "eyebrow" }, t("searchProfile.title")),
    h("p", { class: "hint", style: "margin:-0.3rem 0 1.1rem" }, t("searchProfile.sub")),
  );

  if (!searchProfile) {
    const genBtn = h("button", { class: "btn btn-primary", type: "button" }, t("searchProfile.generate"));
    genBtn.addEventListener("click", () => void rebuildProfile(genBtn as HTMLButtonElement));
    panel.append(
      h("div", { class: "empty", style: "padding-top:0" },
        h("p", {}, t("searchProfile.empty")),
        h("div", { style: "margin-top:1rem" }, genBtn)),
    );
    return h("section", { class: "section" }, panel);
  }

  // tagInput mutates in place, so edit a copy and only persist on save.
  const draft: SearchProfileOut = {
    ...searchProfile,
    target_titles: [...searchProfile.target_titles],
    function_terms: [...searchProfile.function_terms],
    sector_terms: [...searchProfile.sector_terms],
    exclusion_terms: [...searchProfile.exclusion_terms],
  };

  if (searchProfile.stale) {
    panel.append(h("div", { class: "notice notice-warn" }, t("searchProfile.stale")));
  }
  if (searchProfile.long_titles.length) {
    panel.append(
      h("div", { class: "notice notice-warn" },
        t("searchProfile.longTitles").replace("{titles}", searchProfile.long_titles.join(", "))),
    );
  }

  panel.append(
    field(t("searchProfile.titles"), tagInput(draft.target_titles), t("searchProfile.titlesHint")),
    field(t("searchProfile.exclusions"), tagInput(draft.exclusion_terms), t("searchProfile.exclusionsHint")),
    field(t("searchProfile.functions"), tagInput(draft.function_terms), t("searchProfile.functionsHint")),
    field(t("searchProfile.sectors"), tagInput(draft.sector_terms), t("searchProfile.sectorsHint")),
  );

  const saveBtn = h("button", { class: "btn btn-primary", type: "button" }, t("btn.save"));
  saveBtn.addEventListener("click", () => void saveProfile(draft, saveBtn as HTMLButtonElement));
  const rebuildBtn = h("button", { class: "btn btn-secondary", type: "button" }, t("searchProfile.regenerate"));
  rebuildBtn.addEventListener("click", () => void rebuildProfile(rebuildBtn as HTMLButtonElement));

  const updated = new Date(searchProfile.generated_at).toLocaleDateString(undefined, {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
  panel.append(
    h("div", { class: "actions" },
      saveBtn,
      rebuildBtn,
      h("span", { class: "hint" },
        `${t("searchProfile.updatedOn").replace("{date}", updated)} · ` +
        t("searchProfile.queryCount").replace("{n}", String(searchProfile.query_count))),
    ),
  );

  return h("section", { class: "section" }, panel);
}

function setRunning(v: boolean, btn: HTMLButtonElement): void {
  running = v;
  btn.disabled = v;
}

async function runAll(btn: HTMLButtonElement): Promise<void> {
  setRunning(true, btn);
  const label = btn.textContent;

  let scan: ScanResultOut;
  try {
    btn.replaceChildren(h("span", { class: "spin" }), t("scan.runningScan"));
    scan = await api.runScan();
  } catch (e) {
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
    setRunning(false, btn);
    btn.textContent = label;
    return;
  }

  let score: ScoringResultOut | null = null;
  try {
    btn.replaceChildren(h("span", { class: "spin" }), t("scan.runningScore"));
    score = await api.runScoring();
  } catch (e) {
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
  }

  let notify: NotifyResultOut | null = null;
  if (score) {
    try {
      btn.replaceChildren(h("span", { class: "spin" }), t("scan.runningNotify"));
      notify = await api.runNotify();
    } catch (e) {
      toast(`${t("toast.error")}: ${(e as Error).message}`, true);
    }
  }

  lastResult = { scan, score, notify };
  if (score) toast(t("scan.done"));
  setRunning(false, btn);
  btn.textContent = label;
  render();
}

function actionsSection(): HTMLElement {
  const btn = h("button", { class: "btn btn-primary", type: "button", disabled: running }, t("scan.action"));
  btn.addEventListener("click", () => void runAll(btn as HTMLButtonElement));

  return h(
    "section",
    { class: "section" },
    h(
      "div",
      { class: "panel" },
      h("div", { class: "eyebrow" }, t("scan.actions")),
      h("div", { class: "scan-actions" }, btn),
    ),
  );
}

function statTile(label: string, value: number): HTMLElement {
  return h("div", { class: "stat-tile" }, h("div", { class: "label" }, label), h("div", { class: "value" }, String(value)));
}

function errorsList(errors: string[]): HTMLElement | null {
  if (!errors.length) return null;
  return h("div", { class: "notice notice-warn", style: "flex-direction:column;align-items:flex-start" }, t("scan.errorsNote"), h("ul", { class: "scan-errors" }, ...errors.map((e) => h("li", {}, e))));
}

function lastResultSection(): HTMLElement {
  const body: HTMLElement[] = [];

  if (!lastResult) {
    body.push(h("p", { class: "scan-idle" }, t("scan.idle")));
  } else {
    const { scan, score, notify } = lastResult;
    const fetched = Object.values(scan.fetched_by_source).reduce((a, b) => a + b, 0);
    const tiles = [
      statTile(t("scan.fetched"), fetched),
      statTile(t("scan.queries"), scan.queries_run),
      statTile(t("scan.skipped"), scan.low_relevance_skipped),
      statTile(t("scan.locationFiltered"), scan.location_filtered_skipped),
      statTile(t("scan.duplicates"), scan.duplicates_skipped),
      statTile(t("scan.newOpportunities"), scan.new_opportunities),
      statTile(t("scan.atsCompanies"), scan.ats_companies_checked),
    ];
    if (score) tiles.push(statTile(t("scan.scored"), score.scored), statTile(t("scan.errors"), score.errors.length));
    body.push(h("div", { class: "stat-row" }, ...tiles));

    if (!score) body.push(h("div", { class: "notice notice-warn" }, t("scan.scoreFailed")));

    if (notify) {
      if (notify.sent) {
        body.push(h("div", { class: "notice notice-info" }, t("scan.notifySent").replace("{n}", String(notify.count))));
      } else if (!notify.errors.length) {
        body.push(h("div", { class: "notice notice-info" }, t("scan.notifyNone")));
      }
    }

    const allErrors = [...scan.errors, ...(score?.errors ?? []), ...(notify?.errors ?? [])];
    const err = errorsList(allErrors);
    if (err) body.push(err);
  }

  return h("section", { class: "section" }, h("div", { class: "panel" }, h("div", { class: "eyebrow" }, t("scan.lastResult")), ...body));
}

function render(): void {
  clear(host);
  const content = h("div", { class: "content" });

  content.append(
    h(
      "div",
      { class: "identity", style: "margin-bottom:1.5rem" },
      h("div", {}, h("h1", {}, t("nav.scan")), h("div", { class: "role" }, t("scan.sub"))),
    ),
  );

  content.append(searchProfileSection());
  if (schedule) content.append(scheduleSection(schedule));
  content.append(actionsSection());
  content.append(lastResultSection());

  host.append(content);
}
