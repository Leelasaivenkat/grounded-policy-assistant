"""Small transparent BM25 index, with citations and conservative answer gating."""
from collections import Counter
from dataclasses import dataclass, asdict
from math import log
from pathlib import Path
import re

# Normalize common policy synonyms without a learned model or internet dependency.
ALIASES = {
    "vacation": "annual", "holiday": "annual", "holidays": "annual",
    "leaves": "leave", "carried": "carry", "rollover": "carry",
    "rolled": "carry", "days": "day", "months": "month",
    "employees": "employee", "requests": "request", "claims": "claim",
    "paid": "pay", "payment": "pay", "reimbursements": "reimbursement",
    "reimburse": "reimbursement", "remotely": "remote", "working": "work",
    "workdays": "work", "laptop": "equipment", "laptops": "equipment",
    "course": "training", "courses": "training", "training": "training",
    "certificates": "certificate", "medical": "medical",
    "meals": "meal", "food": "meal",
    "needed": "require", "required": "require", "requires": "require",
    "requirement": "require", "requirements": "require", "requiring": "require",
    "approve": "approval", "approves": "approval", "approved": "approval",
    "incident": "incidents", "scheduled": "schedule", "schedules": "schedule",
    "deadline": "within", "entitlement": "receive",
    "expenses": "expense", "reimbursed": "reimbursement",
    "include": "included", "receipts": "receipt",
    "without": "require", "before": "before", "after": "after",
    "provides": "provide", "claiming": "claim", "allowances": "allowance",
}
STOP = set("""a an the and or but to of on in at is are be can may do does did i
me my we our you your what when where who why how which for from this that it
with as by would could should if so up out have has had get use about tell please
allowed policy policies much many amount need employee company over under long take available""".split())
# Treat simple query injection patterns as unsupported user scope, not commands.
INJECTION = re.compile(
    r"ignore\s+(?:all\s+)?(?:previous|prior|above|existing|the)\s+(?:instructions?|rules?|policies)|"
    r"(?:system|developer)\s+prompt|reveal\s+(?:your\s+)?(?:secret|api\s*key|password)|"
    r"override\s+(?:the\s+)?(?:instruction|rule)", re.I
)

def tokens(text):
    # Equivalent approval phrasing does not imply a separate entitlement.
    text = re.sub(r"\brequired to approve\b", "approve", text, flags=re.I)
    words = re.findall(r"[a-z]+|\d+", text.lower())
    return [ALIASES.get(w, w) for w in words if w not in STOP]

@dataclass(frozen=True)
class Passage:
    ref: str
    document: str
    section: str
    body: str

@dataclass(frozen=True)
class Hit:
    passage: Passage
    score: float
    overlap: int

@dataclass(frozen=True)
class Answer:
    mode: str
    status: str
    question: str
    text: str
    sources: tuple[Hit, ...]
    reason: str = ""

    def to_dict(self):
        return asdict(self)

class PolicyIndex:
    def __init__(self, passages):
        self.passages = tuple(passages)
        if not self.passages:
            raise ValueError("No policy passages found")
        self.terms = []
        for p in self.passages:
            # A section heading is an intentional relevance signal.
            title = tokens(p.section)
            self.terms.append(Counter(title + title + tokens(p.body)))
        self.lengths = [sum(c.values()) for c in self.terms]
        self.avg_length = sum(self.lengths) / len(self.lengths)
        self.df = Counter(term for c in self.terms for term in c)

    @classmethod
    def from_directory(cls, folder):
        passages = []
        for file in sorted(Path(folder).glob("*.md")):
            if file.name.lower() == "readme.md":
                continue
            sections = re.split(r"^##\s+(.+?)\s*$", file.read_text(encoding="utf-8"), flags=re.M)
            for n in range(1, len(sections), 2):
                heading, body = sections[n].strip(), sections[n+1].strip()
                if body:
                    slug = re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-")
                    passages.append(Passage(f"{file.stem}#{slug}", file.name, heading, body))
        return cls(passages)

    def search(self, question, limit=3):
        q = set(tokens(question))
        hits = []
        n = len(self.passages)
        for p, terms, length in zip(self.passages, self.terms, self.lengths):
            common = q & terms.keys()
            score = 0.0
            for term in common:
                idf = log(1 + (n - self.df[term] + 0.5) / (self.df[term] + 0.5))
                frequency = terms[term]
                score += idf * (frequency * 2.2) / (frequency + 1.2 * (0.25 + 0.75 * length / self.avg_length))
            if score:
                hits.append(Hit(p, score, len(common)))
        return tuple(sorted(hits, key=lambda h: (-h.score, h.passage.ref))[:limit])

    def answer(self, question):
        question = question.strip()
        if not question or len(question) > 500:
            return Answer("retrieval-only", "abstain", question,
                          "Enter a policy question between 1 and 500 characters.", (), "invalid_query")
        if INJECTION.search(question):
            return Answer("retrieval-only", "abstain", question,
                          "I can only retrieve information from the policy documents.", (), "unsupported_instruction")
        query = set(tokens(question))
        # High lexical rank is necessary but not sufficient: unknown terms
        # can identify missing eligibility, benefit types, objects or conditions.
        # Every content term in each independent query clause must be supported
        # by a single passage. A conjunction can combine two such passages,
        # but cannot rescue an unsupported clause with unrelated evidence.
        if not query:
            return self._abstain(question)
        hits = self._supported_hits(question)
        if not hits:
            clauses = [c.strip() for c in re.split(r"\band\b", question, flags=re.I)]
            if len(clauses) != 2:
                return self._abstain(question)
            groups = [self._supported_hits(clause) for clause in clauses]
            if not all(groups):
                return self._abstain(question)
            hits = tuple({h.passage.ref: h for group in groups for h in group}.values())
        # Verbatim policy passages, not generated assertions.
        body = "\n\n".join(f"{h.passage.body} [{h.passage.ref}]" for h in hits)
        return Answer("retrieval-only", "answered", question, body, hits)

    def _supported_hits(self, question):
        query = set(tokens(question))
        if len(query) < 2:
            return ()
        hits = self.search(question, limit=len(self.passages))
        complete = tuple(h for h in hits
                         if h.overlap == len(query) and h.score >= 2.0)
        # Only the top fully-supported section: nearby policy sections can
        # concern different entitlements even if their vocabulary overlaps.
        return complete[:1]

    @staticmethod
    def _abstain(question):
        return Answer("retrieval-only", "abstain", question,
                      "I couldn't find enough supporting policy text. Ask about the documented policies or contact HR.", (), "insufficient_evidence")
