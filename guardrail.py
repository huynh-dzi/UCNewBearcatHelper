import re
from agents import (
    GuardrailFunctionOutput,
    RunContextWrapper,
    input_guardrail,
    output_guardrail,
)

# Social Security number: 123-45-6789
SSN_PATTERN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")

# Card number: 13 to 16 digits, with optional spaces or dashes between them
CARD_PATTERN = re.compile(r"\b\d(?:[ -]?\d){12,15}\b")


def find_sensitive_info(text: str) -> list[str]:
    """Return a list of what was found. An empty list means the text is safe."""
    found = []
    if SSN_PATTERN.search(text):
        found.append("a Social Security number")
    if CARD_PATTERN.search(text):
        found.append("a card number")
    return found


def _latest_user_text(user_input) -> str:
    """Return only the newest message from the user, not the saved chat history."""
    if isinstance(user_input, str):
        return user_input
    user_texts = []
    for item in user_input:
        if isinstance(item, dict) and item.get("role") == "user":
            user_texts.append(str(item.get("content", "")))
    return user_texts[-1] if user_texts else str(user_input)


@input_guardrail(run_in_parallel=False)
async def sensitive_info_guardrail(
    ctx: RunContextWrapper, agent, user_input
) -> GuardrailFunctionOutput:
    """Stops the run when the student's newest message contains an SSN or card number."""
    found = find_sensitive_info(_latest_user_text(user_input))
    return GuardrailFunctionOutput(
        output_info={"found": found},
        tripwire_triggered=bool(found),
    )


@output_guardrail
async def sensitive_output_guardrail(
    ctx: RunContextWrapper, agent, output
) -> GuardrailFunctionOutput:
    """Stops a reply that would repeat a Social Security or card number."""
    found = find_sensitive_info(str(output))
    return GuardrailFunctionOutput(
        output_info={"found": found},
        tripwire_triggered=bool(found),
    )


OFFLINE_CASES = [
    ("My SSN is 123-45-6789", True),
    ("My card number is 4111 1111 1111 1111", True),
    ("Card 4111-1111-1111-1111 expires soon", True),
    ("What is the tuition per credit?", False),
    ("My phone is 513-556-1000", False),
    ("Order number 12345", False),
]


def run_offline_tests():
    passed = 0
    for text, should_block in OFFLINE_CASES:
        blocked = bool(find_sensitive_info(text))
        ok = blocked == should_block
        passed += ok
        print("PASS" if ok else "FAIL", "| blocked:", blocked, "|", text)
    print(f"{passed}/{len(OFFLINE_CASES)} passed")


if __name__ == "__main__":
    run_offline_tests()