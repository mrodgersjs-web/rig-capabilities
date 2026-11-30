"""List every numeral in step bodies with whether a source sits beside it on the same line.
A source is a file path, a doctrine or memory reference, or a dated ruling.
Usage: python3 tools/scan-numbers.py [root]"""
import os,re,sys
root=sys.argv[1] if len(sys.argv)>1 else '.'
NUM=re.compile(r'\b\d+(?:[.,]\d+)?\b')
SRC=re.compile(r'([a-z0-9_-]+/[A-Za-z0-9_./-]+|doctrine|memory/|line \d+|20\d\d-\d\d-\d\d|\.json|\.md)')
def is_sourced(line):
    """True when a path, doctrine reference or dated ruling sits on the same line."""
    return bool(SRC.search(line))

def skip(line):
    """Frontmatter and the stage banner carry step numbers, not claims."""
    return line.startswith(('name:','description:','Stage:'))

total=0; unsourced=0
for d in sorted(os.listdir(os.path.join(root,'steps/'))):
    p=os.path.join(root,'steps',d,'SKILL.md')
    if not os.path.exists(p): continue
    for i,line in enumerate(open(p),1):
        if skip(line): continue
        for n in NUM.findall(line):
            total+=1; has=is_sourced(line)
            if not has: unsourced+=1
            print('%s:%d %s source=%s'%(p,i,n,'yes' if has else 'no'))
print('numerals=%d unsourced=%d'%(total,unsourced))
# The count above is a list for a reader, not a verdict:
# an unsourced numeral is a place to look, not a failure.
