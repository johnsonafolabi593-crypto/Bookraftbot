from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class Book:
    id: int
    title: str
    author: str
    genre: str
    fiction: bool
    description: str
    language: str
    pages: Optional[int]
    difficulty: str        # beginner | intermediate | advanced
    themes: List[str]
    year: Optional[int]

@dataclass
class UserProfile:
    user_id: int
    language: str = "en"
    genres: List[str] = field(default_factory=list)
    purpose: str = ""
    fiction_pref: str = "both"      # fiction | nonfiction | both
    experience: str = "intermediate"
    length: str = "medium"          # short | medium | long
    authors: List[str] = field(default_factory=list)
    goal: str = ""
    book_language: str = "english"
    avoid: List[str] = field(default_factory=list)
    daily_opt_in: bool = False
