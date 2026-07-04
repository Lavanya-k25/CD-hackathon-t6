from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


OUT = Path("ParseGen_Project_Description.docx")


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(cell, text, bold=False):
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(text)
    run.bold = bold
    run.font.name = "Calibri"
    run.font.size = Pt(10)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_table(doc, rows, headers=None, widths=None):
    table = doc.add_table(rows=1 if headers else 0, cols=len(headers or rows[0]))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    if headers:
        header_cells = table.rows[0].cells
        for i, header in enumerate(headers):
            set_cell_text(header_cells[i], header, bold=True)
            set_cell_shading(header_cells[i], "E8EEF5")
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(cells[i], value)
    if widths:
        for row in table.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Inches(width)
    doc.add_paragraph()
    return table


def add_bullets(doc, items):
    for item in items:
        doc.add_paragraph(item, style="List Bullet")


def add_numbered(doc, items):
    for item in items:
        doc.add_paragraph(item, style="List Number")


def add_code_block(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)
    for line in text.splitlines():
        run = p.add_run(line + "\n")
        run.font.name = "Consolas"
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(31, 41, 55)


def add_heading(doc, text, level=1):
    doc.add_heading(text, level=level)


def build():
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.1

    for style_name, size, color in [
        ("Heading 1", 16, RGBColor(46, 116, 181)),
        ("Heading 2", 13, RGBColor(46, 116, 181)),
        ("Heading 3", 12, RGBColor(31, 77, 120)),
    ]:
        style = styles[style_name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.color.rgb = color
        style.font.bold = True
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(6)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("ParseGen: Interactive LL(1) Parse Tree Generator")
    run.bold = True
    run.font.name = "Calibri"
    run.font.size = Pt(20)
    run.font.color.rgb = RGBColor(11, 37, 69)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub = subtitle.add_run("Compiler Design Project Description and Presentation Notes")
    sub.font.name = "Calibri"
    sub.font.size = Pt(11)
    sub.font.color.rgb = RGBColor(85, 85, 85)

    add_heading(doc, "1. Project Overview", 1)
    doc.add_paragraph(
        "ParseGen is an interactive LL(1) parser construction and parse tree visualization tool built for the Compiler Design syllabus, especially Unit II: Parsing (Top-Down). The project accepts a context-free grammar (CFG) and an input string, preprocesses the grammar, computes FIRST and FOLLOW sets, builds the LL(1) parsing table, detects conflicts, animates the predictive parsing process, and finally displays the parse tree visually."
    )
    doc.add_paragraph(
        "The main idea is to help students understand how an abstract grammar is converted into a practical top-down parsing process. Instead of only memorizing formulas for left recursion, left factoring, FIRST, FOLLOW, and parse table generation, the user can see every intermediate stage."
    )

    add_table(
        doc,
        [
            ["Project name", "ParseGen - Interactive LL(1) Parse Tree Generator"],
            ["Subject", "Compiler Design"],
            ["Unit focus", "Unit II: Parsing (Top-Down)"],
            ["Core concept", "CFG preprocessing, LL(1) parsing table, predictive parsing, parse tree visualization"],
            ["Technology", "Python with Tkinter GUI and standard Python libraries"],
            ["Output", "Transformed grammar, FIRST/FOLLOW sets, LL(1) parse table, parsing steps, parse tree, XLSX/SVG exports"],
        ],
        headers=["Item", "Description"],
        widths=[1.7, 4.8],
    )

    add_heading(doc, "2. Problem Statement", 1)
    doc.add_paragraph(
        "In compiler design, parse trees and grammar transformations are important but often difficult to understand. Students may know the steps theoretically, but they may not clearly see why left recursion must be removed, why common prefixes need left factoring, or how FIRST and FOLLOW sets are used in parse table construction."
    )
    doc.add_paragraph(
        "This project solves that problem by providing an interactive grammar explorer. A user enters a CFG and a test string, clicks Analyze, and the system shows the complete LL(1) parser construction pipeline from grammar preprocessing to parse tree generation."
    )

    add_heading(doc, "3. Main Objective", 1)
    doc.add_paragraph(
        "The objective of ParseGen is to build an educational tool that converts a user-entered CFG into an LL(1)-suitable form, constructs the parsing table, parses the input string using predictive parsing, and visualizes the generated parse tree."
    )
    add_bullets(
        doc,
        [
            "Accept a custom context-free grammar and input string.",
            "Automatically remove direct and indirect left recursion.",
            "Apply left factoring to remove common prefixes.",
            "Compute FIRST and FOLLOW sets for all non-terminals.",
            "Construct the LL(1) parsing table.",
            "Detect LL(1) conflicts and report them clearly.",
            "Show step-by-step predictive parsing using stack and input buffer.",
            "Generate and display the parse tree visually.",
            "Export the parse table as an Excel workbook and the parse tree as an SVG image.",
        ],
    )

    add_heading(doc, "4. Final User Flow", 1)
    add_numbered(
        doc,
        [
            "The app opens with empty grammar, input, and output areas.",
            "The user either types a custom grammar or clicks Load Sample.",
            "Load Sample only fills the grammar and input fields. It does not generate output immediately.",
            "The user clicks Analyze.",
            "The program removes left recursion and applies left factoring.",
            "The program computes FIRST and FOLLOW sets.",
            "The program builds the LL(1) parse table and detects conflicts.",
            "The parser analyzes the input string step by step.",
            "The app automatically switches to the Tree tab and shows the parse tree visualization.",
            "The user can inspect other tabs such as Transform, Sets, Table, Steps, and Conflicts.",
        ],
    )

    add_heading(doc, "5. Grammar Input Format", 1)
    doc.add_paragraph("The grammar is entered one production per line. Symbols must be separated by spaces.")
    add_code_block(
        doc,
        """E -> E + T | T
T -> T * F | F
F -> ( E ) | id

Input string:
id + id * id""",
    )
    doc.add_paragraph(
        "The first production's left-hand side is treated as the start symbol. Epsilon productions are supported using names such as epsilon, eps, lambda, null, #, or the epsilon symbol."
    )

    add_heading(doc, "6. Complete LL(1) Pipeline", 1)
    add_table(
        doc,
        [
            ["1", "Original CFG", "User enters grammar and input string."],
            ["2", "Remove left recursion", "Rewrites grammar so recursive calls are not immediately on the left."],
            ["3", "Apply left factoring", "Removes common prefixes so parser decisions become clearer."],
            ["4", "Compute FIRST", "Finds terminals that can appear first from each non-terminal."],
            ["5", "Compute FOLLOW", "Finds terminals that can appear after each non-terminal."],
            ["6", "Build parse table", "Uses FIRST and FOLLOW sets to fill LL(1) table cells."],
            ["7", "Detect conflicts", "Reports cells with more than one production."],
            ["8", "Parse input", "Uses stack-based predictive parsing."],
            ["9", "Visualize tree", "Displays the derivation as a parse tree."],
        ],
        headers=["Step", "Stage", "Purpose"],
        widths=[0.55, 1.9, 4.05],
    )

    add_heading(doc, "7. Grammar Transformations", 1)
    add_heading(doc, "7.1 Left Recursion Removal", 2)
    doc.add_paragraph(
        "An LL(1) top-down parser cannot directly handle left-recursive grammar because it may enter infinite recursion. Therefore, the project first removes direct and indirect left recursion."
    )
    add_code_block(
        doc,
        """Before:
E -> E + T | T

After:
E  -> T E'
E' -> + T E' | epsilon""",
    )
    doc.add_paragraph(
        "The language represented by the grammar is preserved, but the grammar structure becomes suitable for top-down parsing."
    )

    add_heading(doc, "7.2 Left Factoring", 2)
    doc.add_paragraph(
        "Left factoring is applied when multiple alternatives of a production begin with the same prefix. It delays the parser decision until enough input is seen."
    )
    add_code_block(
        doc,
        """Before:
S -> a b | a c | d

After:
S    -> d | a S_F1
S_F1 -> b | c""",
    )

    add_heading(doc, "7.3 Ambiguity and Conflicts", 2)
    doc.add_paragraph(
        "The project does not claim to remove all ambiguity automatically. Instead, ambiguity-like LL(1) problems are detected through parse table conflicts. If two or more productions enter the same parse table cell, the grammar is not suitable for LL(1) parsing."
    )
    add_code_block(
        doc,
        """Example conflict grammar:
S -> A | B
A -> a
B -> a

Both S -> A and S -> B can start with terminal a.
So M[S, a] receives two productions, causing an LL(1) conflict.""",
    )

    add_heading(doc, "8. FIRST and FOLLOW Sets", 1)
    doc.add_paragraph(
        "FIRST and FOLLOW sets are central to LL(1) parser construction. The project computes them automatically after grammar preprocessing."
    )
    add_table(
        doc,
        [
            ["FIRST(X)", "The set of terminals that can appear first in strings derived from X."],
            ["FOLLOW(X)", "The set of terminals that can appear immediately after X in some sentential form."],
            ["$", "End marker placed in FOLLOW of the start symbol."],
            ["epsilon", "Represents an empty production."],
        ],
        headers=["Term", "Meaning"],
        widths=[1.5, 5.0],
    )
    doc.add_paragraph(
        "FIRST sets help decide which production to use when a non-terminal is on top of the stack. FOLLOW sets are used when a production can derive epsilon."
    )

    add_heading(doc, "9. LL(1) Parsing Table", 1)
    doc.add_paragraph(
        "The LL(1) parsing table is built using FIRST and FOLLOW sets. Rows represent non-terminals and columns represent terminals, including the end marker $. Each table cell contains the production that should be applied for a particular non-terminal and lookahead terminal."
    )
    add_bullets(
        doc,
        [
            "If FIRST of a production contains a terminal, the production is placed in the corresponding terminal column.",
            "If FIRST of a production contains epsilon, the production is placed in columns listed in FOLLOW of the non-terminal.",
            "If a cell receives more than one production, the grammar has an LL(1) conflict.",
        ],
    )

    add_heading(doc, "10. Predictive Parsing Animation", 1)
    doc.add_paragraph(
        "The project shows the parsing process step by step. Each step includes the parser stack, remaining input, and the action performed. This makes it easier to understand how the LL(1) parser uses the parse table."
    )
    add_table(
        doc,
        [
            ["Stack", "Shows current parser stack with grammar symbols."],
            ["Input", "Shows remaining input tokens."],
            ["Action", "Shows whether the parser applies a production, matches a terminal, accepts, or reports an error."],
            ["Start", "Jumps to the first parsing step."],
            ["Next", "Moves one step forward manually."],
            ["End", "Jumps to the final parsing step."],
            ["Auto Play", "Automatically plays the parsing steps."],
            ["Stop", "Stops the automatic playback."],
        ],
        headers=["Item", "Description"],
        widths=[1.45, 5.05],
    )

    add_heading(doc, "11. Parse Tree Visualization", 1)
    doc.add_paragraph(
        "After Analyze is clicked, the app automatically opens the Tree tab and displays the parse tree. The root node is the start symbol. Internal nodes are non-terminals, leaf nodes are terminals or epsilon. This visual tree shows how the input string is derived from the grammar."
    )
    add_bullets(
        doc,
        [
            "Non-terminals and terminals are displayed as connected nodes.",
            "Epsilon productions are shown distinctly.",
            "The tree can be exported as an SVG file.",
            "The tree helps explain the derivation clearly during presentation or viva.",
        ],
    )

    add_heading(doc, "12. User Interface Tabs", 1)
    add_table(
        doc,
        [
            ["Transform", "Shows original grammar, left recursion removal, left factoring, and final grammar."],
            ["Sets", "Shows FIRST and FOLLOW sets."],
            ["Table", "Shows the LL(1) parsing table."],
            ["Steps", "Shows stack, input buffer, and parser action at each step."],
            ["Tree", "Shows the parse tree visualization."],
            ["Conflicts", "Shows LL(1) conflicts if any exist."],
        ],
        headers=["Tab", "Purpose"],
        widths=[1.35, 5.15],
    )

    add_heading(doc, "13. Buttons and Behavior", 1)
    add_table(
        doc,
        [
            ["Analyze", "Runs the complete pipeline and opens the parse tree automatically."],
            ["Load Sample", "Loads a different sample grammar and input each time. It does not analyze automatically."],
            ["Export XLSX", "Exports the LL(1) parse table as an Excel workbook."],
            ["Export SVG", "Exports the parse tree as an SVG image."],
            ["Start", "Shows the first parsing step in the Steps tab."],
            ["Next", "Moves to the next parsing step."],
            ["End", "Moves to the final parsing step."],
            ["Auto Play", "Animates parsing steps automatically."],
            ["Stop", "Stops Auto Play."],
        ],
        headers=["Button", "Function"],
        widths=[1.45, 5.05],
    )

    add_heading(doc, "14. Built-In Sample Grammars", 1)
    doc.add_paragraph(
        "The Load Sample button cycles through multiple examples so different compiler design cases can be demonstrated."
    )
    add_table(
        doc,
        [
            ["Expression grammar", "Shows left recursion removal and successful parsing of id + id * id."],
            ["Epsilon grammar", "Shows epsilon productions and FOLLOW-based table entries."],
            ["Left factoring grammar", "Shows common prefix removal."],
            ["Conflict grammar", "Shows an LL(1) conflict where two productions start with the same terminal."],
            ["Balanced parentheses grammar", "Shows recursive parsing with epsilon."],
        ],
        headers=["Sample", "Purpose"],
        widths=[2.0, 4.5],
    )

    add_heading(doc, "15. Implementation Details", 1)
    add_table(
        doc,
        [
            ["run.py", "Launcher file that starts the Tkinter application."],
            ["parsegen/app.py", "Contains GUI layout, buttons, tabs, animation controls, and visual tree drawing."],
            ["parsegen/grammar.py", "Contains CFG parsing, transformations, FIRST/FOLLOW, parse table, conflict detection, predictive parser, and parse tree data structure."],
            ["parsegen/exporters.py", "Contains XLSX parse table export and SVG parse tree export logic."],
            ["tests/test_grammar.py", "Contains unit tests for grammar pipeline, conflicts, epsilon handling, and exports."],
            ["README.md", "Contains run instructions and project notes."],
        ],
        headers=["File", "Role"],
        widths=[2.15, 4.35],
    )

    add_heading(doc, "16. Technology Stack", 1)
    add_bullets(
        doc,
        [
            "Python is used as the main programming language.",
            "Tkinter is used for the desktop graphical user interface.",
            "Python standard library is used for exports and file handling.",
            "No mandatory external libraries are required, making the project easy to run in college labs.",
            "The parse table can be exported as XLSX using OOXML generation.",
            "The parse tree can be exported as SVG using generated vector markup.",
        ],
    )

    add_heading(doc, "17. Testing and Verification", 1)
    doc.add_paragraph(
        "The project includes automated tests to check the correctness of important grammar operations. These tests verify successful parsing, left factoring, conflict detection, epsilon handling, and export file creation."
    )
    add_code_block(
        doc,
        """Test result:
Ran 5 tests
OK""",
    )

    add_heading(doc, "18. Limitations", 1)
    add_bullets(
        doc,
        [
            "The tool is focused on LL(1) parsing, not all possible CFG parsing strategies.",
            "Some ambiguous grammars cannot be automatically converted into LL(1) grammars.",
            "Ambiguity is mainly identified through LL(1) parse table conflicts.",
            "Input symbols must be space-separated.",
            "The parse tree is generated according to the transformed grammar, not always the exact original grammar form.",
        ],
    )

    add_heading(doc, "19. Future Enhancements", 1)
    add_bullets(
        doc,
        [
            "Add grammar ambiguity detection beyond LL(1) table conflicts.",
            "Add support for saving and loading grammar project files.",
            "Add better parse tree zoom and pan controls.",
            "Add side-by-side original and transformed parse tree comparison.",
            "Add web-based version using HTML, CSS, JavaScript, and D3.js.",
            "Add detailed explanation notes for every transformation step.",
        ],
    )

    add_heading(doc, "20. Abstract Draft", 1)
    doc.add_paragraph(
        "ParseGen is an interactive LL(1) parse tree generator designed for compiler design learning. The tool accepts a context-free grammar and input string, performs grammar preprocessing by removing left recursion and applying left factoring, computes FIRST and FOLLOW sets, constructs the LL(1) parsing table, detects conflicts, and performs predictive parsing. It also visualizes the final parse tree and provides step-by-step parsing animation showing the stack, input buffer, and parser actions. The project helps students understand the complete top-down parsing pipeline and bridges the gap between theoretical grammar rules and practical parser construction."
    )

    add_heading(doc, "21. Short Presentation Explanation", 1)
    doc.add_paragraph(
        "We created an LL(1) parser with parse tree visualization. First, the user enters a context-free grammar and an input string. The system applies grammar preprocessing steps such as removing left recursion and applying left factoring. Then it computes FIRST and FOLLOW sets, builds the LL(1) parsing table, detects conflicts, and finally parses the input string. After analysis, the parse tree visualization is displayed automatically."
    )

    add_heading(doc, "22. Viva Questions and Answers", 1)
    qa = [
        ["What is the main goal of this project?", "To generate and visualize a parse tree by constructing an LL(1) parser from a user-entered CFG."],
        ["Why remove left recursion?", "A top-down parser may enter infinite recursion when the grammar is left recursive."],
        ["Why apply left factoring?", "It removes common prefixes so the parser can choose the correct production using one lookahead symbol."],
        ["What are FIRST sets?", "FIRST sets contain terminals that can appear first in strings derived from a grammar symbol."],
        ["What are FOLLOW sets?", "FOLLOW sets contain terminals that can appear immediately after a non-terminal."],
        ["What is an LL(1) conflict?", "A conflict occurs when more than one production is placed in the same parse table cell."],
        ["Does the project remove all ambiguity?", "No. It detects LL(1) conflicts, which often indicate ambiguity or non-LL(1) grammar structure."],
        ["What is the final output?", "The final output is the parse tree, along with transformations, FIRST/FOLLOW sets, parse table, and parsing steps."],
    ]
    add_table(doc, qa, headers=["Question", "Answer"], widths=[2.25, 4.25])

    add_heading(doc, "23. Conclusion", 1)
    doc.add_paragraph(
        "ParseGen is a complete educational tool for understanding LL(1) parsing. It starts from a CFG and input string, applies grammar transformations, computes FIRST and FOLLOW sets, builds the parse table, detects conflicts, animates predictive parsing, and displays the final parse tree. This makes the project useful for both demonstration and learning because it connects compiler design theory with an interactive visual output."
    )

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_run = footer.add_run("ParseGen Project Brief")
    footer_run.font.size = Pt(9)
    footer_run.font.color.rgb = RGBColor(85, 85, 85)

    doc.save(OUT)


if __name__ == "__main__":
    build()
