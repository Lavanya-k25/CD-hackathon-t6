from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple


EPSILON = "\u03b5"
EOF_SYMBOL = "$"
EPSILON_ALIASES = {"epsilon", "eps", "lambda", "null", "#", EPSILON}


Production = Tuple[str, ...]
GrammarMap = Dict[str, List[Production]]


@dataclass
class Grammar:
    productions: GrammarMap
    start_symbol: str
    order: List[str]

    def copy(self) -> "Grammar":
        return Grammar(
            {name: [tuple(prod) for prod in prods] for name, prods in self.productions.items()},
            self.start_symbol,
            list(self.order),
        )

    @property
    def nonterminals(self) -> Set[str]:
        return set(self.productions)

    @property
    def terminals(self) -> Set[str]:
        terms: Set[str] = set()
        nts = self.nonterminals
        for prods in self.productions.values():
            for prod in prods:
                for symbol in prod:
                    if symbol != EPSILON and symbol not in nts:
                        terms.add(symbol)
        return terms


@dataclass
class TransformationStep:
    title: str
    before: Grammar
    after: Grammar
    explanation: str


@dataclass
class ParseTreeNode:
    symbol: str
    children: List["ParseTreeNode"] = field(default_factory=list)


@dataclass
class ParseStep:
    step: int
    stack: List[str]
    input_buffer: List[str]
    action: str
    status: str


@dataclass
class AnalysisResult:
    original: Grammar
    no_left_recursion: Grammar
    factored: Grammar
    transformations: List[TransformationStep]
    first: Dict[str, Set[str]]
    follow: Dict[str, Set[str]]
    parse_table: Dict[str, Dict[str, List[Production]]]
    conflicts: List[Tuple[str, str, List[Production]]]
    parse_steps: List[ParseStep]
    parse_tree: Optional[ParseTreeNode]
    parse_success: bool
    diagnostics: List[str]


class GrammarError(ValueError):
    pass


def parse_grammar(text: str) -> Grammar:
    productions: GrammarMap = {}
    order: List[str] = []

    for raw_line in text.splitlines():
        line = raw_line.split("//", 1)[0].split("# ", 1)[0].strip()
        if not line:
            continue
        arrow = "->" if "->" in line else "::=" if "::=" in line else None
        if arrow is None:
            raise GrammarError(f"Missing production arrow in line: {raw_line!r}")

        lhs, rhs = [part.strip() for part in line.split(arrow, 1)]
        if not lhs:
            raise GrammarError(f"Missing non-terminal before arrow in line: {raw_line!r}")
        if " " in lhs:
            raise GrammarError(f"Non-terminal names cannot contain spaces: {lhs!r}")
        if lhs not in productions:
            productions[lhs] = []
            order.append(lhs)

        alternatives = split_alternatives(rhs)
        if not alternatives:
            raise GrammarError(f"Missing right-hand side for {lhs}")
        for alternative in alternatives:
            productions[lhs].append(normalize_production(alternative))

    if not order:
        raise GrammarError("Enter at least one production.")

    return Grammar(productions, order[0], order)


def split_alternatives(rhs: str) -> List[str]:
    return [part.strip() for part in rhs.split("|")]


def normalize_production(text: str) -> Production:
    if not text:
        return (EPSILON,)
    parts = text.split()
    if len(parts) == 1 and parts[0].lower() in EPSILON_ALIASES:
        return (EPSILON,)
    return tuple(EPSILON if part.lower() in EPSILON_ALIASES else part for part in parts)


def production_to_text(production: Production) -> str:
    return EPSILON if production == (EPSILON,) else " ".join(production)


def grammar_to_text(grammar: Grammar) -> str:
    lines = []
    for nt in grammar.order:
        rhs = " | ".join(production_to_text(prod) for prod in grammar.productions[nt])
        lines.append(f"{nt} -> {rhs}")
    return "\n".join(lines)


def unique_nonterminal(base: str, productions: GrammarMap) -> str:
    candidate = f"{base}'"
    while candidate in productions:
        candidate += "'"
    return candidate


