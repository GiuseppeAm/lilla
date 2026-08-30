import { clear, field, h } from "../dom";
import { t } from "../i18n";
import { api } from "../api";
import { goTo } from "../main";
import { setApplicationTarget } from "./application";
import type { OpportunityOut } from "../types";

type ScoreFilter = "1" | "2" | "3" | "4" | "5" | "pending";

const SCORE_LEVELS: ScoreFilter[] = ["5", "4", "3", "2", "1"];

export function getCachedOpportunity(id: number): OpportunityOut | undefined {
  return opportunities?.find((o) => o.id === id);
}

let opportunities: OpportunityOut[] | null = null;
let host: HTMLElement;

const filters: { scores: Set<ScoreFilter>; dateFrom: string; dateTo: string } = {
  scores: new Set(),
  dateFrom: "",
  dateTo: "",
};

export function opportunitiesView(): HTMLElement {
  host = h("div");
  // Always re-fetch on mount (e.g. a scan just ran and found new opportunities) rather than
  // reusing whatever was cached from a previous visit this session. Render the stale cached
  // list immediately if there is one, to avoid a loading flash on every tab switch, then
  // refresh in place once the real request resolves.
  void load();
  if (opportunities === null) {
    renderLoading();
  } else {
    render();
  }
  return host;
}

async function load(): Promise<void> {
  try {
    opportunities = await api.getOpportunities();
  } catch {
    opportunities = null;
  } finally {
    render();
  }
}

function renderLoading(): void {
  clear(host);
  const cards = [1, 2, 3].map(() =>
    h(
      "div",
      { class: "panel", style: "padding:1.1rem 1.25rem" },
      h("div", { class: "skeleton sk-line", style: "width:40%" }),
      h("div", { class: "skeleton sk-line", style: "width:65%" }),
    ),
  );
  host.append(
    h(
      "div",
      { class: "content" },
      h("div", { class: "identity", style: "margin-bottom:1.5rem" }, h("div", {}, h("h1", {}, t("nav.opportunities")), h("div", { class: "role" }, t("opportunities.sub")))),
      ...cards,
    ),
  );
}

function scoreKey(fit: number | null): ScoreFilter {
  return fit === null ? "pending" : (String(fit) as ScoreFilter);
}

function fitClass(fit: number | null): string {
  return `f-${scoreKey(fit)}`;
}

function scoreLabel(key: ScoreFilter): string {
  return key === "pending" ? t("opportunities.pending") : t(`opportunities.score${key}`);
}

function metaLine(company: string | null, location: string | null): string {
  return [company, location].filter(Boolean).join(" · ");
}

function fmtDate(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, { day: "2-digit", month: "2-digit", year: "2-digit" });
}

function breakdownItem(label: string, value: string): HTMLElement {
  return h("div", {}, h("h4", {}, label), h("p", {}, value));
}

function statTile(label: string, value: number): HTMLElement {
  return h("div", { class: "stat-tile" }, h("div", { class: "label" }, label), h("div", { class: "value" }, String(value)));
}

function summarySection(all: OpportunityOut[]): HTMLElement {
  const counts: Record<ScoreFilter, number> = { "1": 0, "2": 0, "3": 0, "4": 0, "5": 0, pending: 0 };
  for (const o of all) counts[scoreKey(o.predicted_fit)]++;
  const evaluated = all.length - counts.pending;

  const legendGroup = (key: ScoreFilter) =>
    h("span", { class: "grp" }, h("span", { class: `opp-fit f-${key}` }, key === "pending" ? "–" : key), h("span", { class: "n" }, String(counts[key])), scoreLabel(key));

  return h(
    "div",
    { class: "opp-summary" },
    h(
      "div",
      { class: "stat-row" },
      statTile(t("opportunities.total"), all.length),
      statTile(t("opportunities.evaluated"), evaluated),
    ),
    h(
      "div",
      { class: "opp-score-legend" },
      ...SCORE_LEVELS.map(legendGroup),
      legendGroup("pending"),
    ),
  );
}

function toggleScore(key: ScoreFilter): void {
  if (filters.scores.has(key)) filters.scores.delete(key);
  else filters.scores.add(key);
  render();
}

