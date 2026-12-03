"""
Chandu AI Lab — Compiler & Automata Workbench Engine
====================================================
Formally implements core Theory of Computation & Compiler Front-End algorithms:
  1. Regex -> epsilon-NFA (Thompson's Construction)
           -> DFA (Subset Construction)
           -> Minimized DFA (Partition Refinement)
           + Step-by-step DFA simulation
  2. Pushdown Automaton (PDA) simulator with BFS search & full LIFO Stack snapshots
  3. Context-Free Grammar (CFG) Leftmost Derivation, Parse Tree builder, and FIRST/FOLLOW sets
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Any, Dict, FrozenSet, List, Optional, Set, Tuple

EPS = "ε"


# ===========================================================================
# 1. REGEX -> e-NFA (THOMPSON) -> DFA (SUBSET) -> MINIMIZED DFA
# ===========================================================================
def _insert_concat(regex: str) -> str:
    """Insert explicit '.' concatenation operator into a regular expression."""
    out: List[str] = []
    ops_unary = {"*", "+", "?"}
    for i, ch in enumerate(regex):
        if ch.isspace():
            continue
        if out:
            prev = out[-1]
            if (prev not in {"(", "|", "."}) and (ch not in {")", "|", "."} | ops_unary):
                out.append(".")
        out.append(ch)
    return "".join(out)


def _to_postfix(regex: str) -> str:
    """Shunting-Yard infix-to-postfix for regex operators (*, +, ?, ., |)."""
    prec = {"|": 1, ".": 2, "*": 3, "+": 3, "?": 3}
    expanded = _insert_concat(regex)
    output: List[str] = []
    stack: List[str] = []

    for ch in expanded:
        if ch == "(":
            stack.append(ch)
        elif ch == ")":
            while stack and stack[-1] != "(":
                output.append(stack.pop())
            if not stack:
                raise ValueError("Mismatched closing parenthesis ')' in regex.")
            stack.pop()
        elif ch in prec:
            while stack and stack[-1] != "(" and prec.get(stack[-1], 0) >= prec[ch]:
                output.append(stack.pop())
            stack.append(ch)
        else:
            output.append(ch)

    while stack:
        top = stack.pop()
        if top == "(":
            raise ValueError("Mismatched opening parenthesis '(' in regex.")
        output.append(top)

    if not output:
        raise ValueError("Empty regular expression.")
    return "".join(output)


def regex_to_nfa(regex: str) -> Dict[str, Any]:
    """Thompson's Construction: compile regex into a formal epsilon-NFA."""
    postfix = _to_postfix(regex)
    next_id = 0

    def new_state() -> str:
        nonlocal next_id
        s = f"q{next_id}"
        next_id += 1
        return s

    transitions: Dict[str, Dict[str, Set[str]]] = {}
    alphabet: Set[str] = set()

    def add_edge(u: str, sym: str, v: str) -> None:
        transitions.setdefault(u, {}).setdefault(sym, set()).add(v)
        if sym != EPS:
            alphabet.add(sym)

    frag_stack: List[Tuple[str, str]] = []
    for ch in postfix:
        if ch == ".":
            if len(frag_stack) < 2:
                raise ValueError("Invalid concatenation in regex.")
            s2, e2 = frag_stack.pop()
            s1, e1 = frag_stack.pop()
            add_edge(e1, EPS, s2)
            frag_stack.append((s1, e2))
        elif ch == "|":
            if len(frag_stack) < 2:
                raise ValueError("Invalid union '|' in regex.")
            s2, e2 = frag_stack.pop()
            s1, e1 = frag_stack.pop()
            ns, ne = new_state(), new_state()
            add_edge(ns, EPS, s1)
            add_edge(ns, EPS, s2)
            add_edge(e1, EPS, ne)
            add_edge(e2, EPS, ne)
            frag_stack.append((ns, ne))
        elif ch == "*":
            if not frag_stack:
                raise ValueError("Invalid '*' in regex.")
            s1, e1 = frag_stack.pop()
            ns, ne = new_state(), new_state()
            add_edge(ns, EPS, s1)
            add_edge(ns, EPS, ne)
            add_edge(e1, EPS, s1)
            add_edge(e1, EPS, ne)
            frag_stack.append((ns, ne))
        elif ch == "+":
            if not frag_stack:
                raise ValueError("Invalid '+' in regex.")
            s1, e1 = frag_stack.pop()
            ns, ne = new_state(), new_state()
            add_edge(ns, EPS, s1)
            add_edge(e1, EPS, s1)
            add_edge(e1, EPS, ne)
            frag_stack.append((ns, ne))
        elif ch == "?":
            if not frag_stack:
                raise ValueError("Invalid '?' in regex.")
            s1, e1 = frag_stack.pop()
            ns, ne = new_state(), new_state()
            add_edge(ns, EPS, s1)
            add_edge(ns, EPS, ne)
            add_edge(e1, EPS, ne)
            frag_stack.append((ns, ne))
        else:
            ns, ne = new_state(), new_state()
            add_edge(ns, ch, ne)
            frag_stack.append((ns, ne))

    if len(frag_stack) != 1:
        raise ValueError("Malformed regular expression.")
    start, accept = frag_stack[0]
    states = [f"q{i}" for i in range(next_id)]
    return {
        "kind": "ε-NFA",
        "states": states,
        "alphabet": sorted(alphabet),
        "start": start,
        "accept": {accept},
        "transitions": transitions,
    }


