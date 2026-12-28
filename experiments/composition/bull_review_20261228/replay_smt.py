from pathlib import Path
import sys,subprocess
binary=sys.argv[1] if len(sys.argv)>1 else "z3"
print(subprocess.check_output([binary,'-version'],text=True).strip())
paths=sorted(Path('smt').glob('*.smt2'))
assert len(paths)==39
for p in paths:
    pr=subprocess.run([binary,str(p)],text=True,capture_output=True,timeout=60)
    assert pr.returncode==0 and pr.stdout.split()==['sat','unsat'],(p,pr.stdout,pr.stderr)
    print(p.stem,'sat unsat')
