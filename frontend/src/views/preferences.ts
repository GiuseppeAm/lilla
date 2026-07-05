import { api } from "../api";
import { clear, field, h, tagInput, textarea, textInput, toast } from "../dom";
import { t } from "../i18n";
import type { Preferences } from "../types";

let prefs: Preferences | null = null;
let loaded = false;
let host: HTMLElement;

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
    const { id, ...rest } = res;
    void id;
    prefs = rest;
    toast(t("toast.saved"));
  } catch (e) {
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
  } finally {
    btn.disabled = false;
    btn.textContent = label;
  }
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
        field(
          t("prefs.ralMin"),
          textInput(p, "ral_min", { type: "number", placeholder: "120000" }),
          t("prefs.ralMinHint"),
        ),
      ),
    ),
  );

  const saveBtn = h("button", { class: "btn btn-primary", type: "button" }, t("btn.save"));
  saveBtn.addEventListener("click", () => void save(saveBtn as HTMLButtonElement));
  content.append(h("div", { class: "actions" }, saveBtn));
  host.append(content);
}
