import { api } from "../api";
import { clear, field, h, toast } from "../dom";
import { t } from "../i18n";
import type { BudgetData, ScheduleData, UsageGroup, UsageSummary } from "../types";

let summary: UsageSummary | null = null;
let schedule: ScheduleData | null = null;
let loaded = false;
let host: HTMLElement;

export function costsView(): HTMLElement {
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
    [summary, schedule] = await Promise.all([api.getUsageSummary(), api.getSchedule()]);
  } catch (e) {
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
  } finally {
    loaded = true;
    render();
  }
}

function renderLoading(): void {
  clear(host);
  const lines = [40, 90, 70].map((w) =>
    h("div", { class: "skeleton sk-line", style: `width:${w}%` }),
  );
  host.append(h("div", { class: "content" }, h("div", { class: "panel" }, ...lines)));
}

function fmtUsd(v: number): string {
  const abs = Math.abs(v);
  const decimals = abs > 0 && abs < 1 ? 4 : 2;
  return `$${v.toFixed(decimals)}`;
}

function severity(pct: number, warnThreshold: number): "" | "is-warn" | "is-critical" {
  if (pct >= 100) return "is-critical";
  if (pct >= warnThreshold) return "is-warn";
  return "";
}

function statTile(label: string, value: string, sub?: string): HTMLElement {
  return h(
    "div",
    { class: "stat-tile" },
    h("div", { class: "label" }, label),
    h("div", { class: "value" }, value, sub ? h("small", {}, sub) : null),
  );
}

function budgetMeter(s: UsageSummary): HTMLElement {
  const pct = s.budget_usd > 0 ? (s.month_usd / s.budget_usd) * 100 : 0;
  const sev = severity(pct, s.warn_threshold_pct);
  const width = `${Math.min(pct, 100)}%`;

  const note =
    sev === "is-critical"
      ? t("costs.overBudget")
      : sev === "is-warn"
        ? t("costs.nearBudget").replace("{pct}", Math.round(pct).toString())
        : t("costs.onTrack").replace("{pct}", Math.round(pct).toString());

  return h(
    "div",
    {},
    h(
      "div",
      { class: "meter-head" },
      h("span", { class: "amount" }, fmtUsd(s.month_usd)),
      h("span", { class: "of" }, `${t("costs.of")} ${fmtUsd(s.budget_usd)}`),
    ),
    h(
      "div",
      { class: `meter-track ${sev}` },
      h("div", { class: `meter-fill ${sev}`, style: `width:${width}` }),
    ),
    h("div", { class: `meter-note ${sev}` }, note),
  );
}

function barList(groups: UsageGroup[]): HTMLElement {
  const max = Math.max(...groups.map((g) => g.cost_usd), 0.0001);
  return h(
    "div",
    { class: "bar-list" },
    ...groups.map((g) =>
      h(
        "div",
        { class: "bar-row" },
        h(
          "div",
          { class: "bar-row-head" },
          h("span", { class: "name" }, g.label),
          h("span", { class: "val" }, `${fmtUsd(g.cost_usd)} · ${g.calls}×`),
        ),
        h(
          "div",
          { class: "bar-row-track" },
          h("div", { class: "bar-row-fill", style: `width:${(g.cost_usd / max) * 100}%` }),
        ),
      ),
    ),
  );
}

