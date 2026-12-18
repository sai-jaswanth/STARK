"""Evidence-derived candidate accounts and user hypotheses. No truth ranking is produced."""
import hashlib
from collections import defaultdict
from . import nli
from .extraction import extract, norm
from .reasoning import context_matches, relevance, claim_key

MAX_AUTO = 12
MAX_PASSAGES = 24

def digest(*items): return hashlib.sha256('|'.join(items).encode()).hexdigest()[:16]

def candidates(claims, conflicts):
    by_id = {c['id']: c for c in claims}
    parents = {}
    def root(x):
        parents.setdefault(x, x)
        while parents[x] != x: x = parents[x]
        return x
    for pair in conflicts:
        a, b = by_id[pair['a']]['quote'], by_id[pair['b']]['quote']
        parents[root(b)] = root(a)
    families = defaultdict(set)
    for quote in parents: families[root(quote)].add(quote)
    result = []
    for quotes in sorted(families.values(), key=lambda q: sorted(q)):
        family = digest(*sorted(quotes))
        for quote in sorted(quotes):
            ids = [c['id'] for c in claims if c['quote'] == quote]
            result.append({'id': digest('auto', quote), 'title': 'Candidate account', 'statement': quote,
                'origin': 'evidence-derived', 'family_id': family, 'seed_claim_ids': ids})
    return result[:MAX_AUTO], len(result)

def evaluate_hypotheses(claims, conflicts, clusters, saved=()):
    generated, total_auto = candidates(claims, conflicts)
    inputs = generated + [{'id': h.id, 'title': h.title, 'statement': h.statement, 'origin': 'investigator',
        'family_id': 'investigator', 'seed_claim_ids': []} for h in saved]
    cluster_for = {d: c['id'] for c in clusters for d in c['document_ids']}
    passages = defaultdict(list)
    for c in claims: passages[c['quote']].append(c)
    conflicts_by_id = defaultdict(set)
    for pair in conflicts:
        conflicts_by_id[pair['a']].add(pair['b']); conflicts_by_id[pair['b']].add(pair['a'])
    results = []
    model_errors = set()
    for h in inputs:
        probe = extract([{'number': 1, 'text': h['statement']}], 'hypothesis')
        ranked = sorted(((relevance(quote, h['statement']), quote, group) for quote, group in passages.items()), key=lambda row: (-row[0], row[1]))
        eligible = [row for row in ranked if row[0] >= .25 or norm(row[1]) == norm(h['statement'])]
        rows = []; hypothesis_qualified = any(c.get('uncertain') for c in probe)
        for _, quote, group in eligible[:MAX_PASSAGES]:
            representative = group[0]
            relation = 'unresolved'; method = 'insufficient-relation'; scores = None
            compatible = not probe or any(context_matches(p, representative) for p in probe)
            if not compatible:
                relation, method = 'context-different', 'context-guard'
            elif hypothesis_qualified or any(c.get('uncertain') for c in group):
                method = 'qualified-language'
            elif norm(quote) == norm(h['statement']):
                relation, method = 'supports', 'exact-statement'
            elif h['seed_claim_ids'] and any(c['id'] in conflicts_by_id[s] for s in h['seed_claim_ids'] for c in group):
                relation, method = 'challenges', 'detected-conflict'
            else:
                typed = [p for p in probe if p['kind'] != 'assertion']
                matched = [(p, c) for p in typed for c in group if claim_key(p) == claim_key(c) and not c.get('uncertain')]
                if any(p['value'] != c['value'] for p, c in matched):
                    relation, method = 'challenges', 'normalized-property-rule'
                elif typed and len(typed) == len(probe) and all(any(claim_key(p) == claim_key(c) and p['value'] == c['value'] for c in group) for p in typed):
                    relation, method = 'supports', 'normalized-property-rule'
                elif typed and all(c['kind'] != 'assertion' for c in group):
                    relation, method = 'context-different', 'different-entity-or-property'
                elif nli.available():
                    try:
                        result = nli.classify(quote, h['statement']); scores = result['forward']
                        method = 'nli'
                        if result['contradiction_score'] >= nli.THRESHOLD: relation = 'challenges'
                        elif scores['entailment'] >= nli.THRESHOLD: relation = 'supports'
                        elif scores['neutral'] >= nli.THRESHOLD: relation = 'neutral'
                    except Exception as exc:
                        method = 'nli-unavailable'; model_errors.add(type(exc).__name__)
            for document_id in sorted({c['document_id'] for c in group}):
                c = next(c for c in group if c['document_id'] == document_id)
                rows.append({'claim_id': c['id'], 'document_id': document_id, 'cluster_id': cluster_for[document_id],
                    'relation': relation, 'method': method, 'scores': scores})
        support = {r['cluster_id'] for r in rows if r['relation'] == 'supports'}
        challenge = {r['cluster_id'] for r in rows if r['relation'] == 'challenges'}
        mixed = support & challenge
        assessment = 'contested' if support and challenge else 'challenged' if challenge else 'support-in-record' if support else 'unresolved'
        results.append({**h, 'relations': rows, 'supporting_clusters': len(support), 'challenging_clusters': len(challenge),
            'mixed_clusters': len(mixed), 'fragile': len(support) <= 1, 'assessment': assessment,
            'coverage': {'eligible_passages': len(eligible), 'evaluated_passages': min(len(eligible), MAX_PASSAGES),
                'passage_limit': MAX_PASSAGES, 'truncated': len(eligible) > MAX_PASSAGES},
            'unresolved_question': 'Which independent original record could distinguish this account from its alternatives?'})
    return results, {'generated_candidates': total_auto, 'generated_limit': MAX_AUTO, 'truncated': total_auto > MAX_AUTO,
        'model_errors': sorted(model_errors), 'score_meaning': 'Evidence relations and cluster counts, not truth probabilities or a winning verdict.'}
