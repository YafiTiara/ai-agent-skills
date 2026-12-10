"""Skripsi DOCX Pagination & Multilevel Heading Formatter.

Configures thesis section breaks, page numbering (empty front pages, lowerRoman at
Kata Pengantar/Prakata, decimal at BAB I with Different First Page bottom-center /
top-right), and multilevel headings (BAB I, 1.1, 1.1.1, 1.1.1.1 with <w:isLgl/>).
Preserves existing Mendeley SDTs, webextensions, margins, and body formatting.
"""

import argparse
import os
import re
import shutil
import tempfile
import zipfile
from copy import deepcopy
from pathlib import Path
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = f"{{{W_NS}}}"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

HDR_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/header"
FTR_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer"
NUM_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering"

HDR_CT = "application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"
FTR_CT = "application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"
NUM_CT = "application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"

ROMAN_START_PREFIXES = ("KATA PENGANTAR", "PRAKATA")
NON_BAB_HEADINGS = {
    "KATA PENGANTAR",
    "PRAKATA",
    "ABSTRAK",
    "ABSTRACT",
    "DAFTAR ISI",
    "DAFTAR TABEL",
    "DAFTAR GAMBAR",
    "DAFTAR LAMPIRAN",
    "DAFTAR PUSTAKA",
    "DAFTAR RIWAYAT HIDUP",
    "LAMPIRAN",
    "HALAMAN PENGESAHAN",
    "LEMBAR PENGESAHAN",
    "SURAT PERNYATAAN",
    "PERNYATAAN",
    "PERSEMBAHAN",
    "MOTTO",
}


def _para_text(p):
    return "".join(t.text or "" for t in p.findall(f".//{W}t")).strip()


