import "./styles.css";
import { clear, h } from "./dom";
import { getLang, onLangChange, setLang, t, type Lang } from "./i18n";
import { profileView } from "./views/profile";
import { preferencesView } from "./views/preferences";

type ViewId = "profile" | "preferences";
let current: ViewId = "profile";

const root = document.querySelector<HTMLDivElement>("#app")!;

function langToggle(): HTMLElement {
  const mk = (l: Lang, label: string) =>
    h(
      "button",
      { type: "button", "aria-pressed": getLang() === l, onclick: () => setLang(l) },
      label,
    );
  return h("div", { class: "lang" }, mk("it", "IT"), mk("en", "EN"));
}

function topbar(): HTMLElement {
  return h(
    "header",
    { class: "topbar" },
    h(
      "div",
      { class: "brand" },
      h("span", { class: "mark" }, "Lill", h("b", {}, "AI")),
      h("span", { class: "tag" }, t("app.tagline")),
    ),
    langToggle(),
  );
}

function nav(): HTMLElement {
  const item = (id: ViewId, label: string) =>
    h(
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
      label,
    );
  return h("nav", { class: "nav" }, item("profile", t("nav.profile")), item("preferences", t("nav.preferences")));
}

function render(): void {
  clear(root);
  const content = current === "profile" ? profileView() : preferencesView();
  root.append(topbar(), h("main", { class: "shell" }, nav(), content));
}

document.documentElement.lang = getLang();
onLangChange(render);
render();
