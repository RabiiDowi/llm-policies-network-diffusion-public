"""Build paper/final_research_paper.docx from the course's Word template.

The template is the journal-style Word template supplied for the course. It is third-party material and is
NOT distributed in the public repository; the committed final_research_paper.docx is the built result.
To rebuild, place the template .docx and its text-anchor file (template_anchors.json, which locates the
template's sample title, authors, abstract and keywords) in paper/template/, or point PAPER_TEMPLATE and
PAPER_TEMPLATE_ANCHORS at them. The template is unpacked, its sample article is replaced by
paper/manuscript_source.md, and the package is re-zipped.
Page size, margins, section breaks, styles, header and front-matter table are kept from the template.
Citations [@key] are numbered in order of first appearance (Elsevier numbered style); the reference list
and paper/references.bib are generated from the REFS table below (every entry verified, see
paper/paper_validation.md).

Appendix tables and verbatim prompt blocks are generated at build time from the committed configuration
(config/*.yaml) and analysis outputs (analysis/stage1_main_v1_supplement/, results/stage2_v2/analysis/),
so they cannot drift from the research files.

Run with the project venv (needs PyYAML):  .venv/bin/python paper/scripts/build_paper.py
"""
import csv
import json
import os
import re
import sys
from datetime import datetime, timezone
import struct
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"
TEMPLATE_DIR = PAPER / "template"
TEMPLATE = Path(os.environ["PAPER_TEMPLATE"]) if "PAPER_TEMPLATE" in os.environ else next(iter(sorted(TEMPLATE_DIR.glob("*.docx"))), None)
ANCHORS = Path(os.environ.get("PAPER_TEMPLATE_ANCHORS", TEMPLATE_DIR / "template_anchors.json"))
AUTHORS = ["Rabih Eldawi"]                                   # title page (confirmed by the author)
AFFILIATION = "Department of Computer Science and Mathematics, Lebanese American University (LAU), Lebanon"  # confirmed by the author
SOURCE = PAPER / "manuscript_source.md"
OUT = PAPER / "final_research_paper.docx"
FIGDIR = PAPER / "figures"

