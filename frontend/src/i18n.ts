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

  "prefs.title": "Cosa cerchi",
  "prefs.sub": "Descrivi il lavoro che desideri: LillA incrocia questo con il tuo profilo per trovare le opportunita' piu' affini.",
  "prefs.describe": "Descrivi il lavoro che desideri",
  "prefs.describePlaceholder": "Es. Un ruolo executive nell'AI/automazione in ambito assicurativo o industriale, con mandato di gruppo e team da costruire. Mi interessano scopo strategico e leadership tecnica; evito ruoli puramente di people management. Contesto internazionale, tra Italia e Francia o da remoto.",
  "prefs.describeHint": "Piu' e' ricco (ruolo, settore, ambito, cosa ti motiva, cosa eviti), migliore sara' l'affinita' calcolata.",
  "prefs.filters": "Filtri",
  "prefs.filtersHint": "Sono guide, non esclusioni rigide. Nella descrizione puoi chiedere flessibilita' (es. «flessibile sulla RAL per il ruolo giusto» o «aperto ad altre citta'»).",
  "prefs.locations": "Localita'",
  "prefs.locationsHint": "Es. Milano, Parigi, Remoto. Le fonti cercano per area.",
  "prefs.ralMin": "RAL minima (EUR)",
  "prefs.ralMinHint": "Preferibilmente escludi sotto questa soglia, salvo forte affinita'.",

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

  "prefs.title": "What you want",
  "prefs.sub": "Describe the job you want: LillA matches it against your profile to surface the most relevant opportunities.",
  "prefs.describe": "Describe the job you want",
  "prefs.describePlaceholder": "e.g. An executive AI/automation role in insurance or industry, with a group-wide mandate and a team to build. I care about strategic scope and hands-on technical leadership; I avoid pure people-management roles. International context, between Italy and France or remote.",
  "prefs.describeHint": "The richer it is (role, sector, scope, what motivates you, what you avoid), the better the computed affinity.",
  "prefs.filters": "Filters",
  "prefs.filtersHint": "Guidance, not hard exclusions. You can ask for flexibility in the description (e.g. “flexible on salary for the right role” or “open to other cities”).",
  "prefs.locations": "Locations",
  "prefs.locationsHint": "e.g. Milan, Paris, Remote. Sources search by area.",
  "prefs.ralMin": "Min gross salary (EUR)",
  "prefs.ralMinHint": "Prefer to exclude below this, unless affinity is strong.",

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