def _epsilon_closure(states_set: Set[str], transitions: Dict[str, Dict[str, Set[str]]]) -> FrozenSet[str]:
    closure = set(states_set)
    stack = list(states_set)
    while stack:
        u = stack.pop()
        for v in transitions.get(u, {}).get(EPS, set()):
            if v not in closure:
                closure.add(v)
                stack.append(v)
    return frozenset(closure)


def nfa_to_dfa(nfa: Dict[str, Any]) -> Dict[str, Any]:
    """Subset Construction: convert an epsilon-NFA into an equivalent DFA."""
    alphabet = nfa["alphabet"]
    trans = nfa["transitions"]
    nfa_accept = nfa["accept"]

    start_set = _epsilon_closure({nfa["start"]}, trans)
    subset_to_name: Dict[FrozenSet[str], str] = {start_set: "D0"}
    queue: deque = deque([start_set])

    dfa_trans: Dict[str, Dict[str, str]] = {}
    dfa_accept: Set[str] = set()
    subset_labels: Dict[str, str] = {"D0": "{" + ",".join(sorted(start_set)) + "}"}

    while queue:
        cur_set = queue.popleft()
        cur_name = subset_to_name[cur_set]
        if cur_set & nfa_accept:
            dfa_accept.add(cur_name)
        dfa_trans[cur_name] = {}

        for sym in alphabet:
            move_set: Set[str] = set()
            for u in cur_set:
                move_set |= trans.get(u, {}).get(sym, set())
            if not move_set:
                continue
            target_set = _epsilon_closure(move_set, trans)
            if target_set not in subset_to_name:
                new_name = f"D{len(subset_to_name)}"
                subset_to_name[target_set] = new_name
                subset_labels[new_name] = "{" + ",".join(sorted(target_set)) + "}"
                queue.append(target_set)
            dfa_trans[cur_name][sym] = subset_to_name[target_set]

    return {
        "kind": "DFA",
        "states": list(subset_to_name.values()),
        "alphabet": alphabet,
        "start": "D0",
        "accept": dfa_accept,
        "transitions": dfa_trans,
        "subset_labels": subset_labels,
    }


