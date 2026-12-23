# Offline Ticket Triage Assistant

Help desk staff read every new ticket, decide how urgent it is, and look for how it was fixed last time. This tool does a first pass and leaves the decision to the analyst. It runs on one computer, because tickets often hold names and private details.

This is a personal project. All 240 tickets are made up.

![The triage screen](screenshot.png)

## What it does

- Suggests a category, a priority and a fix that worked on a similar ticket
- Says so when it is not sure
- Lets the analyst accept or correct each suggestion, and learns from the corrections
- Groups repeat problems and starts a checklist for each one
- Shows how often the analyst agreed with it

## How to run it

Python 3.10 or later is needed.

    pip install -r requirements.txt
    streamlit run app.py --server.address localhost --browser.gatherUsageStats false

Internet is only needed for the install. If Ollama is running with a small model, the app can also write a draft checklist with it. Everything else works without it.

To use your own tickets, upload a CSV with these columns: id, opened, description, status, category, resolution. The status should be Open or Resolved.

## How it works

- Category: TF-IDF and logistic regression from scikit-learn, trained on resolved tickets.
- Priority: a short list of rules in triage.py. I used rules here so that anyone can see why a ticket was marked urgent.
- Fix: the most similar resolved ticket, if one is close enough.
- Repeat problems: clustering on the description and the fix together.

## How well it works

On wording it has never seen, it picks the right category about 50% of the time. Guessing would get about 17%. On the 40 open sample tickets it gets 95%, but most of those use wording that is also in the resolved tickets, so that number is too kind.

200 resolved tickets is a small set, so a real history should help. This is why the app shows its confidence and never closes or changes a ticket by itself.

## Limits

- Grouping is easier here than in real life, because the made-up fixes always use the same words.
- The priority rules match English phrases and will miss some urgent tickets.
- The Ollama part was tested with a stand-in server, not with a real model.
- The .db files hold ticket text, so do not upload them to GitHub.

## Tests

    pip install pytest
    python -m pytest
