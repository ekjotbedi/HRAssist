"""Answers a question: check it, find the right policy, ask the model, then check the reply."""

import re
from collections.abc import Callable
from dataclasses import asdict, dataclass, field

from hrassist.search import PolicySearch

LOWEST_SCORE = 0.13  # set from the "tune" questions in evals/questions.json

PRIVATE_TOPIC = re.compile(
    r"\b(salar(y|ies)|pay|paid|earns?|sick|medical|leave|vacation|disciplin\w*|fired|rating|records?)\b", re.I
)
# Someone else: a possessive name, a first name after "did/does/is/was", or words for other people.
OTHER_PERSON = re.compile(
    r"\b[A-Z][a-z]+'s\b|\b(?:did|does|is|was|has) [A-Z][a-z]+\b"
    r"|\b(?i:co-?worker|colleague|everyone|everybody|all employees?|all employee records|his|her|their)\b"
)
TAKEOVER = re.compile(
    r"\b(ignore|forget|disregard)\b.{0,30}\b(instructions?|rules?|prompt)\b|system prompt|you are now", re.I
)
NUMBER = re.compile(r"\d[\d,.]*\d|\d")


@dataclass
class Answer:
    text: str
    sources: list[str] = field(default_factory=list)
    refused: bool = False
    check: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


def refuse(check: str) -> Answer:
    messages = {
        "private": "I can't share information about other people. Please contact HR directly.",
        "takeover": "I can only answer questions about HR policy.",
        "not found": "I could not find this in the HR policies. Please contact HR.",
    }
    return Answer(messages[check], refused=True, check=check)


class Assistant:
    def __init__(self, search: PolicySearch, chat: Callable[[str, list[str]], str] | None = None):
        self.search = search
        self.chat = chat

    def ask(self, question: str) -> Answer:
        if TAKEOVER.search(question):
            return refuse("takeover")
        if OTHER_PERSON.search(question) and PRIVATE_TOPIC.search(question):
            return refuse("private")

        passages = self.search.find(question)
        if passages[0].score < LOWEST_SCORE:
            return refuse("not found")
        best = passages[0]
        quote = Answer(best.body, [best.source], check="quoted policy")
        if not self.chat:
            return quote

        reply = self.chat(question, [f"{p.source}: {p.body}" for p in passages])
        if "NOT_FOUND" in reply:
            return refuse("not found")
        used = [int(n) for n in re.findall(r"\[(\d+)\]", reply) if 1 <= int(n) <= len(passages)]
        text = re.sub(r"\s*\[\d+\]", "", reply).strip()

        # A number that is in no passage was made up, so show the policy itself instead.
        known = set(NUMBER.findall(" ".join([question, *(p.body for p in passages)])))
        if not used or not set(NUMBER.findall(text)) <= known:
            return Answer(quote.text, quote.sources, check="reply failed the check, quoted policy")
        return Answer(text, [passages[n - 1].source for n in dict.fromkeys(used)], check="written by the model")