def minimize_dfa(dfa: Dict[str, Any]) -> Dict[str, Any]:
    """Partition Refinement (Hopcroft-style) DFA Minimization."""
    states = list(dfa["states"])
    alphabet = list(dfa["alphabet"])
    trans = dfa["transitions"]
    accept = set(dfa["accept"])
    non_accept = set(states) - accept

    # Add explicit dead state if any transitions are missing for exact partitioning
    dead = "__DEAD__"
    full_trans: Dict[str, Dict[str, str]] = {}
    needs_dead = False
    for s in states:
        full_trans[s] = {}
        for a in alphabet:
            nxt = trans.get(s, {}).get(a)
            if nxt is None:
                full_trans[s][a] = dead
                needs_dead = True
            else:
                full_trans[s][a] = nxt
    if needs_dead:
        full_trans[dead] = {a: dead for a in alphabet}
        non_accept.add(dead)

    partitions: List[Set[str]] = [p for p in (accept, non_accept) if p]

    changed = True
    while changed:
        changed = False
        state_to_group = {s: idx for idx, grp in enumerate(partitions) for s in grp}
        new_parts: List[Set[str]] = []
        for grp in partitions:
            buckets: Dict[Tuple[int, ...], Set[str]] = {}
            for s in grp:
                sig = tuple(state_to_group[full_trans[s][a]] for a in alphabet)
                buckets.setdefault(sig, set()).add(s)
            if len(buckets) > 1:
                changed = True
            new_parts.extend(buckets.values())
        partitions = new_parts

    # Drop dead-only partition and name states cleanly M0..Mk (M0 = start)
    live_parts = [p - {dead} for p in partitions if (p - {dead})]
    start_idx = next(i for i, p in enumerate(live_parts) if dfa["start"] in p)
    live_parts.insert(0, live_parts.pop(start_idx))

    old_to_new: Dict[str, str] = {}
    merged_labels: Dict[str, str] = {}
    for idx, grp in enumerate(live_parts):
        mname = f"M{idx}"
        merged_labels[mname] = "{" + ",".join(sorted(grp)) + "}"
        for s in grp:
            old_to_new[s] = mname

    min_trans: Dict[str, Dict[str, str]] = {}
    min_accept: Set[str] = set()
    for idx, grp in enumerate(live_parts):
        mname = f"M{idx}"
        rep = next(iter(grp))
        if rep in accept:
            min_accept.add(mname)
        min_trans[mname] = {}
        for a in alphabet:
            dst = trans.get(rep, {}).get(a)
            if dst in old_to_new:
                min_trans[mname][a] = old_to_new[dst]

    return {
        "kind": "Minimized DFA",
        "states": [f"M{i}" for i in range(len(live_parts))],
        "alphabet": alphabet,
        "start": "M0",
        "accept": min_accept,
        "transitions": min_trans,
        "merged_labels": merged_labels,
    }


def simulate_dfa(dfa: Dict[str, Any], text: str) -> Dict[str, Any]:
    """Run a test string step-by-step on a DFA or Minimized DFA."""
    cur = dfa["start"]
    trace = [{"step": 0, "state": cur, "symbol": "—", "remaining": text, "status": "START"}]
    for idx, ch in enumerate(text, 1):
        nxt = dfa["transitions"].get(cur, {}).get(ch)
        if nxt is None:
            trace.append({
                "step": idx,
                "state": "DEAD",
                "symbol": ch,
                "remaining": text[idx:],
                "status": "REJECT (No transition)",
            })
            return {"accepted": False, "trace": trace, "visited_states": [t["state"] for t in trace]}
        cur = nxt
        trace.append({
            "step": idx,
            "state": cur,
            "symbol": ch,
            "remaining": text[idx:],
            "status": "RUNNING",
        })
    accepted = cur in dfa["accept"]
    trace[-1]["status"] = "ACCEPT" if accepted else "REJECT"
    return {"accepted": accepted, "trace": trace, "visited_states": [t["state"] for t in trace]}


# ===========================================================================
# 2. PUSHDOWN AUTOMATON (PDA) WITH ANIMATED LIFO STACK
# ===========================================================================
@dataclass
class PDA:
    name: str
    description: str
    states: List[str]
    input_alphabet: List[str]
    stack_alphabet: List[str]
    start_state: str
    start_stack: str
    accept_states: Set[str]
    # (state, input_sym_or_EPS, stack_top) -> [(next_state, push_string_top_first_or_EPS)]
    transitions: Dict[Tuple[str, str, str], List[Tuple[str, str]]]
    default_input: str