def _normalize_title(text):
    cleaned = re.sub(r"^(BAB\s+[IVXLCDM]+\s*)", "", text.strip(), flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip().upper()


def _is_non_bab_heading(text):
    norm = _normalize_title(text)
    if norm in NON_BAB_HEADINGS:
        return True
    return any(norm.startswith(prefix) for prefix in NON_BAB_HEADINGS)


def _is_roman_start_heading(text):
    norm = _normalize_title(text)
    return any(norm.startswith(prefix) for prefix in ROMAN_START_PREFIXES)


def _next_rel_id(rels_root):
    used = {r.get("Id") for r in rels_root.findall(f"{{{REL_NS}}}Relationship")}
    idx = 1
    while f"rId{idx}" in used:
        idx += 1
    return f"rId{idx}"


def _ensure_override(ct_root, part_name, content_type):
    for ov in ct_root.findall(f"{{{CT_NS}}}Override"):
        if ov.get("PartName") == part_name:
            ov.set("ContentType", content_type)
            return
    ov = etree.SubElement(ct_root, f"{{{CT_NS}}}Override")
    ov.set("PartName", part_name)
    ov.set("ContentType", content_type)


def _build_page_part(root_tag, align=None, include_page=False):
    root = etree.Element(f"{W}{root_tag}", nsmap={"w": W_NS})
    p = etree.SubElement(root, f"{W}p")
    if align:
        pPr = etree.SubElement(p, f"{W}pPr")
        jc = etree.SubElement(pPr, f"{W}jc")
        jc.set(f"{W}val", align)
    if include_page:
        r_begin = etree.SubElement(p, f"{W}r")
        fc_begin = etree.SubElement(r_begin, f"{W}fldChar")
        fc_begin.set(f"{W}fldCharType", "begin")

        r_instr = etree.SubElement(p, f"{W}r")
        instr = etree.SubElement(r_instr, f"{W}instrText")
        instr.set(XML_SPACE, "preserve")
        instr.text = " PAGE "

        r_sep = etree.SubElement(p, f"{W}r")
        fc_sep = etree.SubElement(r_sep, f"{W}fldChar")
        fc_sep.set(f"{W}fldCharType", "separate")

        r_val = etree.SubElement(p, f"{W}r")
        t_val = etree.SubElement(r_val, f"{W}t")
        t_val.text = "1"

        r_end = etree.SubElement(p, f"{W}r")
        fc_end = etree.SubElement(r_end, f"{W}fldChar")
        fc_end.set(f"{W}fldCharType", "end")
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def _build_lvl(ilvl, num_fmt, lvl_text, p_style, is_lgl=False, suff=None, left_twips=0, hanging_twips=0):
    lvl = etree.Element(f"{W}lvl")
    lvl.set(f"{W}ilvl", str(ilvl))

    start = etree.SubElement(lvl, f"{W}start")
    start.set(f"{W}val", "1")

    fmt = etree.SubElement(lvl, f"{W}numFmt")
    fmt.set(f"{W}val", num_fmt)

    ps = etree.SubElement(lvl, f"{W}pStyle")
    ps.set(f"{W}val", p_style)

    if is_lgl:
        etree.SubElement(lvl, f"{W}isLgl")

    if suff:
        sf = etree.SubElement(lvl, f"{W}suff")
        sf.set(f"{W}val", suff)

    lt = etree.SubElement(lvl, f"{W}lvlText")
    lt.set(f"{W}val", lvl_text)

    jc = etree.SubElement(lvl, f"{W}lvlJc")
    jc.set(f"{W}val", "left")

    pPr = etree.SubElement(lvl, f"{W}pPr")
    ind = etree.SubElement(pPr, f"{W}ind")
    ind.set(f"{W}left", str(left_twips))
    if left_twips == 0 and hanging_twips == 0:
        ind.set(f"{W}firstLine", "0")
    else:
        ind.set(f"{W}hanging", str(hanging_twips))
    return lvl


def _set_zero_ind(pPr):
    """Set <w:ind w:left='0' w:firstLine='0'/> in canonical <w:pPr> child order."""
    old_ind = pPr.find(f"{W}ind")
    if old_ind is not None:
        pPr.remove(old_ind)
    ind = etree.Element(f"{W}ind")
    ind.set(f"{W}left", "0")
    ind.set(f"{W}firstLine", "0")
    after_ind = {f"{W}contextualSpacing", f"{W}mirrorIndents", f"{W}suppressOverlap", f"{W}jc", f"{W}textDirection", f"{W}textAlignment", f"{W}textboxTightWrap", f"{W}outlineLvl", f"{W}divId", f"{W}cnfStyle", f"{W}rPr", f"{W}sectPr", f"{W}pPrChange"}
    insert_pos = len(pPr)
    for i, child in enumerate(list(pPr)):
        if child.tag in after_ind:
            insert_pos = i
            break
    pPr.insert(insert_pos, ind)


def _set_num_pr(pPr, ilvl_val, num_id_val):
    """Insert <w:numPr> in canonical OpenXML <w:pPr> child order (before spacing/ind/jc/outlineLvl/rPr/sectPr)."""
    old_numPr = pPr.find(f"{W}numPr")
    if old_numPr is not None:
        pPr.remove(old_numPr)

    numPr = etree.Element(f"{W}numPr")
    ilvl_el = etree.SubElement(numPr, f"{W}ilvl")
    ilvl_el.set(f"{W}val", str(ilvl_val))
    nid_el = etree.SubElement(numPr, f"{W}numId")
    nid_el.set(f"{W}val", str(num_id_val))

    before_num_pr = {
        f"{W}pStyle",
        f"{W}keepNext",
        f"{W}keepLines",
        f"{W}pageBreakBefore",
        f"{W}framePr",
        f"{W}widowControl",
    }
    insert_pos = 0
    for i, child in enumerate(list(pPr)):
        if child.tag in before_num_pr:
            insert_pos = i + 1
        else:
            break
    pPr.insert(insert_pos, numPr)


def apply_multilevel_headings(doc_root, styles_root, numbering_root, trailing_dot=False):
    """Configure BAB I / 1.1 / 1.1.1 / 1.1.1.1 multilevel numbering on Heading1-Heading4."""
    existing_abs = [int(el.get(f"{W}abstractNumId")) for el in numbering_root.findall(f"{W}abstractNum")]
    existing_nums = [int(el.get(f"{W}numId")) for el in numbering_root.findall(f"{W}num")]
    new_abs_id = (max(existing_abs) + 1) if existing_abs else 1
    new_num_id = (max(existing_nums) + 1) if existing_nums else 1

    dot = "." if trailing_dot else ""
    abs_el = etree.Element(f"{W}abstractNum")
    abs_el.set(f"{W}abstractNumId", str(new_abs_id))
    mlt = etree.SubElement(abs_el, f"{W}multiLevelType")
    mlt.set(f"{W}val", "multilevel")

    abs_el.append(_build_lvl(0, "upperRoman", "BAB %1", "Heading1", is_lgl=False, suff="space", left_twips=0, hanging_twips=0))
    abs_el.append(_build_lvl(1, "decimal", f"%1.%2{dot}", "Heading2", is_lgl=True, suff="space", left_twips=576, hanging_twips=576))
    abs_el.append(_build_lvl(2, "decimal", f"%1.%2.%3{dot}", "Heading3", is_lgl=True, suff="space", left_twips=720, hanging_twips=720))
    abs_el.append(_build_lvl(3, "decimal", f"%1.%2.%3.%4{dot}", "Heading4", is_lgl=True, suff="space", left_twips=864, hanging_twips=864))

    # OpenXML requires all <w:abstractNum> elements before any <w:num> element
    first_num = numbering_root.find(f"{W}num")
    if first_num is not None:
        numbering_root.insert(list(numbering_root).index(first_num), abs_el)
    else:
        numbering_root.append(abs_el)

    num_el = etree.SubElement(numbering_root, f"{W}num")
    num_el.set(f"{W}numId", str(new_num_id))
    abs_ref = etree.SubElement(num_el, f"{W}abstractNumId")
    abs_ref.set(f"{W}val", str(new_abs_id))

    # Bind Heading1-Heading4 styles to new_num_id
    heading_levels = {"Heading1": 0, "Heading2": 1, "Heading3": 2, "Heading4": 3}
    for st in styles_root.findall(f"{W}style"):
        sid = st.get(f"{W}styleId")
        if sid not in heading_levels:
            continue
        pPr = st.find(f"{W}pPr")
        if pPr is None:
            pPr = etree.SubElement(st, f"{W}pPr")
        _set_num_pr(pPr, heading_levels[sid], new_num_id)
        if sid == "Heading1":
            _set_zero_ind(pPr)

    # Suppress BAB numbering on non-BAB Heading1 paragraphs (e.g., KATA PENGANTAR, DAFTAR PUSTAKA)
    body = doc_root.find(f"{W}body")
    for p in body.findall(f"{W}p"):
        pPr = p.find(f"{W}pPr")
        if pPr is None:
            continue
        ps = pPr.find(f"{W}pStyle")
        if ps is None or ps.get(f"{W}val") != "Heading1":
            continue
        txt = _para_text(p)
        if not txt or not _is_non_bab_heading(txt):
            continue
        _set_num_pr(pPr, 0, 0)


def _make_sect_pr(pg_sz, pg_mar, hdr_refs=None, ftr_refs=None, pg_fmt=None, pg_start=None, title_pg=False):
    sectPr = etree.Element(f"{W}sectPr")
    for h_type, rid in (hdr_refs or []):
        hr = etree.SubElement(sectPr, f"{W}headerReference")
        hr.set(f"{W}type", h_type)
        hr.set(f"{{{R_NS}}}id", rid)
    for f_type, rid in (ftr_refs or []):
        fr = etree.SubElement(sectPr, f"{W}footerReference")
        fr.set(f"{W}type", f_type)
        fr.set(f"{{{R_NS}}}id", rid)
    if pg_sz is not None:
        sectPr.append(deepcopy(pg_sz))
    if pg_mar is not None:
        sectPr.append(deepcopy(pg_mar))
    if pg_fmt or pg_start:
        pnt = etree.SubElement(sectPr, f"{W}pgNumType")
        if pg_fmt:
            pnt.set(f"{W}fmt", pg_fmt)
        if pg_start:
            pnt.set(f"{W}start", str(pg_start))
    if title_pg:
        etree.SubElement(sectPr, f"{W}titlePg")
    return sectPr


def apply_pagination(doc_root, rels_root, ct_root, zip_entries):
    """Apply thesis section breaks and header/footer page numbering rules."""
    body = doc_root.find(f"{W}body")

    # Preserve existing paper size & campus margins from the document's final sectPr
    final_sect = body.find(f"{W}sectPr")
    pg_sz = deepcopy(final_sect.find(f"{W}pgSz")) if final_sect is not None and final_sect.find(f"{W}pgSz") is not None else None
    pg_mar = deepcopy(final_sect.find(f"{W}pgMar")) if final_sect is not None and final_sect.find(f"{W}pgMar") is not None else None
    if pg_sz is None:
        pg_sz = etree.Element(f"{W}pgSz")
        pg_sz.set(f"{W}w", "11906")
        pg_sz.set(f"{W}h", "16838")

    # Remove any old section breaks inside paragraphs so we rebuild clean boundaries
    for pPr in body.findall(f"./{W}p/{W}pPr"):
        old_sp = pPr.find(f"{W}sectPr")
        if old_sp is not None:
            pPr.remove(old_sp)

    # Identify Heading1 boundary indices in body children
    h1_indices = []
    for idx, child in enumerate(list(body)):
        if child.tag != f"{W}p":
            continue
        ps = child.find(f"{W}pPr/{W}pStyle")
        if ps is not None and ps.get(f"{W}val") == "Heading1":
            txt = _para_text(child)
            if txt:
                h1_indices.append((idx, txt))

    roman_idx = None
    bab1_idx = None
    for idx, txt in h1_indices:
        if roman_idx is None and _is_roman_start_heading(txt):
            roman_idx = idx
            continue
        if bab1_idx is None and not _is_non_bab_heading(txt):
            bab1_idx = idx
            break

    # Fallbacks if Kata Pengantar/Prakata or BAB I wasn't explicitly found
    if roman_idx is None:
        for idx, txt in h1_indices:
            if _is_non_bab_heading(txt):
                roman_idx = idx
                break
    if bab1_idx is None and h1_indices:
        for idx, txt in h1_indices:
            if roman_idx is None or idx > roman_idx:
                bab1_idx = idx
                break

    later_h1_indices = [idx for idx, _ in h1_indices if bab1_idx is not None and idx > bab1_idx]

    # Allocate a unique header/footer part + rId per reference (Word rejects reused header/footer rIds)
    def _alloc_part(kind, align=None, include_page=False):
        root_tag = "hdr" if kind == "header" else "ftr"
        rel_type = HDR_REL_TYPE if kind == "header" else FTR_REL_TYPE
        ct = HDR_CT if kind == "header" else FTR_CT
        xml_bytes = _build_page_part(root_tag, align=align, include_page=include_page)
        i = 1
        while f"word/{kind}{i}.xml" in zip_entries:
            i += 1
        filename = f"{kind}{i}.xml"
        zip_entries[f"word/{filename}"] = xml_bytes
        rid = _next_rel_id(rels_root)
        rel = etree.SubElement(rels_root, f"{{{REL_NS}}}Relationship")
        rel.set("Id", rid)
        rel.set("Type", rel_type)
        rel.set("Target", filename)
        _ensure_override(ct_root, f"/word/{filename}", ct)
        return rid

    def _empty_section_sect():
        return _make_sect_pr(
            pg_sz, pg_mar,
            hdr_refs=[("default", _alloc_part("header"))],
            ftr_refs=[("default", _alloc_part("footer"))],
            title_pg=False,
        )

    def _roman_section_sect():
        return _make_sect_pr(
            pg_sz, pg_mar,
            hdr_refs=[("default", _alloc_part("header"))],
            ftr_refs=[("default", _alloc_part("footer", align="center", include_page=True))],
            pg_fmt="lowerRoman",
            pg_start=1,
            title_pg=False,
        )

    def _bab1_section_sect():
        return _make_sect_pr(
            pg_sz, pg_mar,
            hdr_refs=[
                ("default", _alloc_part("header", align="right", include_page=True)),
                ("first", _alloc_part("header")),
            ],
            ftr_refs=[
                ("default", _alloc_part("footer")),
                ("first", _alloc_part("footer", align="center", include_page=True)),
            ],
            pg_fmt="decimal",
            pg_start=1,
            title_pg=True,
        )

    # Build ordered list of section break targets: (body_index_of_next_section_start, sectPr)
    boundaries = []
    if roman_idx is not None and roman_idx > 0:
        boundaries.append((roman_idx, _empty_section_sect()))

    if bab1_idx is not None and bab1_idx > 0:
        if roman_idx is not None and roman_idx < bab1_idx:
            boundaries.append((bab1_idx, _roman_section_sect()))
        else:
            boundaries.append((bab1_idx, _empty_section_sect()))

    # Each Heading 1 after BAB I starts a new section; the preceding section gets sectPr
    for pos_in_later, h_idx in enumerate(later_h1_indices):
        if pos_in_later == 0:
            sect = _bab1_section_sect()
        else:
            sect = _make_sect_pr(pg_sz, pg_mar, title_pg=True)
        boundaries.append((h_idx, sect))

    # Insert section breaks at the paragraph immediately preceding each boundary index.
    # Iterate in reverse so inserting a carrier paragraph (if preceded by a table) doesn't shift earlier indices.
    for start_idx, sect_pr in reversed(boundaries):
        prev_el = body[start_idx - 1]
        if prev_el.tag != f"{W}p":
            carrier = etree.Element(f"{W}p")
            body.insert(start_idx, carrier)
            target_p = carrier
        else:
            target_p = prev_el
        pPr = target_p.find(f"{W}pPr")
        if pPr is None:
            pPr = etree.Element(f"{W}pPr")
            target_p.insert(0, pPr)
        pPr.append(sect_pr)

    # Configure final <w:sectPr> on body
    if final_sect is not None:
        body.remove(final_sect)

    if bab1_idx is not None and not later_h1_indices:
        last_sect = _bab1_section_sect()
    elif bab1_idx is not None and later_h1_indices:
        last_sect = _make_sect_pr(pg_sz, pg_mar, title_pg=True)
    elif roman_idx is not None:
        last_sect = _roman_section_sect()
    else:
        last_sect = _empty_section_sect()
    body.append(last_sect)


def _verify_layout(docx_path):
    with zipfile.ZipFile(docx_path, "r") as z:
        bad = z.testzip()
        if bad is not None:
            raise RuntimeError(f"Corrupt zip entry in {docx_path}: {bad}")
        doc = etree.fromstring(z.read("word/document.xml"))
        numbering = etree.fromstring(z.read("word/numbering.xml"))
        rels = {r.get("Id"): r.get("Target") for r in etree.fromstring(z.read("word/_rels/document.xml.rels"))}

        has_bab_roman = False
        is_lgl_count = 0
        for an in numbering.findall(f"{W}abstractNum"):
            for lvl in an.findall(f"{W}lvl"):
                fmt = lvl.find(f"{W}numFmt")
                lt = lvl.find(f"{W}lvlText")
                if fmt is not None and fmt.get(f"{W}val") == "upperRoman" and lt is not None and lt.get(f"{W}val") == "BAB %1":
                    has_bab_roman = True
                if lvl.find(f"{W}isLgl") is not None:
                    is_lgl_count += 1
        if not has_bab_roman or is_lgl_count < 3:
            raise RuntimeError(f"Multilevel numbering check failed: bab_roman={has_bab_roman}, isLgl={is_lgl_count}")

        sect_prs = list(doc.findall(f"{W}body/{W}p/{W}pPr/{W}sectPr")) + [doc.find(f"{W}body/{W}sectPr")]
        sect_prs = [s for s in sect_prs if s is not None]
        seen_rids = set()
        summary = []
        for i, sp in enumerate(sect_prs, 1):
            pnt = sp.find(f"{W}pgNumType")
            fmt = pnt.get(f"{W}fmt") if pnt is not None else None
            start = pnt.get(f"{W}start") if pnt is not None else None
            tpg = sp.find(f"{W}titlePg") is not None
            hdrs = []
            for h in sp.findall(f"{W}headerReference"):
                rid = h.get(f"{{{R_NS}}}id")
                if rid in seen_rids:
                    raise RuntimeError(f"Duplicate headerReference rId detected: {rid}")
                seen_rids.add(rid)
                hdrs.append((h.get(f"{W}type"), rels.get(rid)))
            ftrs = []
            for f in sp.findall(f"{W}footerReference"):
                rid = f.get(f"{{{R_NS}}}id")
                if rid in seen_rids:
                    raise RuntimeError(f"Duplicate footerReference rId detected: {rid}")
                seen_rids.add(rid)
                ftrs.append((f.get(f"{W}type"), rels.get(rid)))
            summary.append(f"S{i}(fmt={fmt}, start={start}, titlePg={tpg}, hdrs={hdrs}, ftrs={ftrs})")

        print(f"Verified {docx_path}: {len(sect_prs)} sections | isLgl={is_lgl_count}")
        for line in summary:
            print(" ", line)


def _ensure_paragraph_style(styles_root, style_id, style_name, based_on="Normal"):
    """Ensure a minimal paragraph style exists in styles.xml when referenced."""
    for st in styles_root.findall(f"{W}style"):
        if st.get(f"{W}styleId") == style_id:
            return st
    st = etree.SubElement(styles_root, f"{W}style")
    st.set(f"{W}type", "paragraph")
    st.set(f"{W}styleId", style_id)
    nm = etree.SubElement(st, f"{W}name")
    nm.set(f"{W}val", style_name)
    bo = etree.SubElement(st, f"{W}basedOn")
    bo.set(f"{W}val", based_on)
    return st


def _set_zero_spacing_after(style_el):
    """Set spacing before=0 after=0 on a TOC/TOF style to prevent extra gaps between entries."""
    pPr = style_el.find(f"{W}pPr")
    if pPr is None:
        pPr = etree.SubElement(style_el, f"{W}pPr")
    sp = pPr.find(f"{W}spacing")
    if sp is None:
        sp = etree.Element(f"{W}spacing")
        after_sp = {f"{W}ind", f"{W}contextualSpacing", f"{W}mirrorIndents", f"{W}suppressOverlap", f"{W}jc", f"{W}outlineLvl", f"{W}rPr"}
        pos = len(pPr)
        for i, child in enumerate(list(pPr)):
            if child.tag in after_sp:
                pos = i
                break
        pPr.insert(pos, sp)
    sp.set(f"{W}before", "0")
    sp.set(f"{W}after", "0")


def _append_complex_field(p, instr_text, display_text=""):
    """Append a Word complex field (begin / instrText / separate / display / end) to paragraph."""
    r_begin = etree.SubElement(p, f"{W}r")
    fc_begin = etree.SubElement(r_begin, f"{W}fldChar")
    fc_begin.set(f"{W}fldCharType", "begin")

    r_instr = etree.SubElement(p, f"{W}r")
    instr = etree.SubElement(r_instr, f"{W}instrText")
    instr.set(XML_SPACE, "preserve")
    instr.text = instr_text

    r_sep = etree.SubElement(p, f"{W}r")
    fc_sep = etree.SubElement(r_sep, f"{W}fldChar")
    fc_sep.set(f"{W}fldCharType", "separate")

    if display_text:
        r_val = etree.SubElement(p, f"{W}r")
        rPr = etree.SubElement(r_val, f"{W}rPr")
        etree.SubElement(rPr, f"{W}noProof")
        t_val = etree.SubElement(r_val, f"{W}t")
        t_val.text = display_text

    r_end = etree.SubElement(p, f"{W}r")
    fc_end = etree.SubElement(r_end, f"{W}fldChar")
    fc_end.set(f"{W}fldCharType", "end")


def apply_captions_and_tofs(doc_root, styles_root):
    """Convert Tabel/Gambar captions to native Caption SEQ fields and populate TOC/TOF fields."""
    body = doc_root.find(f"{W}body")
    caption_re = re.compile(r"^(Tabel|Gambar)\s+(\d+)\.\s*(\d+)\s+(.+)$", re.IGNORECASE)
    existing_seq_re = re.compile(r"SEQ\s+(Tabel|Gambar)_(\d+)\.")

    found_chapters = {"Tabel": [], "Gambar": []}

    def _record(kind, bab):
        if bab not in found_chapters[kind]:
            found_chapters[kind].append(bab)

    _ensure_paragraph_style(styles_root, "Caption", "caption")

    for p in list(body.findall(f"{W}p")):
        instrs = " ".join(el.text or "" for el in p.findall(f".//{W}instrText"))
        m_seq = existing_seq_re.search(instrs)
        if m_seq:
            _record(m_seq.group(1).capitalize(), m_seq.group(2))
            continue

        ps = p.find(f"{W}pPr/{W}pStyle")
        if ps is not None and ps.get(f"{W}val", "").startswith("Heading"):
            continue
        if p.findall(f".//{W}fldChar") or p.findall(f".//{W}fldSimple"):
            continue

        txt = _para_text(p)
        m = caption_re.match(txt)
        if not m:
            continue

        kind = m.group(1).capitalize()
        bab = m.group(2)
        num = m.group(3)
        title = m.group(4).strip()
        _record(kind, bab)

        pPr = p.find(f"{W}pPr")
        if pPr is None:
            pPr = etree.Element(f"{W}pPr")
            p.insert(0, pPr)
        old_ps = pPr.find(f"{W}pStyle")
        if old_ps is not None:
            pPr.remove(old_ps)
        new_ps = etree.Element(f"{W}pStyle")
        new_ps.set(f"{W}val", "Caption")
        pPr.insert(0, new_ps)

        for child in list(p):
            if child.tag != f"{W}pPr":
                p.remove(child)

        r1 = etree.SubElement(p, f"{W}r")
        t1 = etree.SubElement(r1, f"{W}t")
        t1.set(XML_SPACE, "preserve")
        t1.text = f"{kind} {bab}. "

        _append_complex_field(p, f" SEQ {kind}_{bab}. \\* ARABIC ", display_text=num)

        r2 = etree.SubElement(p, f"{W}r")
        t2 = etree.SubElement(r2, f"{W}t")
        t2.set(XML_SPACE, "preserve")
        t2.text = f" {title}"

    # Insert native TOC / TOF fields under DAFTAR ISI, DAFTAR TABEL, DAFTAR GAMBAR if not already present
    children = list(body)
    inserts = []
    for idx, child in enumerate(children):
        if child.tag != f"{W}p":
            continue
        ps = child.find(f"{W}pPr/{W}pStyle")
        if ps is None or ps.get(f"{W}val") != "Heading1":
            continue
        norm = _normalize_title(_para_text(child))
        if norm not in ("DAFTAR ISI", "DAFTAR TABEL", "DAFTAR GAMBAR"):
            continue

        has_toc = False
        j = idx + 1
        while j < len(children):
            nxt = children[j]
            if nxt.tag == f"{W}p":
                nps = nxt.find(f"{W}pPr/{W}pStyle")
                if nps is not None and nps.get(f"{W}val") == "Heading1":
                    break
                nxt_instr = " ".join(el.text or "" for el in nxt.findall(f".//{W}instrText"))
                if "TOC" in nxt_instr:
                    has_toc = True
                    break
            j += 1
        if has_toc:
            continue

        if norm == "DAFTAR ISI":
            p_toc = etree.Element(f"{W}p")
            _append_complex_field(p_toc, ' TOC \\o "1-3" \\h \\z \\u ', display_text="(Klik kanan -> Update Field untuk memperbarui Daftar Isi)")
            inserts.append((idx + 1, [p_toc]))
        elif norm == "DAFTAR TABEL" and found_chapters["Tabel"]:
            tof_st = _ensure_paragraph_style(styles_root, "TableofFigures", "table of figures")
            _set_zero_spacing_after(tof_st)
            p_tof = etree.Element(f"{W}p")
            pPr = etree.SubElement(p_tof, f"{W}pPr")
            ps_tof = etree.SubElement(pPr, f"{W}pStyle")
            ps_tof.set(f"{W}val", "TableofFigures")
            sp_tof = etree.SubElement(pPr, f"{W}spacing")
            sp_tof.set(f"{W}before", "0")
            sp_tof.set(f"{W}after", "0")
            for bab in found_chapters["Tabel"]:
                _append_complex_field(p_tof, f' TOC \\h \\z \\c "Tabel {bab}." ', display_text=f"(Update Field: Daftar Tabel Bab {bab})")
            inserts.append((idx + 1, [p_tof]))
        elif norm == "DAFTAR GAMBAR" and found_chapters["Gambar"]:
            tof_st = _ensure_paragraph_style(styles_root, "TableofFigures", "table of figures")
            _set_zero_spacing_after(tof_st)
            p_tof = etree.Element(f"{W}p")
            pPr = etree.SubElement(p_tof, f"{W}pPr")
            ps_tof = etree.SubElement(pPr, f"{W}pStyle")
            ps_tof.set(f"{W}val", "TableofFigures")
            sp_tof = etree.SubElement(pPr, f"{W}spacing")
            sp_tof.set(f"{W}before", "0")
            sp_tof.set(f"{W}after", "0")
            for bab in found_chapters["Gambar"]:
                _append_complex_field(p_tof, f' TOC \\h \\z \\c "Gambar {bab}." ', display_text=f"(Update Field: Daftar Gambar Bab {bab})")
            inserts.append((idx + 1, [p_tof]))

    for pos, new_paras in reversed(inserts):
        for offset, p_el in enumerate(new_paras):
            body.insert(pos + offset, p_el)


def _backup_to_subfolder(target_path):
    """Copy existing output file into a timestamped subfolder under _backup/."""
    from datetime import datetime
    target = Path(target_path)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = target.parent / "_backup" / ts
    backup_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(target, backup_dir / f"{target.stem}.backup{target.suffix}")


def format_docx_layout(input_docx, output_docx, trailing_dot=False):
    input_path = Path(input_docx)
    output_path = Path(output_docx)
    if output_path.exists() and os.path.abspath(input_path) != os.path.abspath(output_path):
        _backup_to_subfolder(output_path)

    zip_entries = {}
    with zipfile.ZipFile(input_path, "r") as z:
        for item in z.infolist():
            zip_entries[item.filename] = z.read(item.filename)

    doc_root = etree.fromstring(zip_entries["word/document.xml"])
    styles_root = etree.fromstring(zip_entries["word/styles.xml"])
    rels_root = etree.fromstring(zip_entries["word/_rels/document.xml.rels"])
    ct_root = etree.fromstring(zip_entries["[Content_Types].xml"])

    if "word/numbering.xml" in zip_entries:
        numbering_root = etree.fromstring(zip_entries["word/numbering.xml"])
    else:
        numbering_root = etree.Element(f"{W}numbering", nsmap={"w": W_NS})
        rid = _next_rel_id(rels_root)
        rel = etree.SubElement(rels_root, f"{{{REL_NS}}}Relationship")
        rel.set("Id", rid)
        rel.set("Type", NUM_REL_TYPE)
        rel.set("Target", "numbering.xml")
        _ensure_override(ct_root, "/word/numbering.xml", NUM_CT)

    apply_multilevel_headings(doc_root, styles_root, numbering_root, trailing_dot=trailing_dot)
    apply_captions_and_tofs(doc_root, styles_root)
    apply_pagination(doc_root, rels_root, ct_root, zip_entries)

    zip_entries["word/document.xml"] = etree.tostring(doc_root, xml_declaration=True, encoding="UTF-8", standalone=True)
    zip_entries["word/styles.xml"] = etree.tostring(styles_root, xml_declaration=True, encoding="UTF-8", standalone=True)
    zip_entries["word/numbering.xml"] = etree.tostring(numbering_root, xml_declaration=True, encoding="UTF-8", standalone=True)
    zip_entries["word/_rels/document.xml.rels"] = etree.tostring(rels_root, xml_declaration=True, encoding="UTF-8", standalone=True)
    zip_entries["[Content_Types].xml"] = etree.tostring(ct_root, xml_declaration=True, encoding="UTF-8", standalone=True)

    tmp_fd, tmp_name = tempfile.mkstemp(suffix=".docx", dir=str(output_path.parent))
    os.close(tmp_fd)
    try:
        with zipfile.ZipFile(tmp_name, "w", zipfile.ZIP_DEFLATED) as zout:
            for name, data in zip_entries.items():
                zout.writestr(name, data)
        shutil.move(tmp_name, output_path)
    except Exception:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise

    _verify_layout(output_path)


def main():
    parser = argparse.ArgumentParser(description="Skripsi DOCX Pagination & Multilevel Heading Formatter")
    parser.add_argument("input_docx", help="Input .docx file path")
    parser.add_argument("output_docx", help="Output .docx file path")
    parser.add_argument("--trailing-dot", action="store_true", help="Use trailing dot on sub-headings (e.g., 1.1.)")
    args = parser.parse_args()
    format_docx_layout(args.input_docx, args.output_docx, trailing_dot=args.trailing_dot)


if __name__ == "__main__":
    main()
