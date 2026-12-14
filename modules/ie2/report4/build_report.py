import copy, re
import docx
from docx.shared import Cm, Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.text import WD_ALIGN_PARAGRAPH

import sys
# usage: python build_report.py [template.docx]
#   template = Progress Report 2 (original layout) or an already-built Report 4 (Literature rows removed)
SRC = sys.argv[1] if len(sys.argv) > 1 else "IE-2_Progress_Report_4.docx"
OUT = "IE-2_Progress_Report_4.docx"
d = docx.Document(SRC)
T = d.tables[0]
rows = T.rows
# Report-2 template has the Literature Review rows (11, 12); a built Report 4 does not -> indices shift by 2
R4 = not any(r.cells[0].text.strip().startswith("Literature") for r in rows)
o = 2 if R4 else 0
ROW = dict(exe=10, meth=14 - o, res=16 - o, prob=18 - o, conc_h=19 - o, conc=20 - o, ref=22 - o)

# ---------------------------------------------------------------- prototypes from the template
def find_para(cell, pred):
    for p in cell.paragraphs:
        if pred(p): return p
    raise ValueError

_m = rows[ROW["meth"]].cells[0]
P_BODY = copy.deepcopy((_m.paragraphs[2] if R4 else _m.paragraphs[1])._p)
P_HEAD = copy.deepcopy(find_para(_m, lambda p: p.text.startswith("1. Scope" if R4 else "1. Data source"))._p)
P_TITLE = copy.deepcopy(_m.paragraphs[0]._p)
P_REF = copy.deepcopy(rows[ROW["ref"]].cells[0].paragraphs[1]._p)
P_BUL = None
for r in rows:
    for p in r.cells[0].paragraphs:
        if p._p.find(".//" + qn("w:numPr")) is not None:
            P_BUL = copy.deepcopy(p._p); break
    if P_BUL is not None: break


def proto_para(proto, cell):
    p = copy.deepcopy(proto)
    for el in list(p):
        if el.tag != qn("w:pPr"): p.remove(el)
    cell._tc.append(p)
    return docx.text.paragraph.Paragraph(p, cell)


def base_rpr(proto):
    r = proto.find(qn("w:r"))
    rp = r.find(qn("w:rPr")) if r is not None else None
    if rp is None:
        return None
    rp = copy.deepcopy(rp)
    for tag in ("w:b", "w:bCs", "w:i", "w:iCs"):          # bold/italic come only from ** and * in the text
        for el in rp.findall(qn(tag)):
            rp.remove(el)
    return rp


RPR = {"body": base_rpr(P_BODY), "head": base_rpr(P_HEAD), "ref": base_rpr(P_REF), "bul": base_rpr(P_BUL)}


def add_runs(par, text, kind, size=None, force_bold=None):
    parts = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text)
    for part in parts:
        if not part: continue
        bold = part.startswith("**"); ital = (not bold) and part.startswith("*") and part.endswith("*") and len(part) > 2
        txt = part.strip("*") if (bold or ital) else part
        run = par.add_run(txt)
        rp = RPR.get(kind)
        if rp is not None:
            run._r.insert(0, copy.deepcopy(rp))
        if bold or force_bold: run.bold = True
        elif force_bold is False: run.bold = False
        if ital: run.italic = True
        if size: run.font.size = Pt(size)
    return par


def clear(cell):
    for el in list(cell._tc):
        if el.tag in (qn("w:p"), qn("w:tbl")): cell._tc.remove(el)


def set_cell_borders(tbl):
    tblPr = tbl._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for e in ("top", "left", "bottom", "right", "insideH", "insideV"):
        x = OxmlElement(f"w:{e}"); x.set(qn("w:val"), "single"); x.set(qn("w:sz"), "4"); x.set(qn("w:space"), "0"); x.set(qn("w:color"), "808080")
        b.append(x)
    tblPr.append(b)


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), fill)
    tcPr.append(sh)


