export type Lang = "it" | "en";

type Dict = Record<string, string>;

const it: Dict = {
  "app.tagline": "Il tuo head-hunter personale",
  "nav.profile": "Profilo",
  "nav.preferences": "Preferenze",
  "nav.opportunities": "Opportunità",
  "nav.costs": "Costi",
  "nav.soon": "presto",
  "sidebar.myProfile": "Il mio profilo",
  "sidebar.search": "Ricerca",
  "profile.you": "Il tuo profilo",
  "profile.noCv": "Carica il tuo CV",
  "theme.toggle": "Tema chiaro / scuro",

  "profile.title": "Il tuo CV",
  "profile.sub": "Carica il CV: LillA ne estrae i contenuti, che puoi correggere. Solo fatti reali, nessuna invenzione.",
  "cv.upload.title": "Trascina qui il tuo CV in PDF",
  "cv.upload.sub": "oppure clicca per selezionarlo",
  "cv.upload.hint": "Solo file PDF",
  "cv.uploading": "Estrazione in corso",
  "cv.skipped": "PDF caricato, ma l'estrazione automatica non e' disponibile (chiave API mancante). Compila i campi manualmente o riprova.",
  "cv.replace": "Sostituisci CV",
  "cv.saveHint": "Le modifiche restano locali sul tuo dispositivo.",
  "cv.file": "File",
  "cv.empty.title": "Nessun CV ancora",
  "cv.empty.body": "Carica il tuo CV in PDF per iniziare. Potrai rivedere e correggere ogni campo prima di salvarlo.",

  "sec.contact": "Contatti",
  "f.name": "Nome",
  "f.email": "Email",
  "f.phone": "Telefono",
  "f.location": "Localita'",
  "f.links": "Link",
  "sec.summary": "Sommario",
  "sec.skills": "Competenze",
  "sec.experience": "Esperienza",
  "exp.company": "Azienda",
  "exp.role": "Ruolo",
  "exp.start": "Da",
  "exp.end": "A",
  "exp.highlights": "Risultati",
  "exp.add": "Aggiungi esperienza",
  "exp.item": "Esperienza",
  "sec.education": "Formazione",
  "edu.institution": "Istituto",
  "edu.degree": "Titolo",
  "edu.field": "Ambito",
  "edu.add": "Aggiungi formazione",
  "edu.item": "Formazione",
  "sec.languages": "Lingue",
  "lng.name": "Lingua",
  "lng.level": "Livello",
  "lng.add": "Aggiungi lingua",
  "lng.item": "Lingua",
  "sec.achievements": "Riconoscimenti",

  "prefs.title": "Preferenze di lavoro",
  "prefs.sub": "Definisci cosa cerchi: LillA usa questi criteri per filtrare e valutare le opportunita'.",
  "prefs.criteria": "Criteri di ricerca",
  "prefs.locations": "Localita'",
  "prefs.roles": "Ruoli",
  "prefs.seniority": "Seniority",
  "prefs.contract": "Inquadramento",
  "prefs.ralMin": "RAL minima (EUR)",
  "prefs.ralTarget": "RAL obiettivo (EUR)",
  "prefs.remote": "Modalita'",
  "prefs.dealbreakers": "Da escludere",
  "prefs.nicetohaves": "Preferibili",

  "sen.none": "Nessuna",
  "sen.junior": "Junior",
  "sen.mid": "Mid",
  "sen.senior": "Senior",
  "sen.lead": "Lead",
  "sen.exec": "Executive",
  "rem.any": "Indifferente",
  "rem.remote": "Da remoto",
  "rem.hybrid": "Ibrido",
  "rem.onsite": "In sede",

  "tag.placeholder": "Scrivi e premi Invio",
  "btn.save": "Salva",
  "btn.saving": "Salvataggio",
  "toast.saved": "Salvato",
  "toast.error": "Errore",
};

const en: Dict = {
  "app.tagline": "Your personal head-hunter",
  "nav.profile": "Profile",
  "nav.preferences": "Preferences",
  "nav.opportunities": "Opportunities",
  "nav.costs": "Costs",
  "nav.soon": "soon",
  "sidebar.myProfile": "My profile",
  "sidebar.search": "Search",
  "profile.you": "Your profile",
  "profile.noCv": "Upload your CV",
  "theme.toggle": "Light / dark theme",

  "profile.title": "Your CV",
  "profile.sub": "Upload your CV: LillA extracts its contents for you to review. Only real facts, nothing invented.",
  "cv.upload.title": "Drop your CV (PDF) here",
  "cv.upload.sub": "or click to choose a file",
  "cv.upload.hint": "PDF files only",
  "cv.uploading": "Extracting",
  "cv.skipped": "PDF uploaded, but automatic extraction is unavailable (missing API key). Fill the fields manually or try again.",
  "cv.replace": "Replace CV",
  "cv.saveHint": "Changes stay local on your device.",
  "cv.file": "File",
  "cv.empty.title": "No CV yet",
  "cv.empty.body": "Upload your CV as a PDF to begin. You can review and correct every field before saving.",

  "sec.contact": "Contact",
  "f.name": "Name",
  "f.email": "Email",
  "f.phone": "Phone",
  "f.location": "Location",
  "f.links": "Links",
  "sec.summary": "Summary",
  "sec.skills": "Skills",
  "sec.experience": "Experience",
  "exp.company": "Company",
  "exp.role": "Role",
  "exp.start": "From",
  "exp.end": "To",
  "exp.highlights": "Highlights",
  "exp.add": "Add experience",
  "exp.item": "Experience",
  "sec.education": "Education",
  "edu.institution": "Institution",
  "edu.degree": "Degree",
  "edu.field": "Field",
  "edu.add": "Add education",
  "edu.item": "Education",
  "sec.languages": "Languages",
  "lng.name": "Language",
  "lng.level": "Level",
  "lng.add": "Add language",
  "lng.item": "Language",
  "sec.achievements": "Achievements",

  "prefs.title": "Work preferences",
  "prefs.sub": "Define what you are looking for: LillA uses these to filter and score opportunities.",
  "prefs.criteria": "Search criteria",
  "prefs.locations": "Locations",
  "prefs.roles": "Roles",
  "prefs.seniority": "Seniority",
  "prefs.contract": "Contract type",
  "prefs.ralMin": "Min gross salary (EUR)",
  "prefs.ralTarget": "Target gross salary (EUR)",
  "prefs.remote": "Work mode",
  "prefs.dealbreakers": "Deal-breakers",
  "prefs.nicetohaves": "Nice to have",

  "sen.none": "None",
  "sen.junior": "Junior",
  "sen.mid": "Mid",
  "sen.senior": "Senior",
  "sen.lead": "Lead",
  "sen.exec": "Executive",
  "rem.any": "Any",
  "rem.remote": "Remote",
  "rem.hybrid": "Hybrid",
  "rem.onsite": "On-site",

  "tag.placeholder": "Type and press Enter",
  "btn.save": "Save",
  "btn.saving": "Saving",
  "toast.saved": "Saved",
  "toast.error": "Error",
};

const dicts: Record<Lang, Dict> = { it, en };

let lang: Lang = (localStorage.getItem("lillai.lang") as Lang) || "it";
const listeners = new Set<() => void>();

export const t = (key: string): string => dicts[lang][key] ?? key;
export const getLang = (): Lang => lang;

export const setLang = (l: Lang): void => {
  if (l === lang) return;
  lang = l;
  localStorage.setItem("lillai.lang", l);
  document.documentElement.lang = l;
  listeners.forEach((fn) => fn());
};

export const onLangChange = (fn: () => void): void => {
  listeners.add(fn);
};
