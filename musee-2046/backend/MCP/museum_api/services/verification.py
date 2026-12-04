"""Extension point for automatic fact-checking of contributions (DocAgent, Info ou intox).

Not implemented yet. To plug a checker in later, add a callable to CHECKERS:

    def docagent_checker(item) -> dict:
        # item is an AchievementProposal or an EvidenceContribution
        return {"checker": "docagent", "status": "supported", "summary": "...", "checked_at": "..."}

Reports are stored in `item.verification_reports` and summarized in `verification_status`.
They only inform moderators: a checker never approves or publishes anything.
Long-running checkers should run in a background job rather than inside the request.
"""

CHECKERS: list = []


def request_checks(item) -> None:
    if not CHECKERS:
        return
    reports = [checker(item) for checker in CHECKERS]
    item.verification_reports = [*item.verification_reports, *reports]
    statuses = {r.get("status") for r in reports}
    item.verification_status = ("disputed" if "disputed" in statuses else
                                "supported" if statuses == {"supported"} else "inconclusive")
    item.save(update_fields=["verification_reports", "verification_status"])
