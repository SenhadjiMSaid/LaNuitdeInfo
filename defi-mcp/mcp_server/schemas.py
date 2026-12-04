"""Typed input and output schemas of the MCP tools.

Outputs mirror the Django API contract (see README.md) and become each tool's outputSchema.
They accept extra keys, so the API can add fields without breaking the MCP server.
"""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

# --- Shared types ------------------------------------------------------------------------

RealityStatus = Literal["existing", "in_development", "future_scenario"]
Audience = Literal["children", "teens", "adults", "families", "students", "experts"]
Level = Literal["beginner", "intermediate", "advanced"]
Difficulty = Literal["easy", "medium", "hard"]
RelationType = Literal["shared_tag", "shared_theme", "shared_source", "timeline", "same_domain", "same_room"]
SupportingField = Literal["problem", "description", "solution", "impact", "real_world_inspiration",
                          "historical_perspective", "title", "year", "reality_status", "tags"]

Slug = r"^[a-z0-9-]{2,30}$"
AchievementId = Annotated[str, Field(pattern=Slug, description="Achievement id, e.g. 'ach-001'.")]
DomainId = Annotated[str, Field(pattern=Slug, description="Domain id, e.g. 'ai', 'space', 'energy', 'health'.")]
RoomId = Annotated[str, Field(pattern=Slug, description="Room id, e.g. 'room-health', 'room-cosmos'.")]
Year = Annotated[int, Field(ge=2026, le=2046)]
Url = Annotated[str, Field(pattern=r"^https?://", max_length=300)]


def text(min_length: int, max_length: int, description: str):
    return Annotated[str, Field(min_length=min_length, max_length=max_length, description=description)]


class Out(BaseModel):
    model_config = ConfigDict(extra="allow")


# --- Achievements ----------------------------------------------------------------------------

class Ref(Out):
    id: str
    name: str


class RoomRef(Ref):
    order: int | None = None


class AchievementCard(Out):
    id: str
    title: str
    year: int
    domain: Ref
    room: RoomRef
    reality_status: RealityStatus
    reality_label: str
    is_imagined: bool = Field(description="True for in_development and future_scenario: imagined, not a fact.")
    tags: list[str]
    summary: str
    source_count: int
    url: str = Field(description="Future website page of the achievement.")


class SearchHit(AchievementCard):
    score: float
    matched_fields: list[str]
    snippet: str


class FacetCount(Out):
    value: str | int
    count: int


class Facets(Out):
    domains: list[FacetCount]
    rooms: list[FacetCount]
    reality_statuses: list[FacetCount]
    years: list[FacetCount]


class SearchResult(Out):
    query: str
    terms: list[str]
    match_mode: Literal["all_terms", "any_term", "no_terms"] | None = Field(
        description="all_terms: every word matched. any_term: nothing matched every word, so partial matches are "
                    "shown. no_terms: the query only had common words, so nothing was searched.")
    total: int
    page: int
    page_size: int
    pages: int
    has_next: bool
    results: list[SearchHit]
    facets: Facets
    available_filters: dict[str, list[dict[str, str]]] = Field(
        default={}, description="Every valid domain, room and reality status id, whatever the current filters.")
    disclaimer: str


class Source(Out):
    url: str
    host: str


class AchievementDetail(AchievementCard):
    problem: str
    description: str
    solution: str
    impact: str
    real_world_inspiration: str
    historical_perspective: str
    image_prompt: str
    sources: list[Source]


class Relation(Out):
    type: RelationType
    label: str
    basis: Literal["explicit", "inferred"]
    explanation: str


class RelatedAchievement(Out):
    id: str
    title: str
    year: int
    domain: str
    domain_name: str
    room: str
    room_name: str
    reality_status: RealityStatus
    score: float
    relations: list[Relation]


class AchievementResult(Out):
    achievement: AchievementDetail
    related: list[RelatedAchievement]
    disclaimer: str


# --- Graph and comparison ----------------------------------------------------------------------

class GraphNode(Out):
    id: str
    title: str
    year: int
    domain: str
    domain_name: str
    room: str
    room_name: str
    reality_status: RealityStatus
    tags: list[str]
    degree: int
    hops: int | None = None