# ------------------------------------------------------------------ verified references
# type, authors (Elsevier style), title, venue, details, year, doi/url, note
REFS = {
    "granovetter1978": dict(au="M. Granovetter", ti="Threshold models of collective behavior", ve="American Journal of Sociology", det="83 (6) 1420–1443", yr=1978, doi="10.1086/226707"),
    "goldenberg2001": dict(au="J. Goldenberg, B. Libai, E. Muller", ti="Talk of the network: A complex systems look at the underlying process of word-of-mouth", ve="Marketing Letters", det="12 (3) 211–223", yr=2001, doi="10.1023/A:1011122126881"),
    "kempe2003": dict(au="D. Kempe, J. Kleinberg, É. Tardos", ti="Maximizing the spread of influence through a social network", ve="in: Proceedings of the Ninth ACM SIGKDD International Conference on Knowledge Discovery and Data Mining (KDD '03), ACM", det="pp. 137–146", yr=2003, doi="10.1145/956750.956769", conf=True),
    "watts2002": dict(au="D.J. Watts", ti="A simple model of global cascades on random networks", ve="Proceedings of the National Academy of Sciences", det="99 (9) 5766–5771", yr=2002, doi="10.1073/pnas.082090499"),
    "dodds2004": dict(au="P.S. Dodds, D.J. Watts", ti="Universal behavior in a generalized model of contagion", ve="Physical Review Letters", det="92 (21) 218701", yr=2004, doi="10.1103/PhysRevLett.92.218701"),
    "centola2007": dict(au="D. Centola, M. Macy", ti="Complex contagions and the weakness of long ties", ve="American Journal of Sociology", det="113 (3) 702–734", yr=2007, doi="10.1086/521848"),
    "centola2010": dict(au="D. Centola", ti="The spread of behavior in an online social network experiment", ve="Science", det="329 (5996) 1194–1197", yr=2010, doi="10.1126/science.1185231"),
    "romero2011": dict(au="D.M. Romero, B. Meeder, J. Kleinberg", ti="Differences in the mechanics of information diffusion across topics: Idioms, political hashtags, and complex contagion on Twitter", ve="in: Proceedings of the 20th International Conference on World Wide Web (WWW '11), ACM", det="pp. 695–704", yr=2011, doi="10.1145/1963405.1963503", conf=True),
    "ugander2012": dict(au="J. Ugander, L. Backstrom, C. Marlow, J. Kleinberg", ti="Structural diversity in social contagion", ve="Proceedings of the National Academy of Sciences", det="109 (16) 5962–5966", yr=2012, doi="10.1073/pnas.1116502109"),
    "pastor2001": dict(au="R. Pastor-Satorras, A. Vespignani", ti="Epidemic spreading in scale-free networks", ve="Physical Review Letters", det="86 (14) 3200–3203", yr=2001, doi="10.1103/PhysRevLett.86.3200"),
    "kitsak2010": dict(au="M. Kitsak, L.K. Gallos, S. Havlin, F. Liljeros, L. Muchnik, H.E. Stanley, H.A. Makse", ti="Identification of influential spreaders in complex networks", ve="Nature Physics", det="6 (11) 888–893", yr=2010, doi="10.1038/nphys1746"),
    "callaway2000": dict(au="D.S. Callaway, M.E.J. Newman, S.H. Strogatz, D.J. Watts", ti="Network robustness and fragility: Percolation on random graphs", ve="Physical Review Letters", det="85 (25) 5468–5471", yr=2000, doi="10.1103/PhysRevLett.85.5468"),
    "newman2002": dict(au="M.E.J. Newman", ti="Spread of epidemic disease on networks", ve="Physical Review E", det="66 (1) 016128", yr=2002, doi="10.1103/PhysRevE.66.016128"),
    "pinheiro2025": dict(au="F.L. Pinheiro, V.V. Vasconcelos", ti="Heterogeneous update processes shape information cascades in social networks", ve="Scientific Reports", det="15 13999", yr=2025, doi="10.1038/s41598-025-97809-3"),
    "park2023": dict(au="J.S. Park, J. O'Brien, C.J. Cai, M.R. Morris, P. Liang, M.S. Bernstein", ti="Generative agents: Interactive simulacra of human behavior", ve="in: Proceedings of the 36th Annual ACM Symposium on User Interface Software and Technology (UIST '23), ACM", det="pp. 1–22", yr=2023, doi="10.1145/3586183.3606763", conf=True),
    "gao2023": dict(au="C. Gao, X. Lan, Z. Lu, J. Mao, J. Piao, H. Wang, D. Jin, Y. Li", ti="S³: Social-network simulation system with large language model-empowered agents", ve="arXiv preprint", det="arXiv:2307.14984", yr=2023, doi="10.48550/arXiv.2307.14984", pre=True),
    "tornberg2023": dict(au="P. Törnberg, D. Valeeva, J. Uitermark, C. Bail", ti="Simulating social media using large language models to evaluate alternative news feed algorithms", ve="arXiv preprint", det="arXiv:2310.05984", yr=2023, doi="10.48550/arXiv.2310.05984", pre=True),
    "chuang2024": dict(au="Y.-S. Chuang, A. Goyal, N. Harlalka, S. Suresh, R. Hawkins, S. Yang, D. Shah, J. Hu, T. Rogers", ti="Simulating opinion dynamics with networks of LLM-based agents", ve="in: Findings of the Association for Computational Linguistics: NAACL 2024, Association for Computational Linguistics", det="pp. 3326–3346", yr=2024, doi="10.18653/v1/2024.findings-naacl.211", conf=True),
    "yang2024": dict(au="Z. Yang, Z. Zhang, Z. Zheng, Y. Jiang, Z. Gan, Z. Wang, Z. Ling, J. Chen, et al.", ti="OASIS: Open agent social interaction simulations with one million agents", ve="arXiv preprint", det="arXiv:2411.11581", yr=2024, doi="10.48550/arXiv.2411.11581", pre=True),
    "mou2024": dict(au="X. Mou, Z. Wei, X. Huang", ti="Unveiling the truth and facilitating change: Towards agent-based large-scale social movement simulation", ve="in: Findings of the Association for Computational Linguistics: ACL 2024, Association for Computational Linguistics", det="pp. 4789–4809", yr=2024, doi="10.18653/v1/2024.findings-acl.285", conf=True),
    "li2025": dict(au="X. Li, Z. Guo, Q. Guo, H. Jin, W. Ma, M. Zhang", ti="Integrating LLM and diffusion-based agents for social simulation", ve="arXiv preprint", det="arXiv:2510.16366", yr=2025, doi="10.48550/arXiv.2510.16366", pre=True),
    "feng2026": dict(au="M. Feng, E. Hitz, L. Lazzaro, R. Tănase, R. Algesheimer, M.S. Mariani", ti="The amplifier effect of artificial agents in social contagion", ve="npj Complexity", det="", yr=2026, doi="10.1038/s44260-026-00101-2"),
    "argyle2023": dict(au="L.P. Argyle, E.C. Busby, N. Fulda, J.R. Gubler, C. Rytting, D. Wingate", ti="Out of one, many: Using language models to simulate human samples", ve="Political Analysis", det="31 (3) 337–351", yr=2023, doi="10.1017/pan.2023.2"),
    "erdos1959": dict(au="P. Erdős, A. Rényi", ti="On random graphs I", ve="Publicationes Mathematicae Debrecen", det="6 (3–4) 290–297", yr=1959, doi="10.5486/PMD.1959.6.3-4.12"),
    "gilbert1959": dict(au="E.N. Gilbert", ti="Random graphs", ve="The Annals of Mathematical Statistics", det="30 (4) 1141–1144", yr=1959, doi="10.1214/aoms/1177706098"),
    "watts1998": dict(au="D.J. Watts, S.H. Strogatz", ti="Collective dynamics of 'small-world' networks", ve="Nature", det="393 (6684) 440–442", yr=1998, doi="10.1038/30918"),
    "barabasi1999": dict(au="A.-L. Barabási, R. Albert", ti="Emergence of scaling in random networks", ve="Science", det="286 (5439) 509–512", yr=1999, doi="10.1126/science.286.5439.509"),
    "shapley1953": dict(au="L.S. Shapley", ti="A value for n-person games", ve="in: H.W. Kuhn, A.W. Tucker (Eds.), Contributions to the Theory of Games, Volume II, Princeton University Press, Princeton", det="pp. 307–317", yr=1953, doi="10.1515/9781400881970-018", conf=True),
    "owen2007": dict(au="A.B. Owen", ti="The pigeonhole bootstrap", ve="The Annals of Applied Statistics", det="1 (2) 386–411", yr=2007, doi="10.1214/07-AOAS122"),
    "cameron2008": dict(au="A.C. Cameron, J.B. Gelbach, D.L. Miller", ti="Bootstrap-based improvements for inference with clustered errors", ve="The Review of Economics and Statistics", det="90 (3) 414–427", yr=2008, doi="10.1162/rest.90.3.414"),
    "holm1979": dict(au="S. Holm", ti="A simple sequentially rejective multiple test procedure", ve="Scandinavian Journal of Statistics", det="6 (2) 65–70", yr=1979, doi=None, url="https://www.jstor.org/stable/4615733"),
    "benjamini1995": dict(au="Y. Benjamini, Y. Hochberg", ti="Controlling the false discovery rate: A practical and powerful approach to multiple testing", ve="Journal of the Royal Statistical Society: Series B (Methodological)", det="57 (1) 289–300", yr=1995, doi="10.1111/j.2517-6161.1995.tb02031.x"),
    "benjamini2001": dict(au="Y. Benjamini, D. Yekutieli", ti="The control of the false discovery rate in multiple testing under dependency", ve="The Annals of Statistics", det="29 (4) 1165–1188", yr=2001, doi="10.1214/aos/1013699998"),
    "nosek2018": dict(au="B.A. Nosek, C.R. Ebersole, A.C. DeHaven, D.T. Mellor", ti="The preregistration revolution", ve="Proceedings of the National Academy of Sciences", det="115 (11) 2600–2606", yr=2018, doi="10.1073/pnas.1708274114"),
}

