"""Idempotent initial candidate profile seed helper (MASTER_SPEC.md §3 / ADR-008 / ADR-009)."""

from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.candidate.models import (
    AvailabilityWindowType,
    CandidateAvailability,
    CandidateEducation,
    CandidateOrigin,
    CandidatePreference,
    CandidateProfile,
    PpoPriority,
)


def seed_initial_candidate_profile(session: Session) -> CandidateProfile:
    """Create the initial editable candidate profile baseline if no active profile exists.

    Only explicitly established facts are populated; unconfirmed contact details,
    exact start/graduation day of month, CGPA/percentage, and active backlogs remain
    ``None`` until entered or verified by the candidate. All seeded records are tagged
    ``origin='SYSTEM_SEEDED'`` and ``is_verified=False``.
    """
    existing = session.scalar(
        select(CandidateProfile).where(CandidateProfile.is_active.is_(True))
    )
    if existing is not None:
        return existing

    profile = CandidateProfile(
        full_name="Harshit Soni",
        email=None,
        phone=None,
        current_city=None,
        current_state=None,
        country="India",
        headline="B.Tech Computer Science and Engineering (2023–2027)",
        origin=CandidateOrigin.SYSTEM_SEEDED.value,
        is_verified=False,
        verified_at=None,
        is_active=True,
    )
    session.add(profile)
    session.flush()

    session.add(
        CandidatePreference(
            candidate_id=profile.id,
            target_roles=[
                "Backend Developer",
                "Full Stack Developer",
                "Python Developer",
                "AI/ML Engineer",
                "Software Engineer",
                "Data Analyst",
            ],
            preferred_locations=[
                "Bengaluru",
                "Pune",
                "Hyderabad",
                "Mumbai",
                "Delhi NCR",
                "Indore",
                "Remote India",
            ],
            workplace_types=["REMOTE", "HYBRID", "ONSITE"],
            preferred_employment_types=["INTERNSHIP", "FRESHER"],
            ppo_priority=PpoPriority.HIGH.value,
            preferred_start_from=date(2027, 1, 1),
            preferred_start_to=date(2027, 4, 30),
            willing_to_continue_beyond_april=True,
            willing_to_relocate=True,
            origin=CandidateOrigin.SYSTEM_SEEDED.value,
            is_verified=False,
            verified_at=None,
        )
    )

    session.add(
        CandidateEducation(
            candidate_id=profile.id,
            degree="B.Tech Computer Science and Engineering",
            field_of_study="Computer Science and Engineering",
            institution="Medicaps University",
            batch_label="2023-2027",
            start_date=None,
            graduation_date=None,
            expected_graduation_month=6,
            expected_graduation_year=2027,
            is_current=True,
            cgpa=None,
            percentage=None,
            active_backlogs=None,
            origin=CandidateOrigin.SYSTEM_SEEDED.value,
            is_verified=False,
            verified_at=None,
        )
    )

    session.add_all(
        [
            CandidateAvailability(
                candidate_id=profile.id,
                window_type=AvailabilityWindowType.INTERNSHIP_WINDOW.value,
                label="8th Semester Internship Window (Jan–Apr 2027)",
                start_date=date(2027, 1, 1),
                end_date=date(2027, 4, 30),
                is_available=True,
                origin=CandidateOrigin.SYSTEM_SEEDED.value,
                is_verified=False,
                verified_at=None,
            ),
            CandidateAvailability(
                candidate_id=profile.id,
                window_type=AvailabilityWindowType.CONTINUATION_WINDOW.value,
                label="Post-April Full-Time / Continuation Availability (Subject to Exams)",
                start_date=date(2027, 5, 1),
                end_date=None,
                is_available=True,
                notes="Subject to 8th-semester university examination schedule",
                origin=CandidateOrigin.SYSTEM_SEEDED.value,
                is_verified=False,
                verified_at=None,
            ),
        ]
    )
    session.flush()
    return profile
