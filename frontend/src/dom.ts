import { t } from "./i18n";

type Attrs = Record<string, unknown>;
type Child = Node | string | null | undefined | false;

const PROPS = new Set(["value", "checked", "disabled", "selected"]);

export function h<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  attrs: Attrs = {},
  ...children: Child[]
): HTMLElementTagNameMap[K] {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === "class") el.className = String(v);
    else if (k.startsWith("on") && typeof v === "function") {
      el.addEventListener(k.slice(2).toLowerCase(), v as EventListener);
    } else if (PROPS.has(k)) {
      (el as unknown as Record<string, unknown>)[k] = v;
    } else {
      el.setAttribute(k, String(v));
    }
  }
  for (const c of children.flat()) {
    if (c == null || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}

export function clear(node: HTMLElement): void {
  node.replaceChildren();
}

/** A removable, numbered item block for repeatable lists (experiences, companies, ...). */
export function itemBlock(
  label: string,
  index: number,
  onRemove: () => void,
  ...fields: Node[]
): HTMLElement {
  return h(
    "div",
    { class: "item" },
    h(
      "div",
      { class: "item-head" },
      h("span", { class: "n" }, `${label} ${index + 1}`),
      h("button", { class: "btn btn-danger-ghost", type: "button", onclick: onRemove }, "×"),
    ),
    ...fields,
  );
}

export function toast(message: string, isError = false): void {
  let box = document.querySelector<HTMLElement>(".toasts");
  if (!box) {
    box = h("div", { class: "toasts" });
    document.body.append(box);
  }
  const el = h("div", { class: isError ? "toast err" : "toast" }, message);
  box.append(el);
  setTimeout(() => el.remove(), 2600);
}

/** Labelled form field wrapper. */
export function field(label: string, control: Node, hint?: string): HTMLElement {
  return h(
    "div",
    { class: "field" },
    h("label", {}, label),
    control,
    hint ? h("div", { class: "hint" }, hint) : null,
  );
}

/** Text-like input bound to an object property. */
export function textInput<T extends object>(
  obj: T,
  key: keyof T,
  opts: { type?: string; placeholder?: string } = {},
): HTMLInputElement {
  const store = obj as Record<keyof T, unknown>;
  const input = h("input", {
    type: opts.type ?? "text",
    placeholder: opts.placeholder ?? "",
    value: (store[key] as string) ?? "",
  });
  input.addEventListener("input", () => {
    const raw = input.value.trim();
    if (opts.type === "number") store[key] = raw === "" ? null : Number(raw);
    else store[key] = raw === "" ? null : input.value;
  });
  return input;
}

export function textarea<T extends object>(obj: T, key: keyof T): HTMLTextAreaElement {
  const store = obj as Record<keyof T, unknown>;
  const ta = h("textarea", {}, ((store[key] as string) ?? "") as string);
  ta.addEventListener("input", () => {
    store[key] = ta.value.trim() === "" ? null : ta.value;
  });
  return ta;
}

export function select<T extends object>(
  obj: T,
  key: keyof T,
  options: { value: string; label: string }[],
): HTMLSelectElement {
  const store = obj as Record<keyof T, unknown>;
  const current = (store[key] as string) ?? "";
  const sel = h(
    "select",
    {},
    ...options.map((o) =>
      h("option", { value: o.value, selected: o.value === current }, o.label),
    ),
  );
  sel.addEventListener("change", () => {
    store[key] = sel.value === "" ? null : sel.value;
  });
  return sel;
}

/** Chip/tag input. Mutates `values` in place.
 * The <input> element is persistent (never re-created), so it never steals or
 * traps focus. Only the chips are re-rendered. */
export function tagInput(values: string[]): HTMLElement {
  const box = h("div", { class: "tags" });
  const input = h("input", { type: "text", placeholder: t("tag.placeholder") });

  const renderChips = () => {
    box.querySelectorAll(".tag").forEach((n) => n.remove());
    values.forEach((v, i) => {
      const chip = h(
        "span",
        { class: "tag" },
        v,
        h(
          "button",
          {
            type: "button",
            "aria-label": "remove",
            onclick: () => {
              values.splice(i, 1);
              renderChips();
            },
          },
          "×",
        ),
      );
      box.insertBefore(chip, input);
    });
  };

  const commit = () => {
    const v = input.value.trim();
    if (v && !values.includes(v)) {
      values.push(v);
      renderChips();
    }
    input.value = "";
  };

  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === ",") {
      e.preventDefault();
      commit();
    } else if (e.key === "Backspace" && input.value === "" && values.length) {
      values.pop();
      renderChips();
    }
  });
  input.addEventListener("blur", commit);

  box.append(input);
  renderChips();
  return box;
}
