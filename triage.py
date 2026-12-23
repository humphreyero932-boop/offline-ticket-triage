"""Suggest a category, priority and fix for each ticket, and find repeat problems."""
import re

import pandas as pd
from sklearn.cluster import AgglomerativeClustering
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline, make_union

COLUMNS = ["id", "opened", "description", "status", "category", "resolution"]
NOT_SURE = 0.40  # below this confidence, the analyst is asked to check
MIN_SIMILAR = 0.20  # below this, no past fix is suggested

# The first rule that matches wins. These are readable on purpose.
PRIORITY_RULES = [
    ("P1", "possible security or safety problem",
     r"clicked the link|suspicious|fake|spam from my|strange email|bulging"),
    ("P1", "many people affected",
     r"\bnobody\b|\beveryone\b|whole (office|building|floor)|every computer|several staff"),
    ("P2", "someone cannot work or teach",
     r"class waiting|locked|can't sign in|cannot log on|will not boot|no bootable|black screen"
     r"|will not connect|no signal|offline"),
    ("P4", "request, not a fault",
     r"no rush|when you have time|please (add|install)|request for|could i get|next term"),
]


def load_tickets(source):
    tickets = pd.read_csv(source, dtype=str, keep_default_na=False)
    missing = [c for c in COLUMNS if c not in tickets.columns]
    if missing:
        raise ValueError(f"The file is missing these columns: {', '.join(missing)}.")
    if tickets["id"].duplicated().any():
        raise ValueError("Some ticket ids are used more than once.")
    return tickets


def suggest_priority(text):
    for level, reason, pattern in PRIORITY_RULES:
        if re.search(pattern, text, re.I):
            return level, reason
    return "P3", "one person, can still work"


def _model():
    words = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    letters = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
    return make_pipeline(
        make_union(words, letters),
        LogisticRegression(C=10, max_iter=2000, class_weight="balanced"),
    )


class Triage:
    """Learns from resolved tickets."""

    def __init__(self, history):
        if history["category"].nunique() < 2:
            raise ValueError("At least two categories of resolved tickets are needed.")
        self.history = history.reset_index(drop=True)
        self.model = _model().fit(self.history["description"], self.history["category"])
        self.fixes = self.history[self.history["resolution"] != ""].reset_index(drop=True)
        self.search = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        self.known = (
            self.search.fit_transform(self.fixes["description"]) if len(self.fixes) else None
        )

    def suggest(self, text):
        chances = self.model.predict_proba([text])[0]
        best = chances.argmax()
        level, reason = suggest_priority(text)
        result = {
            "category": self.model.classes_[best],
            "confidence": float(chances[best]),
            "sure": bool(chances[best] >= NOT_SURE),
            "priority": level,
            "priority_reason": reason,
            "fix": "",
            "similar_id": "",
        }
        if self.known is not None:
            scores = cosine_similarity(self.search.transform([text]), self.known)[0]
            nearest = scores.argmax()
            if scores[nearest] >= MIN_SIMILAR:
                result["fix"] = self.fixes.at[nearest, "resolution"]
                result["similar_id"] = self.fixes.at[nearest, "id"]
        return result


def accuracy(history, groups):
    """Score the category model on wordings that it has never seen."""
    guesses = cross_val_predict(
        _model(), history["description"], history["category"], groups=groups, cv=GroupKFold(4)
    )
    return float((guesses == history["category"]).mean())


def recurring(resolved, smallest=5):
    """Group resolved tickets with a similar problem and a similar fix."""
    resolved = resolved[resolved["resolution"] != ""].reset_index(drop=True)
    if len(resolved) < 2:
        return []
    text = resolved["description"] + " " + resolved["resolution"]
    vectors = TfidfVectorizer(stop_words="english", sublinear_tf=True).fit_transform(text)
    labels = AgglomerativeClustering(
        n_clusters=None, metric="cosine", linkage="average", distance_threshold=0.7
    ).fit_predict(vectors.toarray())

    counter = TfidfVectorizer(stop_words=list(ENGLISH_STOP_WORDS | {"thanks", "hello", "hi", "morning", "good", "happened", "waiting", "rush"}))
    weights = counter.fit_transform(resolved["description"]).toarray()
    names = counter.get_feature_names_out()
    groups = []
    for label in sorted(set(labels)):
        rows = labels == label
        if rows.sum() < smallest:
            continue
        members = resolved[rows]
        top = weights[rows].mean(axis=0).argsort()[::-1][:3]
        groups.append({
            "name": ", ".join(names[top]),
            "category": members["category"].mode()[0],
            "count": int(rows.sum()),
            "first": members["opened"].min(),
            "last": members["opened"].max(),
            "fixes": list(members["resolution"].value_counts().index),
            "examples": list(members["description"].drop_duplicates()[:3]),
            "ids": list(members["id"]),
        })
    return sorted(groups, key=lambda g: -g["count"])


def basic_checklist(group):
    """A checklist made only from what past tickets say. No language model."""
    lines = [f"Checklist for: {group['name']} ({group['count']} tickets)"]
    lines += ["Ask when it started and who else is affected."]
    lines += [f"Try what worked before: {fix}" for fix in group["fixes"][:3]]
    lines += ["Ask the user to confirm that it works before closing the ticket.",
              "If it comes back, link the tickets and look for the root cause."]
    return "\n".join([lines[0]] + [f"[ ] {line}" for line in lines[1:]])
