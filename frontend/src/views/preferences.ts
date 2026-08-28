import { api } from "../api";
import { clear, field, h, itemBlock, tagInput, textarea, textInput, toast } from "../dom";
import { t } from "../i18n";
import type { Preferences, TargetCompany } from "../types";

// Hidden from the UI 2026-08-26 (user call): felt overly complex for its payoff, and
// structurally mismatched to the user's actual target sectors (insurance/banking/large
// industrial groups typically run enterprise ATS platforms like Workday/SuccessFactors, none of
// which the 6 built adapters cover) — most companies the user would realistically watch resolve
// to "unavailable". Backend (ats_resolver.py, sources/ats.py, the ATS loop in sourcing.py) is
// untouched and still functional; flip this back to re-enable the section. See PROJECT.md.
const TARGET_COMPANIES_ENABLED = false;

let prefs: Preferences | null = null;
let loaded = false;
let host: HTMLElement;

// `ats_provider`/`board_token` only reflect the URL that was actually resolved server-side
// (at the last successful load/save) — track which URL that was per company, so an edited-but-
// unsaved URL doesn't keep showing a stale (or premature) resolution status.
const resolvedAgainst = new WeakMap<TargetCompany, string>();

function markResolved(companies: TargetCompany[]): void {
  for (const co of companies) resolvedAgainst.set(co, co.url);
}

export function preferencesView(): HTMLElement {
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
    const res = await api.getPreferences();
    const { id, ...rest } = res;
    void id;
    prefs = rest;
    markResolved(prefs.target_companies);
  } catch (e) {
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
  } finally {
    loaded = true;
    render();
  }
}

function renderLoading(): void {
  clear(host);
  const lines = [60, 80, 50].map((w) =>
    h("div", { class: "skeleton sk-line", style: `width:${w}%` }),
  );
  host.append(h("div", { class: "content" }, h("div", { class: "panel" }, ...lines)));
}

async function save(btn: HTMLButtonElement): Promise<void> {
  btn.disabled = true;
  const label = btn.textContent;
  btn.replaceChildren(h("span", { class: "spin" }), t("btn.saving"));
  try {
    const res = await api.savePreferences(prefs!);
    const { id, search_profile_rebuilt, search_profile_edits_replaced, ...rest } = res;
    void id;
    prefs = rest;
    markResolved(prefs.target_companies);
    render();
    toast(t("toast.saved"));
    if (search_profile_rebuilt) {
      toast(
        search_profile_edits_replaced
          ? t("searchProfile.syncedReplaced")
          : t("searchProfile.synced"),
      );
    }
  } catch (e) {
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
  } finally {
    btn.disabled = false;
    btn.textContent = label;
  }
}

function remoteToggle(p: Preferences): HTMLElement {
  const btn = h(
    "button",
    { type: "button", class: "pill-toggle", "aria-pressed": String(p.remote_ok) },
    t(p.remote_ok ? "prefs.remoteOkOn" : "prefs.remoteOkOff"),
  ) as HTMLButtonElement;
  btn.addEventListener("click", () => {
    p.remote_ok = !p.remote_ok;
    btn.setAttribute("aria-pressed", String(p.remote_ok));
    btn.textContent = t(p.remote_ok ? "prefs.remoteOkOn" : "prefs.remoteOkOff");
  });
  return btn;
}

function atsStatus(co: TargetCompany): HTMLElement | null {
  if (!co.url) return null; // nothing to check yet
  if (resolvedAgainst.get(co) !== co.url) {
    // URL is new or was edited since the last save — nothing has been checked against it yet.
    return h("p", { class: "hint", style: "margin:0.4rem 0 0" }, t("prefs.atsPending"));
  }
  if (co.ats_provider) {
    return h(
      "span",
      { class: "ats-badge" },
      t("prefs.atsActive").replace("{provider}", co.ats_provider),
    );
  }
  return h("p", { class: "hint", style: "margin:0.4rem 0 0" }, t("prefs.atsUnavailable"));
}

function companiesSection(companies: TargetCompany[]): HTMLElement {
  const wrap = h("div");
  const draw = () => {
    clear(wrap);
    if (companies.length === 0) {
      wrap.append(h("p", { class: "hint", style: "margin:0 0 0.9rem" }, t("prefs.companyEmpty")));
    }
    companies.forEach((co, i) => {
      wrap.append(
        itemBlock(
          t("prefs.companies"),
          i,
          () => {
            companies.splice(i, 1);
            draw();
          },
          h(
            "div",
            {},
            h(
              "div",
              { class: "grid-2" },
              field(t("prefs.companyName"), textInput(co, "name")),
              field(t("prefs.companyUrl"), textInput(co, "url", { type: "text", placeholder: "https://..." })),
            ),
            atsStatus(co),
          ),
        ),
      );
    });
    wrap.append(
      h(
        "button",
        {
          class: "btn btn-secondary add-row",
          type: "button",
          onclick: () => {
            companies.push({ name: "", url: "", ats_provider: null, board_token: null });
            draw();
          },
        },
        t("prefs.companyAdd"),
      ),
    );
  };
  draw();
  return wrap;
}

function render(): void {
  if (!prefs) return;
  const p = prefs;
  clear(host);
  const content = h("div", { class: "content" });

  content.append(
    h(
      "div",
      { class: "identity", style: "margin-bottom:1.5rem" },
      h("div", {}, h("h1", {}, t("prefs.title")), h("div", { class: "role" }, t("prefs.sub"))),
    ),
  );

  const desc = textarea(p, "job_description");
  desc.setAttribute("placeholder", t("prefs.describePlaceholder"));
  desc.style.minHeight = "9rem";
  content.append(
    h(
      "section",
      { class: "section" },
      h(
        "div",
        { class: "panel" },
        h("div", { class: "eyebrow" }, t("prefs.describe")),
        desc,
        h("div", { class: "hint", style: "margin-top:0.5rem" }, t("prefs.describeHint")),
      ),
    ),
  );

  content.append(
    h(
      "section",
      { class: "section" },
      h(
        "div",
        { class: "panel" },
        h("div", { class: "eyebrow" }, t("prefs.filters")),
        h("p", { class: "hint", style: "margin:-0.3rem 0 1rem" }, t("prefs.filtersHint")),
        field(t("prefs.locations"), tagInput(p.locations), t("prefs.locationsHint")),
        field(t("prefs.remoteOk"), remoteToggle(p), t("prefs.remoteOkHint")),
        field(
          t("prefs.ralMin"),
          textInput(p, "ral_min", { type: "number", placeholder: "120000" }),
          t("prefs.ralMinHint"),
        ),
      ),
    ),
  );

  if (TARGET_COMPANIES_ENABLED) {
    content.append(
      h(
        "section",
        { class: "section" },
        h(
          "div",
          { class: "panel" },
          h("div", { class: "eyebrow" }, t("prefs.companies")),
          h("p", { class: "hint", style: "margin:-0.3rem 0 1rem" }, t("prefs.companiesHint")),
          companiesSection(p.target_companies),
        ),
      ),
    );
  }

  const saveBtn = h("button", { class: "btn btn-primary", type: "button" }, t("btn.save"));
  saveBtn.addEventListener("click", () => void save(saveBtn as HTMLButtonElement));
  content.append(h("div", { class: "actions" }, saveBtn));
  host.append(content);
}
