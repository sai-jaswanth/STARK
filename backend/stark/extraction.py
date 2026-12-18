"""Exact-span English extraction. Rules produce claims, never truth verdicts."""
import re
import hashlib
from datetime import datetime

STOP = {'the', 'a', 'an', 'this', 'that', 'on', 'at', 'in', 'of', 'to', 'and', 'was', 'is', 'were', 'it', 'as', 'from'}

def norm(value: str) -> str:
    value = re.sub(r'[^\w\s:.-]', '', value.lower()).strip()
    return re.sub(r'\s+', ' ', re.sub(r'^(the|a|an)\s+', '', value))

def tokens(text): return set(re.findall(r'[a-z0-9]+', text.lower())) - STOP

def sentences(text):
    for match in re.finditer(r'[^\n]+?(?:[.!?](?=\s|$)|(?=\n|$))', text):
        raw = match.group()
        start = match.start() + len(raw) - len(raw.lstrip())
        quote = raw.strip()
        if len(quote) >= 12: yield quote, start, start + len(quote)

def normalize_time(value):
    m = re.fullmatch(r'(\d{1,2})\s*:\s*(\d{2})\s*(AM|PM)?', value.strip(), re.I)
    if not m: return norm(value)
    h, minute = int(m[1]), int(m[2])
    if m[3]: h = h % 12 + (12 if m[3].lower() == 'pm' else 0)
    return f'{h:02d}:{minute:02d}'

def extract(pages, doc_id):
    claims = []
    for page in pages:
        text = page['text']
        dates = re.findall(r'\b\d{4}-\d{2}-\d{2}\b', text)
        context_date = dates[0] if len(set(dates)) == 1 else None
        for quote, start, end in sentences(text):
            if re.match(r'^(source|witness|author|date|title|report|classification|file|incident date)\s*:', quote, re.I): continue
            q = re.sub(r'^\s*(?:according to [^,]+,\s*)', '', quote, flags=re.I)
            uncertain = bool(re.search(r'\b(may|might|possibly|perhaps|approximately|around|allegedly|estimated|could|about)\b', q, re.I))
            scope = 'planned' if re.search(r'\b(scheduled|planned|expected|forecast|intended)\b', q, re.I) else 'reported'
            date = (re.findall(r'\b\d{4}-\d{2}-\d{2}\b', q) or [context_date])[0]
            additions = []
            # Time of a named event; no inference from unrelated verbs.
            m = re.search(r'^(.+?)\s+(?:reportedly\s+)?(departed|left|arrived|opened|closed|started|ended|exploded|landed|launched|was scheduled to depart|was planned to depart)\s+(?:at\s+)?(\d{1,2}\s*:\s*\d{2}\s*(?:AM|PM)?)', q, re.I)
            if m:
                verb = {'left':'departed','was scheduled to depart':'departed','was planned to depart':'departed'}.get(m[2].lower(), m[2].lower())
                additions.append((m[1], verb + '_at', normalize_time(m[3]), 'time', ''))
                loc = re.search(r'\b(?:from|at)\s+([A-Z][\w-]*(?:\s+[A-Z][\w-]*){0,3})(?=[.,;]|\s+(?:on|at|with)\b|$)', q)
                if loc: additions.append((m[1], verb + '_location', loc[1], 'location', ''))
            m = re.search(r'^(.+?)\s+(carried|contained|held|transported|had|recorded|counted)\s+(?:(?:approximately|about|around|an estimated)\s+)?(\d+(?:\.\d+)?)\s+([\w -]+?)(?:\s+(?:at|on|from|during|according)\b|[.;]|$)', q, re.I)
            if m: additions.append((m[1], 'quantity_' + norm(m[4]).replace(' ','_'), m[3], 'quantity', norm(m[4])))
            m = re.search(r'^(.+?)\s+(?:was|were|is)\s+(?:seen\s+|located\s+)?at\s+(.+?)(?:\s+at\s+(\d{1,2}:\d{2})|\s+on\s+\d{4}-\d{2}-\d{2}|[.;]|$)', q, re.I)
            if m: additions.append((m[1], 'located_at', m[2], 'location', m[3] or ''))
            m = re.search(r'^(.+?)\s+(was|were|is|are)\s+(not\s+)?(open|closed|active|inactive|present|absent|damaged|intact|operational|offline|online|missing|sealed|unsealed)\b', q, re.I)
            if m:
                value = m[4].lower()
                opposites = {'open':'closed','closed':'open','active':'inactive','inactive':'active', 'present':'absent','absent':'present',
                    'damaged':'intact','intact':'damaged','offline':'online','online':'offline','sealed':'unsealed','unsealed':'sealed'}
                if m[3]: value = opposites.get(value, 'not ' + value)
                dimension = 'access' if value in {'open','closed'} else 'presence' if value in {'present','absent','missing'} else 'integrity' if value in {'damaged','intact'} else 'seal' if value in {'sealed','unsealed'} else 'operation'
                additions.append((m[1], 'state_' + dimension, value, 'state', ''))
            if not additions:
                m = re.search(r'^(.{2,90}?)\s+(is|was|were|are|reported|observed|saw|confirmed|said|detected)\s+(.{2,300}?)[.!?]?$', q, re.I)
                if m: additions.append((m[1], m[2].lower(), m[3].rstrip('.!?'), 'assertion', ''))
            if not additions and quote.endswith(('.', '!')) and len(tokens(quote)) >= 3:
                # Preserve a proposition for NLI without pretending to have parsed its semantics.
                m = re.search(r'^(.{2,90}?)\s+(crossed|entered|left|visited|signed|received|refused|failed|never|did|has|had|can|cannot|must|allowed|prohibited|prevented|caused|triggered|damaged|destroyed)\b', q, re.I)
                subject = m[1] if m else ' '.join(q.split()[:5])
                additions.append((subject, 'statement', q.rstrip('.!'), 'assertion', ''))
            for subject, predicate, value, kind, context in additions:
                if len(subject) > 100: continue
                cid = hashlib.sha256(f'{doc_id}:{page["number"]}:{start}:{predicate}'.encode()).hexdigest()[:16]
                claims.append({'id':cid, 'document_id':doc_id, 'subject':norm(subject), 'predicate':predicate,
                    'value':norm(value), 'kind':kind, 'unit':context if kind == 'quantity' else '',
                    'event_date':date, 'context_time':context if kind == 'location' else '',
                    'scope':scope, 'uncertain':uncertain, 'quote':quote, 'page':page['number'],
                    'start':start, 'end':end, 'engine':'local-statement' if predicate == 'statement' else 'local-rules'})
    return claims

def complete_claims(pages, doc_id, existing):
    """Supplement legacy evidence with cited propositions; never replace stored extraction."""
    spans = {(c['page'], c['start'], c['end']) for c in existing}
    return existing + [c for c in extract(pages, doc_id) if c['engine'] == 'local-statement' and (c['page'], c['start'], c['end']) not in spans]

def valid_citation(claim, pages):
    page = next((p for p in pages if p['number'] == claim['page']), None)
    return bool(page and 0 <= claim['start'] < claim['end'] <= len(page['text']) and page['text'][claim['start']:claim['end']] == claim['quote'])
