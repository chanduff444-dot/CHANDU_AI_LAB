"""
Chandu AI Lab — Formally Verified Benchmark Turing Machine Presets
==================================================================
Includes deterministic (DTM), nondeterministic (NTM), and multi-tape (2-Tape)
machines ready for research demonstrations and complexity experiments.
"""

from __future__ import annotations

from typing import Dict

from core.turing_engine import TuringMachine


def build_presets() -> Dict[str, TuringMachine]:
    presets: Dict[str, TuringMachine] = {}

    # ------------------------------------------------------------------
    # 1. DTM: Binary Increment (1011 -> 1100)
    # ------------------------------------------------------------------
    presets["DTM: Binary Increment (x + 1)"] = TuringMachine(
        name="Binary Increment (x + 1)",
        description="Moves to the rightmost bit and propagates a binary carry leftward. Example: 1011 → 1100.",
        machine_type="DTM",
        num_tapes=1,
        states=["q_right", "q_carry", "q_accept", "q_reject"],
        input_alphabet=["0", "1"],
        tape_alphabet=["0", "1", "_"],
        blank="_",
        start_state="q_right",
        accept_state="q_accept",
        reject_state="q_reject",
        default_input="1011",
        transitions={
            ("q_right", "0"): ("q_right", "0", "R"),
            ("q_right", "1"): ("q_right", "1", "R"),
            ("q_right", "_"): ("q_carry", "_", "L"),
            ("q_carry", "1"): ("q_carry", "0", "L"),
            ("q_carry", "0"): ("q_accept", "1", "S"),
            ("q_carry", "_"): ("q_accept", "1", "S"),
        },
    )

    # ------------------------------------------------------------------
    # 2. DTM: 1-Tape Palindrome Checker over {a, b} (O(n^2) steps)
    # ------------------------------------------------------------------
    presets["DTM: Palindrome Checker (1-Tape)"] = TuringMachine(
        name="Palindrome Checker (1-Tape)",
        description="Accepts strings over {a, b} that read the same forward and backward by crossing off outer matching symbols in O(n²) steps.",
        machine_type="DTM",
        num_tapes=1,
        states=["q0", "q_ra", "q_rb", "q_ca", "q_cb", "q_back", "q_accept", "q_reject"],
        input_alphabet=["a", "b"],
        tape_alphabet=["a", "b", "_"],
        blank="_",
        start_state="q0",
        accept_state="q_accept",
        reject_state="q_reject",
        default_input="abba",
        transitions={
            # Pick leftmost symbol and cross it out with blank
            ("q0", "a"): ("q_ra", "_", "R"),
            ("q0", "b"): ("q_rb", "_", "R"),
            ("q0", "_"): ("q_accept", "_", "S"),
            # Scan right to end remembering 'a'
            ("q_ra", "a"): ("q_ra", "a", "R"),
            ("q_ra", "b"): ("q_ra", "b", "R"),
            ("q_ra", "_"): ("q_ca", "_", "L"),
            # Scan right to end remembering 'b'
            ("q_rb", "a"): ("q_rb", "a", "R"),
            ("q_rb", "b"): ("q_rb", "b", "R"),
            ("q_rb", "_"): ("q_cb", "_", "L"),
            # Verify rightmost symbol matches 'a' (or blank if odd length)
            ("q_ca", "a"): ("q_back", "_", "L"),
            ("q_ca", "_"): ("q_accept", "_", "S"),
            ("q_ca", "b"): ("q_reject", "b", "S"),
            # Verify rightmost symbol matches 'b' (or blank if odd length)
            ("q_cb", "b"): ("q_back", "_", "L"),
            ("q_cb", "_"): ("q_accept", "_", "S"),
            ("q_cb", "a"): ("q_reject", "a", "S"),
            # Return left to first unmarked symbol
            ("q_back", "a"): ("q_back", "a", "L"),
            ("q_back", "b"): ("q_back", "b", "L"),
            ("q_back", "_"): ("q0", "_", "R"),
        },
    )

    # ------------------------------------------------------------------
    # 3. DTM: Balanced Language 0^n 1^n
    # ------------------------------------------------------------------
    presets["DTM: Balanced 0ⁿ1ⁿ Recognizer"] = TuringMachine(
        name="Balanced 0ⁿ1ⁿ Recognizer",
        description="Accepts strings of the form 0ⁿ1ⁿ (n ≥ 1) by pairing each unmarked 0 with an unmarked 1 using X and Y markers.",
        machine_type="DTM",
        num_tapes=1,
        states=["q0", "q1", "q2", "q3", "q_accept", "q_reject"],
        input_alphabet=["0", "1"],
        tape_alphabet=["0", "1", "X", "Y", "_"],
        blank="_",
        start_state="q0",
        accept_state="q_accept",
        reject_state="q_reject",
        default_input="0011",
        transitions={
            ("q0", "0"): ("q1", "X", "R"),
            ("q0", "Y"): ("q3", "Y", "R"),
            ("q0", "1"): ("q_reject", "1", "S"),
            ("q0", "_"): ("q_reject", "_", "S"),
            ("q1", "0"): ("q1", "0", "R"),
            ("q1", "Y"): ("q1", "Y", "R"),
            ("q1", "1"): ("q2", "Y", "L"),
            ("q1", "_"): ("q_reject", "_", "S"),
            ("q2", "0"): ("q2", "0", "L"),
            ("q2", "Y"): ("q2", "Y", "L"),
            ("q2", "X"): ("q0", "X", "R"),
            ("q3", "Y"): ("q3", "Y", "R"),
            ("q3", "_"): ("q_accept", "_", "S"),
            ("q3", "0"): ("q_reject", "0", "S"),
            ("q3", "1"): ("q_reject", "1", "S"),
        },
    )

    # ------------------------------------------------------------------
    # 4. DTM: Infinite Loop / Cycle Detector Demo
    # ------------------------------------------------------------------
    presets["DTM: Infinite Loop (Cycle Detector Demo)"] = TuringMachine(
        name="Infinite Loop Demo",
        description="Oscillates between q0 and q1 over a '0' and '1' so the Configuration Graph formally detects an exact repeated configuration cycle.",
        machine_type="DTM",
        num_tapes=1,
        states=["q0", "q1", "q_accept", "q_reject"],
        input_alphabet=["0", "1"],
        tape_alphabet=["0", "1", "_"],
        blank="_",
        start_state="q0",
        accept_state="q_accept",
        reject_state="q_reject",
        default_input="01",
        transitions={
            ("q0", "0"): ("q1", "0", "R"),
            ("q1", "1"): ("q0", "1", "L"),
            ("q0", "1"): ("q_accept", "1", "S"),
            ("q0", "_"): ("q_reject", "_", "S"),
        },
    )

    # ------------------------------------------------------------------
    # 5. NTM: Nondeterministic Substring '101' Finder (Computation Tree)
    # ------------------------------------------------------------------
    presets["NTM: Substring '101' Recognizer"] = TuringMachine(
        name="NTM: Substring '101' Recognizer",
        description="Nondeterministically branches on every '1': one branch keeps scanning, while another guesses that '101' starts right here.",
        machine_type="NTM",
        num_tapes=1,
        states=["q0", "q1", "q2", "q_accept", "q_reject"],
        input_alphabet=["0", "1"],
        tape_alphabet=["0", "1", "_"],
        blank="_",
        start_state="q0",
        accept_state="q_accept",
        reject_state="q_reject",
        default_input="1101",
        transitions={
            ("q0", "0"): [("q0", "0", "R")],
            # Nondeterministic branch! Keep scanning OR guess start of '101'
            ("q0", "1"): [("q0", "1", "R"), ("q1", "1", "R")],
            ("q0", "_"): [("q_reject", "_", "S")],
            ("q1", "0"): [("q2", "0", "R")],
            ("q1", "1"): [("q_reject", "1", "S")],
            ("q1", "_"): [("q_reject", "_", "S")],
            ("q2", "1"): [("q_accept", "1", "S")],
            ("q2", "0"): [("q_reject", "0", "S")],
            ("q2", "_"): [("q_reject", "_", "S")],
        },
    )

    # ------------------------------------------------------------------
    # 6. MULTI-TAPE (2-Tape): Linear-Time Palindrome Checker (O(n) steps!)
    # ------------------------------------------------------------------
    presets["2-Tape TM: Palindrome Checker (O(n))"] = TuringMachine(
        name="2-Tape Palindrome Checker (O(n))",
        description="Copies Tape 1 onto Tape 2, rewinds Tape 1, then compares Tape 1 (left→right) against Tape 2 (right→left) in linear O(n) steps!",
        machine_type="MULTI_TAPE",
        num_tapes=2,
        states=["q_copy", "q_rewind", "q_cmp", "q_accept", "q_reject"],
        input_alphabet=["a", "b"],
        tape_alphabet=["a", "b", "_"],
        blank="_",
        start_state="q_copy",
        accept_state="q_accept",
        reject_state="q_reject",
        default_input="abba",
        transitions={
            # Phase 1: Copy Tape 1 -> Tape 2 moving both heads right
            ("q_copy", ("a", "_")): ("q_copy", ("a", "a"), ("R", "R")),
            ("q_copy", ("b", "_")): ("q_copy", ("b", "b"), ("R", "R")),
            ("q_copy", ("_", "_")): ("q_rewind", ("_", "_"), ("L", "L")),
            # Phase 2: Rewind Tape 1 to start while Tape 2 stays on last symbol
            ("q_rewind", ("a", "a")): ("q_rewind", ("a", "a"), ("L", "S")),
            ("q_rewind", ("a", "b")): ("q_rewind", ("a", "b"), ("L", "S")),
            ("q_rewind", ("b", "a")): ("q_rewind", ("b", "a"), ("L", "S")),
            ("q_rewind", ("b", "b")): ("q_rewind", ("b", "b"), ("L", "S")),
            ("q_rewind", ("_", "a")): ("q_cmp", ("_", "a"), ("R", "S")),
            ("q_rewind", ("_", "b")): ("q_cmp", ("_", "b"), ("R", "S")),
            ("q_rewind", ("_", "_")): ("q_accept", ("_", "_"), ("S", "S")),
            # Phase 3: Compare Tape 1 (L->R) with Tape 2 (R->L)
            ("q_cmp", ("a", "a")): ("q_cmp", ("a", "a"), ("R", "L")),
            ("q_cmp", ("b", "b")): ("q_cmp", ("b", "b"), ("R", "L")),
            ("q_cmp", ("_", "_")): ("q_accept", ("_", "_"), ("S", "S")),
            ("q_cmp", ("a", "b")): ("q_reject", ("a", "b"), ("S", "S")),
            ("q_cmp", ("b", "a")): ("q_reject", ("b", "a"), ("S", "S")),
        },
    )

    return presets
