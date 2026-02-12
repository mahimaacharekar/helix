from pydantic import BaseModel
from typing import List


class ResearchPlan(BaseModel):
    main_topic: str
    subtopics: List[str]
