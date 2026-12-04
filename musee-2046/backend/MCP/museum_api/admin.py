"""Django admin: browse the museum and moderate contributions (approve / reject actions)."""

from django.contrib import admin, messages

from .models import (Achievement, AchievementProposal, Activity, ActivityQuestion, Domain, EvidenceContribution, MuseumInfo, Room,
                     Visit, VisitStop)
from .services import contributions


@admin.register(MuseumInfo)
class MuseumInfoAdmin(admin.ModelAdmin):
    list_display = ("__str__",)


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "order")


@admin.register(Domain)
class DomainAdmin(admin.ModelAdmin):
    list_display = ("id", "name")


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "year", "domain", "room", "reality_status")
    list_filter = ("reality_status", "domain", "room")
    search_fields = ("id", "title", "description")


def _moderate(modeladmin, request, queryset, approve: bool):
    model = queryset.model
    done = 0
    for obj in queryset:
        try:
            if approve and model is AchievementProposal:
                contributions.approve_proposal(obj.pk, request.user.get_username())
            elif approve:
                contributions.approve_evidence(obj.pk, request.user.get_username())
            else:
                contributions.reject(model, obj.pk, request.user.get_username(), "")
            done += 1
        except contributions.Conflict as exc:
            modeladmin.message_user(request, f"{obj}: {exc}", messages.WARNING)
    modeladmin.message_user(request, f"{done} item(s) {'approved' if approve else 'rejected'}.")


@admin.action(description="Approve (publish / apply)")
def approve(modeladmin, request, queryset):
    _moderate(modeladmin, request, queryset, approve=True)


@admin.action(description="Reject")
def reject(modeladmin, request, queryset):
    _moderate(modeladmin, request, queryset, approve=False)


class ModeratedAdmin(admin.ModelAdmin):
    actions = [approve, reject]
    list_filter = ("status", "verification_status", "submitted_via")
    readonly_fields = ("status", "reviewed_by", "reviewed_at", "verification_status", "verification_reports",
                       "submitted_via", "created_at")


@admin.register(AchievementProposal)
class AchievementProposalAdmin(ModeratedAdmin):
    list_display = ("title", "year", "domain", "reality_status", "status", "created_at")
    readonly_fields = (*ModeratedAdmin.readonly_fields, "possible_duplicates", "published_achievement")


@admin.register(EvidenceContribution)
class EvidenceContributionAdmin(ModeratedAdmin):
    list_display = ("achievement", "kind", "field", "status", "created_at")
    readonly_fields = (*ModeratedAdmin.readonly_fields, "achievement", "kind", "field", "original_value",
                       "applied_at")


class VisitStopInline(admin.TabularInline):
    model = VisitStop
    extra = 0


@admin.register(Visit)
class VisitAdmin(admin.ModelAdmin):
    list_display = ("title", "audience", "knowledge_level", "available_minutes", "created_via", "created_at")
    inlines = [VisitStopInline]


class ActivityQuestionInline(admin.StackedInline):
    model = ActivityQuestion
    extra = 0


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ("title", "audience", "difficulty", "created_via", "created_at")
    inlines = [ActivityQuestionInline]