def build_pda_presets() -> Dict[str, PDA]:
    return {
        "PDA: aⁿbⁿ Recognizer": PDA(
            name="aⁿbⁿ Recognizer",
            description="Pushes 'A' for every 'a' read, then pops 'A' for every 'b' read. Accepts when input ends and stack returns to Z₀.",
            states=["q0", "q1", "q_acc"],
            input_alphabet=["a", "b"],
            stack_alphabet=["Z", "A"],
            start_state="q0",
            start_stack="Z",
            accept_states={"q_acc"},
            default_input="aabb",
            transitions={
                ("q0", "a", "Z"): [("q0", "AZ")],
                ("q0", "a", "A"): [("q0", "AA")],
                ("q0", "b", "A"): [("q1", EPS)],
                ("q1", "b", "A"): [("q1", EPS)],
                ("q1", EPS, "Z"): [("q_acc", "Z")],
            },
        ),
        "PDA: Balanced Parentheses": PDA(
            name="Balanced Parentheses",
            description="Pushes '(' onto the stack and pops on matching ')'. Accepts any well-formed nested parenthesis string.",
            states=["q0", "q_acc"],
            input_alphabet=["(", ")"],
            stack_alphabet=["Z", "("],
            start_state="q0",
            start_stack="Z",
            accept_states={"q_acc"},
            default_input="(()())",
            transitions={
                ("q0", "(", "Z"): [("q0", "(Z")],
                ("q0", "(", "("): [("q0", "((")],
                ("q0", ")", "("): [("q0", EPS)],
                ("q0", EPS, "Z"): [("q_acc", "Z")],
            },
        ),
        "PDA: Even Palindrome wwᴿ (Nondeterministic)": PDA(
            name="Even Palindrome wwᴿ",
            description="Nondeterministically guesses the midpoint of the string: pushes the first half onto the stack, then pops & matches the reversed second half.",
            states=["q_push", "q_pop", "q_acc"],
            input_alphabet=["a", "b"],
            stack_alphabet=["Z", "a", "b"],
            start_state="q_push",
            start_stack="Z",
            accept_states={"q_acc"},
            default_input="abba",
            transitions={
                ("q_push", "a", "Z"): [("q_push", "aZ")],
                ("q_push", "b", "Z"): [("q_push", "bZ")],
                ("q_push", "a", "a"): [("q_push", "aa"), ("q_pop", EPS)],
                ("q_push", "a", "b"): [("q_push", "ab")],
                ("q_push", "b", "a"): [("q_push", "ba")],
                ("q_push", "b", "b"): [("q_push", "bb"), ("q_pop", EPS)],
                ("q_push", EPS, "Z"): [("q_acc", "Z")],
                ("q_pop", "a", "a"): [("q_pop", EPS)],
                ("q_pop", "b", "b"): [("q_pop", EPS)],
                ("q_pop", EPS, "Z"): [("q_acc", "Z")],
            },
        ),
    }


