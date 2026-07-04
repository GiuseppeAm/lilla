"""Pydantic schemas. `MasterCVData` is used both as the LLM structured-output
target (extraction) and as the API request/response body for editing."""

from pydantic import BaseModel


class Contact(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    links: list[str] = []


class Experience(BaseModel):
    company: str | None = None
    role: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    location: str | None = None
    highlights: list[str] = []


class Education(BaseModel):
    institution: str | None = None
    degree: str | None = None
    field: str | None = None
    start_date: str | None = None
    end_date: str | None = None


class Language(BaseModel):
    language: str | None = None
    proficiency: str | None = None


class MasterCVData(BaseModel):
    contact: Contact = Contact()
    summary: str | None = None
    experiences: list[Experience] = []
    skills: list[str] = []
    education: list[Education] = []
    achievements: list[str] = []
    languages: list[Language] = []


class MasterCVOut(MasterCVData):
    id: int
    source_pdf_path: str | None = None
    extraction_skipped: bool = False


class PreferencesData(BaseModel):
    locations: list[str] = []
    roles: list[str] = []
    seniority: str | None = None
    contract_type: str | None = None  # inquadramento
    ral_min: int | None = None
    ral_target: int | None = None
    remote_policy: str | None = None
    deal_breakers: list[str] = []
    nice_to_haves: list[str] = []


class PreferencesOut(PreferencesData):
    id: int
