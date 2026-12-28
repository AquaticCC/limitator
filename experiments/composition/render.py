"""Render the short note with ReportLab. Source text in bull_note.md."""
from pathlib import Path
from xml.sax.saxutils import escape
import re
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor as col
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
base=Path(__file__).resolve().parent
out=base/'output'/'pdf';out.mkdir(exist_ok=True,parents=True)
fn=out/'bull_coloring_note.pdf'
for f,n in [('Serif','Times New Roman'),('Strong','Times New Roman Bold'),('Label','Arial'),('Head','Arial Bold')]:
    fm.registerFont(TTFont(f,'/System/Library/Fonts/Supplemental/'+n+'.ttf'))
fm.registerFontFamily('Serif',normal='Serif',bold='Strong')
src=(base/'bull_note.md').read_text()
for char in set(src):
    if ord(char)>127:assert ord(char) in fm.getFont('Serif').face.charWidths,char
W,H=A4
X=56; CW=W-2*X
c=Canvas(str(fn),pagesize=A4);c.setTitle('Exact online token coloring of the bull graph');c.setAuthor('Research draft')
teal='#086F6E';ink='#142C41';slate='#445C6A'
def label(x,y,s,name='Label',size=9,color=slate,right=False):
    c.setFillColor(col(color));c.setFont(name,size)
    (c.drawRightString if right else c.drawString)(x,y,s)
def rule(y):
    c.setStrokeColor(col('#BCD0D1'));c.setLineWidth(.7);c.line(X,y,W-X,y)
def graph(y):
    C=W/2
    dots=[(C-149,y-29,'x'),(C-52,y-29,'A'),(C,y-63,'y'),(C+52,y-29,'B′'),(C+149,y-29,'z')]
    c.setStrokeColor(col(slate));c.setLineWidth(1)
    for i,j in [(0,1),(1,2),(1,3),(2,3),(3,4)]:c.line(*dots[i][:2],*dots[j][:2])
    for x,y0,s in dots:
        c.setFillColor(col(teal if len(s)>1 or s=='A' else ink));c.circle(x,y0,10,fill=1,stroke=0)
        c.setFont('Strong',11);c.setFillColor(col('#FFFFFF'));c.drawCentredString(x,y0-3.6,s)
    label(X,y-10,'FIG. 1',size=8,color=teal)
    label(W-X,y-65,'Conflict graph',size=8,right=True)
    return y-84
pages=src.split('\n---\n')
def render(body,no,fs,draw=False):
    y=H-63
    for line in body.strip().splitlines():
        if not line:continue
        if line.startswith('# '):
            if draw:label(X,y-21,line[2:],'Strong',23,ink)
            y-=37
        elif line.startswith('## '):
            if draw:label(X,y-18,line[3:],'Head',13,teal)
            y-=28
        elif line.startswith('> '):
            text=line[2:].strip()
            num=re.search(r'\s+\((\d)\)$',text)
            if num:text=text[:num.start()]
            if draw:
                c.setFillColor(col('#EFF5F5'));c.rect(X,y-fs-7,CW,fs+7,stroke=0,fill=1)
                label(X+12,y-fs-1.5,text,'Serif',fs+.7,ink)
                if num:label(W-X-9,y-fs-1,'('+num[1]+')','Label',fs-1,teal,True)
            y-=fs+7
        elif line=='[Graph]':
            y=graph(y) if draw else y-84
        else:
            if line.startswith('[1]'):line=line.replace('https://arxiv.org/abs/1712.08699','')
            if line.startswith('[1]') and draw:c.linkURL('https://arxiv.org/abs/1712.08699',(X,y-37,W-X,y),relative=0)
            txt=re.sub(r'\*\*(.*?)\*\*',r'<b>\1</b>',escape(line))
            if line.startswith('[1]'):txt=txt.replace('arXiv:1712.08699','<font color="#086F6E">arXiv:1712.08699</font>')
            p=Paragraph(txt,ParagraphStyle('body',fontName='Serif',fontSize=fs,leading=fs*1.26,textColor=col('#182938')))
            y-=3
            _,height=p.wrap(CW,800)
            if draw:p.drawOn(c,X,y-height)
            y-=height+5
    return y
for page,body in enumerate(pages,1):
    label(X,H-31,'DISCRETE MATHEMATICS     /     ONLINE COLORING','Head',8,teal)
    label(W-X,H-31,'RESEARCH DRAFT     /     FOR REVIEW','Label',8,slate,True)
    rule(H-42);rule(44)
    label(X,28,'Exact online token coloring of the bull graph',size=8.5)
    label(W-X,28,f'{page}   /   {len(pages)}',size=8.5,right=True)
    fs=12.5
    while render(body,page,fs)<57:fs-=.1
    end=render(body,page,fs,True)
    print(page,round(fs,1),round(end,1))
    c.showPage()
c.save()
