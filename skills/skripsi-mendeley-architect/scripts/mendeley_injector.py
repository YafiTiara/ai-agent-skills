import re
import json
import uuid
import time
import base64
import random
import shutil
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

import docx
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls


def _strip_braces(text):
    return re.sub(r"[{}]", "", text or "").strip()


def parse_bibtex(bib_path):
    """Membaca file .bib (hasil export/auto-sync Mendeley) dan mengekstrak metadata CSL JSON."""
    content = Path(bib_path).read_text(encoding="utf-8")
    entries = {}
    raw_entries = re.split(r"\n(?=@)", "\n" + content.strip())

    type_map = {
        "article": "article-journal",
        "book": "book",
        "inproceedings": "paper-conference",
        "conference": "paper-conference",
        "incollection": "chapter",
        "phdthesis": "thesis",
        "mastersthesis": "thesis",
        "techreport": "report",
        "misc": "article",
        "online": "webpage",
    }

    for entry in raw_entries:
        entry = entry.strip()
        if not entry.startswith("@"):
            continue
        header_match = re.match(r"@(\w+)\s*\{\s*([^,]+)\s*,", entry)
        if not header_match:
            continue
        entry_type, cite_key = header_match.groups()
        cite_key = cite_key.strip()

        fields = {}
        # Tangkap field = {value} atau "value" atau angka tanpa kurung
        for field_match in re.finditer(
            r"(\w+)\s*=\s*(?:\{((?:[^{}]|\{[^{}]*\})*)\}|\"([^\"]*)\"|(\d+))\s*(?:,|\s*\})",
            entry,
            re.DOTALL,
        ):
            k = field_match.group(1).lower()
            v = field_match.group(2) or field_match.group(3) or field_match.group(4) or ""
            fields[k] = re.sub(r"\s+", " ", v).strip()

        # Parsing penulis untuk format CSL JSON
        authors_raw = [a.strip() for a in fields.get("author", "Unknown").split(" and ") if a.strip()]
        csl_authors = []
        for auth in authors_raw:
            if "," in auth:
                family, given = [x.strip() for x in auth.split(",", 1)]
            else:
                parts = auth.split()
                family = parts[-1] if parts else "Unknown"
                given = " ".join(parts[:-1]) if len(parts) > 1 else ""
            csl_authors.append(
                {
                    "family": _strip_braces(family),
                    "given": _strip_braces(given),
                    "parse-names": False,
                    "dropping-particle": "",
                    "non-dropping-particle": "",
                }
            )

        year_str = fields.get("year", "")
        year_val = int(year_str) if year_str.isdigit() else year_str or "n.d."

        # UUID deterministik per cite_key jika tidak ada mendeley-uuid/mendeley-tags
        item_id = fields.get("mendeley-uuid") or fields.get("mendeley-tags") or str(
            uuid.uuid5(uuid.NAMESPACE_DNS, f"mendeley-cite:{cite_key}")
        )

        item_data = {
            "type": type_map.get(entry_type.lower(), "article-journal"),
            "id": item_id,
            "title": _strip_braces(fields.get("title", cite_key)),
            "author": csl_authors,
            "issued": {"date-parts": [[year_val]]},
            "container-title-short": "",
        }
        if fields.get("journal"):
            item_data["container-title"] = _strip_braces(fields["journal"])
        if fields.get("publisher"):
            item_data["publisher"] = _strip_braces(fields["publisher"])
        if fields.get("address"):
            item_data["publisher-place"] = _strip_braces(fields["address"])
        if fields.get("volume"):
            item_data["volume"] = fields["volume"]
        if fields.get("number"):
            item_data["issue"] = fields["number"]
        if fields.get("pages"):
            item_data["page"] = fields["pages"]
        if fields.get("doi"):
            item_data["DOI"] = fields["doi"]
        if fields.get("url"):
            item_data["URL"] = fields["url"]
        if fields.get("isbn"):
            item_data["ISBN"] = fields["isbn"]

        entries[cite_key] = {
            "id": item_id,
            "year_display": str(year_val),
            "author": csl_authors,
            "itemData": item_data,
        }
    return entries


def _format_author_label(authors):
    if not authors:
        return "Unknown"
    first = authors[0]["family"]
    if len(authors) == 2:
        return f"{first} & {authors[1]['family']}"
    if len(authors) > 2:
        return f"{first} et al."
    return first