FONT = '<w:rFonts w:asciiTheme="majorBidi" w:hAnsiTheme="majorBidi" w:cstheme="majorBidi"/>'
TEXT_TWIPS = 11906 - 680 - 851          # body section: page width minus left/right margins


# ------------------------------------------------------------------ inline markup -> runs
HYPERLINKS = {}                      # url -> relationship id (external hyperlinks, added to document.xml.rels)
URL_RE = re.compile(r"(https?://[^\s<>()\[\]]+[^\s<>()\[\].,;:])")


def hyperlink(url, rpr):
    """A clickable external hyperlink run in the template's Hyperlink character style."""
    rid = HYPERLINKS.setdefault(url, f"rIdPaperLink{len(HYPERLINKS) + 1}")
    return (f'<w:hyperlink r:id="{rid}" w:history="1"><w:r><w:rPr><w:rStyle w:val="Hyperlink"/>{rpr}</w:rPr>'
            f'<w:t xml:space="preserve">{escape(url)}</w:t></w:r></w:hyperlink>')


def runs(text, size=None, base_bold=False, base_italic=False, cites=None):
    """**bold**, *italic*, [@a; @b] citations -> numbered [n, m]."""
    if cites is not None:
        def rep(m):
            keys = [k.strip().lstrip("@") for k in m.group(1).split(";")]
            nums = []
            for k in keys:
                if k not in REFS:
                    raise KeyError(f"unknown citation {k}")
                if k not in cites:
                    cites[k] = len(cites) + 1
                nums.append(cites[k])
            nums = sorted(nums)
            # compress consecutive numbers: 3,4,5 -> 3–5
            out, i = [], 0
            while i < len(nums):
                j = i
                while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
                    j += 1
                out.append(f"{nums[i]}–{nums[j]}" if j - i >= 2 else ", ".join(str(n) for n in nums[i:j + 1]))
                i = j + 1
            return "[" + ", ".join(out) + "]"
        text = re.sub(r"\[(@[^\]]+)\]", rep, text)
    parts = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text)
    xml = []
    for p in parts:
        if not p:
            continue
        b, i, t = base_bold, base_italic, p
        if p.startswith("**") and p.endswith("**"):
            b, t = True, p[2:-2]
        elif p.startswith("*") and p.endswith("*") and len(p) > 2:
            i, t = not base_italic, p[1:-1]
        rpr = FONT + ("<w:b/><w:bCs/>" if b else "") + ("<w:i/><w:iCs/>" if i else "")
        if size:
            rpr += f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
        for seg in re.split(r"(_\{[^}]*\}|\^\{[^}]*\})", t):
            if not seg:
                continue
            va = ""
            if seg.startswith("_{"):
                va, seg = '<w:vertAlign w:val="subscript"/>', seg[2:-1]
            elif seg.startswith("^{"):
                va, seg = '<w:vertAlign w:val="superscript"/>', seg[2:-1]
            for k, piece in enumerate(URL_RE.split(seg)):
                if not piece:
                    continue
                if k % 2 == 1:
                    xml.append(hyperlink(piece, rpr + va))
                else:
                    xml.append(f'<w:r><w:rPr>{rpr}{va}</w:rPr><w:t xml:space="preserve">{escape(piece)}</w:t></w:r>')
    return "".join(xml)


def para(text, cites, style=None, jc="both", size=None, before=0, after=120, line=264, ind="", keep=False,
         bold=False, italic=False):
    ps = f'<w:pStyle w:val="{style}"/>' if style else ""
    ps += "<w:keepNext/>" if keep else ""
    ps += f'<w:spacing w:before="{before}" w:after="{after}" w:line="{line}" w:lineRule="auto"/>{ind}<w:jc w:val="{jc}"/>'
    return f"<w:p><w:pPr>{ps}<w:rPr>{FONT}</w:rPr></w:pPr>{runs(text, size, bold, italic, cites)}</w:p>"