def remove_left_recursion(grammar: Grammar) -> Tuple[Grammar, List[TransformationStep]]:
    current = grammar.copy()
    steps: List[TransformationStep] = []

    i = 0
    while i < len(current.order):
        ai = current.order[i]

        for j in range(i):
            aj = current.order[j]
            replaced: List[Production] = []
            changed = False
            for prod in current.productions[ai]:
                if prod and prod[0] == aj:
                    changed = True
                    suffix = prod[1:]
                    for aj_prod in current.productions[aj]:
                        if aj_prod == (EPSILON,):
                            replaced.append(suffix or (EPSILON,))
                        else:
                            replaced.append(aj_prod + suffix)
                else:
                    replaced.append(prod)
            if changed:
                before = current.copy()
                current.productions[ai] = dedupe_productions(replaced)
                steps.append(
                    TransformationStep(
                        f"Replace indirect left recursion in {ai}",
                        before,
                        current.copy(),
                        f"Productions beginning with {aj} are expanded using {aj}'s alternatives.",
                    )
                )

        recursive: List[Production] = []
        non_recursive: List[Production] = []
        for prod in current.productions[ai]:
            if prod and prod[0] == ai:
                recursive.append(prod[1:] or (EPSILON,))
            else:
                non_recursive.append(prod)

        if recursive:
            before = current.copy()
            helper = unique_nonterminal(ai, current.productions)
            current.productions[helper] = []
            current.order.insert(i + 1, helper)

            if not non_recursive:
                non_recursive = [(EPSILON,)]

            current.productions[ai] = []
            for beta in non_recursive:
                if beta == (EPSILON,):
                    current.productions[ai].append((helper,))
                else:
                    current.productions[ai].append(beta + (helper,))

            for alpha in recursive:
                if alpha != (EPSILON,):
                    current.productions[helper].append(alpha + (helper,))
            current.productions[helper].append((EPSILON,))

            current.productions[ai] = dedupe_productions(current.productions[ai])
            current.productions[helper] = dedupe_productions(current.productions[helper])
            steps.append(
                TransformationStep(
                    f"Eliminate immediate left recursion in {ai}",
                    before,
                    current.copy(),
                    f"A helper non-terminal {helper} carries the repeated suffixes.",
                )
            )
            i += 1
        i += 1

    if not steps:
        steps.append(
            TransformationStep(
                "Left recursion check",
                grammar.copy(),
                current.copy(),
                "No direct or indirect left recursion was detected.",
            )
        )
    return current, steps


def left_factor(grammar: Grammar) -> Tuple[Grammar, List[TransformationStep]]:
    current = grammar.copy()
    steps: List[TransformationStep] = []
    changed = True
    counter = 1

    while changed:
        changed = False
        for nt in list(current.order):
            factor = find_factor_group(current.productions[nt])
            if factor is None:
                continue

            prefix, group = factor
            before = current.copy()
            helper = f"{nt}_F{counter}"
            counter += 1
            while helper in current.productions:
                helper = f"{nt}_F{counter}"
                counter += 1

            remaining = [prod for prod in current.productions[nt] if prod not in group]
            helper_prods: List[Production] = []
            for prod in group:
                suffix = prod[len(prefix):]
                helper_prods.append(suffix or (EPSILON,))

            current.productions[nt] = dedupe_productions(remaining + [prefix + (helper,)])
            current.productions[helper] = dedupe_productions(helper_prods)
            insert_at = current.order.index(nt) + 1
            current.order.insert(insert_at, helper)

            steps.append(
                TransformationStep(
                    f"Left factor {nt}",
                    before,
                    current.copy(),
                    f"Common prefix {production_to_text(prefix)} is moved into {helper}.",
                )
            )
            changed = True
            break

    if not steps:
        steps.append(
            TransformationStep(
                "Left factoring check",
                grammar.copy(),
                current.copy(),
                "No common prefixes requiring left factoring were detected.",
            )
        )
    return current, steps


