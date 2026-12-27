"""Coding exercise: merge the claims.

Two subagents have read about the same suppliers. Each claim comes with
its source and its date. Your function brings the claims together for
the report. Complete the function merge_claims at the end of this file.
No model is called: the tests call your function.
"""


def merge_claims(claims):
    """One entry for every topic of every supplier, as a dict.

    claims is a list of dicts with five fields. For example:

    {"supplier": "Harbor Dock", "topic": "delivery days", "value": 10,
     "source": "harbor_dock_terms.md", "date": "2026-11-10"}

    The key of an entry is (supplier, topic). An entry is a dict:

    "values": a list, in the order in which the values come up. Every
        value is a dict with "value" and "sources". "sources" is a list
        of pairs: (source, date).
    "contested": True or False.
    """
    entries = {}
    for claim in claims:
        key = (claim["supplier"], claim["topic"])
        entry = entries.setdefault(key, {"values": [], "contested": False})
        for one in entry["values"]:
            if one["value"] == claim["value"]:
                break
        else:
            one = {"value": claim["value"], "sources": []}
            entry["values"].append(one)
        source = (claim["source"], claim["date"])
        if source not in one["sources"]:
            one["sources"].append(source)
        entry["contested"] = len(entry["values"]) > 1
    return entries
