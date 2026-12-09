from src.property_poll_service import decide_inspection


def test_maintenance_poll_reaches_inspection_decision_at_threshold():
    outcome = decide_inspection(5, 1)
    assert outcome.decision == "schedule_inspection"
    assert outcome.yes_votes == 5


def test_maintenance_poll_stays_under_review_below_threshold():
    assert decide_inspection(4, 2).decision == "keep_under_review"