def find_factor_group(productions: List[Production]) -> Optional[Tuple[Production, List[Production]]]:
    best_prefix: Production = ()
    best_group: List[Production] = []

    for i, prod in enumerate(productions):
        if prod == (EPSILON,):
            continue
        for other in productions[i + 1:]:
            if other == (EPSILON,):
                continue
            prefix = common_prefix(prod, other)
            if len(prefix) > len(best_prefix):
                group = [p for p in productions if starts_with(p, prefix)]
                if len(group) > 1:
                    best_prefix = prefix
                    best_group = group

    if not best_prefix:
        return None
    return best_prefix, best_group


def common_prefix(a: Production, b: Production) -> Production:
    prefix = []
    for left, right in zip(a, b):
        if left != right or left == EPSILON:
            break
        prefix.append(left)
    return tuple(prefix)


def starts_with(production: Production, prefix: Production) -> bool:
    return len(production) >= len(prefix) and production[: len(prefix)] == prefix


def dedupe_productions(productions: Iterable[Production]) -> List[Production]:
    seen: Set[Production] = set()
    result: List[Production] = []
    for prod in productions:
        if prod not in seen:
            seen.add(prod)
            result.append(prod)
    return result


def compute_first(grammar: Grammar) -> Dict[str, Set[str]]:
    first: Dict[str, Set[str]] = {nt: set() for nt in grammar.order}
    changed = True

    while changed:
        changed = False
        for nt in grammar.order:
            for prod in grammar.productions[nt]:
                before = len(first[nt])
                first[nt].update(first_of_sequence(prod, grammar, first))
                changed = changed or len(first[nt]) != before

    return first


def first_of_sequence(sequence: Sequence[str], grammar: Grammar, first: Dict[str, Set[str]]) -> Set[str]:
    if not sequence or sequence == (EPSILON,):
        return {EPSILON}

    result: Set[str] = set()
    for symbol in sequence:
        if symbol == EPSILON:
            result.add(EPSILON)
            break
        if symbol not in grammar.nonterminals:
            result.add(symbol)
            break

        result.update(first[symbol] - {EPSILON})
        if EPSILON not in first[symbol]:
            break
    else:
        result.add(EPSILON)

    return result


def compute_follow(grammar: Grammar, first: Dict[str, Set[str]]) -> Dict[str, Set[str]]:
    follow: Dict[str, Set[str]] = {nt: set() for nt in grammar.order}
    follow[grammar.start_symbol].add(EOF_SYMBOL)
    changed = True

    while changed:
        changed = False
        for lhs in grammar.order:
            for prod in grammar.productions[lhs]:
                if prod == (EPSILON,):
                    continue
                for index, symbol in enumerate(prod):
                    if symbol not in grammar.nonterminals:
                        continue
                    beta = prod[index + 1 :]
                    beta_first = first_of_sequence(beta, grammar, first)
                    before = len(follow[symbol])
                    follow[symbol].update(beta_first - {EPSILON})
                    if not beta or EPSILON in beta_first:
                        follow[symbol].update(follow[lhs])
                    changed = changed or len(follow[symbol]) != before

    return follow


def build_parse_table(
    grammar: Grammar, first: Dict[str, Set[str]], follow: Dict[str, Set[str]]
) -> Tuple[Dict[str, Dict[str, List[Production]]], List[Tuple[str, str, List[Production]]]]:
    terminals = sorted(grammar.terminals | {EOF_SYMBOL})
    table: Dict[str, Dict[str, List[Production]]] = {
        nt: {terminal: [] for terminal in terminals} for nt in grammar.order
    }

    for nt in grammar.order:
        for prod in grammar.productions[nt]:
            prod_first = first_of_sequence(prod, grammar, first)
            for terminal in sorted(prod_first - {EPSILON}):
                table[nt].setdefault(terminal, []).append(prod)
            if EPSILON in prod_first:
                for terminal in sorted(follow[nt]):
                    table[nt].setdefault(terminal, []).append(prod)

    conflicts = []
    for nt in grammar.order:
        for terminal, entries in table[nt].items():
            if len(entries) > 1:
                conflicts.append((nt, terminal, entries))

    return table, conflicts


