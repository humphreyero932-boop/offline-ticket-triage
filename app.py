"""Streamlit screen for the offline ticket triage assistant."""
from pathlib import Path

import pandas as pd
import streamlit as st

import local_model
from store import Store, agreement
from triage import Triage, accuracy, basic_checklist, load_tickets, recurring

HERE = Path(__file__).parent
PRIORITIES = ["P1", "P2", "P3", "P4"]

st.set_page_config(page_title="Offline ticket triage", layout="wide")
st.title("Offline ticket triage assistant")

with st.sidebar:
    st.header("Tickets")
    upload = st.file_uploader("Ticket export (.csv)", type="csv")
    st.caption("Tickets are read and stored on this computer only.")

sample = upload is None
try:
    tickets = load_tickets(upload or HERE / "sample_tickets.csv")
except (ValueError, UnicodeDecodeError) as error:
    st.error(f"Could not read the file. {error}")
    st.stop()

store = Store(HERE / ("sample_decisions.db" if sample else "decisions.db"))
decisions = store.all()
resolved = tickets[(tickets["status"] == "Resolved") & (tickets["category"] != "")]


@st.cache_resource(show_spinner="Learning from past tickets", max_entries=4)
def learn(history):
    return Triage(history)


@st.cache_data(show_spinner="Checking accuracy")
def check(history):
    return accuracy(history, history["wording"])


@st.cache_data(show_spinner="Looking for repeat problems")
def repeats(history):
    return recurring(history)


# Confirmed decisions become new examples, so corrections improve later suggestions.
confirmed = decisions.rename(columns={"ticket_id": "id", "final_category": "category"})
confirmed = confirmed[["id", "description", "category"]].assign(resolution="")
history = pd.concat([resolved, confirmed[~confirmed["id"].isin(resolved["id"])]]).fillna("")
try:
    engine = learn(history[["id", "description", "category", "resolution"]])
except ValueError as error:
    st.error(f"There are not enough resolved tickets to learn from. {error}")
    st.stop()

if sample:
    st.info("Showing made-up tickets. Upload your own export on the left.")

waiting = tickets[(tickets["status"] == "Open") & ~tickets["id"].isin(decisions["ticket_id"])]
triage_tab, repeat_tab, score_tab = st.tabs(["Triage", "Recurring problems", "How well it works"])

with triage_tab:
    if waiting.empty:
        st.success("No tickets are waiting.")
    else:
        suggestions = {r.id: engine.suggest(r.description) for r in waiting.itertuples()}
        order = sorted(suggestions, key=lambda i: (suggestions[i]["priority"], i))
        texts = waiting.set_index("id")["description"]
        queue, detail = st.columns([3, 2], gap="large")
        with queue:
            st.subheader(f"{len(order)} waiting, most urgent first")
            st.dataframe(
                pd.DataFrame({
                    "Priority": [suggestions[i]["priority"] for i in order],
                    "Ticket": order,
                    "Description": [texts[i] for i in order],
                    "Category": [
                        suggestions[i]["category"] + ("" if suggestions[i]["sure"] else " (not sure)")
                        for i in order
                    ],
                }),
                hide_index=True, width="stretch", height=460,
            )
        with detail:
            chosen = st.selectbox("Ticket", order, format_func=lambda i: f"{i}: {texts[i]}")
            s = suggestions[chosen]
            st.write(texts[chosen])
            if s["sure"]:
                st.write(f"Suggested category: {s['category']}, {s['confidence']:.0%} confident")
            else:
                st.warning(f"Best guess is {s['category']}, but only {s['confidence']:.0%} confident. Please check it.")
            st.write(f"Suggested priority: {s['priority']}, {s['priority_reason']}")
            if s["fix"]:
                st.write(f"Fix that worked on {s['similar_id']}: {s['fix']}")
            else:
                st.write("No similar past ticket was found.")
            categories = list(engine.model.classes_)
            with st.form(f"decide-{chosen}"):
                category = st.selectbox("Category", categories, categories.index(s["category"]))
                priority = st.selectbox("Priority", PRIORITIES, PRIORITIES.index(s["priority"]))
                if st.form_submit_button("Save decision", type="primary"):
                    store.save(chosen, texts[chosen], s, category, priority)
                    st.rerun()

with repeat_tab:
    groups = repeats(resolved)
    if not groups:
        st.write("No problem has come up five times or more.")
    else:
        st.dataframe(
            pd.DataFrame(groups)[["count", "category", "name", "first", "last"]],
            hide_index=True, width="stretch",
            column_config={"count": "Tickets", "category": "Category", "name": "Common words",
                           "first": "First seen", "last": "Last seen"},
        )
        pick = st.selectbox(
            "Problem", range(len(groups)),
            format_func=lambda i: f"{groups[i]['name']} ({groups[i]['count']} tickets)",
        )
        group = groups[pick]
        st.write("Examples: " + " / ".join(group["examples"]))
        checklist = basic_checklist(group)
        st.text(checklist)
        st.download_button("Download checklist", checklist, "checklist.txt", "text/plain")
        models = local_model.installed_models()
        if models:
            model = st.selectbox("Local model", models)
            if st.button("Write a draft with the local model"):
                try:
                    with st.spinner("Writing"):
                        draft = local_model.draft_checklist(model, group)
                    st.text(draft)
                    st.caption("Written by a language model. Check every step before using it.")
                except local_model.ModelError as error:
                    st.error(f"The local model did not answer. {error}")
        else:
            st.caption("Ollama is not running. It is optional and only adds a written draft here.")

with score_tab:
    result = agreement(decisions)
    left, middle, right = st.columns(3)
    left.metric("Decisions saved", result["count"] if result else 0)
    middle.metric("Category kept", f"{result['category']:.0%}" if result else "None yet")
    right.metric("Priority kept", f"{result['priority']:.0%}" if result else "None yet")
    st.write("These show how often the analyst agreed with the suggestion.")
    if "wording" in resolved.columns and resolved["wording"].nunique() >= 4:
        st.metric("Category accuracy on wording it has never seen", f"{check(resolved):.0%}")
        st.write(
            f"There are {resolved['category'].nunique()} categories, so guessing would be right about "
            f"{1 / resolved['category'].nunique():.0%} of the time. "
            "This is the fair test, because real users describe the same problem in new ways."
        )
    if not decisions.empty:
        changed = decisions[decisions["suggested_category"] != decisions["final_category"]]
        if not changed.empty:
            st.subheader("Corrected categories")
            st.dataframe(changed[["ticket_id", "description", "suggested_category", "final_category"]], hide_index=True)
