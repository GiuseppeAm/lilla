import { api } from "../api";
import { clear, h, toast } from "../dom";
import { t } from "../i18n";
import { goTo } from "../main";
import { getCachedOpportunity } from "./opportunities";
import type { ApplicationOut, MasterCVOut } from "../types";

let opportunityId: number | null = null;
let cv: MasterCVOut | null = null;
let application: ApplicationOut | null = null;
let loaded = false;
let host: HTMLElement;

/** Called from the Opportunità card's Apply button before navigating here. */
export function setApplicationTarget(id: number): void {
  if (id === opportunityId) return; // same target, keep what's already loaded
  opportunityId = id;
  cv = null;
  application = null;
  loaded = false;
}

export function applicationView(): HTMLElement {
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
  const targetId = opportunityId;
  if (targetId === null) {
    loaded = true;
    render();
    return;
  }
  try {
    const [fetchedCv, fetchedApp] = await Promise.all([api.getCV(), api.getApplication(targetId)]);
    if (targetId !== opportunityId) return; // superseded by a newer setApplicationTarget()
    cv = fetchedCv;
    application = fetchedApp;
    loaded = true;
    render();
  } catch (e) {
    if (targetId !== opportunityId) return;
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
    loaded = true;
    render();
  }
}

function renderLoading(): void {
  clear(host);
  const lines = [30, 90, 70].map((w) => h("div", { class: "skeleton sk-line", style: `width:${w}%` }));
  host.append(h("div", { class: "content" }, h("div", { class: "panel" }, ...lines)));
}

async function copyText(text: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(text);
    toast(t("application.copied"));
  } catch (e) {
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
  }
}

async function generate(btn: HTMLButtonElement): Promise<void> {
  const targetId = opportunityId;
  if (targetId === null) return;
  btn.disabled = true;
  const label = btn.textContent;
  btn.replaceChildren(h("span", { class: "spin" }), t("application.generating"));
  try {
    const result = await api.createApplication(targetId);
    if (targetId !== opportunityId) return; // user navigated to a different opportunity meanwhile
    application = result;
    render();
  } catch (e) {
    if (targetId !== opportunityId) return;
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
    btn.disabled = false;
    btn.textContent = label;
  }
}

async function regenerate(
  btn: HTMLButtonElement,
  fn: (id: number) => Promise<ApplicationOut>,
): Promise<void> {
  const targetId = opportunityId;
  if (targetId === null) return;
  btn.disabled = true;
  const label = btn.textContent;
  btn.replaceChildren(h("span", { class: "spin" }), t("application.generating"));
  try {
    const result = await fn(targetId);
    if (targetId !== opportunityId) return; // user navigated to a different opportunity meanwhile
    application = result;
    toast(t("application.regenerated"));
    render();
  } catch (e) {
    if (targetId !== opportunityId) return;
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
    btn.disabled = false;
    btn.textContent = label;
  }
}

function sectionActions(
  text: string,
  onRegenerate: (btn: HTMLButtonElement) => void,
): HTMLElement {
  const copyBtn = h("button", { class: "btn btn-ghost", type: "button", onclick: () => void copyText(text) }, t("application.copy"));
  const regenBtn = h("button", { class: "btn btn-secondary", type: "button" }, t("application.regenerate")) as HTMLButtonElement;
  regenBtn.addEventListener("click", () => onRegenerate(regenBtn));
  return h("div", { class: "actions" }, copyBtn, regenBtn);
}

function charCount(current: number, original: number): HTMLElement {
  return h("p", { class: "hint" }, t("application.charCount").replace("{current}", String(current)).replace("{original}", String(original)));
}

function summarySection(app: ApplicationOut, originalLen: number): HTMLElement {
  const text = app.tailored_summary ?? "";
  const box = h("textarea", { readonly: true, style: "min-height:6rem" }, text) as HTMLTextAreaElement;
  const actions = sectionActions(text, (btn) => void regenerate(btn, api.regenerateSummary));

  return h(
    "section",
    { class: "section" },
    h(
      "div",
      { class: "panel" },
      h("div", { class: "eyebrow" }, t("application.summary")),
      box,
      charCount(text.length, originalLen),
      actions,
    ),
  );
}