def write(cell, blocks):
    clear(cell)
    for b in blocks:
        kind = b[0]
        if kind == "title":
            p = proto_para(P_TITLE, cell); add_runs(p, b[1], "head", force_bold=True)
        elif kind == "h":
            p = proto_para(P_HEAD, cell); add_runs(p, b[1], "head", force_bold=True)
        elif kind == "p":
            p = proto_para(P_BODY, cell); add_runs(p, b[1], "body")
        elif kind == "b":
            p = proto_para(P_BUL, cell); add_runs(p, b[1], "bul")
        elif kind == "ref":
            p = proto_para(P_REF, cell); add_runs(p, b[1], "ref")
        elif kind == "eq":
            p = proto_para(P_BODY, cell); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; add_runs(p, b[1], "body")
        elif kind == "cap":
            p = proto_para(P_BODY, cell); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_runs(p, b[1], "body", size=9, force_bold=True)
            p.paragraph_format.keep_with_next = True
        elif kind == "img":
            p = proto_para(P_BODY, cell); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(b[1], width=Cm(15.0))
        elif kind == "figcap":
            p = proto_para(P_BODY, cell); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_runs(p, b[1], "body", size=9, force_bold=True)
        elif kind == "note":
            p = proto_para(P_BODY, cell); add_runs(p, b[1], "body", size=8.5); p.runs[0].italic = True if p.runs else None
        elif kind == "tbl":
            header, data, widths = b[1], b[2], b[3]
            tbl = cell.add_table(rows=1 + len(data), cols=len(header))
            set_cell_borders(tbl)
            tbl.autofit = False
            longcol = [max(len(str(r_[ci])) for r_ in data) > 22 for ci in range(len(header))]
            nrow = len(data) + 1
            for ri, rowvals in enumerate([header] + data):
                trPr = tbl.rows[ri]._tr.get_or_add_trPr()
                cs = OxmlElement("w:cantSplit"); trPr.append(cs)
                if ri == 0:
                    th = OxmlElement("w:tblHeader"); trPr.append(th)
                for ci, v in enumerate(rowvals):
                    c = tbl.rows[ri].cells[ci]
                    c.width = Cm(widths[ci])
                    pp = c.paragraphs[0]
                    pp.paragraph_format.space_before = Pt(1); pp.paragraph_format.space_after = Pt(1)
                    pp.alignment = WD_ALIGN_PARAGRAPH.LEFT if (ci == 0 or longcol[ci]) else WD_ALIGN_PARAGRAPH.CENTER
                    if ri < nrow - 1: pp.paragraph_format.keep_with_next = True
                    add_runs(pp, str(v), "body", size=8.5, force_bold=(ri == 0) or None)
                    if ri == 0: shade(c, "D9E2F3")
            # table width & grid
            tblW = tbl._tbl.tblPr.find(qn("w:tblW"))
            if tblW is None:
                tblW = OxmlElement("w:tblW"); tbl._tbl.tblPr.append(tblW)
            tblW.set(qn("w:w"), str(int(sum(widths) * 567))); tblW.set(qn("w:type"), "dxa")
            for gc, w in zip(tbl._tbl.tblGrid.findall(qn("w:gridCol")), widths):
                gc.set(qn("w:w"), str(int(w * 567)))
            # small spacer paragraph after table
            sp = proto_para(P_BODY, cell); r_ = sp.add_run(""); r_.font.size = Pt(4)
            sp.paragraph_format.space_after = Pt(0); sp.paragraph_format.space_before = Pt(0)
    if cell._tc[-1].tag != qn("w:p"):
        proto_para(P_BODY, cell)


# ---------------------------------------------------------------- header fields
def replace_text(el, old, new):
    for t in el.iter(qn("w:t")):
        if t.text and old in t.text: t.text = t.text.replace(old, new); return True
    return False

if not R4:
    assert replace_text(rows[0]._tr, "No: 2", "No: 4")
    assert replace_text(rows[2]._tr, "06/11/2026", "01/12/2026")

TITLE = "Assortment Optimization, Replenishment Planning, Performance Analysis and LLM Analyst (IE-2)"
from content import EXEC, METH, RES, PROB, CONC, REFS

write(rows[ROW["exe"]].cells[0], [("title", TITLE)] + EXEC)
write(rows[ROW["meth"]].cells[0], [("title", TITLE)] + METH)
write(rows[ROW["res"]].cells[0], [("title", TITLE)] + RES)
write(rows[ROW["prob"]].cells[0], [("title", TITLE)] + PROB)
if not R4:
    assert replace_text(rows[ROW["conc_h"]]._tr, "Next Steps / Plan for Completion", "Conclusions and Recommendations")
write(rows[ROW["conc"]].cells[0], [("title", TITLE)] + CONC)
write(rows[ROW["ref"]].cells[0], [("title", TITLE)] + [("ref", r) for r in REFS])

# remove Literature Review rows (11, 12): this report covers methodology, tools and results
if not R4:
    for r in (rows[12], rows[11]):
        T._tbl.remove(r._tr)

d.save(OUT)
print("saved", OUT)