class GraphEdge(Out):
    id: str
    source: str
    target: str
    type: RelationType
    label: str
    basis: Literal["explicit", "inferred"] = Field(
        description="explicit: read from structured fields. inferred: derived from the text.")
    directed: bool
    cross_domain: bool
    weight: float
    explanation: str
    evidence: list[dict[str, Any]]


class RelationTypeInfo(Out):
    type: RelationType
    label: str
    basis: Literal["explicit", "inferred"]
    directed: bool
    default: bool
    description: str


class GraphResult(Out):
    center: str | None
    depth: int | None
    filters: dict[str, Any]
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    truncated: bool
    stats: dict[str, int]
    relation_types: list[RelationTypeInfo]


class CompareRow(Out):
    key: str
    label: str
    kind: Literal["number", "ref", "status", "list", "text"]
    values: dict[str, Any] = Field(description="Value per achievement id. null when the dataset has no value.")
    identical: bool
    missing: list[str]


class CompareCommon(Out):
    same_domain: bool
    same_room: bool
    shared_tags: list[str]
    reality_statuses: dict[str, int]
    year_min: int
    year_max: int
    year_span: int
    chronological_order: list[str]


class ComparisonResult(Out):
    ids: list[str]
    achievements: list[AchievementDetail]
    rows: list[CompareRow]
    common: CompareCommon
    relations: list[GraphEdge]
    notes: list[str]
    disclaimer: str


# --- Visits ---------------------------------------------------------------------------------

class VisitStop(Out):
    id: int
    position: int
    duration_minutes: int
    reason: str
    note: str
    achievement: AchievementCard


class Visit(Out):
    id: str
    title: str
    audience: Audience
    knowledge_level: Level
    available_minutes: int
    interests: list[str]
    preferred_domains: list[str]
    reality_statuses: list[str]
    stops: list[VisitStop]
    stop_count: int
    total_minutes: int
    remaining_minutes: int
    includes_imagined_content: bool
    share_url: str
    edit_key: str | None = Field(default=None, description="Secret that lets its creator edit the visit on the website.")
    edit_url: str | None = Field(default=None, description="Website link that opens the visit in edit mode (contains the key).")
    unmatched_interests: list[str] = []
    skipped_achievements: list[dict[str, str]] = Field(
        default=[], description="Requested achievement_ids left out (not enough time or too many stops), with why.")


class VisitResult(Out):
    status: Literal["created"]
    message: str
    visit: Visit


# --- Activities -----------------------------------------------------------------------------

class QuestionInput(BaseModel):
    kind: Literal["single_choice", "multiple_choice", "true_false"]
    prompt: text(5, 500, "The question, in the visitor's language.")
    choices: list[Annotated[str, Field(min_length=1, max_length=200)]] = Field(
        default=[], max_length=6, description="2 to 6 possible answers. Leave empty for true_false (Vrai/Faux).")
    correct_choices: list[Annotated[int, Field(ge=0, le=5)]] = Field(
        min_length=1, max_length=6,
        description="Indexes (from 0) of the right answers. Exactly one except for multiple_choice. "
                    "For true_false: 0 = Vrai, 1 = Faux.")
    explanation: text(10, 1000, "Why this is the answer, citing what the achievement says.")
    achievement_id: AchievementId = Field(description="The achievement the answer comes from. Must be in achievement_ids.")
    supporting_field: SupportingField = Field(description="The achievement field that supports the answer.")
    source_urls: list[Url] = Field(default=[], max_length=5,
                                   description="Optional: URLs taken from that achievement's sources only.")


class Question(Out):
    id: int
    position: int
    kind: str
    prompt: str
    choices: list[str]
    correct_choices: list[int] | None = None
    explanation: str | None = None
    achievement_id: str
    reality_status: RealityStatus
    is_imagined: bool
    supporting_field: str
    source_urls: list[str]


