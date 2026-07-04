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
  locations: string[];
  roles: string[];
  seniority: string | null;
  contract_type: string | null;
  ral_min: number | null;
  ral_target: number | null;
  remote_policy: string | null;
  deal_breakers: string[];
  nice_to_haves: string[];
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
