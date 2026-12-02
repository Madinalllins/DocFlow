import hashlib
from .ai import (TASKS, SYSTEM, REVIEW, TOKEN, REF, protected, plain,
                 ServiceError, Service, reviewed)
from .word import Item, Importer, paragraph

RULES = {'direct': 'Прямой перенос', 'shorten': 'Сократить', 'expand': 'Развернуть', 'custom': 'Преобразовать'}

def batches(paras,limit=6000):
    """Keep paragraphs together; split an oversized paragraph at a word when possible."""
    carried = []
    length = 0
    for p in paras:
        parts = []
        while len(p)>limit:
            cut = p.rfind(' ', 0, limit + 1)
            if cut <= 0:
                cut = limit
            parts.append(p[:cut])
            p = p[cut:].lstrip()
        parts.append(p)
        for line in parts:
            if carried and length+len(line)+1>limit:
                yield '\n'.join(carried)
                carried = []
                length = 0
            carried.append(line)
            length += len(line) + (len(carried) > 1)
    if carried:
        yield '\n'.join(carried)

def plan(items,link):
    texts = []
    out = []
    def flush():
        if link['rule'] == 'direct':
            out.extend((Item('direct', p) for p in texts))
        else: out.extend(Item('rewrite',s) for s in batches(texts))
        texts.clear()
    for item in items:
        if item.kind == 'text':
            texts.append(item.value)
        elif link['tables' if item.kind=='table' else 'figures']:
            flush()
            out.append(item)
    flush()
    return out

def build(sources,target,links,service,progress=lambda *args:None):
    order = {k: i for i, k in enumerate(sources)}
    links = sorted(links, key=lambda l: (order[l['source']], l['head']))
    jobs = [(l, plan(sources[l['source']].groups[l['head']], l)) for l in links]
    total = sum((1 for _, items in jobs for x in items if x.kind in ('direct', 'rewrite')))
    done = 0
    warnings = []
    audit = []
    anchors = {}
    objects = Importer(target)
    for link,items in jobs:
        src = sources[link['source']]
        h = link['head']
        dest = link['target']
        rule = link['rule']
        title = src.headers[h]['text'] + ' → ' + target.headers[dest]['text']
        progress(done, total, RULES[rule] + ' · ' + title)
        anchor = anchors.get(dest)
        if anchor is None:
            anchor = target.anchor(dest)
        if not items:
            warnings.append('Пустой перенос: ' + title)
        for item in items:
            if item.kind in ('table','figure'):
                nodes = [objects.object(src, e) for e in item.value]
            else:
                original = item.value
                try: result=original if rule=='direct' else reviewed(original,rule,link['instruction'],service)
                except ValueError as exc: raise ValueError(title+' · '+str(exc)) from exc
                ratio = len(result) / max(1, len(original))
                if (rule=='shorten' and not .35<=ratio<=.7) or (rule=='expand' and not 1.5<=ratio<=2):
                    warnings.append(f'{title}: отношение длин {ratio:.2f}, вне целевого диапазона.')
                nodes = [paragraph(s) for s in result.splitlines() if s.strip()] if rule != 'direct' else [paragraph(result)]
                audit.append({'source_id':link['source'],'source_heading':src.headers[h]['text'],'target_heading':target.headers[dest]['text'],'rule':rule,'source_sha256':hashlib.sha256(original.encode()).hexdigest(),'output_sha256':hashlib.sha256(result.encode()).hexdigest(),'length_ratio':round(ratio,3),'checks':['protected_tokens','list_items','semantic_review'] if rule!='direct' else []})
                done += 1
                progress(done, total, RULES[rule] + ' · ' + title)
            for n in nodes:
                anchor.addnext(n)
                anchor = n
        anchors[dest] = anchor
    objects.finish()
    return (target.bytes(), warnings, audit)
