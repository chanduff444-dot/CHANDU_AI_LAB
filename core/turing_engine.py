"""
Chandu AI Lab — Formal Turing Machine Computational-Model Engine
================================================================
Formally implements:
  M = (Q, Sigma, Gamma, delta, q0, q_accept, q_reject)

Supports three computational models:
  1. DTM        — Single-Tape Deterministic Turing Machine
  2. NTM        — Nondeterministic Turing Machine (BFS Computation Tree + Accepting Path)
  3. MULTI_TAPE — k-Tape Deterministic Turing Machine (synchronized k tapes & heads)

Includes:
  - Full Configuration snapshots C_i = (tapes, heads, state) + compact notation (e.g. 1011q1_)
  - Formal Trace Validator verifying every transition C_i |-_M C_{i+1} obeys delta
  - Configuration Graph construction & exact Cycle (Infinite Loop) Detection
  - Research Complexity Analytics (steps, tape space over time, state/rule frequencies, branching)
"""

from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class TuringMachine:
    name: str
    description: str
    machine_type: str  # "DTM" | "NTM" | "MULTI_TAPE"
    states: List[str]
    input_alphabet: List[str]
    tape_alphabet: List[str]
    blank: str
    start_state: str
    accept_state: str
    reject_state: str
    # Transitions:
    #   DTM:        (state, read_sym) -> (next_state, write_sym, move)
    #   NTM:        (state, read_sym) -> [(next_state, write_sym, move), ...]
    #   MULTI_TAPE: (state, (r1, ..., rk)) -> (next_state, (w1, ..., wk), (m1, ..., mk))
    transitions: Dict[Any, Any]
    num_tapes: int = 1
    default_input: str = ""

    def to_dict(self) -> Dict[str, Any]:
        rules = []
        for k, v in self.transitions.items():
            if self.machine_type == "DTM":
                st, r = k
                ns, w, m = v
                rules.append({"state": st, "read": r, "next_state": ns, "write": w, "move": m})
            elif self.machine_type == "NTM":
                st, r = k
                for ns, w, m in v:
                    rules.append({"state": st, "read": r, "next_state": ns, "write": w, "move": m})
            else:
                st, reads = k
                ns, writes, moves = v
                rules.append({
                    "state": st,
                    "read": list(reads),
                    "next_state": ns,
                    "write": list(writes),
                    "move": list(moves),
                })
        return {
            "name": self.name,
            "description": self.description,
            "machine_type": self.machine_type,
            "num_tapes": self.num_tapes,
            "states": self.states,
            "input_alphabet": self.input_alphabet,
            "tape_alphabet": self.tape_alphabet,
            "blank": self.blank,
            "start_state": self.start_state,
            "accept_state": self.accept_state,
            "reject_state": self.reject_state,
            "default_input": self.default_input,
            "transitions": rules,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TuringMachine":
        mtype = str(data.get("machine_type", "DTM")).upper()
        num_tapes = int(data.get("num_tapes", 1) or 1)
        transitions: Dict[Any, Any] = {}
        for r in data.get("transitions", []):
            st = str(r["state"])
            ns = str(r["next_state"])
            if mtype == "DTM":
                transitions[(st, str(r["read"]))] = (ns, str(r["write"]), str(r["move"]).upper())
            elif mtype == "NTM":
                key = (st, str(r["read"]))
                transitions.setdefault(key, []).append((ns, str(r["write"]), str(r["move"]).upper()))
            else:
                reads = tuple(str(x) for x in r["read"])
                writes = tuple(str(x) for x in r["write"])
                moves = tuple(str(x).upper() for x in r["move"])
                transitions[(st, reads)] = (ns, writes, moves)
        return cls(
            name=str(data.get("name", "Custom TM")),
            description=str(data.get("description", "")),
            machine_type=mtype,
            num_tapes=num_tapes,
            states=[str(s) for s in data.get("states", [])],
            input_alphabet=[str(s) for s in data.get("input_alphabet", [])],
            tape_alphabet=[str(s) for s in data.get("tape_alphabet", [])],
            blank=str(data.get("blank", "_")),
            start_state=str(data.get("start_state", "q0")),
            accept_state=str(data.get("accept_state", "q_accept")),
            reject_state=str(data.get("reject_state", "q_reject")),
            default_input=str(data.get("default_input", "")),
            transitions=transitions,
        )


def _tape_to_window(tape: Dict[int, str], head: int, blank: str) -> Tuple[int, int, List[str]]:
    keys = list(tape.keys()) + [head]
    lo = min(keys)
    hi = max(keys)
    # Trim outer blanks while keeping head visible
    while lo < head and tape.get(lo, blank) == blank:
        lo += 1
    while hi > head and tape.get(hi, blank) == blank:
        hi -= 1
    cells = [tape.get(i, blank) for i in range(lo, hi + 1)]
    return lo, hi, cells


def format_configuration_string(
    tapes: List[Dict[int, str]],
    heads: List[int],
    state: str,
    blank: str,
) -> str:
    """Compact formal configuration notation: e.g. 10q111_ (state immediately before symbol under head)."""
    parts = []
    for tape, head in zip(tapes, heads):
        lo, hi, cells = _tape_to_window(tape, head, blank)
        rel_head = head - lo
        left_s = "".join(cells[:rel_head])
        right_s = "".join(cells[rel_head:]) or blank
        parts.append(f"{left_s}[{state}]{right_s}")
    return "  |  ".join(parts)


def canonical_config_key(
    tapes: List[Dict[int, str]],
    heads: List[int],
    state: str,
    blank: str,
) -> Tuple[Any, ...]:
    """Canonical hashable representation for exact cycle/loop detection."""
    tape_sigs = []
    for tape, head in zip(tapes, heads):
        non_blank = tuple(sorted((pos, sym) for pos, sym in tape.items() if sym != blank))
        tape_sigs.append((head, non_blank))
    return (state, tuple(tape_sigs))


def _move_head(pos: int, direction: str) -> int:
    d = direction.upper()
    if d == "R":
        return pos + 1
    if d == "L":
        return pos - 1
    return pos  # "S" (Stay)


def _make_initial_tapes(input_str: str, num_tapes: int, blank: str) -> Tuple[List[Dict[int, str]], List[int]]:
    tapes: List[Dict[int, str]] = []
    for t in range(num_tapes):
        if t == 0 and input_str:
            tapes.append({i: ch for i, ch in enumerate(input_str)})
        else:
            tapes.append({0: blank})
    heads = [0 for _ in range(num_tapes)]
    return tapes, heads


# ---------------------------------------------------------------------------
# 1. Deterministic & Multi-Tape Execution Engine
# ---------------------------------------------------------------------------
def run_deterministic(
    tm: TuringMachine,
    input_str: str,
    max_steps: int = 250,
) -> Dict[str, Any]:
    """
    Execute a DTM (1-tape) or MULTI_TAPE (k-tape) machine step-by-step, recording every
    full configuration C_0 .. C_n, configuration graph edges, cycle detection, and analytics.
    """
    tapes, heads = _make_initial_tapes(input_str, tm.num_tapes, tm.blank)
    state = tm.start_state

    visited_cells: List[set] = [{0} | set(t.keys()) for t in tapes]
    initial_input_positions = set(range(len(input_str)))
    written_positions: List[set] = [set() for _ in range(tm.num_tapes)]

    history: List[Dict[str, Any]] = []
    seen_configs: Dict[Tuple[Any, ...], int] = {}
    config_nodes: List[Dict[str, Any]] = []
    config_edges: List[Dict[str, Any]] = []

    def _snapshot(
        step: int,
        applied_rule: Optional[str] = None,
        read_syms: Optional[List[str]] = None,
        written_syms: Optional[List[str]] = None,
        moves: Optional[List[str]] = None,
        status: str = "RUNNING",
    ) -> Dict[str, Any]:
        tape_copies = [dict(t) for t in tapes]
        head_copies = list(heads)
        formal = format_configuration_string(tape_copies, head_copies, state, tm.blank)
        space_used = sum(len(s) for s in visited_cells)
        return {
            "step": step,
            "state": state,
            "tapes": tape_copies,
            "heads": head_copies,
            "formal": formal,
            "applied_rule": applied_rule,
            "read": read_syms,
            "written": written_syms,
            "moves": moves,
            "space_used": space_used,
            "written_positions": [set(wp) for wp in written_positions],
            "initial_input_len": len(input_str),
            "status": status,
        }

    status = "ACCEPT" if state == tm.accept_state else ("REJECT" if state == tm.reject_state else "RUNNING")
    c0 = _snapshot(0, status=status)
    history.append(c0)

    k0 = canonical_config_key(tapes, heads, state, tm.blank)
    seen_configs[k0] = 0
    config_nodes.append({"id": 0, "formal": c0["formal"], "state": state, "status": status})

    loop_detected = False
    cycle_info: Optional[Dict[str, int]] = None
    rejection_reason = ""
    rule_usage: Counter = Counter()
    state_usage: Counter = Counter({state: 1})

    for step in range(1, max_steps + 1):
        if state == tm.accept_state:
            status = "ACCEPT"
            break
        if state == tm.reject_state:
            status = "REJECT"
            break

        prev_node_id = seen_configs[canonical_config_key(tapes, heads, state, tm.blank)]

        if tm.machine_type == "DTM":
            r_sym = tapes[0].get(heads[0], tm.blank)
            rule = tm.transitions.get((state, r_sym))
            if rule is None:
                status = "REJECT"
                rejection_reason = f"No transition defined for δ({state}, '{r_sym}')."
                state = tm.reject_state
                snap = _snapshot(step, applied_rule=f"MISSING δ({state}, {r_sym})", read_syms=[r_sym], status="REJECT")
                history.append(snap)
                state_usage[state] += 1
                new_nid = len(config_nodes)
                config_nodes.append({"id": new_nid, "formal": snap["formal"], "state": state, "status": "REJECT"})
                config_edges.append({"from": prev_node_id, "to": new_nid, "label": f"missing({r_sym})", "is_cycle": False})
                break

            next_state, w_sym, move = rule
            rule_label = f"δ({state}, {r_sym}) → ({next_state}, {w_sym}, {move})"
            rule_usage[rule_label] += 1

            tapes[0][heads[0]] = w_sym
            if w_sym != r_sym or heads[0] not in initial_input_positions:
                written_positions[0].add(heads[0])
            heads[0] = _move_head(heads[0], move)
            visited_cells[0].add(heads[0])
            state = next_state
            read_list, write_list, move_list = [r_sym], [w_sym], [move]
        else:
            reads = tuple(tapes[i].get(heads[i], tm.blank) for i in range(tm.num_tapes))
            rule = tm.transitions.get((state, reads))
            if rule is None:
                status = "REJECT"
                rejection_reason = f"No transition defined for δ({state}, {reads})."
                state = tm.reject_state
                snap = _snapshot(step, applied_rule=f"MISSING δ({state}, {reads})", read_syms=list(reads), status="REJECT")
                history.append(snap)
                state_usage[state] += 1
                new_nid = len(config_nodes)
                config_nodes.append({"id": new_nid, "formal": snap["formal"], "state": state, "status": "REJECT"})
                config_edges.append({"from": prev_node_id, "to": new_nid, "label": "missing", "is_cycle": False})
                break

            next_state, writes, moves = rule
            rule_label = f"δ({state}, {','.join(reads)}) → ({next_state}, {','.join(writes)}, {','.join(moves)})"
            rule_usage[rule_label] += 1

            for i in range(tm.num_tapes):
                if writes[i] != reads[i]:
                    written_positions[i].add(heads[i])
                tapes[i][heads[i]] = writes[i]
                heads[i] = _move_head(heads[i], moves[i])
                visited_cells[i].add(heads[i])
            state = next_state
            read_list, write_list, move_list = list(reads), list(writes), list(moves)

        state_usage[state] += 1
        step_status = "ACCEPT" if state == tm.accept_state else ("REJECT" if state == tm.reject_state else "RUNNING")
        ckey = canonical_config_key(tapes, heads, state, tm.blank)

        if ckey in seen_configs and step_status == "RUNNING":
            loop_detected = True
            target_nid = seen_configs[ckey]
            cycle_info = {"from_step": step, "revisits_step": target_nid}
            snap = _snapshot(step, applied_rule=rule_label, read_syms=read_list, written_syms=write_list, moves=move_list, status="LOOP")
            history.append(snap)
            config_edges.append({"from": prev_node_id, "to": target_nid, "label": rule_label, "is_cycle": True})
            status = "LOOP"
            break

        snap = _snapshot(step, applied_rule=rule_label, read_syms=read_list, written_syms=write_list, moves=move_list, status=step_status)
        history.append(snap)

        new_nid = len(config_nodes)
        seen_configs[ckey] = new_nid
        config_nodes.append({"id": new_nid, "formal": snap["formal"], "state": state, "status": step_status})
        config_edges.append({"from": prev_node_id, "to": new_nid, "label": rule_label, "is_cycle": False})

        if step_status in ("ACCEPT", "REJECT"):
            status = step_status
            break
    else:
        if status == "RUNNING":
            status = "STEP_LIMIT"

    # Extract final output tape string (non-blank content of Tape 0)
    final_tape0 = history[-1]["tapes"][0]
    lo, hi, cells = _tape_to_window(final_tape0, history[-1]["heads"][0], tm.blank)
    output_str = "".join(c for c in cells if c != tm.blank)

    validation = validate_deterministic_trace(tm, history)

    return {
        "machine_type": tm.machine_type,
        "status": status,
        "steps": len(history) - 1,
        "output": output_str,
        "history": history,
        "loop_detected": loop_detected,
        "cycle_info": cycle_info,
        "rejection_reason": rejection_reason,
        "config_graph": {"nodes": config_nodes, "edges": config_edges},
        "state_usage": dict(state_usage),
        "rule_usage": dict(rule_usage),
        "max_space": max(h["space_used"] for h in history),
        "space_curve": [h["space_used"] for h in history],
        "trace_valid": validation["valid"],
        "trace_errors": validation["errors"],
    }


def validate_deterministic_trace(tm: TuringMachine, history: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Formal Trace Validator (Validation Experiment #2):
    Independently verifies that every consecutive configuration pair C_i |-_M C_{i+1}
    legally follows the transition function delta.
    """
    errors: List[str] = []
    if not history:
        return {"valid": False, "errors": ["Empty computation history."]}

    for i in range(len(history) - 1):
        cur = history[i]
        nxt = history[i + 1]
        if cur["state"] in (tm.accept_state, tm.reject_state):
            errors.append(f"Step {i}: machine continued after halting in {cur['state']}.")
            continue

        if tm.machine_type == "DTM":
            r_sym = cur["tapes"][0].get(cur["heads"][0], tm.blank)
            rule = tm.transitions.get((cur["state"], r_sym))
            if rule is None:
                if nxt["state"] != tm.reject_state:
                    errors.append(f"Step {i + 1}: missing rule should transition to {tm.reject_state}.")
                continue
            exp_state, exp_write, exp_move = rule
            if nxt["state"] != exp_state:
                errors.append(f"Step {i + 1}: expected state {exp_state}, got {nxt['state']}.")
            if nxt["tapes"][0].get(cur["heads"][0], tm.blank) != exp_write:
                errors.append(f"Step {i + 1}: expected write '{exp_write}' at head {cur['heads'][0]}.")
            if nxt["heads"][0] != _move_head(cur["heads"][0], exp_move):
                errors.append(f"Step {i + 1}: invalid head move '{exp_move}'.")
        else:
            reads = tuple(cur["tapes"][t].get(cur["heads"][t], tm.blank) for t in range(tm.num_tapes))
            rule = tm.transitions.get((cur["state"], reads))
            if rule is None:
                if nxt["state"] != tm.reject_state:
                    errors.append(f"Step {i + 1}: missing multi-tape rule should reject.")
                continue
            exp_state, exp_writes, exp_moves = rule
            if nxt["state"] != exp_state:
                errors.append(f"Step {i + 1}: expected state {exp_state}, got {nxt['state']}.")
            for t in range(tm.num_tapes):
                if nxt["tapes"][t].get(cur["heads"][t], tm.blank) != exp_writes[t]:
                    errors.append(f"Step {i + 1} tape {t + 1}: expected write '{exp_writes[t]}'.")
                if nxt["heads"][t] != _move_head(cur["heads"][t], exp_moves[t]):
                    errors.append(f"Step {i + 1} tape {t + 1}: invalid move '{exp_moves[t]}'.")

    return {"valid": len(errors) == 0, "errors": errors}


# ---------------------------------------------------------------------------
# 2. Nondeterministic Turing Machine (NTM) BFS Computation Tree Engine
# ---------------------------------------------------------------------------
def run_nondeterministic(
    tm: TuringMachine,
    input_str: str,
    max_depth: int = 20,
    max_nodes: int = 220,
) -> Dict[str, Any]:
    """
    Explore a Nondeterministic Turing Machine using Breadth-First Search (BFS) so the
    shortest accepting path is always found if one exists within (max_depth, max_nodes).
    """
    tapes0, heads0 = _make_initial_tapes(input_str, 1, tm.blank)
    root_formal = format_configuration_string(tapes0, heads0, tm.start_state, tm.blank)

    nodes: List[Dict[str, Any]] = [
        {
            "id": 0,
            "parent": None,
            "depth": 0,
            "state": tm.start_state,
            "tapes": tapes0,
            "heads": heads0,
            "formal": root_formal,
            "applied_rule": None,
            "status": "ACCEPT" if tm.start_state == tm.accept_state else "RUNNING",
        }
    ]
    edges: List[Dict[str, Any]] = []
    queue: deque = deque([0])

    accepting_node_id: Optional[int] = 0 if tm.start_state == tm.accept_state else None
    max_branching = 0
    depth_reached = 0
    cutoff_hit = False
    state_usage: Counter = Counter({tm.start_state: 1})
    rule_usage: Counter = Counter()

    while queue:
        nid = queue.popleft()
        node = nodes[nid]
        depth_reached = max(depth_reached, node["depth"])

        if node["status"] in ("ACCEPT", "REJECT"):
            continue
        if node["depth"] >= max_depth:
            node["status"] = "CUTOFF"
            cutoff_hit = True
            continue

        r_sym = node["tapes"][0].get(node["heads"][0], tm.blank)
        options = tm.transitions.get((node["state"], r_sym), [])
        if not options:
            node["status"] = "REJECT"
            continue

        max_branching = max(max_branching, len(options))
        for next_state, w_sym, move in options:
            if len(nodes) >= max_nodes:
                cutoff_hit = True
                break

            new_tape = dict(node["tapes"][0])
            new_tape[node["heads"][0]] = w_sym
            new_head = _move_head(node["heads"][0], move)
            rule_lbl = f"δ({node['state']}, {r_sym}) → ({next_state}, {w_sym}, {move})"
            rule_usage[rule_lbl] += 1
            state_usage[next_state] += 1

            c_status = "ACCEPT" if next_state == tm.accept_state else ("REJECT" if next_state == tm.reject_state else "RUNNING")
            cid = len(nodes)
            child = {
                "id": cid,
                "parent": nid,
                "depth": node["depth"] + 1,
                "state": next_state,
                "tapes": [new_tape],
                "heads": [new_head],
                "formal": format_configuration_string([new_tape], [new_head], next_state, tm.blank),
                "applied_rule": rule_lbl,
                "status": c_status,
            }
            nodes.append(child)
            edges.append({"from": nid, "to": cid, "label": f"{r_sym}/{w_sym},{move}"})

            if c_status == "ACCEPT" and accepting_node_id is None:
                accepting_node_id = cid
            elif c_status == "RUNNING":
                queue.append(cid)

    # Extract accepting path (or deepest path if rejected) for synchronized playback!
    accepting_path_ids: List[int] = []
    if accepting_node_id is not None:
        cur = accepting_node_id
        while cur is not None:
            accepting_path_ids.append(cur)
            cur = nodes[cur]["parent"]
        accepting_path_ids.reverse()
        overall_status = "ACCEPT"
    else:
        overall_status = "CUTOFF" if cutoff_hit else "REJECT"
        # Pick deepest leaf for inspection
        deepest = max(nodes, key=lambda n: n["depth"])
        cur = deepest["id"]
        while cur is not None:
            accepting_path_ids.append(cur)
            cur = nodes[cur]["parent"]
        accepting_path_ids.reverse()

    # Build linear history along the highlighted path so the 4-view UI works seamlessly
    history = []
    for step_idx, pid in enumerate(accepting_path_ids):
        nd = nodes[pid]
        history.append({
            "step": step_idx,
            "state": nd["state"],
            "tapes": nd["tapes"],
            "heads": nd["heads"],
            "formal": nd["formal"],
            "applied_rule": nd["applied_rule"],
            "space_used": len(nd["tapes"][0]),
            "written_positions": [set()],
            "initial_input_len": len(input_str),
            "status": nd["status"],
        })

    return {
        "machine_type": "NTM",
        "status": overall_status,
        "steps": len(history) - 1,
        "history": history,
        "tree": {"nodes": nodes, "edges": edges},
        "accepting_path_ids": accepting_path_ids,
        "total_nodes": len(nodes),
        "max_branching_factor": max_branching,
        "depth_reached": depth_reached,
        "cutoff_hit": cutoff_hit,
        "state_usage": dict(state_usage),
        "rule_usage": dict(rule_usage),
        "max_space": max(h["space_used"] for h in history),
        "space_curve": [h["space_used"] for h in history],
        "loop_detected": False,
        "trace_valid": True,
        "trace_errors": [],
    }