def heading1(text, first=False):
    return ('<w:p><w:pPr><w:pStyle w:val="Heading1"/>'
            f'<w:spacing w:before="{0 if first else 360}" w:after="200"/>'
            f'<w:rPr><w:rStyle w:val="Strong"/>{FONT}<w:sz w:val="32"/><w:szCs w:val="32"/></w:rPr></w:pPr>'
            f'<w:r><w:rPr><w:rStyle w:val="Strong"/>{FONT}<w:b/><w:bCs/><w:sz w:val="32"/><w:szCs w:val="32"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>')


def heading2(text):
    return ('<w:p><w:pPr><w:pStyle w:val="Heading2"/><w:spacing w:before="240" w:after="100"/>'
            f'<w:rPr>{FONT}</w:rPr></w:pPr>'
            f'<w:r><w:rPr>{FONT}<w:b/><w:bCs/><w:i/><w:iCs/><w:sz w:val="26"/><w:szCs w:val="26"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>')


def caption(text, style, cites):
    m = re.match(r"((?:Fig\.|Table) [A-Z]?\d+\.)\s*(.*)", text)
    lab, rest = m.group(1), m.group(2)
    before, after = ("200", "100") if style == "ElsTableCaption" else ("80", "240")
    keep = "<w:keepNext/><w:keepLines/>" if style == "ElsTableCaption" else "<w:keepLines/>"
    return (f'<w:p><w:pPr><w:pStyle w:val="{style}"/>{keep}<w:spacing w:before="{before}" w:after="{after}" '
            f'w:line="240" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="left"/><w:rPr>{FONT}</w:rPr></w:pPr>'
            f'{runs("**" + lab + "** ", 18, cites=cites)}{runs(rest, 18, cites=cites)}</w:p>')


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def _mr(t):
    return f'<m:r><w:rPr>{FONT}</w:rPr><m:t xml:space="preserve">{escape(t)}</m:t></m:r>'


SHAPLEY_MATH = ('<m:oMathPara><m:oMath>'
                f'<m:sSub><m:e>{_mr("φ")}</m:e><m:sub>{_mr("r")}</m:sub></m:sSub>{_mr("=")}'
                '<m:nary><m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="undOvr"/><m:supHide m:val="1"/></m:naryPr>'
                f'<m:sub>{_mr("S⊆R∖{r}")}</m:sub><m:sup/><m:e>'
                f'<m:f><m:num>{_mr("|S|! (|R|−|S|−1)!")}</m:num><m:den>{_mr("|R|!")}</m:den></m:f>'
                f'<m:d><m:dPr><m:begChr m:val="["/><m:endChr m:val="]"/></m:dPr><m:e>{_mr("v(S∪{r})−v(S)")}</m:e></m:d>'
                '</m:e></m:nary></m:oMath></m:oMathPara>')


def numbered_equation(math, number):
    """Display equation (editable Word equation) centred, with its number right-aligned: a borderless
    one-row table [spacer | equation | (n)], the usual layout for numbered equations in Word."""
    side = 900
    mid = TEXT_TWIPS - 2 * side
    cell = lambda w, inner, jc: (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
                                 f'<w:p><w:pPr><w:spacing w:before="0" w:after="0"/><w:jc w:val="{jc}"/></w:pPr>{inner}</w:p></w:tc>')
    num = f'<w:r><w:rPr>{FONT}</w:rPr><w:t xml:space="preserve">({number})</w:t></w:r>'
    return ('<w:tbl><w:tblPr><w:tblW w:w="' + str(TEXT_TWIPS) + '" w:type="dxa"/><w:jc w:val="center"/>'
            '<w:tblBorders><w:top w:val="nil"/><w:left w:val="nil"/><w:bottom w:val="nil"/><w:right w:val="nil"/>'
            '<w:insideH w:val="nil"/><w:insideV w:val="nil"/></w:tblBorders><w:tblLayout w:type="fixed"/>'
            '<w:tblCellMar><w:left w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar>'
            '<w:tblLook w:val="0000"/></w:tblPr>'
            f'<w:tblGrid><w:gridCol w:w="{side}"/><w:gridCol w:w="{mid}"/><w:gridCol w:w="{side}"/></w:tblGrid>'
            '<w:tr><w:trPr><w:cantSplit/></w:trPr>' + cell(side, "", "left") + cell(mid, math, "center") + cell(side, num, "right") + '</w:tr></w:tbl>'
            '<w:p><w:pPr><w:spacing w:before="0" w:after="60"/></w:pPr></w:p>')


class Figures:
    def __init__(self):
        self.items = []

    def add(self, fname, width_in):
        idx = len(self.items) + 1
        rid = f"rIdPaperFig{idx}"
        self.items.append((rid, fname))
        w_px, h_px = png_size(FIGDIR / fname)
        cx = int(width_in * 914400)
        cy = int(cx * h_px / w_px)
        did = 500 + idx
        return ('<w:p><w:pPr><w:keepNext/><w:spacing w:before="160" w:after="0"/><w:jc w:val="center"/></w:pPr><w:r><w:drawing>'
                f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
                f'<wp:docPr id="{did}" name="Figure {idx}" descr="{escape(fname)}"/>'
                '<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
                '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                f'<pic:nvPicPr><pic:cNvPr id="{did}" name="{escape(fname)}"/><pic:cNvPicPr/></pic:nvPicPr>'
                f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
                '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
                '</wp:inline></w:drawing></w:r></w:p>')


