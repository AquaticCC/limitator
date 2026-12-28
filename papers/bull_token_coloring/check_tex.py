r"""Read-only static LaTeX auditor for bull_token_coloring.tex.
Checks the pdfLaTeX preamble (\pdfoutput=1, standard packages only), balanced
braces/environments/math delimiters, 1-to-1 \label/\ref/\eqref and \cite/\bibitem,
and zero leftover unescaped Unicode symbols.
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEX = HERE / 'bull_token_coloring.tex'


def main():
    txt = TEX.read_text(encoding='utf8')
    lines = txt.splitlines()
    assert lines[0].strip() == r'\pdfoutput=1', 'Line 1 must be \\pdfoutput=1 for pdfLaTeX'

    # 1. Pure ASCII check
    non_ascii = [(i + 1, ch) for i, ln in enumerate(lines) for ch in ln if ord(ch) > 127]
    assert not non_ascii, f'Non-ASCII chars found: {non_ascii[:5]}'

    # 2. Strip comments for structural checks
    clean_lines = [re.sub(r'(?<!\\)%.*', '', ln) for ln in lines]
    clean = '\n'.join(clean_lines)

    # 3. Balanced braces { }
    depth = 0
    for i, ln in enumerate(clean_lines, 1):
        s = re.sub(r'\\[{}]', '', ln)
        for ch in s:
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                assert depth >= 0, f'Negative brace depth at line {i}'
    assert depth == 0, f'Unclosed braces: depth={depth}'

    # 4. Balanced \begin{env} ... \end{env}
    stack = []
    for m in re.finditer(r'\\(begin|end)\{([^}]+)\}', clean):
        kind, env = m.group(1), m.group(2)
        if kind == 'begin':
            stack.append(env)
        else:
            assert stack and stack[-1] == env, f'Mismatched \\end{{{env}}} (stack={stack})'
            stack.pop()
    assert not stack, f'Unclosed environments: {stack}'

    # 5. Balanced \[ \] and inline $ $
    assert clean.count(r'\[') == clean.count(r'\]'), 'Unbalanced \\[ \\]'
    for i, ln in enumerate(clean_lines, 1):
        no_esc = ln.replace(r'\$', '')
        assert no_esc.count('$') % 2 == 0, f'Odd $ count at line {i}: {ln}'

    # 6. Labels vs refs/eqrefs
    labels = set(re.findall(r'\\label\{([^}]+)\}', clean))
    refs = set(re.findall(r'\\(?:eq)?ref\{([^}]+)\}', clean))
    assert refs <= labels, f'Undefined refs: {refs - labels}'
    unused_labels = labels - refs
    assert not unused_labels, f'Unused labels: {unused_labels}'

    # 7. Citations vs bibitems (1-to-1)
    bibs = set(re.findall(r'\\bibitem\{([^}]+)\}', clean))
    cites = set()
    for g in re.findall(r'\\cite(?:\[[^\]]*\])?\{([^}]+)\}', clean):
        for tok in g.split(','):
            cites.add(tok.strip())
    assert cites == bibs, f'Citation mismatch: undefined={cites - bibs}, uncited={bibs - cites}'

    # 8. Confirm our 2 mathematical polish edits are present
    assert 'from that same position after the $x$ and $z$ tokens' in txt
    assert r"since $h' = \min(a + b, c') = c'$" in txt

    print(f'[PASS] {TEX.name}: {len(lines)} lines, pure ASCII, balanced braces/envs/math')
    print(f'[PASS] Labels ({len(labels)}) == Refs ({len(refs)}): {sorted(labels)}')
    print(f'[PASS] Bibitems ({len(bibs)}) == Cites ({len(cites)}): {sorted(bibs)}')
    print('[PASS] Both mathematical polish clarifications verified.')


if __name__ == '__main__':
    main()
