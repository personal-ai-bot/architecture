"""Convert plain Markdown pages to the Material patterns this repo uses. Rewrites files in place.

  1. Drop a hand-written "## Table of Contents" block (Material renders the TOC on the right).
  2. "**Note:** text" / "**Note**: text" paragraphs -> "!!! note" admonitions.
  3. Consecutive "**<X> Payload**:" labels (+ their fenced block or inline text) -> "=== \"<X>\"" content tabs.

Usage: convert_to_material.py FILE [FILE ...]      convert_to_material.py demo   (self-check)
Review the git diff afterwards; run mkdocs build --strict.
"""
import re, sys
LABEL = re.compile(r'^\*\*((?:Request|Response|Kafka Success|Kafka Failure)) Payload\*\*:\s*(.*?)\s*$')
NOTE = re.compile(r'^\*\*Note(?::\*\*|\*\*:)\s*(.*)$')
ind = lambda ls: [('    ' + l) if l.strip() else '' for l in ls]

def migrate(text):
    L = text.split('\n'); out = []; i = 0
    while i < len(L):
        l = L[i]
        if l.strip() == '## Table of Contents':
            i += 1
            while i < len(L) and not L[i].startswith('#') and L[i].strip() != '---':
                i += 1
            if i < len(L) and L[i].strip() == '---':
                i += 1
            while i < len(L) and not L[i].strip(): i += 1
            continue
        m = NOTE.match(l)
        if m:
            para = [m.group(1)]; i += 1
            while i < len(L) and L[i].strip(): para.append(L[i]); i += 1
            out += ['!!! note', ''] + ind(para); continue
        if LABEL.match(l):
            while LABEL.match(L[i]) if i < len(L) else False:
                name, rest = LABEL.match(L[i]).groups(); i += 1
                body = [rest] if rest else []
                j = i
                while j < len(L) and not L[j].strip(): j += 1
                if j < len(L) and L[j].startswith('```'):
                    k = j + 1
                    while not L[k].startswith('```'): k += 1
                    body += L[j:k + 1]; i = k + 1
                out += [f'=== "{name}"', ''] + ind(body or ['None']) + ['']
                j = i
                while j < len(L) and not L[j].strip(): j += 1
                if j < len(L) and LABEL.match(L[j]): i = j
                else: break
            continue
        out.append(l); i += 1
    return '\n'.join(out)

def demo():
    src = "# T\n\n## Table of Contents\n\n- [A](#a)\n\n---\n\n## A\n\n**Note**: hi\nthere\n\n**Request Payload**: None\n\n**Response Payload**:\n\n```json\n{\n  \"a\": 1\n}\n```\n\nafter\n"
    r = migrate(src)
    assert 'Table of Contents' not in r and r.startswith('# T\n\n## A')
    assert '!!! note\n\n    hi\n    there' in r
    assert '=== "Request"\n\n    None\n' in r
    assert '=== "Response"\n\n    ```json\n    {\n      "a": 1\n    }\n    ```' in r
    assert r.rstrip().endswith('after')
    print('demo ok')

if __name__ == '__main__':
    if sys.argv[1:] == ['demo']: demo()
    else:
        for p in sys.argv[1:]:
            s = open(p).read(); n = migrate(s)
            if n != s: open(p, 'w').write(n); print('changed', p)