def table(rows, cites):
    ncol = len(rows[0])
    lens = [max(len(re.sub(r"\[@[^\]]+\]", "[00]", r[c])) for r in rows) for c in range(ncol)]
    weights = [min(max(l, 6), 60) for l in lens]
    tot = sum(weights)
    widths = [int(TEXT_TWIPS * w / tot) for w in weights]
    widths[-1] = TEXT_TWIPS - sum(widths[:-1])
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    xml = [f'<w:tbl><w:tblPr><w:tblW w:w="{TEXT_TWIPS}" w:type="dxa"/>'
           '<w:tblBorders><w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
           '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/></w:tblBorders><w:tblLayout w:type="fixed"/>'
           '<w:tblCellMar><w:top w:w="30" w:type="dxa"/><w:left w:w="70" w:type="dxa"/><w:bottom w:w="30" w:type="dxa"/>'
           f'<w:right w:w="70" w:type="dxa"/></w:tblCellMar><w:tblLook w:val="0000"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>']
    for ri, row in enumerate(rows):
        hdr = ri == 0
        xml.append("<w:tr>" + ("<w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>" if hdr else "<w:trPr><w:cantSplit/></w:trPr>"))
        for ci, cell in enumerate(row):
            border = '<w:tcBorders><w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/></w:tcBorders>' if hdr else ""
            xml.append(f'<w:tc><w:tcPr><w:tcW w:w="{widths[ci]}" w:type="dxa"/>{border}</w:tcPr>'
                       f'<w:p><w:pPr>{"<w:keepNext/>" if ri < len(rows) - 1 else ""}<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/></w:pPr>'
                       f'{runs(cell, 17, base_bold=hdr, cites=cites)}</w:p></w:tc>')
        xml.append("</w:tr>")
    xml.append("</w:tbl>")
    xml.append('<w:p><w:pPr><w:spacing w:before="0" w:after="120"/></w:pPr></w:p>')
    return "".join(xml)


def reference_entry(n, key):
    r = REFS[key]
    link = f"https://doi.org/{r['doi']}" if r.get("doi") else r.get("url", "")
    if r.get("conf"):
        body = f"{r['au']}, {r['ti']}, {r['ve']}, {r['yr']}, {r['det']}."
    elif r.get("pre"):
        body = f"{r['au']}, {r['ti']}, {r['det']} [preprint], {r['yr']}."
    else:
        body = f"{r['au']}, {r['ti']}, {r['ve']}{' ' + r['det'] if r['det'] else ''} ({r['yr']})."
    text = f"[{n}]\t{body} "
    rpr = f'{FONT}<w:sz w:val="18"/><w:szCs w:val="18"/>'
    return ('<w:p><w:pPr><w:pStyle w:val="ElsReferences"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="0"/></w:numPr>'
            '<w:tabs><w:tab w:val="left" w:pos="510"/></w:tabs><w:spacing w:before="0" w:after="60" w:line="240" w:lineRule="auto"/>'
            '<w:ind w:left="510" w:hanging="510"/><w:jc w:val="both"/></w:pPr>'
            + "".join(
                f'<w:r><w:rPr>{FONT}<w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr>' + ("<w:tab/>" if seg == "\t" else f'<w:t xml:space="preserve">{escape(seg)}</w:t>') + "</w:r>"
                for seg in re.split(r"(\t)", text) if seg)
            + (hyperlink(link, rpr) if link else "")
            + "</w:p>")


# ------------------------------------------------------------------ parse manuscript
def parse():
    src = SOURCE.read_text()
    title = re.search(r"^TITLE: (.+)$", src, re.M).group(1).strip()
    keywords = re.search(r"^KEYWORDS: (.+)$", src, re.M).group(1).strip()
    abstract = src.split("ABSTRACT:")[1].split("\n# ")[0].strip().split("\n")
    body = "# " + src.split("\n# ", 1)[1]
    return title, keywords, [a.strip() for a in abstract if a.strip()], body


# ------------------------------------------------------------------ generated appendix content
def _yaml(path):
    import yaml
    return yaml.safe_load((ROOT / path).read_text())


def verbatim(text):
    out = []
    for line in text.rstrip("\n").split("\n"):
        out.append('<w:p><w:pPr><w:keepLines/><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
                   '<w:ind w:left="284"/><w:jc w:val="left"/></w:pPr>'
                   '<w:r><w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/>'
                   f'<w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr><w:t xml:space="preserve">{escape(line)}</w:t></w:r></w:p>')
    out.append('<w:p><w:pPr><w:spacing w:before="0" w:after="160"/></w:pPr></w:p>')
    return "".join(out)


