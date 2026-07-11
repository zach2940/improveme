"""
The three target-workflow instructions from the engineering spec.

Each instruction is written as the natural-language step that would eventually
come from Ashu's routine-JSON parser. `{placeholders}` stand in for parameters
the parser would extract at replay time; for now they're filled with defaults
below so each task can be smoke-tested standalone.
"""

TASKS = {
    "gmail_travel_sync": {
        "instruction": (
            "Open Gmail, find the latest travel booking or visa confirmation email, "
            "and copy the confirmation number and travel dates into the master "
            "travel sheet at {sheet_url}."
        ),
        "defaults": {
            "sheet_url": "https://docs.google.com/spreadsheets/d/REPLACE_ME",
        },
    },
    "work_summary": {
        "instruction": (
            "Open Gmail, review today's unread emails, and write a 3-bullet "
            "summary of what needs attention."
        ),
        "defaults": {},
    },
    "linkedin_dm": {
        "instruction": (
            "Open LinkedIn, go to {lead_profile_url}, and send a DM saying: {message}"
        ),
        "defaults": {
            "lead_profile_url": "https://www.linkedin.com/in/REPLACE_ME",
            "message": "hey, following up on our conversation",
        },
    },
    # No-auth smoke test task — safe to run on the plain cloud sandbox, no
    # browser profile needed. Useful for verifying the pipeline end-to-end
    # without touching real accounts.
    "flight_search": {
        "instruction": (
            "On Google Flights, find round-trip flight prices from {origin} to "
            "{destination} departing {depart_date} and returning {return_date}. "
            "Report the cheapest 3 options with airline, price, and duration."
        ),
        "defaults": {
            "origin": "San Francisco (SFO)",
            "destination": "Las Vegas (LAS)",
            "depart_date": "next Friday",
            "return_date": "the following Sunday",
        },
    },
}
