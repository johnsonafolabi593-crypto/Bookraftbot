"""
Weighted recommendation engine.

Each candidate book gets a score in [0, 1] from a weighted sum of features:
  genres, fiction match, experience/difficulty, length, authors, purpose/goal,
  book language, avoid-topic penalty.

Only books that pass a minimum score are returned. We never "randomly pick 5" —
if fewer than 5 strong matches exist, we return only strong matches.
"""
from typing import List, Tuple
from models import Book, UserProfile
from catalogue import BOOKS, BOOKS_BY_ID

WEIGHTS = {
    "genre":        0.28,
    "fiction":      0.12,
    "difficulty":   0.12,
    "length":       0.08,
    "author":       0.15,
    "purpose_goal": 0.15,
    "language":     0.07,
    "avoid":       -0.30,   # penalty
}
MIN_SCORE = 0.35            # threshold for "strong match"

LENGTH_BUCKETS = {
    "short": (0, 250),
    "medium": (250, 450),
    "long": (450, 10_000),
}

def _bucket(pages: int | None) -> str | None:
    if not pages:
        return None
    for name, (lo, hi) in LENGTH_BUCKETS.items():
        if lo <= pages < hi:
            return name
    return None

def _difficulty_distance(user_exp: str, book_diff: str) -> float:
    order = {"beginner": 0, "intermediate": 1, "advanced": 2}
    if user_exp not in order or book_diff not in order:
        return 0.0
    d = abs(order[user_exp] - order[book_diff])
    return {0: 1.0, 1: 0.5, 2: 0.0}[d]

def _norm(tokens: List[str]) -> set[str]:
    return {t.strip().lower() for t in tokens if t and t.strip()}

def score_book(book: Book, p: UserProfile) -> Tuple[float, List[str]]:
    """Return (score, reasons)."""
    score = 0.0
    reasons: List[str] = []

    # --- Genre ---
    if p.genres and book.genre.lower() in _norm(p.genres):
        score += WEIGHTS["genre"]
        reasons.append(f"Matches your interest in {book.genre}")

    # --- Fiction / nonfiction ---
    if p.fiction_pref in ("fiction", "nonfiction"):
        want = (p.fiction_pref == "fiction")
        if book.fiction == want:
            score += WEIGHTS["fiction"]
            reasons.append("Fiction" if want else "Nonfiction" + " as you prefer")

    # --- Difficulty ---
    dd = _difficulty_distance(p.experience, book.difficulty)
    if dd > 0:
        score += WEIGHTS["difficulty"] * dd
        if dd == 1.0:
            reasons.append(f"Difficulty fits your {p.experience} level")

    # --- Length ---
    if p.length and _bucket(book.pages) == p.length:
        score += WEIGHTS["length"]
        reasons.append(f"Fits your preferred {p.length} length")

    # --- Authors ---
    if p.authors:
        author_hit = any(a.lower() in book.author.lower() for a in p.authors if a)
        if author_hit:
            score += WEIGHTS["author"]
            reasons.append(f"By {book.author}, an author you named")

    # --- Purpose / goal (keyword match against description+themes) ---
    goal_terms = _norm(([p.purpose] if p.purpose else []) + ([p.goal] if p.goal else []))
    if goal_terms:
        hay = (book.description + " " + " ".join(book.themes)).lower()
        if any(term in hay for term in goal_terms):
            score += WEIGHTS["purpose_goal"]
            reasons.append(f"Aligns with your goal: {p.goal or p.purpose}")

    # --- Language ---
    if p.book_language and book.language.lower() == p.book_language.lower():
        score += WEIGHTS["language"]
        reasons.append(f"Available in {book.language}")

    # --- Avoid penalty ---
    if p.avoid:
        hay = (book.description + " " + " ".join(book.themes)).lower()
        for term in _norm(p.avoid):
            if term and term in hay:
                score += WEIGHTS["avoid"]
                reasons.append(f"Warning: touches on '{term}' which you asked to avoid")
                break

    return max(0.0, min(1.0, score)), reasons

def recommend(p: UserProfile, n: int = 5) -> List[Tuple[Book, float, List[str]]]:
    scored = []
    for book in BOOKS:
        s, why = score_book(book, p)
        if s >= MIN_SCORE:
            scored.append((book, s, why))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:n]

def surprise(p: UserProfile) -> Tuple[Book, float, List[str]] | None:
    """High-quality but not top-ranked — a pleasant surprise, still matched."""
    scored = [(b, s, w) for b, s, w in
              ((b, *score_book(b, p)) for b in BOOKS) if s >= MIN_SCORE]
    if not scored:
        return None
    scored.sort(key=lambda x: x[1], reverse=True)
    pool = scored[5:25] if len(scored) > 5 else scored
    # deterministic: pick the highest in pool (still personalized, not random garbage)
    return pool[0] if pool else None

def similar(book_id: int, n: int = 5) -> List[Book]:
    """Same genre first, then shared themes, then same author."""
    src = BOOKS_BY_ID.get(book_id)
    if not src:
        return []
    scored = []
    for b in BOOKS:
        if b.id == src.id:
            continue
        s = 0.0
        if b.genre == src.genre:
            s += 3.0
        if b.fiction == src.fiction:
            s += 1.0
        s += len(set(b.themes) & set(src.themes)) * 1.5
        if b.author == src.author:
            s += 2.0
        if s > 0:
            scored.append((b, s))
    scored.sort(key=lambda x: x[1], reverse=True)
    return [b for b, _ in scored[:n]]

def search(query: str, limit: int = 10) -> List[Book]:
    q = query.lower().strip()
    if not q:
        return []
    hits = []
    for b in BOOKS:
        hay = f"{b.title} {b.author} {b.genre} {b.description} {' '.join(b.themes)}".lower()
        if q in hay:
            hits.append(b)
    return hits[:limit]