def generated_rows(kind):
    if kind == "ROLES":
        roles = _yaml("config/roles.yaml")
        return [["Role", "Description (verbatim, inserted as {role_description})"]] + \
               [[r.capitalize(), " ".join(roles[r]["description"].split())] for r in ["viewer", "socializer", "sharer", "debater"]]
    if kind == "POSTS":
        posts = _yaml("config/contextual_posts.yaml")["posts"]
        return [["Post", "Topic", "Text (verbatim)"]] + [[str(p["post_id"]), p["topic"].replace("_", " "), p["text"]] for p in posts]
    if kind == "PAIRS":
        a = _yaml("config/agent_profiles_contextual.yaml")
        lab = a["interest_labels"]
        return [["Post", "Focal interest (high)", "Replacement interest (low)", "Background interests (both)"]] + \
               [[str(p["post_id"]), lab[p["focal_interest"]], lab[p["replacement_interest"]],
                 "; ".join(lab[b] for b in p["background_interests"])] for p in a["profile_pairs"]]
    if kind == "S1HIGHLOW":
        rows = list(csv.DictReader(open(ROOT / "analysis/stage1_main_v1_supplement/reshare_high_low.csv")))
        out = [["Model", "Prompt", "Role", "High", "Low", "High − low (pp)", "95% bootstrap interval (pp)", "Holm p (24)"]]
        for r in rows:
            out.append([r["model"].capitalize(), r["prompt"], r["role"], f"{float(r['reshare_high']):.3f}", f"{float(r['reshare_low']):.3f}",
                        f"{float(r['high_minus_low_pp']):+.1f}", f"[{float(r['bootstrap_low_pp']):.1f}, {float(r['bootstrap_high_pp']):.1f}]",
                        f"{float(r['p_holm_24']):.3f}"])
        return out
    names = [("H_heterogeneity", "H (heterogeneity)"), ("M_models", "M (models)"), ("P_prompts", "P (prompts)"),
             ("R_relevance", "R (relevance)"), ("T_template_plus_context", "T (template + context)"),
             ("E_conventional", "E (reference models)"), ("A_legacy_pooled", "A (legacy)")]
    if kind in ("CASCADE", "MULTTEST"):
        # boundary-corrected p-values (post-analysis correction, paper/boundary_correction/); original
        # committed p-values are kept alongside in that file
        rows = [r for r in csv.DictReader(open(ROOT / "paper/boundary_correction/contrasts_boundary_corrected.csv"))
                if r["source"] == "primary"]
        key = lambda r: (r["family"], r["arm_a"], r["arm_b"], r["topology"], r["size"], r["placement"])
        reach = {key(r): r for r in rows if r["metric"] == "reach"}
        casc = {key(r): r for r in rows if r["metric"] == "cascade_size"}
        sig = lambda r, c: float(r[c]) < 0.05
    if kind == "CASCADE":
        out = [["Family", "Contrasts", "Significant: reach", "Significant: cascade size", "Same sign (%)"]]
        for f, lab in names:
            ks = [k for k in reach if k[0] == f]
            sr = sum(sig(reach[k], "p_holm_corr") for k in ks)
            sc = sum(sig(casc[k], "p_holm_corr") for k in ks)
            sgn = lambda x: (x > 0) - (x < 0)
            same = sum(sgn(float(reach[k]["estimate"])) == sgn(float(casc[k]["estimate"])) for k in ks) / len(ks) * 100
            out.append([lab + ("*" if f == "E_conventional" else ""), str(len(ks)), str(sr), str(sc), f"{same:.1f}"])
        return out
    if kind == "MULTTEST":
        out = [["Family (reach)", "Contrasts", "Boundary", "Holm, original p", "Holm, corrected p", "BH", "BY"]]
        tot = [0] * 6
        for f, lab in names:
            ks = [k for k in reach if k[0] == f]
            vals = [len(ks), sum(reach[k]["boundary"] == "True" for k in ks), sum(sig(reach[k], "p_holm") for k in ks),
                    sum(sig(reach[k], "p_holm_corr") for k in ks), sum(sig(reach[k], "p_bh_corr") for k in ks),
                    sum(sig(reach[k], "p_by_corr") for k in ks)]
            tot = [a + b for a, b in zip(tot, vals)]
            out.append([lab] + [str(v) for v in vals])
        out.append(["All families"] + [str(v) for v in tot])
        return out
    if kind == "PREDICT":
        summ = list(csv.DictReader(open(ROOT / "paper/prediction_analysis/heldout_summary.csv")))
        pairs = list(csv.DictReader(open(ROOT / "paper/prediction_analysis/heldout_paired.csv")))
        prev = {"role": "role − pooled", "model+prompt+role": "model+prompt+role − role",
                "full cell": "full cell − model+prompt+role"}
        out = [["Predictor (estimated without the held-out post)", "Log-loss, mean (SD) [range]", "Brier, mean (SD)",
                "Log-loss vs previous row [95% t interval]; posts better"]]
        for r in summ:
            if r["scheme"] != "post" or r["smoothing"] != "Jeffreys (0.5)":
                continue
            pr = next((x for x in pairs if x["scheme"] == "post" and x["metric"] == "log_loss"
                       and x["comparison"] == prev.get(r["predictor"])), None)
            cmp_ = (f"{float(pr['mean_diff']):+.3f} [{float(pr['ci_low']):+.3f}, {float(pr['ci_high']):+.3f}]; "
                    f"{pr['folds_better']}/{pr['folds']}") if pr else "—"
            out.append([r["predictor"], f"{float(r['log_loss_mean']):.3f} ({float(r['log_loss_sd']):.3f}) "
                        f"[{float(r['log_loss_min']):.3f}, {float(r['log_loss_max']):.3f}]",
                        f"{float(r['brier_mean']):.3f} ({float(r['brier_sd']):.3f})", cmp_])
        return out
    raise KeyError(kind)