def _resolve_ref(cite_key, bib_data):
    if cite_key in bib_data:
        return bib_data[cite_key]
    fallback_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"mendeley-cite:{cite_key}"))
    fallback_author = [
        {
            "family": cite_key,
            "given": "",
            "parse-names": False,
            "dropping-particle": "",
            "non-dropping-particle": "",
        }
    ]
    return {
        "id": fallback_id,
        "year_display": "2024",
        "author": fallback_author,
        "itemData": {
            "type": "article-journal",
            "id": fallback_id,
            "title": cite_key,
            "author": fallback_author,
            "issued": {"date-parts": [[2024]]},
            "container-title-short": "",
        },
    }


def build_mendeley_v3_sdt(items, mode, bib_data, font_name="Times New Roman", font_size=12):
    """
    Membangun elemen <w:sdt> (Content Control) berformat MENDELEY_CITATION_v3_<base64>
    yang kompatibel dengan add-in Mendeley Cite modern di Microsoft Word.

    items: list of (cite_key, page_or_None) — mendukung 1 atau lebih sumber sekaligus.
    mode:
      - "NAR": Naratif penuh (composite), contoh: Kasmir (2014, hlm. 34)
      - "PAR": Parentetik (tunggal/jamak), contoh: (Kasmir, 2014; Kasmir & Jakfar, 2007)
      - "SUP": Suppress-author, contoh: (2014, hlm. 34)
    """
    is_multi = len(items) > 1
    is_composite = (mode == "NAR") and not is_multi
    suppress_author = (mode == "SUP")

    citation_items = []
    display_parts = []

    for cite_key, page in items:
        ref = _resolve_ref(cite_key, bib_data)
        author_label = _format_author_label(ref["author"])
        year = ref["year_display"]
        locator_str = f", hlm. {page}" if page else ""

        if is_composite:
            display_parts.append(f"{author_label} ({year}{locator_str})")
        elif suppress_author:
            display_parts.append(f"{year}{locator_str}")
        else:
            display_parts.append(f"{author_label}, {year}{locator_str}")

        c_item = {
            "id": ref["id"],
            "itemData": ref["itemData"],
            "isTemporary": False,
        }
        if not is_multi:
            c_item["suppress-author"] = suppress_author
            c_item["composite"] = is_composite
            c_item["author-only"] = False
            if is_composite:
                c_item["displayAs"] = "composite"
            elif page:
                c_item["displayAs"] = "original"

        if page:
            c_item["label"] = "page"
            c_item["locator"] = str(page)

        citation_items.append(c_item)

    if is_composite:
        display_text = display_parts[0]
    else:
        display_text = f"({'; '.join(display_parts)})"

    citation_id = f"MENDELEY_CITATION_{uuid.uuid4()}"
    properties = {"noteIndex": 0}
    if is_composite:
        properties["mode"] = "composite"

    payload = {
        "citationID": citation_id,
        "properties": properties,
        "isEdited": False,
        "manualOverride": {
            "isManuallyOverridden": False,
            "citeprocText": display_text.replace("&", "&#38;"),
            "manualOverrideText": "",
        },
        "citationItems": citation_items,
    }

    payload_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    b64_tag = base64.b64encode(payload_json.encode("utf-8")).decode("ascii")
    citation_tag = f"MENDELEY_CITATION_v3_{b64_tag}"

    # ID unik signed 32-bit integer untuk <w:id> pada Content Control Word
    sdt_id = str(random.randint(-2147483647, -100000000))
    half_pts = int(font_size * 2)
    safe_font = escape(font_name)
    safe_text = escape(display_text)

    sdt_xml = (
        f'<w:sdt {nsdecls("w")}>'
        f"  <w:sdtPr>"
        f'    <w:tag w:val="{citation_tag}"/>'
        f'    <w:id w:val="{sdt_id}"/>'
        f"    <w:placeholder>"
        f'      <w:docPart w:val="DefaultPlaceholder_-1854013440"/>'
        f"    </w:placeholder>"
        f"  </w:sdtPr>"
        f"  <w:sdtContent>"
        f"    <w:r>"
        f"      <w:rPr>"
        f'        <w:rFonts w:ascii="{safe_font}" w:hAnsi="{safe_font}"/>'
        f'        <w:color w:val="000000"/>'
        f'        <w:sz w:val="{half_pts}"/>'
        f'        <w:szCs w:val="{half_pts}"/>'
        f"      </w:rPr>"
        f'      <w:t xml:space="preserve">{safe_text}</w:t>'
        f"    </w:r>"
        f"  </w:sdtContent>"
        f"</w:sdt>"
    )

    webext_record = {
        "citationID": citation_id,
        "properties": properties,
        "isEdited": False,
        "manualOverride": payload["manualOverride"],
        "citationTag": citation_tag,
        "citationItems": citation_items,
    }

    return parse_xml(sdt_xml), webext_record


