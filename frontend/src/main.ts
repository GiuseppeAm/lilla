import "./styles.css";
import { clear, h } from "./dom";
import { getLang, onLangChange, setLang, t, type Lang } from "./i18n";
import { onProfileIdentity, profileIdentity, profileView } from "./views/profile";
import { preferencesView } from "./views/preferences";
import { opportunitiesView } from "./views/opportunities";
import { scanView } from "./views/scan";
import { costsView } from "./views/costs";
import { applicationView } from "./views/application";

type ViewId = "profile" | "preferences" | "scan" | "opportunities" | "costs" | "application";
let current: ViewId = "profile";

/** Not in the sidebar — reached only via the Apply button on an Opportunità card. */
export function goTo(view: ViewId): void {
  current = view;
  render();
}

const root = document.querySelector<HTMLDivElement>("#app")!;

const SVG = "http://www.w3.org/2000/svg";
function icon(paths: string): SVGSVGElement {
  const el = document.createElementNS(SVG, "svg");
  el.setAttribute("viewBox", "0 0 24 24");
  el.setAttribute("fill", "none");
  el.setAttribute("stroke", "currentColor");
  el.setAttribute("stroke-width", "1.8");
  el.setAttribute("stroke-linecap", "round");
  el.setAttribute("stroke-linejoin", "round");
  el.innerHTML = paths;
  return el;
}
const ICONS = {
  profile: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-6 8-6s8 2 8 6"/>',
  prefs: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  scan: '<circle cx="12" cy="12" r="7"/><path d="M12 5v2M12 17v2M5 12h2M17 12h2"/>',
  jobs: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
  costs: '<path d="M4 19V5M4 19h16M8 16v-4M12 16V8M16 16v-6"/>',
  moon: '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
};

/* ---------- theme ---------- */
type Theme = "light" | "dark";
function applyTheme(): void {
  const th = localStorage.getItem("lilla.theme") as Theme | null;
  if (th) document.documentElement.setAttribute("data-theme", th);
  else document.documentElement.removeAttribute("data-theme");
}
function toggleTheme(): void {
  const stored = localStorage.getItem("lilla.theme") as Theme | null;
  const cur = stored ?? (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  localStorage.setItem("lilla.theme", cur === "dark" ? "light" : "dark");
  applyTheme();
}

/* ---------- sidebar ---------- */
function initials(name: string | null): string {
  if (!name) return "LA";
  const parts = name.trim().split(/\s+/);
  return ((parts[0]?.[0] ?? "") + (parts[1]?.[0] ?? "")).toUpperCase() || "LA";
}

function navItem(id: ViewId, label: string, glyph: string): HTMLElement {
  return h(
    "button",
    {
      type: "button",
      "aria-current": current === id,
      onclick: () => {
        if (current === id) return;
        current = id;
        render();
      },
    },
    icon(glyph),
    label,
  );
}

function sidebar(): HTMLElement {
  const id = profileIdentity();
  const langBtn = (l: Lang, label: string) =>
    h("button", { type: "button", "aria-pressed": getLang() === l, onclick: () => setLang(l) }, label);

  return h(
    "aside",
    { class: "sidebar" },
    h(
      "div",
      { class: "brand" },
      h("div", { class: "glyph" }, "L"),
      h("div", { class: "mark" }, "Lill", h("b", {}, "A")),
    ),
    h("div", { class: "navlabel" }, t("sidebar.myProfile")),
    h("nav", { class: "nav" }, navItem("profile", t("nav.profile"), ICONS.profile), navItem("preferences", t("nav.preferences"), ICONS.prefs)),
    h("div", { class: "navlabel" }, t("sidebar.search")),
    h(
      "nav",
      { class: "nav" },
      navItem("scan", t("nav.scan"), ICONS.scan),
      navItem("opportunities", t("nav.opportunities"), ICONS.jobs),
      navItem("costs", t("nav.costs"), ICONS.costs),
    ),
    // Its own row, not nested in .side-foot: that block is hidden on narrow screens to fit the
    // collapsed mobile bar, and the language switch was getting hidden along with it (found
    // live: unreachable from a phone, not just unrefined there).
    h("div", { class: "langrow" }, langBtn("it", "IT"), langBtn("en", "EN")),
    h(
      "div",
      { class: "side-foot" },
      h(
        "div",
        { class: "userchip" },
        h("div", { class: "mono" }, initials(id.name)),
        h(
          "div",
          { class: "who" },
          h("div", { class: "n" }, id.name ?? "LillA"),
          h("div", { class: "r" }, id.name ? t("profile.you") : t("profile.noCv")),
        ),
      ),
    ),
  );
}

/* ---------- shell ---------- */
const VIEWS: Record<ViewId, () => HTMLElement> = {
  profile: profileView,
  preferences: preferencesView,
  scan: scanView,
  opportunities: opportunitiesView,
  costs: costsView,
  application: applicationView,
};
const CRUMB_KEY: Record<ViewId, string> = {
  profile: "nav.profile",
  preferences: "nav.preferences",
  scan: "nav.scan",
  opportunities: "nav.opportunities",
  costs: "nav.costs",
  application: "nav.application",
};

function render(): void {
  clear(root);
  const content = VIEWS[current]();
  const themeBtn = h("button", { class: "icon-btn", type: "button", "aria-label": t("theme.toggle"), title: t("theme.toggle"), onclick: toggleTheme }, icon(ICONS.moon));
  root.append(
    h(
      "div",
      { class: "app" },
      sidebar(),
      h(
        "div",
        { class: "main" },
        h("div", { class: "topbar" }, h("div", { class: "crumb" }, t(CRUMB_KEY[current])), h("div", { class: "topbar-actions" }, themeBtn)),
        content,
      ),
    ),
  );
}

applyTheme();
document.documentElement.lang = getLang();
onLangChange(render);
onProfileIdentity(render);
render();