class Activity(Out):
    id: str
    title: str
    description: str
    audience: Audience
    difficulty: Difficulty
    learning_objectives: list[str]
    achievements: list[AchievementCard]
    questions: list[Question]
    question_count: int
    max_score: int
    includes_imagined_content: bool
    share_url: str
    edit_key: str | None = None
    edit_url: str | None = Field(default=None, description="Website link that opens the activity in edit mode (contains the key).")


class ActivityResult(Out):
    status: Literal["created"]
    message: str
    activity: Activity


# --- Proposals and evidence (confirmed writes) ----------------------------------------------------

class ProposedAchievement(BaseModel):
    """A new achievement in the museum schema. Write the texts in French, like the museum."""

    title: text(3, 80, "Short title.")
    year: Year = Field(description="Year of the achievement, 2026 to 2046.")
    domain: DomainId
    room_id: RoomId
    problem: text(10, 400, "The problem it answers.")
    description: text(10, 400, "What happened.")
    solution: text(10, 400, "How it works.")
    impact: text(10, 400, "Its impact on humanity.")
    reality_status: RealityStatus = Field(
        default="future_scenario",
        description="'existing' = real, verifiable fact (needs sources); 'in_development' = ongoing research; "
                    "'future_scenario' = imagined. Never claim 'existing' without real sources.")
    real_world_inspiration: text(0, 400, "Real projects or research that inspired it.") = ""
    historical_perspective: text(0, 300, "A sentence looking back from 2046.") = ""
    tags: list[Annotated[str, Field(min_length=2, max_length=40)]] = Field(min_length=1, max_length=5,
                                                                         description="1 to 5 keywords.")
    image_prompt: text(0, 300, "Description of an illustration, without text or logos.") = ""
    sources: list[Url] = Field(default=[], max_length=5, description="Source URLs given by the user. Never invent URLs.")


class DuplicateCandidate(Out):
    kind: Literal["achievement", "pending_proposal"]
    id: str
    title: str
    similarity: float
    same_title: bool
    shared_terms: list[str]


class ProposalPreview(Out):
    status: str
    achievement: dict[str, Any]
    possible_duplicates: list[DuplicateCandidate]
    will_be_published: bool
    moderation_note: str


class Proposal(Out):
    id: str
    status: Literal["pending", "approved", "rejected"]
    achievement: dict[str, Any]
    possible_duplicates: list[DuplicateCandidate]
    verification_status: str


class ProposalResult(Out):
    status: Literal["submitted", "confirmation_required", "cancelled"]
    message: str
    preview: ProposalPreview | None = None
    confirmation_token: str | None = None
    proposal: Proposal | None = None


class EvidenceInput(BaseModel):
    kind: Literal["reference", "correction", "update", "reality_status"] = Field(
        description="reference: add source URLs. correction: fix a factual error. update: newer information. "
                    "reality_status: change existing / in_development / future_scenario.")
    field: Literal["title", "year", "problem", "description", "solution", "impact", "real_world_inspiration",
                   "historical_perspective", "tags"] | None = Field(
        default=None, description="Required for correction and update: the field to change. Ignored otherwise.")
    proposed_value: str | int | list[str] = Field(
        description="reference: list of new source URLs. reality_status: the new status. "
                    "correction/update: the complete new value of the field (text, year, or list of tags).")
    explanation: text(20, 1000, "Why the change is right, citing the evidence.")
    supporting_sources: list[Url] = Field(default=[], max_length=5,
                                          description="URLs backing the change. Required for reality_status.")


class ChangePreview(Out):
    field: str
    original_value: Any
    proposed_value: Any


class EvidencePreview(Out):
    achievement: AchievementCard
    kind: str
    changes: list[ChangePreview]
    explanation: str
    supporting_sources: list[str]
    will_be_applied: bool
    notes: list[str]
    moderation_note: str


class Contribution(Out):
    id: str
    status: Literal["pending", "approved", "rejected"]
    achievement_id: str
    kind: str
    field: str
    original_value: Any
    proposed_value: Any


class EvidenceResult(Out):
    status: Literal["submitted", "confirmation_required", "cancelled"]
    message: str
    preview: EvidencePreview | None = None
    confirmation_token: str | None = None
    contribution: Contribution | None = None