def process_paragraph_text(paragraph, text, bib_data, citations_log, font_name="Times New Roman", font_size=12):
    """Memecah teks berdasarkan tag sitasi & *italic*, lalu merendernya ke dalam paragraf Word."""
    # Bersihkan em-dash dan en-dash jika masih ada yang lolos
    text = text.replace("—", ", ").replace("–", "-")

    # Pattern menangkap {{CITE_NAR:...}}, {{CITE_PAR:...}}, {{CITE_SUP:...}}, dan *kata asing*
    token_pattern = re.compile(r"(\{\{CITE_(?:NAR|PAR|SUP):[^}]+\}\}|\*[^*]+\*)")
    tokens = token_pattern.split(text)

    for token in tokens:
        if not token:
            continue
        if token.startswith("{{CITE_"):
            match = re.match(r"\{\{CITE_(NAR|PAR|SUP):\s*([^}]+)\}\}", token)
            if match:
                mode, body = match.groups()
                items = []
                for part in body.split(";"):
                    part = part.strip()
                    if not part:
                        continue
                    if "|" in part:
                        k, p = part.split("|", 1)
                        items.append((k.strip(), p.strip() or None))
                    else:
                        items.append((part, None))
                if items:
                    sdt_el, webext_rec = build_mendeley_v3_sdt(
                        items,
                        mode,
                        bib_data,
                        font_name=font_name,
                        font_size=font_size,
                    )
                    paragraph._p.append(sdt_el)
                    citations_log.append(webext_rec)
        elif token.startswith("*") and token.endswith("*"):
            clean_word = token[1:-1]
            run = paragraph.add_run(clean_word)
            run.italic = True
            run.font.name = font_name
            run.font.size = Pt(font_size)
        else:
            run = paragraph.add_run(token)
            run.font.name = font_name
            run.font.size = Pt(font_size)