def build_body(body, figs):
    cites = {}
    out = []
    lines = body.split("\n")
    i, first = 0, True
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln:
            i += 1
            continue
        if ln.startswith("# "):
            out.append(heading1(ln[2:], first))
            first = False
        elif ln.startswith("## "):
            out.append(heading2(ln[3:]))
        elif ln.startswith("{{FIG|"):
            _, fname, w, cap = ln.strip("{}").split("|", 3)
            out.append(figs.add(fname, float(w)))
            out.append(caption(cap, "ElsFigureCaption", cites))
        elif ln == "{{EQ|shapley}}":
            out.append(numbered_equation(SHAPLEY_MATH, 1))
        elif ln.startswith("{{VERBATIM|"):
            path, k = ln[11:-2].split("|")
            out.append(verbatim(_yaml(path)[k]))
        elif ln.startswith("{{GENTABLE|"):
            kind, cap = ln[11:-2].split("|", 1)
            out.append(caption(cap, "ElsTableCaption", cites))
            out.append(table(generated_rows(kind), cites))
        elif ln.startswith("{{TABLE|"):
            out.append(caption(ln[8:-2], "ElsTableCaption", cites))
            rows = []
            i += 1
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append(table(rows, cites))
            continue
        else:
            out.append(para(ln, cites))
        i += 1
    # references
    out.append(heading1("References"))
    for key, n in sorted(cites.items(), key=lambda kv: kv[1]):
        out.append(reference_entry(n, key))
    return "".join(out), cites


def front_matter(doc, title, keywords, abstract):
    A = json.loads(ANCHORS.read_text(encoding="utf-8"))
    old_title = A["sample_title"]
    assert old_title in doc
    doc = doc.replace(old_title, escape(title))
    # authors: replace the template's sample author runs
    a0 = doc.index(f"<w:t>{A['first_author_token']}</w:t>")
    p_start = doc.rindex("<w:p ", 0, a0)
    ppr_end = doc.index("</w:pPr>", p_start) + len("</w:pPr>")
    p_end = doc.index("</w:p>", a0)
    sup = f'<w:r><w:rPr>{FONT}<w:szCs w:val="24"/><w:vertAlign w:val="superscript"/></w:rPr><w:t>a</w:t></w:r>'
    authors = "".join(f'<w:r><w:rPr>{FONT}<w:szCs w:val="24"/></w:rPr><w:t xml:space="preserve">{"" if i == 0 else ", "}{escape(a)} </w:t></w:r>{sup}'
                      for i, a in enumerate(AUTHORS))
    doc = doc[:ppr_end] + authors + doc[p_end:]
    # affiliation
    doc = doc.replace(f"<w:t>{A['affiliation_marker']}</w:t>", "<w:t></w:t>")
    doc = doc.replace(A["affiliation_text"], " " + escape(AFFILIATION))
    # abstract: replace the NormalWeb paragraphs in the abstract cell
    s = doc.index(A["abstract_start"])
    ps = doc.rindex("<w:p ", 0, s)
    e = doc.index(A["abstract_end"])
    pe = doc.index("</w:p>", e) + len("</w:p>")
    ppr = re.search(r"<w:pPr>.*?</w:pPr>", doc[ps:s]).group(0)
    new = "".join(f'<w:p>{ppr}{runs(p)}</w:p>' for p in abstract)
    doc = doc[:ps] + new + doc[pe:]
    # keywords
    old_kw = A["sample_keywords"]
    assert old_kw in doc
    doc = doc.replace(old_kw, escape(keywords))
    return doc


