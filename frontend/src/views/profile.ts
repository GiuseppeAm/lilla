import { api } from "../api";
import { clear, field, h, tagInput, textarea, textInput, toast } from "../dom";
import { t } from "../i18n";
import { emptyCV, type Education, type Experience, type Language, type MasterCV } from "../types";

let cv: MasterCV | null = null;
let extractionSkipped = false;
let sourcePath: string | null = null;
let loaded = false;
let host: HTMLElement;

export function profileView(): HTMLElement {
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
    const res = await api.getCV();
    if (res) {
      cv = stripMeta(res);
      sourcePath = res.source_pdf_path;
    }
  } catch (e) {
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
  } finally {
    loaded = true;
    render();
  }
}

function stripMeta(o: MasterCV): MasterCV {
  const { contact, summary, experiences, skills, education, achievements, languages } = o;
  return { contact, summary, experiences, skills, education, achievements, languages };
}

function renderLoading(): void {
  clear(host);
  const lines = [70, 90, 60].map((w) =>
    h("div", { class: "skeleton sk-line", style: `width:${w}%` }),
  );
  host.append(h("div", { class: "panel" }, ...lines));
}

function renderUploading(): void {
  clear(host);
  host.append(
    h(
      "div",
      { class: "dropzone", style: "cursor:default" },
      h(
        "div",
        { style: "display:inline-flex;align-items:center;gap:0.6rem;color:var(--text-muted)" },
        h("span", { class: "spin", style: "color:var(--accent)" }),
        h("span", { class: "dz-title", style: "margin:0" }, t("cv.uploading")),
      ),
    ),
  );
}

async function upload(file: File): Promise<void> {
  renderUploading();
  try {
    const res = await api.uploadCV(file);
    cv = stripMeta(res);
    extractionSkipped = res.extraction_skipped;
    sourcePath = res.source_pdf_path;
    render();
  } catch (e) {
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
    render();
  }
}

function dropzone(): HTMLElement {
  const fileInput = h("input", { type: "file", accept: "application/pdf" });
  const zone = h(
    "label",
    { class: "dropzone" },
    fileInput,
    h("div", { class: "dz-title" }, t("cv.upload.title")),
    h("div", { class: "dz-sub" }, t("cv.upload.sub")),
    h("div", { class: "filemeta" }, t("cv.upload.hint")),
  );

  const handle = (file: File | undefined) => {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      toast(t("cv.upload.hint"), true);
      return;
    }
    void upload(file);
  };
  fileInput.addEventListener("change", () => handle(fileInput.files?.[0]));
  ["dragover", "dragenter"].forEach((ev) =>
    zone.addEventListener(ev, (e) => {
      e.preventDefault();
      zone.classList.add("over");
    }),
  );
  ["dragleave", "drop"].forEach((ev) =>
    zone.addEventListener(ev, (e) => {
      e.preventDefault();
      zone.classList.remove("over");
    }),
  );
  zone.addEventListener("drop", (e) => handle((e as DragEvent).dataTransfer?.files?.[0]));
  return zone;
}

