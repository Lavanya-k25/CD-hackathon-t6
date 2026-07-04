from __future__ import annotations

import html
import math
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple
from xml.sax.saxutils import escape

from .grammar import EPSILON, EOF_SYMBOL, Grammar, ParseTreeNode, Production, production_to_text


def table_cell_text(nonterminal: str, entries: List[Production]) -> str:
    if not entries:
        return ""
    return "\n".join(f"{nonterminal} -> {production_to_text(prod)}" for prod in entries)


def export_parse_table_xlsx(path: str | Path, grammar: Grammar, parse_table: Dict[str, Dict[str, List[Production]]]) -> None:
    target = Path(path)
    terminals = sorted(grammar.terminals | {EOF_SYMBOL})
    rows: List[List[str]] = [["Non-terminal"] + terminals]
    for nt in grammar.order:
        rows.append([nt] + [table_cell_text(nt, parse_table.get(nt, {}).get(term, [])) for term in terminals])

    sheet_xml = build_sheet_xml(rows)
    styles_xml = build_styles_xml()
    workbook_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets><sheet name="LL(1) Parse Table" sheetId="1" r:id="rId1"/></sheets>
</workbook>"""
    workbook_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""
    root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"""
    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>"""

    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", root_rels)
        archive.writestr("xl/workbook.xml", workbook_xml)
        archive.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        archive.writestr("xl/worksheets/sheet1.xml", sheet_xml)
        archive.writestr("xl/styles.xml", styles_xml)


def build_sheet_xml(rows: List[List[str]]) -> str:
    col_count = max((len(row) for row in rows), default=1)
    columns = "".join(f'<col min="{i}" max="{i}" width="22" customWidth="1"/>' for i in range(1, col_count + 1))
    row_xml = []
    for row_index, row in enumerate(rows, start=1):
        cells = []
        for col_index, value in enumerate(row, start=1):
            cell_ref = f"{column_name(col_index)}{row_index}"
            style = "1" if row_index == 1 or col_index == 1 else "0"
            cells.append(
                f'<c r="{cell_ref}" t="inlineStr" s="{style}"><is><t>{escape(value)}</t></is></c>'
            )
        row_xml.append(f'<row r="{row_index}" ht="36" customHeight="1">{"".join(cells)}</row>')
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <cols>{columns}</cols>
  <sheetData>{''.join(row_xml)}</sheetData>
</worksheet>"""


def column_name(index: int) -> str:
    name = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        name = chr(65 + remainder) + name
    return name


def build_styles_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="2">
    <font><sz val="11"/><name val="Calibri"/></font>
    <font><b/><sz val="11"/><name val="Calibri"/></font>
  </fonts>
  <fills count="3">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFD9EAF7"/><bgColor indexed="64"/></patternFill></fill>
  </fills>
  <borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="2">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment wrapText="1" vertical="top"/></xf>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyAlignment="1"><alignment wrapText="1" horizontal="center" vertical="center"/></xf>
  </cellXfs>
  <cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>"""


def export_parse_tree_svg(path: str | Path, root: ParseTreeNode) -> None:
    positions, width, height = layout_tree(root)
    node_radius_x = 28
    node_radius_y = 18
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<style>text{font-family:Segoe UI,Arial,sans-serif;font-size:13px}.node{fill:#f7fbff;stroke:#2f5d7c;stroke-width:1.5}.eps{fill:#fff7e6;stroke:#a66b00}.edge{stroke:#8aa0ad;stroke-width:1.4}</style>',
    ]
    for parent, children in iter_edges(root):
        x1, y1 = positions[id(parent)]
        for child in children:
            x2, y2 = positions[id(child)]
            parts.append(f'<line class="edge" x1="{x1}" y1="{y1 + node_radius_y}" x2="{x2}" y2="{y2 - node_radius_y}"/>')
    for node in iter_nodes(root):
        x, y = positions[id(node)]
        css = "node eps" if node.symbol == EPSILON else "node"
        label = html.escape(node.symbol)
        parts.append(f'<ellipse class="{css}" cx="{x}" cy="{y}" rx="{node_radius_x}" ry="{node_radius_y}"/>')
        parts.append(f'<text x="{x}" y="{y + 4}" text-anchor="middle">{label}</text>')
    parts.append("</svg>")
    Path(path).write_text("\n".join(parts), encoding="utf-8")


def layout_tree(root: ParseTreeNode) -> Tuple[Dict[int, Tuple[int, int]], int, int]:
    positions: Dict[int, Tuple[int, int]] = {}
    leaf_gap = 86
    level_gap = 82
    margin_x = 50
    margin_y = 38
    leaf_index = 0
    max_depth = 0

    def visit(node: ParseTreeNode, depth: int) -> float:
        nonlocal leaf_index, max_depth
        max_depth = max(max_depth, depth)
        if not node.children:
            x = margin_x + leaf_index * leaf_gap
            leaf_index += 1
        else:
            child_positions = [visit(child, depth + 1) for child in node.children]
            x = sum(child_positions) / len(child_positions)
        y = margin_y + depth * level_gap
        positions[id(node)] = (int(x), int(y))
        return x

    visit(root, 0)
    width = max(220, margin_x * 2 + max(0, leaf_index - 1) * leaf_gap)
    height = max(160, margin_y * 2 + max_depth * level_gap)
    return positions, width, height


def iter_nodes(root: ParseTreeNode):
    yield root
    for child in root.children:
        yield from iter_nodes(child)


def iter_edges(root: ParseTreeNode):
    if root.children:
        yield root, root.children
    for child in root.children:
        yield from iter_edges(child)
