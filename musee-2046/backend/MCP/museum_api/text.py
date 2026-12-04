"""Text helpers shared by search, duplicate detection and the knowledge graph."""

import re
import unicodedata

# Common French (and a few English) words that carry no topic.
STOPWORDS = set("""
a au aux avec ce ces cet cette dans de des du elle elles en entre est et etre eux il ils je la le les leur leurs
lui mais meme ne ni nos notre nous on ou par pas plus pour qu que qui sa sans se ses son sont sur ta te tes
ton tu un une vos votre vous y d l s c n j m t qu plus moins tres bien tout tous toute toutes autre autres
aussi ainsi comme dont donc deja encore apres avant depuis vers chez sous selon lors avoir fait faire font
peut peuvent ont ete etait etaient sera seront deux trois premier premiere premiers premieres nouveau nouvelle
nouveaux nouvelles grand grande grands grandes petit petite chaque quand celui celle ceux celles leur
annee annees an ans fois jour jours personne personnes monde temps partie the of and to in for on with by
mieux sans plusieurs certains certaines ensemble afin cela ceci ici
""".split())

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f​-‏‪-‮⁦-⁩]")
_TAG_RE = re.compile(r"<\s*/?\s*[a-zA-Z][^>]*>")
# Markdown images/links: an assistant may render them, and an image URL can leak data when loaded.
_MARKDOWN_LINK_RE = re.compile(r"!?\[[^\]]*\]\([^)]*\)")
# Greek and Cyrillic letters that look like Latin ones ("Ιgnore" with a Greek iota).
_CONFUSABLES = str.maketrans("αβεικμνορτυχаеіјкорсуухԁһԛԝ", "abeikmnoptuxaeijkopcyyxdhqw")


def normalize(text: str) -> str:
    """Lowercase and strip accents so 'Énergie' matches 'energie'."""
    decomposed = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def stem(token: str) -> str:
    """Very light French plural folding: 'batteries' -> 'batterie', 'coraux' stays."""
    if len(token) > 4 and token.endswith(("s", "x")) and not token.endswith(("ss", "us")):
        return token[:-1]
    return token


def tokens(text: str, min_length: int = 2) -> list[str]:
    """Normalized, stemmed tokens without stopwords."""
    return [stem(t) for t in _TOKEN_RE.findall(normalize(text)) if len(t) >= min_length and t not in STOPWORDS]


def clean_text(value: str) -> str:
    """Strip invisible/control characters and collapse spaces. Newlines are kept."""
    value = _CONTROL_RE.sub("", unicodedata.normalize("NFC", value))
    lines = [" ".join(line.split()) for line in value.splitlines()]
    return "\n".join(line for line in lines if line).strip()


def contains_markup(value: str) -> bool:
    return bool(_TAG_RE.search(value))


def contains_markdown_link(value: str) -> bool:
    return bool(_MARKDOWN_LINK_RE.search(value))


def skeleton(text: str) -> str:
    """Lowercase, accent-free, look-alike letters folded, punctuation as spaces: for pattern checks."""
    folded = normalize(text).translate(_CONFUSABLES)
    return " ".join(re.sub(r"[^a-z0-9]+", " ", folded).split())


def similarity(a: set, b: set) -> float:
    """Jaccard similarity of two token sets."""
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)