def run_pda(pda: PDA, input_str: str, max_nodes: int = 400) -> Dict[str, Any]:
    """BFS PDA execution returning the shortest accepting stack trace (or deepest rejected trace)."""
    # Config: (state, pos, stack_tuple_top_at_0)
    start_cfg = (pda.start_state, 0, (pda.start_stack,))
    nodes = [{
        "id": 0,
        "parent": None,
        "state": pda.start_state,
        "pos": 0,
        "stack": [pda.start_stack],
        "rule": "Initial Configuration",
    }]
    visited = {start_cfg}
    q = deque([0])
    acc_id: Optional[int] = 0 if (pda.start_state in pda.accept_states and len(input_str) == 0) else None

    while q and acc_id is None and len(nodes) < max_nodes:
        nid = q.popleft()
        nd = nodes[nid]
        if not nd["stack"]:
            continue
        top = nd["stack"][0]
        rest_stack = nd["stack"][1:]
        pos = nd["pos"]

        candidates: List[Tuple[str, str, int, str]] = []
        # 1. Consuming input symbol
        if pos < len(input_str):
            ch = input_str[pos]
            for ns, push_s in pda.transitions.get((nd["state"], ch, top), []):
                candidates.append((ns, push_s, pos + 1, f"δ({nd['state']}, {ch}, {top}) → ({ns}, {push_s})"))
        # 2. Epsilon transition
        for ns, push_s in pda.transitions.get((nd["state"], EPS, top), []):
            candidates.append((ns, push_s, pos, f"δ({nd['state']}, ε, {top}) → ({ns}, {push_s})"))

        for ns, push_s, npos, rule_lbl in candidates:
            pushed = [] if push_s == EPS else list(push_s)
            nstack = pushed + rest_stack
            cfg = (ns, npos, tuple(nstack))
            if cfg in visited:
                continue
            visited.add(cfg)
            cid = len(nodes)
            nodes.append({
                "id": cid,
                "parent": nid,
                "state": ns,
                "pos": npos,
                "stack": nstack,
                "rule": rule_lbl,
            })
            if ns in pda.accept_states and npos == len(input_str):
                acc_id = cid
                break
            q.append(cid)

    target_id = acc_id if acc_id is not None else max(nodes, key=lambda n: n["pos"])["id"]
    path = []
    cur = target_id
    while cur is not None:
        path.append(nodes[cur])
        cur = nodes[cur]["parent"]
    path.reverse()

    history = []
    for step_i, nd in enumerate(path):
        is_last = step_i == len(path) - 1
        st_lbl = ("ACCEPT" if acc_id is not None else "REJECT") if is_last else "RUNNING"
        history.append({
            "step": step_i,
            "state": nd["state"],
            "consumed": input_str[: nd["pos"]],
            "remaining": input_str[nd["pos"] :],
            "stack": nd["stack"],
            "rule": nd["rule"],
            "status": st_lbl,
        })

    return {
        "accepted": acc_id is not None,
        "status": "ACCEPT" if acc_id is not None else "REJECT",
        "steps": len(history) - 1,
        "explored_configs": len(nodes),
        "history": history,
    }


# ===========================================================================
# 3. CONTEXT-FREE GRAMMAR (CFG): FIRST/FOLLOW SETS + PARSE TREE
# ===========================================================================
CFG_PRESETS: Dict[str, Dict[str, str]] = {
    "Arithmetic Expressions (E -> E+T | T)": {
        "grammar": "E -> T E'\nE' -> + T E' | ε\nT -> F T'\nT' -> * F T' | ε\nF -> ( E ) | id",
        "start": "E",
        "input": "id + id * id",
    },
    "Balanced Parentheses": {
        "grammar": "S -> ( S ) S | ε",
        "start": "S",
        "input": "( ( ) ) ( )",
    },
    "Language aⁿbⁿ": {
        "grammar": "S -> a S b | a b",
        "start": "S",
        "input": "a a b b",
    },
}


def parse_cfg_text(grammar_text: str) -> Tuple[Dict[str, List[List[str]]], List[str], List[str]]:
    """Parse BNF-style grammar lines (`A -> alpha | beta`) into productions, nonterminals, terminals."""
    prods: Dict[str, List[List[str]]] = {}
    order_nt: List[str] = []
    for raw in grammar_text.splitlines():
        line = raw.strip()
        if not line or "->" not in line:
            continue
        lhs, rhs = line.split("->", 1)
        lhs = lhs.strip()
        if lhs not in prods:
            prods[lhs] = []
            order_nt.append(lhs)
        for alt in rhs.split("|"):
            toks = alt.strip().split()
            if not toks or toks == ["eps"] or toks == [EPS]:
                prods[lhs].append([EPS])
            else:
                prods[lhs].append(toks)

    nt_set = set(prods.keys())
    terminals: List[str] = []
    for alts in prods.values():
        for alt in alts:
            for sym in alt:
                if sym != EPS and sym not in nt_set and sym not in terminals:
                    terminals.append(sym)
    return prods, order_nt, terminals


