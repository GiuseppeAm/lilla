// Mirrors app/schemas.py

export interface Contact {
  name: string | null;
  email: string | null;
  phone: string | null;
  location: string | null;
  links: string[];
}

export interface Experience {
  company: string | null;
  role: string | null;
  start_date: string | null;
  end_date: string | null;
  location: string | null;
  highlights: string[];
}

export interface Education {
  institution: string | null;
  degree: string | null;
  field: string | null;
  start_date: string | null;
  end_date: string | null;
}

export interface Language {
  language: string | null;
  proficiency: string | null;
}

export interface MasterCV {
  contact: Contact;
  summary: string | null;
  experiences: Experience[];
  skills: string[];
  education: Education[];
  achievements: string[];
  languages: Language[];
}

export interface MasterCVOut extends MasterCV {
  id: number;
  source_pdf_path: string | null;
  extraction_skipped: boolean;
}

export interface Preferences {
  job_description: string | null;
  locations: string[];
  ral_min: number | null;
}

export interface PreferencesOut extends Preferences {
  id: number;
}

export const emptyCV = (): MasterCV => ({
  contact: { name: null, email: null, phone: null, location: null, links: [] },
  summary: null,
  experiences: [],
  skills: [],
  education: [],
  achievements: [],
  languages: [],
});