function filtersSection(): HTMLElement {
  const scoreBtn = (key: ScoreFilter) =>
    h(
      "button",
      {
        type: "button",
        class: `sf-${key}`,
        "aria-pressed": filters.scores.has(key),
        title: scoreLabel(key),
        onclick: () => toggleScore(key),
      },
      key === "pending" ? "–" : key,
    );

  const fromInput = h("input", { type: "date", value: filters.dateFrom }) as HTMLInputElement;
  fromInput.addEventListener("change", () => {
    filters.dateFrom = fromInput.value;
    render();
  });
  const toInput = h("input", { type: "date", value: filters.dateTo }) as HTMLInputElement;
  toInput.addEventListener("change", () => {
    filters.dateTo = toInput.value;
    render();
  });

  const hasFilters = filters.scores.size > 0 || filters.dateFrom || filters.dateTo;
  const resetBtn = hasFilters
    ? h(
        "button",
        {
          class: "btn btn-ghost",
          type: "button",
          onclick: () => {
            filters.scores.clear();
            filters.dateFrom = "";
            filters.dateTo = "";
            render();
          },
        },
        t("opportunities.resetFilters"),
      )
    : null;

  return h(
    "div",
    { class: "opp-filters" },
    field(t("opportunities.filterScore"), h("div", { class: "score-filter" }, ...SCORE_LEVELS.map(scoreBtn), scoreBtn("pending"))),
    h("div", { class: "date-filter" }, field(t("opportunities.dateFrom"), fromInput), field(t("opportunities.dateTo"), toInput)),
    resetBtn,
  );
}

function passesFilters(opp: OpportunityOut): boolean {
  if (filters.scores.size > 0 && !filters.scores.has(scoreKey(opp.predicted_fit))) return false;
  const day = opp.fetched_at.slice(0, 10);
  if (filters.dateFrom && day < filters.dateFrom) return false;
  if (filters.dateTo && day > filters.dateTo) return false;
  return true;
}

function opportunityCard(opp: OpportunityOut): HTMLElement {
  const applyBtn = h(
    "button",
    {
      class: "btn btn-secondary",
      type: "button",
      onclick: () => {
        setApplicationTarget(opp.id);
        goTo("application");
      },
    },
    t("opportunities.apply"),
  );

  const footer = h(
    "div",
    { class: "opp-footer" },
    opp.url ? h("a", { class: "opp-link", href: opp.url, target: "_blank", rel: "noopener" }, t("opportunities.viewListing")) : null,
    applyBtn,
  );

  const body =
    opp.predicted_fit !== null && opp.feature_breakdown
      ? h(
          "div",
          { class: "opp-body" },
          // The judgement is relative to the search profile of that day, so it's dated:
          // an older score isn't wrong, it just answered an older version of the question.
          opp.scored_at
            ? h("p", { class: "opp-scored-at" },
                t("opportunities.scoredOn").replace("{date}", fmtDate(opp.scored_at)))
            : null,
          h("p", { class: "opp-rationale" }, opp.rationale ?? ""),
          h(
            "div",
            { class: "opp-breakdown" },
            breakdownItem(t("opportunities.seniority"), opp.feature_breakdown.seniority_fit),
            breakdownItem(t("opportunities.domain"), opp.feature_breakdown.domain_fit),
            breakdownItem(t("opportunities.location"), opp.feature_breakdown.location_fit),
            breakdownItem(t("opportunities.compensation"), opp.feature_breakdown.compensation_fit),
          ),
          opp.feature_breakdown.concerns.length
            ? h(
                "div",
                {},
                h("p", { class: "opp-concerns-label" }, t("opportunities.concerns")),
                h("ul", { class: "opp-concerns" }, ...opp.feature_breakdown.concerns.map((c) => h("li", {}, c))),
              )
            : null,
          footer,
        )
      : h(
          "div",
          { class: "opp-body" },
          h("p", { class: "opp-pending-note" }, t("opportunities.pendingHint")),
          footer,
        );

  return h(
    "details",
    { class: "opp-card" },
    h(
      "summary",
      {},
      h("span", { class: `opp-fit ${fitClass(opp.predicted_fit)}` }, opp.predicted_fit !== null ? String(opp.predicted_fit) : "–"),
      h(
        "span",
        { class: "opp-main" },
        h("span", { class: "opp-title" }, opp.title),
        h("span", { class: "opp-meta" }, [metaLine(opp.company, opp.location) || t("opportunities.pending"), fmtDate(opp.fetched_at)].filter(Boolean).join(" · ")),
      ),
      h("span", { class: "opp-source" }, opp.source),
      h("span", { class: "opp-chevron" }, "›"),
    ),
    body,
  );
}

function render(): void {
  clear(host);
  const content = h("div", { class: "content" });

  content.append(
    h(
      "div",
      { class: "identity", style: "margin-bottom:1.5rem" },
      h("div", {}, h("h1", {}, t("nav.opportunities")), h("div", { class: "role" }, t("opportunities.sub"))),
    ),
  );

  if (!opportunities || opportunities.length === 0) {
    content.append(
      h(
        "div",
        { class: "empty" },
        h("h3", {}, t("opportunities.empty.title")),
        h("p", {}, t("opportunities.empty.body")),
      ),
    );
    host.append(content);
    return;
  }

  content.append(summarySection(opportunities));
  content.append(filtersSection());

  const visible = opportunities.filter(passesFilters);
  if (visible.length === 0) {
    content.append(h("div", { class: "empty" }, h("h3", {}, t("opportunities.noMatch.title")), h("p", {}, t("opportunities.noMatch.body"))));
  } else {
    content.append(h("div", { class: "opp-list" }, ...visible.map(opportunityCard)));
  }

  host.append(content);
}
