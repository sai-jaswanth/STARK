import pytest
from backend.stark import semantic
from backend.stark.extraction import extract, valid_citation

def test_ocr_spacing_preserves_citation():
    pages=[{'number':1,'text':'The Oriole ferry departed at 08 : 23 on 2026-04-17.'}]
    c=extract(pages,'spaced-time')
    assert c[0]['value']=='08:23' and valid_citation(c[0],pages)

def test_state_equivalence_and_different_dimensions():
    from backend.stark.analysis import compare
    c=[x for i,t in enumerate(['The hatch was open.','The hatch was not closed.','The hatch was damaged.']) for x in extract([{'number':1,'text':t}],str(i))]
    assert not compare(c)[0]

def test_decimal_quantity_and_unicode_offsets():
    pages=[{'number':1,'text':'🧭 Archive transcription\nThe sensor recorded 2.5 pressure units.'}]
    claims=extract(pages,'unicode')
    assert claims[0]['value']=='2.5'
    assert claims[0]['quote']=='The sensor recorded 2.5 pressure units.'
    assert valid_citation(claims[0],pages)