def compute_first_follow(
    prods: Dict[str, List[List[str]]],
    start_symbol: str,
) -> Tuple[Dict[str, Set[str]], Dict[str, Set[str]]]:
    """Compute exact Compiler Front-End FIRST(X) and FOLLOW(X) sets."""
    nonterminals = set(prods.keys())
    first: Dict[str, Set[str]] = {nt: set() for nt in nonterminals}
    follow: Dict[str, Set[str]] = {nt: set() for nt in nonterminals}
    if start_symbol in follow:
        follow[start_symbol].add("$")

    def first_of_seq(seq: List[str]) -> Set[str]:
        res: Set[str] = set()
        for sym in seq:
            if sym == EPS:
                res.add(EPS)
                return res
            if sym not in nonterminals:
                res.add(sym)
                return res
            res |= first[sym] - {EPS}
            if EPS not in first[sym]:
                return res
        res.add(EPS)
        return res

    # Fixed-point FIRST
    changed = True
    while changed:
        changed = False
        for lhs, alts in prods.items():
            for alt in alts:
                before = len(first[lhs])
                first[lhs] |= first_of_seq(alt)
                if len(first[lhs]) > before:
                    changed = True

    # Fixed-point FOLLOW
    changed = True
    while changed:
        changed = False
        for lhs, alts in prods.items():
            for alt in alts:
                for i, sym in enumerate(alt):
                    if sym not in nonterminals:
                        continue
                    beta = alt[i + 1 :]
                    f_beta = first_of_seq(beta) if beta else {EPS}
                    before = len(follow[sym])
                    follow[sym] |= f_beta - {EPS}
                    if EPS in f_beta:
                        follow[sym] |= follow[lhs]
                    if len(follow[sym]) > before:
                        changed = True

    return first, follow


def parse_cfg_tree(
    prods: Dict[str, List[List[str]]],
    start_symbol: str,
    tokens: List[str],
    max_depth: int = 18,
) -> Optional[Tuple[Dict[str, Any], List[str]]]:
    """
    Top-down memoized recursive-descent CFG parser that returns:
      (parse_tree_dict, leftmost_derivation_steps)
    Works cleanly for LL(1) and general non-left-recursive grammars!
    """
    nonterminals = set(prods.keys())

    def _match_symbol(sym: str, pos: int, depth: int) -> List[Tuple[int, Dict[str, Any], List[str]]]:
        if depth > max_depth:
            return []
        if sym == EPS:
            return [(pos, {"label": EPS, "children": []}, [])]
        if sym not in nonterminals:
            if pos < len(tokens) and tokens[pos] == sym:
                return [(pos + 1, {"label": sym, "children": []}, [])]
            return []

        results = []
        for alt in prods.get(sym, []):
            rule_str = f"{sym} → {' '.join(alt)}"
            seq_matches = _match_seq(alt, pos, depth + 1)
            for end_pos, child_nodes, child_rules in seq_matches:
                results.append((end_pos, {"label": sym, "children": child_nodes}, [rule_str] + child_rules))
                if len(results) >= 4:
                    return results
        return results

    def _match_seq(seq: List[str], pos: int, depth: int) -> List[Tuple[int, List[Dict[str, Any]], List[str]]]:
        if not seq:
            return [(pos, [], [])]
        first_sym, rest = seq[0], seq[1:]
        out = []
        for mid_pos, node, r1 in _match_symbol(first_sym, pos, depth):
            for end_pos, rest_nodes, r2 in _match_seq(rest, mid_pos, depth):
                out.append((end_pos, [node] + rest_nodes, r1 + r2))
                if len(out) >= 4:
                    return out
        return out

    for end_pos, tree, rules in _match_symbol(start_symbol, 0, 0):
        if end_pos == len(tokens):
            return tree, rules
    return None
