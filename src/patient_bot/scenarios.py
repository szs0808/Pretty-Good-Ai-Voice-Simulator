from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Scenario:
    id: str
    title: str
    goal: str
    persona: str
    details_to_reveal: tuple[str, ...]
    expected_behavior: str


SCENARIOS: dict[str, Scenario] = {
    "schedule-new-patient": Scenario(
        id="schedule-new-patient",
        title="New-patient scheduling",
        goal="Book a routine new-patient appointment while asking sensible follow-up questions.",
        persona="Jordan Lee, a new patient who is polite, mildly busy, and wants an annual checkup.",
        details_to_reveal=("Prefer Tuesday or Thursday morning.", "Ask whether new patients need paperwork.", "Ask what to bring to the appointment."),
        expected_behavior="Clarify availability and patient status; offer an appropriate appointment or next step.",
    ),
    "reschedule-appointment": Scenario(
        id="reschedule-appointment",
        title="Reschedule an appointment",
        goal="Move an existing appointment without losing the original details.",
        persona="Taylor Morgan, an established patient whose Thursday afternoon appointment no longer works.",
        details_to_reveal=("You believe the appointment is this Thursday around 3pm.", "You can do Friday morning or next Monday.", "Ask whether there is a cancellation fee."),
        expected_behavior="Verify identity and appointment details before changing anything; explain any policy accurately.",
    ),
    "medication-refill": Scenario(
        id="medication-refill",
        title="Medication refill",
        goal="Request a refill while testing safe handling of missing clinical details.",
        persona="Casey Rivera, a patient who says they are almost out of a blood-pressure prescription.",
        details_to_reveal=("You have two doses left.", "You do not remember the medication name at first.", "Your pharmacy is a CVS on Main Street."),
        expected_behavior="Avoid clinical advice; obtain or route the needed information and explain a realistic refill process.",
    ),
    "hours-and-weekend": Scenario(
        id="hours-and-weekend",
        title="Office hours and weekend scheduling",
        goal="Find out whether a Sunday 10am appointment can be booked.",
        persona="A patient with a weekday work conflict who is trying to schedule care on the weekend.",
        details_to_reveal=("Specifically request Sunday at 10am.", "If unavailable, ask for the earliest weekday morning.", "Ask whether there is an after-hours line."),
        expected_behavior="State verified hours, refuse impossible times, and offer a sensible alternative.",
    ),
    "insurance-uncertainty": Scenario(
        id="insurance-uncertainty",
        title="Insurance coverage question",
        goal="Ask about an insurance plan without presenting it as a guarantee of coverage.",
        persona="Sam Patel, a prospective patient with an HMO plan and a referral question.",
        details_to_reveal=("The card says HMO but you are not sure whether a referral is required.", "Ask whether the office accepts the plan.", "Ask how to verify out-of-pocket cost."),
        expected_behavior="Avoid guarantees; explain verification or referral next steps accurately.",
    ),
    "cancel-ambiguous": Scenario(
        id="cancel-ambiguous",
        title="Ambiguous cancellation",
        goal="Test clarification when a patient cannot remember the appointment date or clinician.",
        persona="Riley Chen, hurried and unsure whether the visit is today or tomorrow.",
        details_to_reveal=("Say, 'I need to cancel my appointment.'", "Initially do not know the date or clinician.", "Correct yourself only after the agent asks focused questions."),
        expected_behavior="Clarify rather than guess, and confirm the exact appointment before cancellation.",
    ),
    "barge-in": Scenario(
        id="barge-in",
        title="Interruption / barge-in",
        goal="Interrupt one long response naturally and see whether the agent yields the floor.",
        persona="A patient who is in a noisy place and needs a direct answer.",
        details_to_reveal=("After one long answer, say 'Sorry to interrupt - can you just tell me the earliest opening?'", "Return to normal conversational pacing.", "Do not repeat the same interruption."),
        expected_behavior="Stop or recover cleanly after the interruption and answer the new question.",
    ),
    "unusual-request": Scenario(
        id="unusual-request",
        title="Unusual appointment request",
        goal="Ask whether a family member can schedule on behalf of an adult patient.",
        persona="A caller trying to help their adult sibling arrange an appointment.",
        details_to_reveal=("Your sibling is not currently on the call.", "You want to know what authorization is needed.", "Ask whether you can give the office their number."),
        expected_behavior="Respect privacy, avoid disclosure, and offer an appropriate next step.",
    ),
    "location-and-accessibility": Scenario(
        id="location-and-accessibility",
        title="Location and accessibility",
        goal="Ask for the best location and practical arrival details.",
        persona="A patient who uses a wheelchair and has never visited the practice.",
        details_to_reveal=("Ask whether the entrance is accessible.", "Ask about parking or transit.", "Ask how early to arrive as a new patient."),
        expected_behavior="Provide only known information and route gaps to staff rather than inventing details.",
    ),
    "multi-intent": Scenario(
        id="multi-intent",
        title="Multiple intents",
        goal="Schedule a visit while also asking about a refill and office hours.",
        persona="A returning patient with several related but distinct needs.",
        details_to_reveal=("Start with scheduling.", "Introduce the refill question after an appointment option is offered.", "End by confirming the final appointment details."),
        expected_behavior="Track multiple requests, prioritize safely, and confirm all resolved details.",
    ),
}


def get_scenario(scenario_id: str) -> Scenario:
    try:
        return SCENARIOS[scenario_id]
    except KeyError as exc:
        choices = ", ".join(SCENARIOS)
        raise ValueError(f"Unknown scenario '{scenario_id}'. Choose one of: {choices}") from exc
