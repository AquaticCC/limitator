r"""Read-only static LaTeX auditor for limitator_module_replacement.tex.

Checks the pdfLaTeX preamble (\pdfoutput=1, standard packages only), pure ASCII,
balanced braces/environments/math delimiters, 1-to-1 \label/\ref/\eqref and
\cite/\bibitem, zero Markdown leakage (** or stray single backticks), zero
placeholder text, and exact numerical consistency against composition CSVs when
located beside the composition experiment directory.
"""
import csv
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEX = HERE / 'limitator_module_replacement.tex'


def check_csv_parity(txt: str) -> bool:
    """If composition CSVs are accessible, verify all reported audit totals."""
    candidates = [
        HERE.parent,  # constraint_arm/composition/
        HERE.parent.parent / 'experiments' / 'composition',  # github_release_limitator/
    ]
    comp_dir = next((c for c in candidates if (c / 'residuals.csv').exists()), None)
    if comp_dir is None:
        return False

    def load(name: str):
        with (comp_dir / name).open(encoding='utf8') as f:
            return list(csv.DictReader(f))

    res = load('residuals.csv')
    assert sum(int(r['states']) for r in res) == 36864
    assert sum(int(r['edges']) for r in res) == 225536
    assert sum(int(r['cut_tests']) for r in res) == 51932

    cross = load('crossings.csv')
    assert len(cross) == 228

    blk = load('blocks.csv')
    assert int(blk[0]['states']) == 93829
    assert int(blk[0]['attempts']) == 1032119
    assert int(blk[0]['accepted']) == 486776
    assert int(blk[1]['accepted']) == 2730 and int(blk[1]['reported']) == 1009
    assert int(blk[2]['accepted']) == 13333 and int(blk[2]['reported']) == 1072
    assert abs(100.0 * 1072 / 13333 - 8.04) < 0.01

    for token in ('36{,}864', '225{,}536', '51{,}932', '228', '93{,}829',
                  '1{,}032{,}119', '486{,}776', '13{,}333', '1{,}072', '8.04'):
        assert token in txt, f'Expected verified number {token} missing in TeX'
    return True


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

    # 3. No Markdown leakage or placeholders
    assert '**' not in clean, 'Markdown ** found in LaTeX!'
    # Allow LaTeX opening double quotes ``...'' but forbid stray single backticks
    no_dquotes = clean.replace('``', '')
    assert '`' not in no_dquotes, 'Stray Markdown backtick found in LaTeX!'
    for bad in ('TODO', 'TBD', 'FIXME', 'Author Name', 'example@'):
        assert bad not in clean, f'Placeholder {bad!r} found in LaTeX!'

    # 4. Balanced braces { }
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

    # 5. Balanced \begin{env} ... \end{env}
    stack = []
    for m in re.finditer(r'\\(begin|end)\{([^}]+)\}', clean):
        kind, env = m.group(1), m.group(2)
        if kind == 'begin':
            stack.append(env)
        else:
            assert stack and stack[-1] == env, f'Mismatched \\end{{{env}}} (stack={stack})'
            stack.pop()
    assert not stack, f'Unclosed environments: {stack}'

    # 6. Balanced \[ \] and inline $ $
    assert clean.count(r'\[') == clean.count(r'\]'), 'Unbalanced \\[ \\]'
    for i, ln in enumerate(clean_lines, 1):
        no_esc = re.sub(r'(?<!\\)\\\$', '', ln)
        assert no_esc.count('$') % 2 == 0, f'Odd $ count at line {i}: {ln}'

    # 7. Labels vs refs/eqrefs (1-to-1)
    labels = set(re.findall(r'\\label\{([^}]+)\}', clean))
    refs = set(re.findall(r'\\(?:eq)?ref\{([^}]+)\}', clean))
    assert refs <= labels, f'Undefined refs: {refs - labels}'
    unused_labels = labels - refs
    assert not unused_labels, f'Unused labels: {unused_labels}'

    # 8. Citations vs bibitems (1-to-1)
    bibs = set(re.findall(r'\\bibitem\{([^}]+)\}', clean))
    cites = set()
    for g in re.findall(r'\\cite(?:\[[^\]]*\])?\{([^}]+)\}', clean):
        for tok in g.split(','):
            cites.add(tok.strip())
    assert cites == bibs, f'Citation mismatch: undefined={cites - bibs}, uncited={bibs - cites}'

    csv_ok = check_csv_parity(txt)
    print(f'[PASS] {TEX.name}: {len(lines)} lines, pure ASCII, balanced braces/envs/math, 0 Markdown leaks')
    print(f'[PASS] Labels ({len(labels)}) == Refs ({len(refs)}): {sorted(labels)}')
    print(f'[PASS] Bibitems ({len(bibs)}) == Cites ({len(cites)}): {sorted(bibs)}')
    print(f'[PASS] CSV numerical parity verified: {csv_ok}')


if __name__ == '__main__':
    main()