function experienceSection(index: number, app: ApplicationOut, cvRow: MasterCVOut): HTMLElement {
  const orig = cvRow.experiences[index];
  const tailored = app.tailored_experiences[index]?.highlights ?? [];
  const text = tailored.join("\n");
  const originalLen = (orig.highlights ?? []).reduce((n, h2) => n + h2.length, 0);
  const box = h("textarea", { readonly: true, style: "min-height:8rem" }, text) as HTMLTextAreaElement;
  const actions = sectionActions(text, (btn) =>
    void regenerate(btn, (id) => api.regenerateExperience(id, index)),
  );

  const span = `${orig.start_date ?? "?"} – ${orig.end_date ?? "present"}`;
  return h(
    "section",
    { class: "section" },
    h(
      "div",
      { class: "panel" },
      h("div", { class: "eyebrow" }, `${orig.role ?? ""} · ${orig.company ?? ""}`, h("span", { class: "count" }, span)),
      box,
      charCount(text.length, originalLen),
      actions,
    ),
  );
}

function skillsSection(app: ApplicationOut): HTMLElement {
  const text = (app.tailored_skills ?? []).join(", ");
  const box = h("textarea", { readonly: true, style: "min-height:4rem" }, text) as HTMLTextAreaElement;
  const actions = sectionActions(text, (btn) => void regenerate(btn, api.regenerateSkills));

  return h(
    "section",
    { class: "section" },
    h("div", { class: "panel" }, h("div", { class: "eyebrow" }, t("application.skills")), box, actions),
  );
}

function coverLetterSection(app: ApplicationOut): HTMLElement {
  const text = app.cover_letter ?? "";
  const box = h("textarea", { readonly: true, style: "min-height:12rem" }, text) as HTMLTextAreaElement;
  const actions = sectionActions(text, (btn) => void regenerate(btn, api.regenerateCoverLetter));

  return h(
    "section",
    { class: "section" },
    h("div", { class: "panel" }, h("div", { class: "eyebrow" }, t("application.coverLetter")), box, actions),
  );
}

function gapsSection(app: ApplicationOut): HTMLElement {
  const body = app.gaps_flagged.length
    ? h("ul", { class: "opp-concerns" }, ...app.gaps_flagged.map((g) => h("li", {}, g)))
    : h("p", { class: "hint" }, t("application.noGaps"));

  return h(
    "section",
    { class: "section" },
    h(
      "div",
      { class: "panel" },
      h("div", { class: "eyebrow" }, t("application.gaps")),
      h("p", { class: "hint", style: "margin:-0.3rem 0 1rem" }, t("application.gapsHint")),
      body,
    ),
  );
}

function render(): void {
  clear(host);
  const content = h("div", { class: "content" });
  const opp = opportunityId !== null ? getCachedOpportunity(opportunityId) : undefined;

  content.append(
    h(
      "div",
      { class: "identity", style: "margin-bottom:1rem" },
      h(
        "div",
        {},
        h("a", { class: "opp-link", href: "#", onclick: (e: Event) => { e.preventDefault(); goTo("opportunities"); } }, t("application.back")),
        h("h1", { style: "margin-top:0.4rem" }, opp?.title ?? t("nav.application")),
        opp ? h("div", { class: "role" }, [opp.company, opp.location].filter(Boolean).join(" · ")) : null,
      ),
    ),
  );

  if (!cv || !opportunityId) {
    content.append(h("div", { class: "empty" }, h("p", {}, t("toast.error"))));
    host.append(content);
    return;
  }

  if (!application) {
    const genBtn = h("button", { class: "btn btn-primary", type: "button" }, t("application.generate"));
    genBtn.addEventListener("click", () => void generate(genBtn as HTMLButtonElement));
    content.append(
      h(
        "div",
        { class: "empty" },
        h("h3", {}, t("application.empty.title")),
        h("p", {}, t("application.empty.body")),
        h("div", { style: "margin-top:1rem" }, genBtn),
      ),
    );
    host.append(content);
    return;
  }

  content.append(h("div", { class: "notice notice-info" }, t("application.hint")));
  content.append(summarySection(application, (cv.summary ?? "").length));
  cv.experiences.forEach((_exp, i) => content.append(experienceSection(i, application!, cv!)));
  content.append(skillsSection(application));
  content.append(coverLetterSection(application));
  content.append(gapsSection(application));

  host.append(content);
}
