"""guardrails.py: checks that run in code, before the model sees anything."""
import re  # pattern matching

MAX_LENGTH = 1000  # longest question we accept
CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")  # 13 to 19 digits in a row


def is_card(digits):  # the Luhn check every real card number passes
    values = [int(d) for d in digits][::-1]  # digits from the right
    return sum(v if i % 2 == 0 else sum(divmod(v * 2, 10)) for i, v in enumerate(values)) % 10 == 0  # checksum


def check_question(text):  # returns a reason to refuse, or None
    if not text.strip():  # empty message
        return "Please type a question."  # ask again
    if len(text) > MAX_LENGTH:  # very long input
        return f"Please keep the question under {MAX_LENGTH} characters."  # too long
    if any(is_card(re.sub(r"\D", "", m.group())) for m in CARD.finditer(text)):  # sensitive data
        return "Please don't share card numbers. Remove it and ask again."  # block it
    return None  # all good

# The other guardrail is the role filter in retriever.py:
# a chunk your role may not read never leaves the database.
