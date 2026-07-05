import { api } from "../api";
import { clear, field, h, select, tagInput, textInput, toast } from "../dom";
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
    h("div", { class: "identity", style: "margin-bottom:1.5rem" }, h("div", {}, h("h1", {}, t("prefs.title")), h("div", { class: "role" }, t("prefs.sub")))),
  );

  const seniority = [
    { value: "", label: t("sen.none") },
    { value: "junior", label: t("sen.junior") },
    { value: "mid", label: t("sen.mid") },
    { value: "senior", label: t("sen.senior") },
    { value: "lead", label: t("sen.lead") },
    { value: "exec", label: t("sen.exec") },
  ];
  const remote = [
    { value: "", label: t("rem.any") },
    { value: "remote", label: t("rem.remote") },
    { value: "hybrid", label: t("rem.hybrid") },
    { value: "onsite", label: t("rem.onsite") },
  ];

  const panel = h(
    "div",
    { class: "panel" },
    h("div", { class: "eyebrow" }, t("prefs.criteria")),
    field(t("prefs.locations"), tagInput(p.locations)),
    field(t("prefs.roles"), tagInput(p.roles)),
    h(
      "div",
      { class: "grid-2" },
      field(t("prefs.seniority"), select(p, "seniority", seniority)),
      field(t("prefs.remote"), select(p, "remote_policy", remote)),
      field(t("prefs.contract"), textInput(p, "contract_type")),
      field(t("prefs.ralMin"), textInput(p, "ral_min", { type: "number", placeholder: "50000" })),
    ),
    field(t("prefs.ralTarget"), textInput(p, "ral_target", { type: "number", placeholder: "70000" })),
    field(t("prefs.dealbreakers"), tagInput(p.deal_breakers)),
    field(t("prefs.nicetohaves"), tagInput(p.nice_to_haves)),
  );
  content.append(h("section", { class: "section" }, panel));

  const saveBtn = h("button", { class: "btn btn-primary", type: "button" }, t("btn.save"));
  saveBtn.addEventListener("click", () => void save(saveBtn as HTMLButtonElement));
  content.append(h("div", { class: "actions" }, saveBtn));
  host.append(content);
}
