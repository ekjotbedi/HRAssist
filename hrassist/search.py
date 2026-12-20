"""Finds the policy sections closest to a question, using TF-IDF text matching."""

from dataclasses import dataclass

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import make_union

from hrassist.settings import engine


@dataclass(frozen=True)
class Passage:
    source: str
    body: str
    score: float


class PolicySearch:
    def __init__(self, sections: pd.DataFrame):
        self.sections = sections.reset_index(drop=True)
        # Whole words find exact terms. Parts of words match "adopting" with "adoptive".
        self.vectorizer = make_union(
            TfidfVectorizer(stop_words="english", sublinear_tf=True),
            TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True),
        )
        # The heading says what a section is about, so it counts twice.
        text = self.sections["source"] + " " + self.sections["source"] + " " + self.sections["body"]
        self.matrix = self.vectorizer.fit_transform(text)

    @classmethod
    def from_database(cls) -> "PolicySearch":
        return cls(pd.read_sql("SELECT source, body FROM policy_sections ORDER BY source", engine))

    def find(self, question: str, count: int = 3) -> list[Passage]:
        scores = (self.matrix @ self.vectorizer.transform([question]).T).toarray()[:, 0] / 2
        best = scores.argsort()[::-1][:count]
        return [Passage(*self.sections.loc[i, ["source", "body"]], score=float(scores[i])) for i in best]