function itemBlock(label: string, index: number, onRemove: () => void, ...fields: Node[]): HTMLElement {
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

function experienceSection(): HTMLElement {
  const wrap = h("div");
  const draw = () => {
    clear(wrap);
    cv!.experiences.forEach((exp: Experience, i) => {
      wrap.append(
        itemBlock(
          t("exp.item"),
          i,
          () => {
            cv!.experiences.splice(i, 1);
            draw();
          },
          h(
            "div",
            { class: "grid-2" },
            field(t("exp.role"), textInput(exp, "role")),
            field(t("exp.company"), textInput(exp, "company")),
            field(t("exp.start"), textInput(exp, "start_date")),
            field(t("exp.end"), textInput(exp, "end_date")),
          ),
          field(t("f.location"), textInput(exp, "location")),
          field(t("exp.highlights"), tagInput(exp.highlights)),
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
            cv!.experiences.push({
              company: null,
              role: null,
              start_date: null,
              end_date: null,
              location: null,
              highlights: [],
            });
            draw();
          },
        },
        t("exp.add"),
      ),
    );
  };
  draw();
  return wrap;
}

function educationSection(): HTMLElement {
  const wrap = h("div");
  const draw = () => {
    clear(wrap);
    cv!.education.forEach((ed: Education, i) => {
      wrap.append(
        itemBlock(
          t("edu.item"),
          i,
          () => {
            cv!.education.splice(i, 1);
            draw();
          },
          field(t("edu.institution"), textInput(ed, "institution")),
          h(
            "div",
            { class: "grid-2" },
            field(t("edu.degree"), textInput(ed, "degree")),
            field(t("edu.field"), textInput(ed, "field")),
            field(t("edu.start"), textInput(ed, "start_date")),
            field(t("edu.end"), textInput(ed, "end_date")),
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
            cv!.education.push({
              institution: null,
              degree: null,
              field: null,
              start_date: null,
              end_date: null,
            });
            draw();
          },
        },
        t("edu.add"),
      ),
    );
  };
  draw();
  return wrap;
}

function languageSection(): HTMLElement {
  const wrap = h("div");
  const draw = () => {
    clear(wrap);
    cv!.languages.forEach((lg: Language, i) => {
      wrap.append(
        itemBlock(
          t("lng.item"),
          i,
          () => {
            cv!.languages.splice(i, 1);
            draw();
          },
          h(
            "div",
            { class: "grid-2" },
            field(t("lng.name"), textInput(lg, "language")),
            field(t("lng.level"), textInput(lg, "proficiency")),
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
            cv!.languages.push({ language: null, proficiency: null });
            draw();
          },
        },
        t("lng.add"),
      ),
    );
  };
  draw();
  return wrap;
}

function sectionBlock(title: string, body: Node): HTMLElement {
  return h(
    "section",
    { class: "section" },
    h("header", {}, h("h2", {}, title)),
    h("div", { class: "panel" }, body),
  );
}

async function save(btn: HTMLButtonElement): Promise<void> {
  btn.disabled = true;
  const label = btn.textContent;
  btn.replaceChildren(h("span", { class: "spin" }), t("btn.saving"));
  try {
    const res = await api.saveCV(cv!);
    cv = stripMeta(res);
    toast(t("toast.saved"));
  } catch (e) {
    toast(`${t("toast.error")}: ${(e as Error).message}`, true);
  } finally {
    btn.disabled = false;
    btn.textContent = label;
  }
}

function render(): void {
  clear(host);
  host.append(
    h(
      "header",
      { class: "section", style: "margin-bottom:1.5rem" },
      h("h2", {}, t("profile.title")),
      h("div", { class: "sub" }, t("profile.sub")),
    ),
  );

  if (!cv) {
    host.append(
      dropzone(),
      h(
        "div",
        { class: "empty" },
        h("h3", {}, t("cv.empty.title")),
        h("p", {}, t("cv.empty.body")),
      ),
    );
    return;
  }

  if (extractionSkipped) {
    host.append(h("div", { class: "notice notice-warn" }, t("cv.skipped")));
  }

  const replaceBtn = h("button", { class: "btn btn-secondary", type: "button" }, t("cv.replace"));
  const fileInput = h("input", { type: "file", accept: "application/pdf", style: "display:none" });
  replaceBtn.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", () => {
    const f = fileInput.files?.[0];
    if (f) void upload(f);
  });
  host.append(
    h(
      "div",
      { style: "display:flex;align-items:center;gap:0.9rem;margin-bottom:1.5rem" },
      replaceBtn,
      fileInput,
      sourcePath ? h("span", { class: "filemeta" }, `${t("cv.file")}: ${sourcePath}`) : null,
    ),
  );

  const c = cv.contact;
  host.append(
    sectionBlock(
      t("sec.contact"),
      h(
        "div",
        {},
        h(
          "div",
          { class: "grid-2" },
          field(t("f.name"), textInput(c, "name")),
          field(t("f.email"), textInput(c, "email", { type: "email" })),
          field(t("f.phone"), textInput(c, "phone", { type: "tel" })),
          field(t("f.location"), textInput(c, "location")),
        ),
        field(t("f.links"), tagInput(c.links)),
      ),
    ),
    sectionBlock(t("sec.summary"), textarea(cv, "summary")),
    sectionBlock(t("sec.skills"), tagInput(cv.skills)),
    sectionBlock(t("sec.experience"), experienceSection()),
    sectionBlock(t("sec.education"), educationSection()),
    sectionBlock(t("sec.languages"), languageSection()),
    sectionBlock(t("sec.achievements"), tagInput(cv.achievements)),
  );

  const saveBtn = h("button", { class: "btn btn-primary", type: "button" }, t("btn.save"));
  saveBtn.addEventListener("click", () => void save(saveBtn as HTMLButtonElement));
  host.append(h("div", { class: "actions" }, saveBtn));
}

// used by the "no CV yet" empty state to seed a blank editable CV is not needed;
// upload is the entry point. emptyCV kept available for future manual-create flow.
void emptyCV;
