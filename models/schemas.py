from pydantic import BaseModel, ConfigDict
from typing import List, Dict

class WorkItem(BaseModel):
    company: str = ""
    title: str = ""
    start_date: str = ""
    end_date: str = ""
    location: str = ""
    description: List[str] = []
    achievements: List[str] = []

class EducationItem(BaseModel):
    institution: str = ""
    degree: str = ""
    field: str = ""
    graduation_date: str = ""
    gpa: str = ""
    honors: List[str] = []

class CvResult(BaseModel):
    model_config = ConfigDict(extra='forbid')
    schema_version: int = 1
    id: str
    personal_info: Dict[str, str]
    professional_summary: str
    work_experience: List[WorkItem]
    education: List[EducationItem]
    skills: Dict[str, List[str]] | Dict[str, str]
    certifications: List[Dict[str, str]]
    projects: List[Dict[str, str | List[str]]]
    meta: Dict[str, str]

class JobResult(BaseModel):
    model_config = ConfigDict(extra='forbid')
    schema_version: int = 1
    id: str
    job_info: Dict[str, str]
    company: Dict[str, str]
    requirements: Dict[str, str | List[str]]
    compensation: Dict[str, str | List[str]]
    meta: Dict[str, str]