def inject_mendeley_webextension(docx_path, citations_log, locale_code="id-ID"):
    """
    Menambahkan/memperbarui struktur Web Extension Mendeley Cite (webextension1.xml & taskpanes.xml)
    ke dalam arsip .docx agar Mendeley Cite langsung mengenali seluruh sitasi saat dibuka.
    """
    docx_path = Path(docx_path)
    tmp_path = docx_path.with_suffix(".tmp.docx")

    citations_json = json.dumps(citations_log, ensure_ascii=False, separators=(",", ":"))
    style_json = json.dumps(
        {
            "id": "https://www.zotero.org/styles/apa",
            "title": "APA Style 7th edition",
            "format": "author-date",
            "defaultLocale": None,
            "isLocaleCodeValid": True,
        },
        separators=(",", ":"),
    )
    now_ms = str(int(time.time() * 1000))
    webext_guid = f"{{{str(uuid.uuid4()).upper()}}}"

    webextension1_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        '<we:webextension xmlns:we="http://schemas.microsoft.com/office/webextensions/webextension/2010/11" '
        f'id="{webext_guid}">'
        '<we:reference id="f78a3046-9e99-4300-aa2b-5814002b01a2" version="1.55.1.0" store="EXCatalog" storeType="EXCatalog"/>'
        "<we:alternateReferences>"
        '<we:reference id="WA104382081" version="1.55.1.0" store="en-US" storeType="OMEX"/>'
        "</we:alternateReferences>"
        "<we:properties>"
        '<we:property name="MENDELEY_BIBLIOGRAPHY_IS_DIRTY" value="true"/>'
        f'<we:property name="MENDELEY_BIBLIOGRAPHY_LAST_MODIFIED" value="{now_ms}"/>'
        f'<we:property name="MENDELEY_CITATIONS" value="{escape(citations_json, {chr(34): "&quot;"})}"/>'
        f'<we:property name="MENDELEY_CITATIONS_LOCALE_CODE" value="{escape(json.dumps(locale_code), {chr(34): "&quot;"})}"/>'
        f'<we:property name="MENDELEY_CITATIONS_STYLE" value="{escape(style_json, {chr(34): "&quot;"})}"/>'
        "</we:properties>"
        "<we:bindings/>"
        '<we:snapshot xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"/>'
        "</we:webextension>"
    ).encode("utf-8")

    taskpanes_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        '<wetp:taskpanes xmlns:wetp="http://schemas.microsoft.com/office/webextensions/taskpanes/2010/11">'
        '<wetp:taskpane dockstate="right" visibility="0" width="525" row="0">'
        '<wetp:webextensionref xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:id="rId1"/>'
        "</wetp:taskpane>"
        "</wetp:taskpanes>"
    ).encode("utf-8")

    taskpanes_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.microsoft.com/office/2011/relationships/webextension" Target="webextension1.xml"/>'
        "</Relationships>"
    ).encode("utf-8")

    with zipfile.ZipFile(docx_path, "r") as zin, zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
        skip_parts = {
            "word/webextensions/webextension1.xml",
            "word/webextensions/taskpanes.xml",
            "word/webextensions/_rels/taskpanes.xml.rels",
        }
        for item in zin.infolist():
            if item.filename in skip_parts:
                continue
            data = zin.read(item.filename)

            if item.filename == "[Content_Types].xml":
                ET.register_namespace("", "http://schemas.openxmlformats.org/package/2006/content-types")
                ct_root = ET.fromstring(data)
                ns_ct = "http://schemas.openxmlformats.org/package/2006/content-types"
                existing_parts = {el.attrib.get("PartName") for el in ct_root.findall(f"{{{ns_ct}}}Override")}
                overrides = {
                    "/word/webextensions/taskpanes.xml": "application/vnd.ms-office.webextensiontaskpanes+xml",
                    "/word/webextensions/webextension1.xml": "application/vnd.ms-office.webextension+xml",
                }
                for part_name, content_type in overrides.items():
                    if part_name not in existing_parts:
                        ET.SubElement(
                            ct_root,
                            f"{{{ns_ct}}}Override",
                            {"PartName": part_name, "ContentType": content_type},
                        )
                data = ET.tostring(ct_root, encoding="utf-8", xml_declaration=True)

            elif item.filename == "_rels/.rels":
                ET.register_namespace("", "http://schemas.openxmlformats.org/package/2006/relationships")
                rels_root = ET.fromstring(data)
                ns_rel = "http://schemas.openxmlformats.org/package/2006/relationships"
                tp_type = "http://schemas.microsoft.com/office/2011/relationships/webextensiontaskpanes"
                has_tp = any(el.attrib.get("Type") == tp_type for el in rels_root.findall(f"{{{ns_rel}}}Relationship"))
                if not has_tp:
                    used_ids = {el.attrib.get("Id") for el in rels_root.findall(f"{{{ns_rel}}}Relationship")}
                    idx = 1
                    while f"rId{idx}" in used_ids:
                        idx += 1
                    ET.SubElement(
                        rels_root,
                        f"{{{ns_rel}}}Relationship",
                        {"Id": f"rId{idx}", "Type": tp_type, "Target": "word/webextensions/taskpanes.xml"},
                    )
                data = ET.tostring(rels_root, encoding="utf-8", xml_declaration=True)

            zout.writestr(item, data)

        zout.writestr("word/webextensions/webextension1.xml", webextension1_xml)
        zout.writestr("word/webextensions/taskpanes.xml", taskpanes_xml)
        zout.writestr("word/webextensions/_rels/taskpanes.xml.rels", taskpanes_rels_xml)

    shutil.move(str(tmp_path), str(docx_path))


def generate_docx_from_md(
    md_path,
    bib_path,
    output_docx,
    font_name="Times New Roman",
    font_size=12,
    line_spacing=1.5,
    locale_code="id-ID",
):
    """Mengonversi draf Markdown beranotasi menjadi .docx berformat Justify dengan Mendeley Cite v3 aktif."""
    if Path(output_docx).exists():
        shutil.copy2(output_docx, f"{output_docx}.backup.docx")

    bib_data = parse_bibtex(bib_path)
    md_lines = Path(md_path).read_text(encoding="utf-8").splitlines()

    doc = docx.Document()
    style = doc.styles["Normal"]
    style.font.name = font_name
    style.font.size = Pt(font_size)

    citations_log = []

    for line in md_lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("# "):
            p = doc.add_heading(stripped[2:], level=1)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif stripped.startswith("## "):
            p = doc.add_heading(stripped[3:], level=2)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        elif stripped.startswith("### "):
            p = doc.add_heading(stripped[4:], level=3)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        else:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = line_spacing
            process_paragraph_text(p, stripped, bib_data, citations_log, font_name, font_size)

    doc.save(output_docx)
    inject_mendeley_webextension(output_docx, citations_log, locale_code=locale_code)
    print(f"Sukses! {len(citations_log)} sitasi Mendeley Cite v3 disuntikkan ke {output_docx}.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) >= 4:
        generate_docx_from_md(sys.argv[1], sys.argv[2], sys.argv[3])