def main():
    if TEMPLATE is None or not TEMPLATE.exists() or not ANCHORS.exists():
        sys.exit("The course Word template is not distributed with this repository (third-party material).\n"
                 "The committed paper/final_research_paper.docx is the built manuscript. To rebuild it, put the\n"
                 "template .docx and template_anchors.json in paper/template/ (or set PAPER_TEMPLATE and\n"
                 "PAPER_TEMPLATE_ANCHORS).")
    A = json.loads(ANCHORS.read_text(encoding="utf-8"))
    title, keywords, abstract, body = parse()
    zin = zipfile.ZipFile(TEMPLATE)
    files = {n: zin.read(n) for n in zin.namelist()}
    doc = files["word/document.xml"].decode("utf-8")
    doc = front_matter(doc, title, keywords, abstract)
    # body: everything after the paragraph carrying the first (front-matter) section break,
    # up to the final body sectPr, is the sample article -> replaced
    first_sect = doc.index("<w:sectPr")
    body_start = doc.index("</w:p>", first_sect) + len("</w:p>")
    final_sect = doc.rindex("<w:sectPr")
    figs = Figures()
    body_xml, cites = build_body(body, figs)
    doc = doc[:body_start] + body_xml + doc[final_sect:]
    for ns, uri in [("wp", "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"),
                    ("r", "http://schemas.openxmlformats.org/officeDocument/2006/relationships")]:
        assert f'xmlns:{ns}="{uri}"' in doc[:3000], ns
    files["word/document.xml"] = doc.encode("utf-8")
    rels = files["word/_rels/document.xml.rels"].decode()
    add = "".join(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
                  f'Target="media/{fn}"/>' for rid, fn in figs.items)
    add += "".join(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" '
                   f'Target="{escape(url)}" TargetMode="External"/>' for url, rid in HYPERLINKS.items())
    files["word/_rels/document.xml.rels"] = rels.replace("</Relationships>", add + "</Relationships>").encode()
    for rid, fn in figs.items:
        files[f"word/media/{fn}"] = (FIGDIR / fn).read_bytes()
    ct = files["[Content_Types].xml"].decode()
    if 'Extension="png"' not in ct:
        ct = ct.replace("<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1)
    files["[Content_Types].xml"] = ct.encode()
    core = files["docProps/core.xml"].decode()
    # document metadata: no trace of the template's authors, origin or file paths
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    core = re.sub(r"<cp:lastModifiedBy>.*?</cp:lastModifiedBy>", f"<cp:lastModifiedBy>{escape(AUTHORS[0])}</cp:lastModifiedBy>", core)
    core = re.sub(r"<cp:lastPrinted>.*?</cp:lastPrinted>", "", core)
    core = re.sub(r"(<dcterms:(?:created|modified)\b[^>]*>).*?(</dcterms:)", lambda m: m.group(1) + now + m.group(2), core)
    if "<dc:creator>" not in core:
        core = core.replace("<cp:lastModifiedBy>", f"<dc:creator>{escape(AUTHORS[0])}</dc:creator><cp:lastModifiedBy>", 1)
    files["docProps/app.xml"] = (   # neutral extended properties (the template's carry its title and statistics)
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
        'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
        '<Template>Normal.dotm</Template><Application>Microsoft Office Word</Application><DocSecurity>0</DocSecurity>'
        '<ScaleCrop>false</ScaleCrop><LinksUpToDate>false</LinksUpToDate><SharedDoc>false</SharedDoc>'
        '<HyperlinksChanged>false</HyperlinksChanged><AppVersion>16.0000</AppVersion></Properties>').encode()
    settings = files["word/settings.xml"].decode()
    files["word/settings.xml"] = re.sub(r"<w:attachedTemplate [^>]*/>", "", settings).encode()
    srels = "word/_rels/settings.xml.rels"
    if srels in files:
        files[srels] = re.sub(r'<Relationship [^>]*attachedTemplate[^>]*/>', "", files[srels].decode()).encode()
    if "<dc:title>" not in core:
        core = core.replace("<cp:lastModifiedBy>", f"<dc:title>{escape(title)}</dc:title><cp:lastModifiedBy>", 1)
    files["docProps/core.xml"] = core.encode()
    # inherited Microsoft Information Protection (sensitivity label) properties of the template's organization:
    # drop every MSIP_Label_* custom property, and the custom-properties part itself if nothing else remains
    if "docProps/custom.xml" in files:
        custom = re.sub(r'<property [^>]*name="MSIP_Label_[^"]*"[^>]*>.*?</property>', "", files["docProps/custom.xml"].decode(), flags=re.S)
        if "<property " in custom:
            files["docProps/custom.xml"] = custom.encode()
        else:
            del files["docProps/custom.xml"]
            files["_rels/.rels"] = re.sub(r'<Relationship [^>]*Target="docProps/custom.xml"/>', "", files["_rels/.rels"].decode()).encode()
            files["[Content_Types].xml"] = re.sub(r'<Override PartName="/docProps/custom.xml"[^>]*/>', "", files["[Content_Types].xml"].decode()).encode()
    OUT.unlink(missing_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for n in zin.namelist():
            if n in files:
                z.writestr(n, files[n])
        for rid, fn in figs.items:
            z.writestr(f"word/media/{fn}", files[f"word/media/{fn}"])
    # bibliography (cited entries, in citation order)
    bib = []
    for key, n in sorted(cites.items(), key=lambda kv: kv[1]):
        r = REFS[key]
        kind = "inproceedings" if r.get("conf") else ("misc" if r.get("pre") else "article")
        authors = " and ".join(a.strip() for a in r["au"].replace(", et al.", "").split(", "))
        if r["au"].endswith("et al."):
            authors += " and others"
        fields = {"author": authors, "title": "{" + r["title"] + "}" if "title" in r else "{" + r["ti"] + "}", "year": str(r["yr"])}
        venue_field = "booktitle" if kind == "inproceedings" else ("howpublished" if kind == "misc" else "journal")
        fields[venue_field] = r["ve"].removeprefix("in: ")
        fields["note"] = r["det"]
        if r.get("doi"):
            fields["doi"] = r["doi"]
        if r.get("url"):
            fields["url"] = r["url"]
        bib.append(f"@{kind}{{{key},\n" + ",\n".join(f"  {k} = {{{v}}}" for k, v in fields.items()) + "\n}\n")
    (PAPER / "references.bib").write_text(
        "% Verified references cited in paper/final_research_paper.docx (citation order).\n"
        "% Verification: Crossref API / arXiv API / JSTOR record, see paper/paper_validation.md.\n\n" + "\n".join(bib))
    print(f"wrote {OUT} ({len(figs.items)} figures, {len(cites)} references)")
    unused = sorted(set(REFS) - set(cites))
    print("uncited REFS entries:", unused)


if __name__ == "__main__":
    main()