function recentTable(s: UsageSummary): HTMLElement {
  const rows = s.recent.map((e) => {
    const dt = new Date(e.created_at);
    const when = dt.toLocaleString(undefined, {
      day: "2-digit",
      month: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
    return h(
      "tr",
      {},
      h("td", {}, when),
      h("td", { class: "op" }, t(`costs.op.${e.operation}`)),
      h("td", {}, e.model ? h("span", { class: "model-chip" }, e.model) : "—"),
      h("td", { class: "num" }, `${(e.input_tokens + e.output_tokens).toLocaleString()}`),
      h("td", { class: "num" }, fmtUsd(e.cost_usd)),
    );
  });
  return h(
    "table",
    { class: "usage-table" },
    h(
      "thead",
      {},
      h(
        "tr",
        {},
        h("th", {}, t("costs.when")),
        h("th", {}, t("costs.operation")),
        h("th", {}, t("costs.model")),
        h("th", { class: "num" }, t("costs.tokens")),
        h("th", { class: "num" }, t("costs.cost")),
      ),
    ),
    h("tbody", {}, ...rows),
  );
}

function budgetEditor(s: UsageSummary): HTMLElement {
  const draft: BudgetData = { monthly_limit_usd: s.budget_usd, warn_threshold_pct: s.warn_threshold_pct };
  const input = h("input", {
    type: "number",
    placeholder: "20",
    value: String(s.budget_usd),
  }) as HTMLInputElement;
  input.addEventListener("input", () => {
    draft.monthly_limit_usd = Number(input.value) || 0;
  });
  const saveBtn = h("button", { class: "btn btn-secondary", type: "button" }, t("btn.save"));
  saveBtn.addEventListener("click", () => void saveBudget(draft, saveBtn as HTMLButtonElement));
  return h("div", { class: "budget-row" }, field(t("costs.monthlyBudget"), input), saveBtn);
}

async function saveBudget(data: BudgetData, btn: HTMLButtonElement): Promise<void> {
  btn.disabled = true;
  const label = btn.textContent;
  btn.replaceChildren(h("span", { class: "spin" }), t("btn.saving"));
  try {
    await api.saveBudget(data);
    summary = await api.getUsageSummary();
    toast(t("toast.saved"));
    render();
  } catch (e) {
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
  } finally {
    btn.disabled = false;
    btn.textContent = label;
  }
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

  const timeInput = h("input", {
    type: "time",
    class: "schedule-time",
    value: draft.time_of_day,
  }) as HTMLInputElement;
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
      h(
        "div",
        { class: "schedule-row" },
        h("div", { class: "daypicker" }, ...dayButtons),
        field(t("schedule.time"), timeInput),
        saveBtn,
      ),
      noteBox,
    ),
  );
}

function render(): void {
  clear(host);
  const content = h("div", { class: "content" });

  content.append(
    h(
      "div",
      { class: "identity", style: "margin-bottom:1.5rem" },
      h("div", {}, h("h1", {}, t("nav.costs")), h("div", { class: "role" }, t("costs.sub"))),
    ),
  );

  if (schedule) content.append(scheduleSection(schedule));

  if (!summary) {
    content.append(h("div", { class: "empty" }, h("p", {}, t("toast.error"))));
    host.append(content);
    return;
  }
  const s = summary;

  content.append(
    h(
      "section",
      { class: "section" },
      h(
        "div",
        { class: "panel" },
        h("div", { class: "eyebrow" }, t("costs.budget")),
        budgetMeter(s),
        budgetEditor(s),
      ),
    ),
  );

  content.append(
    h(
      "section",
      { class: "section" },
      h(
        "div",
        { class: "stat-row" },
        statTile(t("costs.today"), fmtUsd(s.today_usd)),
        statTile(t("costs.month"), fmtUsd(s.month_usd)),
        statTile(t("costs.calls"), s.calls_this_month.toLocaleString()),
      ),
    ),
  );

  if (s.calls_this_month === 0) {
    content.append(h("div", { class: "notice notice-info" }, t("costs.empty")));
    host.append(content);
    return;
  }

  content.append(
    h(
      "section",
      { class: "section" },
      h(
        "div",
        { class: "panel" },
        h("div", { class: "eyebrow" }, t("costs.byModel")),
        barList(s.by_model),
      ),
    ),
  );

  if (s.by_service.length > 1) {
    content.append(
      h(
        "section",
        { class: "section" },
        h(
          "div",
          { class: "panel" },
          h("div", { class: "eyebrow" }, t("costs.byService")),
          barList(s.by_service),
        ),
      ),
    );
  }

  content.append(
    h(
      "section",
      { class: "section" },
      h(
        "div",
        { class: "panel" },
        h("div", { class: "eyebrow" }, t("costs.recent")),
        recentTable(s),
      ),
    ),
  );

  host.append(content);
}
