"""Shared context guards and passage selection, without access to evaluation labels."""
import re
from .extraction import tokens
from . import semantic

def context_matches(a, b):
    if a.get('scope', 'reported') != b.get('scope', 'reported'): return False
    for field in ('event_date', 'context_time'):
        if a.get(field) and b.get(field) and a[field] != b[field]: return False
    # Different unspecified subsets may coexist: "some wore helmets" and "some did not".
    if all(re.match(r'^(some|several|many|a few)\b', c.get('quote',''), re.I) for c in (a,b)): return False
    def person(c):
        match = re.match(r'^(?:The\s+)?([A-Z][a-z]+\s+[A-Z][a-z]+)\b', c.get('quote', ''))
        return match[1] if match else None
    pa, pb = person(a), person(b)
    if pa and pb and pa != pb: return False
    return True

def relevance(a, b):
    ta, tb = tokens(a), tokens(b)
    overlap = len(ta & tb) / max(min(len(ta), len(tb)), 1)
    # Semantic similarity selects candidates only, never a contradiction verdict.
    if overlap >= .25: return overlap
    if semantic.available():
        similarity = semantic.similarity(a, b)
        if similarity >= .55: return similarity
    return overlap

def claim_key(c):
    return (c['subject'], c['predicate'], c.get('event_date'), c.get('context_time', ''), c.get('scope', 'reported'))
