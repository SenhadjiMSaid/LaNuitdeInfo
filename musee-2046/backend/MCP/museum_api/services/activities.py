"""Educational activities: the AI writes the content, Django checks it is grounded and scores answers.

Grounding rules (enforced by the serializer and here):
  - every question cites one achievement of the activity and the field that supports its answer;
  - cited source URLs must be among that achievement's sources;
  - questions about imagined achievements are flagged so the quiz can say so.
"""

from django.db import transaction

from ..models import Activity, ActivityAttempt, ActivityQuestion, RealityStatus
from .catalog import card, frontend_url

TRUE_FALSE_CHOICES = ["Vrai", "Faux"]


@transaction.atomic
def save(data: dict, activity: Activity | None = None, created_via: str = "api") -> Activity:
    """Create, or fully replace the content of, an activity. `data` is serializer-validated."""
    fields = {k: data[k] for k in ("title", "description", "audience", "difficulty", "learning_objectives")}
    if activity is None:
        activity = Activity.objects.create(created_via=created_via, **fields)
    else:
        for k, v in fields.items():
            setattr(activity, k, v)
        activity.save()
        activity.questions.all().delete()
    activity.achievements.set(data["achievements"])
    ActivityQuestion.objects.bulk_create(
        ActivityQuestion(activity=activity, position=i, kind=q["kind"], prompt=q["prompt"], choices=q["choices"],
                         correct_choices=q["correct_choices"], explanation=q["explanation"],
                         achievement=q["achievement"], supporting_field=q["supporting_field"],
                         source_urls=q["source_urls"])
        for i, q in enumerate(data["questions"], start=1))
    return activity


def serialize(activity: Activity, include_answers: bool = False, include_edit_key: bool = False) -> dict:
    questions = list(activity.questions.select_related("achievement__domain", "achievement__room"))
    achievements = list(activity.achievements.select_related("domain", "room"))
    data = {
        "id": str(activity.id),
        "title": activity.title,
        "description": activity.description,
        "audience": activity.audience,
        "difficulty": activity.difficulty,
        "learning_objectives": activity.learning_objectives,
        "achievements": [card(a) for a in achievements],
        "questions": [_question(q, include_answers) for q in questions],
        "question_count": len(questions),
        "max_score": len(questions),
        "includes_imagined_content": any(a.reality_status != RealityStatus.EXISTING for a in achievements),
        "share_url": frontend_url("activity", id=activity.id),
        "created_at": activity.created_at.isoformat(),
        "updated_at": activity.updated_at.isoformat(),
    }
    if include_edit_key:
        data["edit_key"] = activity.edit_key
        data["edit_url"] = frontend_url("activity_edit", id=activity.id, key=activity.edit_key)
    return data


def _question(q: ActivityQuestion, include_answers: bool) -> dict:
    data = {
        "id": q.id, "position": q.position, "kind": q.kind, "prompt": q.prompt, "choices": q.choices,
        "achievement_id": q.achievement_id,
        "achievement_title": q.achievement.title,
        "reality_status": q.achievement.reality_status,
        "is_imagined": q.achievement.reality_status != RealityStatus.EXISTING,
        "supporting_field": q.supporting_field,
        "source_urls": q.source_urls,
        "achievement_url": frontend_url("achievement", id=q.achievement_id),
    }
    if include_answers:
        data["correct_choices"] = q.correct_choices
        data["explanation"] = q.explanation
    return data


def score(activity: Activity, answers: dict[int, list[int]]) -> dict:
    """Score submitted answers ({question_id: [choice indexes]}). One point per exactly-right question."""
    questions = list(activity.questions.all())
    unknown = set(answers) - {q.id for q in questions}
    if unknown:
        raise ValueError(f"Unknown question id(s) for this activity: {', '.join(map(str, sorted(unknown)))}.")
    results, points = [], 0
    for q in questions:
        selected = sorted(set(answers.get(q.id, [])))
        bad = [i for i in selected if not 0 <= i < len(q.choices)]
        if bad:
            raise ValueError(f"Question {q.id}: choice index(es) {bad} out of range 0..{len(q.choices) - 1}.")
        correct = selected == sorted(q.correct_choices)
        points += correct
        results.append({"question_id": q.id, "position": q.position, "selected": selected, "answered": bool(selected),
                        "correct": correct, "correct_choices": q.correct_choices, "explanation": q.explanation,
                        "achievement_id": q.achievement_id})
    attempt = ActivityAttempt.objects.create(activity=activity, answers={str(k): v for k, v in answers.items()},
                                             score=points, max_score=len(questions))
    return {"attempt_id": attempt.id, "score": points, "max_score": len(questions),
            "percent": round(100 * points / len(questions)) if questions else 0, "results": results}