def tokenize_input(text: str) -> List[str]:
    return [part for part in text.strip().split() if part]


def parse_input(
    grammar: Grammar,
    parse_table: Dict[str, Dict[str, List[Production]]],
    input_text: str,
) -> Tuple[List[ParseStep], Optional[ParseTreeNode], bool]:
    tokens = tokenize_input(input_text) + [EOF_SYMBOL]
    root = ParseTreeNode(grammar.start_symbol)
    stack: List[Tuple[str, Optional[ParseTreeNode]]] = [(EOF_SYMBOL, None), (grammar.start_symbol, root)]
    steps: List[ParseStep] = []
    pointer = 0
    step_no = 1

    while stack:
        stack_symbols = [symbol for symbol, _ in reversed(stack)]
        remaining_input = tokens[pointer:]
        top, node = stack.pop()
        lookahead = tokens[pointer] if pointer < len(tokens) else EOF_SYMBOL

        if top == EOF_SYMBOL and lookahead == EOF_SYMBOL:
            steps.append(ParseStep(step_no, stack_symbols, remaining_input, "Accept", "ok"))
            return steps, root, True

        if top == EPSILON:
            steps.append(ParseStep(step_no, stack_symbols, remaining_input, "Apply epsilon", "ok"))
            step_no += 1
            continue

        if top not in grammar.nonterminals:
            if top == lookahead:
                steps.append(ParseStep(step_no, stack_symbols, remaining_input, f"Match {top}", "ok"))
                pointer += 1
                step_no += 1
                continue
            steps.append(
                ParseStep(step_no, stack_symbols, remaining_input, f"Error: expected {top}, found {lookahead}", "error")
            )
            return steps, root, False

        entries = parse_table.get(top, {}).get(lookahead, [])
        if len(entries) > 1:
            text = " / ".join(f"{top} -> {production_to_text(prod)}" for prod in entries)
            steps.append(ParseStep(step_no, stack_symbols, remaining_input, f"Conflict: {text}", "error"))
            return steps, root, False
        if not entries:
            steps.append(ParseStep(step_no, stack_symbols, remaining_input, f"Error: no rule for M[{top}, {lookahead}]", "error"))
            return steps, root, False

        production = entries[0]
        action = f"{top} -> {production_to_text(production)}"
        children = [ParseTreeNode(symbol) for symbol in production]
        if node is not None:
            node.children.extend(children)
        for symbol, child in reversed(list(zip(production, children))):
            if symbol != EPSILON:
                stack.append((symbol, child))
        steps.append(ParseStep(step_no, stack_symbols, remaining_input, action, "ok"))
        step_no += 1

    steps.append(ParseStep(step_no, [], tokens[pointer:], "Error: stack ended before input", "error"))
    return steps, root, False


def analyze(grammar_text: str, input_text: str) -> AnalysisResult:
    diagnostics: List[str] = []
    original = parse_grammar(grammar_text)
    no_left_recursion, lr_steps = remove_left_recursion(original)
    factored, lf_steps = left_factor(no_left_recursion)
    first = compute_first(factored)
    follow = compute_follow(factored, first)
    parse_table, conflicts = build_parse_table(factored, first, follow)
    parse_steps, parse_tree, parse_success = parse_input(factored, parse_table, input_text)

    if conflicts:
        diagnostics.append(f"{len(conflicts)} LL(1) conflict(s) detected in the parsing table.")
    if not parse_success:
        diagnostics.append("The input string was not accepted by the transformed grammar.")
    if parse_success and not conflicts:
        diagnostics.append("The grammar parsed the input successfully with no LL(1) conflicts.")

    return AnalysisResult(
        original=original,
        no_left_recursion=no_left_recursion,
        factored=factored,
        transformations=lr_steps + lf_steps,
        first=first,
        follow=follow,
        parse_table=parse_table,
        conflicts=conflicts,
        parse_steps=parse_steps,
        parse_tree=parse_tree,
        parse_success=parse_success,
        diagnostics=diagnostics,
    )
