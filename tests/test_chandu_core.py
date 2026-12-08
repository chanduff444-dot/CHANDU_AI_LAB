"""Automated unit tests for Chandu AI Lab core modules."""

import io
import os
import py_compile
import tempfile
import time
import unittest
import wave

from pathlib import Path

import numpy as np

from core.automata_engine import (
    CFG_PRESETS,
    build_pda_presets,
    compute_first_follow,
    minimize_dfa,
    nfa_to_dfa,
    parse_cfg_text,
    parse_cfg_tree,
    regex_to_nfa,
    run_pda,
    simulate_dfa,
)
from core.olap_warehouse import OLAPCube, log_feature_access, run_etl
from core.ops_hub import AIOperationsHub, get_system_telemetry
from core.game_lab_engine import (
    COMPONENT_DEFAULTS,
    UndoRedoStack,
    add_component,
    apply_behavior_preset,
    create_prefab,
    delete_project,
    detect_missing_assets,
    duplicate_project,
    get_active_scene,
    import_asset,
    instantiate_prefab,
    load_project,
    parse_obj_mesh,
    rename_project,
    save_project,
    update_prefab_and_sync_instances,
    validate_events,
)
from core.game_lab_runtime import build_engine_html, export_playable_html
from core.game_lab_templates import TEMPLATE_CATALOG, build_template_project
from core.pdf_report import build_experiments_pdf
from core.storytelling_stage import build_storytelling_html
from core.turing_engine import TuringMachine, run_deterministic, run_nondeterministic
from core.turing_presets import build_presets
from core.video_audio import build_srt_from_timeline, generate_tts_voiceover
from core.video_engine import check_ffmpeg, render_mp4_video
from core.video_fx import export_mp4_to_gif, load_video_project, save_video_project
from core.video_project import render_timeline_project
from core.voice_engine import _decode_wav_bytes, _resample_linear


class TestChanduCore(unittest.TestCase):
    def test_syntax_all_updated_modules(self):
        files = [
            "lab_app.py",
            "style.py",
            "neocortex_page.py",
            "core/automata_engine.py",
            "core/compute_engine.py",
            "core/game_lab_3d_runtime.py",
            "core/game_lab_engine.py",
            "core/game_lab_runtime.py",
            "core/game_lab_templates.py",
            "core/olap_warehouse.py",
            "core/ops_hub.py",
            "core/pdf_report.py",
            "core/storytelling_stage.py",
            "core/turing_engine.py",
            "core/turing_presets.py",
            "core/video_audio.py",
            "core/video_engine.py",
            "core/video_fx.py",
            "core/video_project.py",
            "core/voice_engine.py",
            "pages/automata_workbench.py",
            "pages/brain.py",
            "pages/builder.py",
            "pages/experiments.py",
            "pages/game_lab_engine.py",
            "pages/home.py",
            "pages/olap_warehouse.py",
            "pages/ops_hub.py",
            "pages/turing_lab.py",
            "pages/video_studio.py",
            "desktop/routers_modules.py",
            "desktop/server.py",
            "desktop_app.py",
        ]
        for path in files:
            py_compile.compile(path, doraise=True)

    def test_pdf_report_generation(self):
        exps = [
            {"name": "OLAP-Test", "model": "mistral", "dataset": "logs", "accuracy": 0.945, "loss": 0.12, "notes": "Fast run"},
            {"name": "DQN-Snake", "model": "dqn", "dataset": "snake", "accuracy": 0.88, "loss": 0.25, "notes": "200 episodes"},
        ]
        pdf_bytes = build_experiments_pdf(exps, analysis_text="Strong convergence observed.")
        self.assertTrue(pdf_bytes.startswith(b"%PDF-1.4"))
        self.assertIn(b"%%EOF", pdf_bytes)
        self.assertGreater(len(pdf_bytes), 400)

    def test_voice_wav_decode_and_resample(self):
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(8000)
            samples = (np.sin(np.linspace(0, 10, 800)) * 16000).astype(np.int16)
            wf.writeframes(samples.tobytes())
        audio, sr = _decode_wav_bytes(buf.getvalue())
        self.assertEqual(sr, 8000)
        self.assertEqual(len(audio), 800)
        resampled = _resample_linear(audio, sr, 16000)
        self.assertEqual(len(resampled), 1600)

    def test_olap_warehouse_and_operations(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test_olap.db")
            res1 = run_etl(db_path=db_path)
            res2 = run_etl(db_path=db_path)
            self.assertEqual(res2["newly_loaded"], 0)
            cube = OLAPCube.from_warehouse(db_path=db_path, auto_etl=False)
            if not cube.is_empty:
                ru = cube.rollup(["feature_category"], "Access Count")
                self.assertFalse(ru.empty)
                pv = cube.pivot("feature_name", "memory_layer", "Access Count")
                self.assertFalse(pv.empty)
                grid = cube.build_3d_cube_grid("feature_name", "memory_layer", "month_label")
                self.assertIn("cells", grid)

    def test_video_mp4_rendering(self):
        if not check_ffmpeg():
            self.skipTest("ffmpeg not installed")
        scenes = [
            {"tag": "INTRO", "title": "Chandu Video Test", "body": "Testing real local H.264 MP4 generation."},
            {"tag": "DONE", "title": "Verified", "body": "Rendered with PIL + NumPy + FFmpeg."},
        ]
        meta = render_mp4_video(
            scenes=scenes,
            title="unit-test-video",
            resolution=(640, 360),
            fps=12,
            seconds_per_scene=1.0,
        )
        out_path = Path(meta["path"])
        try:
            self.assertTrue(out_path.exists())
            header = out_path.read_bytes()[:32]
            self.assertIn(b"ftyp", header)
            self.assertGreater(meta["size_kb"], 5.0)
        finally:
            out_path.unlink(missing_ok=True)
            out_path.with_suffix(".json").unlink(missing_ok=True)

    def test_nle_timeline_xfade_and_color_grading(self):
        if not check_ffmpeg():
            self.skipTest("ffmpeg not installed")
        clips = [
            {
                "id": "c1",
                "type": "motion_scene",
                "label": "Intro",
                "tag": "INTRO",
                "title": "CK Lab NLE",
                "body": "Testing multi-clip xfade transitions.",
                "theme": "Chandu Gold Dark",
                "duration": 1.2,
                "transition": "Crossfade",
                "transition_dur": 0.4,
            },
            {
                "id": "c2",
                "type": "motion_scene",
                "label": "Outro",
                "tag": "OUTRO",
                "title": "Color Graded",
                "body": "Chandu Gold LUT + Vignette verified.",
                "theme": "Cyber Neon",
                "duration": 1.2,
                "transition": "None (Hard Cut)",
                "transition_dur": 0.4,
            },
        ]
        meta = render_timeline_project(
            clips=clips,
            title="nle-phase1-test",
            resolution=(640, 360),
            fps=12,
            color_grade={"preset": "Chandu Gold", "brightness": 0.02, "contrast": 1.05, "saturation": 1.1, "vignette": True},
        )
        out_path = Path(meta["path"])
        try:
            self.assertTrue(out_path.exists())
            self.assertIn(b"ftyp", out_path.read_bytes()[:32])
            self.assertGreater(meta["duration_sec"], 1.5)
        finally:
            out_path.unlink(missing_ok=True)
            out_path.with_suffix(".json").unlink(missing_ok=True)

    def test_video_phase2_tts_and_caption_burnin(self):
        if not check_ffmpeg():
            self.skipTest("ffmpeg not installed")
        vo_path = None
        if os.name == "nt":
            vo_path, vo_dur = generate_tts_voiceover("Welcome to Chandu AI Lab Video Studio.", engine="Windows Offline TTS")
            self.assertTrue(os.path.exists(vo_path))
            self.assertGreater(vo_dur, 0.3)

        clips = [
            {
                "id": "p2c1",
                "type": "motion_scene",
                "label": "Voiceover Scene",
                "tag": "PHASE 2",
                "title": "Voiceover + Captions",
                "body": "Testing offline TTS and burned-in Reels captions.",
                "narration": "Welcome to Chandu AI Lab Video Studio.",
                "voiceover_path": vo_path,
                "theme": "Chandu Gold Dark",
                "duration": 2.0,
                "transition": "None (Hard Cut)",
                "transition_dur": 0.4,
            }
        ]
        srt = build_srt_from_timeline(clips)
        self.assertIn("00:00:00,000 -->", srt)
        self.assertIn("Welcome to Chandu AI Lab Video Studio.", srt)

        meta = render_timeline_project(
            clips=clips,
            title="nle-phase2-test",
            resolution=(640, 360),
            fps=12,
            srt_content=srt,
            caption_style="Reels Gold Bold",
        )
        out_path = Path(meta["path"])
        try:
            self.assertTrue(out_path.exists())
            self.assertIn(b"ftyp", out_path.read_bytes()[:32])
        finally:
            out_path.unlink(missing_ok=True)
            out_path.with_suffix(".json").unlink(missing_ok=True)
            if vo_path and os.path.exists(vo_path):
                os.remove(vo_path)

    def test_video_phase3_and_4_procedural_overlays_project_and_gif(self):
        if not check_ffmpeg():
            self.skipTest("ffmpeg not installed")
        clips = [
            {
                "id": "p3c1",
                "type": "code_typing",
                "label": "Code Demo",
                "window_title": "olap.py",
                "code": "cube = OLAPCube.from_warehouse()\nprint(cube.pivot('feature_name', 'memory_layer'))",
                "duration": 1.2,
                "transition": "Crossfade",
                "transition_dur": 0.3,
            },
            {
                "id": "p3c2",
                "type": "metric_chart",
                "label": "Metrics",
                "title": "CK Lab Usage",
                "metrics": "Brain:117, OLAP:64, Video:31",
                "duration": 1.2,
                "transition": "None (Hard Cut)",
                "transition_dur": 0.3,
            },
        ]
        proj_path = save_video_project("unit-test-proj", {"timeline": clips})
        loaded = load_video_project(str(proj_path))
        self.assertEqual(len(loaded["timeline"]), 2)

        meta = render_timeline_project(
            clips=loaded["timeline"],
            title="nle-phase34-test",
            resolution=(640, 360),
            fps=12,
            overlays={"lower_third_name": "Chandu", "lower_third_sub": "CK Lab Creator", "lower_third_duration": 2.0},
        )
        out_path = Path(meta["path"])
        gif_path = None
        try:
            self.assertTrue(out_path.exists())
            self.assertIn(b"ftyp", out_path.read_bytes()[:32])
            gif_path = export_mp4_to_gif(str(out_path), fps=8, width=320)
            self.assertTrue(gif_path.exists())
            self.assertTrue(gif_path.read_bytes().startswith(b"GIF89a"))
        finally:
            out_path.unlink(missing_ok=True)
            out_path.with_suffix(".json").unlink(missing_ok=True)
            if gif_path:
                gif_path.unlink(missing_ok=True)
            proj_path.unlink(missing_ok=True)

    def test_video_phase5_karaoke_ass_and_pip(self):
        if not check_ffmpeg():
            self.skipTest("ffmpeg not installed")
        # Create a tiny secondary clip for PiP
        pip_meta = render_mp4_video(
            scenes=[{"tag": "PIP", "title": "PiP Cam", "body": "Overlay demo"}],
            title="pip-src-test",
            resolution=(320, 180),
            fps=12,
            seconds_per_scene=1.0,
        )
        pip_src = Path(pip_meta["path"])
        clips = [
            {
                "id": "p5c1",
                "type": "motion_scene",
                "label": "Karaoke Scene",
                "tag": "PHASE 5",
                "title": "Word-by-Word Karaoke",
                "body": "Chandu AI Lab highlights every spoken word in gold.",
                "narration": "Chandu AI Lab highlights every spoken word in gold.",
                "theme": "Chandu Gold Dark",
                "duration": 1.6,
                "transition": "None (Hard Cut)",
                "transition_dur": 0.3,
            }
        ]
        meta = render_timeline_project(
            clips=clips,
            title="nle-phase5-test",
            resolution=(640, 360),
            fps=12,
            karaoke_captions=True,
            pip_config={"secondary_path": str(pip_src), "layout": "Picture-in-Picture (Bottom-Right)", "pip_scale": 0.28},
        )
        out_path = Path(meta["path"])
        try:
            self.assertTrue(out_path.exists())
            self.assertIn(b"ftyp", out_path.read_bytes()[:32])
        finally:
            out_path.unlink(missing_ok=True)
            out_path.with_suffix(".json").unlink(missing_ok=True)
            pip_src.unlink(missing_ok=True)
            pip_src.with_suffix(".json").unlink(missing_ok=True)

    def test_turing_machine_validation_experiments(self):
        presets = build_presets()

        # 1. Correctness & Trace Validation: Binary Increment
        inc = presets["DTM: Binary Increment (x + 1)"]
        r_inc = run_deterministic(inc, "1011")
        self.assertEqual(r_inc["status"], "ACCEPT")
        self.assertEqual(r_inc["output"], "1100")
        self.assertTrue(r_inc["trace_valid"])

        r_inc2 = run_deterministic(inc, "111")
        self.assertEqual(r_inc2["status"], "ACCEPT")
        self.assertEqual(r_inc2["output"], "1000")

        # 2. Correctness: Balanced 0^n 1^n
        bal = presets["DTM: Balanced 0ⁿ1ⁿ Recognizer"]
        self.assertEqual(run_deterministic(bal, "0011")["status"], "ACCEPT")
        self.assertEqual(run_deterministic(bal, "001")["status"], "REJECT")

        # 3. Formal Loop / Cycle Detection
        loop_tm = presets["DTM: Infinite Loop (Cycle Detector Demo)"]
        r_loop = run_deterministic(loop_tm, "01", max_steps=50)
        self.assertEqual(r_loop["status"], "LOOP")
        self.assertTrue(r_loop["loop_detected"])
        self.assertTrue(r_loop["trace_valid"])

        # 4. Nondeterminism (NTM BFS Computation Tree)
        ntm = presets["NTM: Substring '101' Recognizer"]
        r_ntm_ok = run_nondeterministic(ntm, "1101")
        self.assertEqual(r_ntm_ok["status"], "ACCEPT")
        self.assertGreaterEqual(r_ntm_ok["max_branching_factor"], 2)
        r_ntm_no = run_nondeterministic(ntm, "1100")
        self.assertEqual(r_ntm_no["status"], "REJECT")

        # 5. Multi-Tape Equivalence & Empirical Speedup (O(n) vs O(n^2))
        pal1 = presets["DTM: Palindrome Checker (1-Tape)"]
        pal2 = presets["2-Tape TM: Palindrome Checker (O(n))"]
        w_long = "ababaababa"
        r1 = run_deterministic(pal1, w_long, max_steps=500)
        r2 = run_deterministic(pal2, w_long, max_steps=500)
        self.assertEqual(r1["status"], "ACCEPT")
        self.assertEqual(r2["status"], "ACCEPT")
        self.assertTrue(r1["trace_valid"])
        self.assertTrue(r2["trace_valid"])
        self.assertLess(r2["steps"], r1["steps"])
        self.assertEqual(run_deterministic(pal2, "abab")["status"], "REJECT")

        # 6. 7-Tuple JSON Round-trip
        rebuilt = TuringMachine.from_dict(inc.to_dict())
        self.assertEqual(run_deterministic(rebuilt, "1011")["output"], "1100")

    def test_compiler_and_automata_workbench(self):
        # 1. Regex -> NFA -> DFA -> Minimized DFA
        nfa = regex_to_nfa("(a|b)*abb")
        dfa = nfa_to_dfa(nfa)
        mdfa = minimize_dfa(dfa)
        self.assertLessEqual(len(mdfa["states"]), len(dfa["states"]))
        self.assertTrue(simulate_dfa(mdfa, "aabb")["accepted"])
        self.assertTrue(simulate_dfa(mdfa, "babb")["accepted"])
        self.assertFalse(simulate_dfa(mdfa, "aba")["accepted"])
        self.assertFalse(simulate_dfa(mdfa, "ab")["accepted"])

        # 2. Pushdown Automata (PDA)
        pdas = build_pda_presets()
        self.assertTrue(run_pda(pdas["PDA: aⁿbⁿ Recognizer"], "aabb")["accepted"])
        self.assertFalse(run_pda(pdas["PDA: aⁿbⁿ Recognizer"], "aab")["accepted"])
        self.assertTrue(run_pda(pdas["PDA: Balanced Parentheses"], "(()())")["accepted"])
        self.assertFalse(run_pda(pdas["PDA: Balanced Parentheses"], "(()")["accepted"])
        self.assertTrue(run_pda(pdas["PDA: Even Palindrome wwᴿ (Nondeterministic)"], "abba")["accepted"])

        # 3. CFG Parse Tree & FIRST/FOLLOW sets
        arith = CFG_PRESETS["Arithmetic Expressions (E -> E+T | T)"]
        prods, nts, _ = parse_cfg_text(arith["grammar"])
        first, follow = compute_first_follow(prods, arith["start"])
        self.assertEqual(first["E"], {"(", "id"})
        self.assertEqual(follow["E"], {"$", ")"})
        parsed = parse_cfg_tree(prods, arith["start"], arith["input"].split())
        self.assertIsNotNone(parsed)
        tree, deriv = parsed
        self.assertEqual(tree["label"], "E")
        self.assertGreater(len(deriv), 3)

    def test_ai_operations_hub_parallel_dag_and_persistence(self):
        tel = get_system_telemetry()
        self.assertGreaterEqual(tel["recommended_workers"], 1)

        with tempfile.TemporaryDirectory() as tmpdir:
            db_p = Path(tmpdir) / "test_ops.db"
            hub = AIOperationsHub(max_workers=4, db_path=db_p)
            hub.adaptive_mode = False

            # Stage 1: two real tasks in parallel
            t1 = hub.submit_task("Regex Compile", "automata_compile", {"regex": "(a|b)*abb", "test_str": "aabb"}, priority="HIGH")
            t2 = hub.submit_task("Turing Bench", "turing_benchmark", {"max_half_len": 4}, priority="HIGH")
            # Stage 2: depends on BOTH Stage 1 tasks
            t3 = hub.submit_task("System Audit", "system_audit", priority="NORMAL", depends_on=[t1.task_id, t2.task_id])

            deadline = time.time() + 10.0
            while time.time() < deadline:
                if all(hub.tasks[tid].status == "DONE" for tid in (t1.task_id, t2.task_id, t3.task_id)):
                    break
                time.sleep(0.05)

            self.assertEqual(hub.tasks[t1.task_id].status, "DONE")
            self.assertEqual(hub.tasks[t2.task_id].status, "DONE")
            self.assertEqual(hub.tasks[t3.task_id].status, "DONE")
            # Verify DAG ordering: t3 started after t1 & t2 finished
            self.assertGreaterEqual(hub.tasks[t3.task_id].started_at, hub.tasks[t1.task_id].finished_at - 0.05)
            self.assertGreaterEqual(hub.tasks[t3.task_id].started_at, hub.tasks[t2.task_id].finished_at - 0.05)
            self.assertTrue(hub.tasks[t1.task_id].result["accepted"])

            # Verify SQLite persistence across restart
            hub._pool.shutdown(wait=True)
            hub2 = AIOperationsHub(max_workers=2, db_path=db_p)
            self.assertIn(t3.task_id, hub2.tasks)
            self.assertEqual(hub2.tasks[t3.task_id].status, "DONE")
            hub2._pool.shutdown(wait=True)

    def test_storytelling_stage_html_builder(self):
        html = build_storytelling_html(
            {"csi": 8.42, "interactions": 19, "olap_facts": 144, "workers": 6, "cpu_pct": 14.5, "ram_free_gb": 12.1}
        )
        for label in ("Hybrid Brain", "Parallel DAG", "3D OLAP", "Turing Machine", "Video Studio"):
            self.assertIn(label, html)
        self.assertIn("8.42", html)
        self.assertIn("144", html)
        self.assertIn("14.5", html)
        self.assertNotIn("__LIVE_STATS_JSON__", html)

    def test_game_lab_engine_core_prefabs_events_assets_and_export(self):
        self.assertEqual(len(COMPONENT_DEFAULTS), 22)
        for tname in TEMPLATE_CATALOG:
            proj = build_template_project(tname, f"Test {tname}")
            self.assertGreaterEqual(len(proj["scenes"]), 1)
            sc = get_active_scene(proj)
            self.assertTrue(any(o["tag"] == "Player" for o in sc["objects"]))

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            proj = build_template_project("Skyline Platformer", "Skyline Unit Test")
            save_project(proj, root_dir=root)
            save_project(proj, root_dir=root, autosave=True)
            loaded = load_project(proj["slug"], root_dir=root, prefer_autosave=True)
            self.assertEqual(loaded["name"], "Skyline Unit Test")

            dup = duplicate_project(proj["slug"], "Skyline Clone", root_dir=root)
            self.assertEqual(dup["name"], "Skyline Clone")
            ren = rename_project(dup["slug"], "Skyline Renamed", root_dir=root)
            self.assertEqual(ren["name"], "Skyline Renamed")
            self.assertTrue(delete_project(ren["slug"], root_dir=root))

            # Components, Behavior Presets, Prefabs & Instance Sync
            sc = get_active_scene(loaded)
            player = next(o for o in sc["objects"] if o["tag"] == "Player")
            add_component(player, "ParticleEffect")
            self.assertIn("ParticleEffect", player["components"])
            apply_behavior_preset(player, "Player: Platformer + Double Jump")
            self.assertTrue(player["components"]["CharacterController"]["double_jump"])

            coin = next(o for o in sc["objects"] if o["tag"] == "Collectible")
            pf = create_prefab(loaded, coin, "Synced Coin")
            inst = instantiate_prefab(loaded, sc, pf["id"], x=777.0, y=333.0)
            synced_cnt = update_prefab_and_sync_instances(
                loaded,
                pf["id"],
                {"Collectible": {"score_value": 50}, "SpriteRenderer": {"color": "#2563eb"}},
            )
            self.assertGreaterEqual(synced_cnt, 2)
            self.assertEqual(inst["components"]["Collectible"]["score_value"], 50)
            self.assertEqual(inst["components"]["Transform"]["x"], 777.0)
            self.assertEqual(inst["components"]["Transform"]["y"], 333.0)

            # Event validation
            self.assertEqual(validate_events(sc), [])
            bad_sc = {"events": [{"id": "bad1", "name": "BadRule", "when": {"trigger": "bad"}, "if_cond": {}, "do": []}]}
            self.assertGreaterEqual(len(validate_events(bad_sc)), 2)

            # Assets & Missing Asset check + UndoRedoStack
            import_asset(loaded, "hero_sprite.png", b"\x89PNG\r\n\x1a\n" + b"0" * 32, root_dir=root)
            self.assertEqual(detect_missing_assets(loaded, root_dir=root), [])
            stack = UndoRedoStack()
            stack.push(loaded)
            loaded_copy = dict(loaded, name="Changed")
            restored = stack.undo(loaded_copy)
            self.assertEqual(restored["name"], "Skyline Unit Test")

            # HTML5 Editor & Standalone Export (2D + 3D)
            ed_html = build_engine_html(loaded, standalone=False)
            ex_html = export_playable_html(loaded)
            for out_html in (ed_html, ex_html):
                self.assertIn("Skyline Unit Test", out_html)
                self.assertNotIn("__PROJECT_JSON__", out_html)
                self.assertNotIn("__STANDALONE_FLAG__", out_html)
                self.assertIn("stepSimulation", out_html)

            # 3D Modelled Engine: Wavefront .OBJ Import + 3D Export Routing
            obj_bytes = (
                b"v -1 -1 -1\nv 1 -1 -1\nv 1 1 -1\nv -1 1 -1\n"
                b"f 1 2 3 4\n"
            )
            parsed_mesh = parse_obj_mesh(obj_bytes)
            self.assertEqual(parsed_mesh["vertex_count"], 4)
            self.assertEqual(parsed_mesh["face_count"], 2)

            proj3d = build_template_project("3D Cyber Parkour", "Parkour 3D Test")
            self.assertEqual(proj3d["mode"], "3D")
            asset3d = import_asset(proj3d, "wedge.obj", obj_bytes, root_dir=root)
            self.assertEqual(asset3d["category"], "model3d")
            self.assertEqual(asset3d["mesh_data"]["face_count"], 2)
            html3d = export_playable_html(proj3d)
            self.assertIn("Parkour 3D Test", html3d)
            self.assertIn("MESH_BUILDERS", html3d)
            self.assertIn("project3D", html3d)
            self.assertNotIn("__PROJECT_JSON__", html3d)

    def test_desktop_app_compute_engine_and_api(self):
        from core.compute_engine import ComputeManager, get_hardware_telemetry
        from desktop.server import (
            api_game_templates,
            api_list_files,
            api_sync_state,
            api_telemetry,
            index_page,
        )

        tel = get_hardware_telemetry()
        self.assertIn("cpu", tel)
        self.assertGreaterEqual(tel["cpu"]["cores"], 1)
        self.assertIn("gpu", tel)
        self.assertIn("ram", tel)

        with tempfile.TemporaryDirectory() as tmpdir:
            mgr = ComputeManager(jobs_path=Path(tmpdir) / "jobs.json")
            j1 = mgr.run_job_sync("matrix_gemm", {"size": 256, "iterations": 2, "workers": 2})
            self.assertEqual(j1["status"], "DONE")
            self.assertGreater(j1["result"]["gflops"], 0.0)

            j2 = mgr.run_job_sync("multicore_montecarlo", {"samples": 200000, "workers": 2})
            self.assertEqual(j2["status"], "DONE")
            self.assertGreater(j2["result"]["samples_per_sec"], 0)
            mgr._pool.shutdown(wait=True)

        self.assertIn("telemetry", api_telemetry())
        self.assertGreaterEqual(len(api_game_templates()["templates"]), 12)
        self.assertIn("entries", api_list_files())
        sync_st = api_sync_state()
        self.assertIn("olap_summary", sync_st)
        html = index_page().body.decode("utf-8")
        for section in ("Game Lab Editor", "Local AI Models", "Heavy Computation", "File &amp; Project Manager", "Offline &amp; Web Sync"):
            self.assertIn(section, html)

    def test_desktop_full_native_modules_api(self):
        from desktop.routers_modules import (
            api_automata_cfg,
            api_automata_pda,
            api_automata_presets,
            api_automata_regex,
            api_dashboard_csi,
            api_experiments_list,
            api_git_status,
            api_knowledge_stats,
            api_olap_cube,
            api_olap_sql,
            api_ops_status,
            api_rl_snake_demo,
            api_tools_python,
            api_turing_presets,
            api_turing_run,
            api_video_list,
            get_ops_hub,
        )
        from desktop.server import index_page, static_app_js

        html = index_page().body.decode("utf-8")
        js = static_app_js().body.decode("utf-8")
        for mod in ("Turing Machine Lab", "Automata Workbench", "OLAP 3D Warehouse", "AI Operations Hub", "Video Studio", "NN Visualiser", "Physics Sim Lab", "GitHub"):
            self.assertIn(mod, html)
        self.assertIn("drawOlap3DCube", js)
        self.assertIn("drawNeuralNet", js)

        self.assertGreaterEqual(len(api_turing_presets()["presets"]), 4)
        tm_res = api_turing_run({"preset": "DTM: Binary Increment (x + 1)", "input_str": "1011"})
        self.assertEqual(tm_res["status"], "ACCEPT")
        self.assertEqual(tm_res["output"], "1100")

        ap = api_automata_presets()
        self.assertGreaterEqual(len(ap["pda_presets"]), 2)
        self.assertTrue(api_automata_regex({"regex": "(a|b)*abb", "test_str": "aabb"})["accepted"])
        self.assertTrue(api_automata_pda({"preset": ap["pda_presets"][0], "test_str": "aabb"})["accepted"])
        self.assertTrue(api_automata_cfg({})["parsed"])

        olap = api_olap_cube()
        self.assertIn("summary", olap)
        sql_res = api_olap_sql({"sql": "SELECT COUNT(*) AS cnt FROM fact_feature_access"})
        self.assertEqual(sql_res["columns"], ["cnt"])

        self.assertIn("scores", api_dashboard_csi())
        self.assertIn("experiments", api_experiments_list())
        self.assertIn("tasks", api_ops_status())
        self.assertIn("local_chunks", api_knowledge_stats())
        self.assertIn("videos", api_video_list())
        self.assertIn("branch", api_git_status())

        py_out = api_tools_python({"code": "print('ck-ok')"})
        self.assertTrue(py_out["success"])
        self.assertIn("ck-ok", py_out["stdout"])

        rl_res = api_rl_snake_demo()
        self.assertGreater(len(rl_res["frames"]), 1)

        hub = get_ops_hub()
        hub._pool.shutdown(wait=True)

        # Verify background desktop server startup & HTTP telemetry readiness
        from desktop_app import _choose_available_port, _start_background_server, _wait_for_http_ready

        test_port = _choose_available_port("127.0.0.1", 18765)
        srv, th = _start_background_server("127.0.0.1", test_port)
        try:
            self.assertTrue(_wait_for_http_ready(f"http://127.0.0.1:{test_port}", timeout=10.0))
        finally:
            srv.should_exit = True
            th.join(timeout=3.0)


class ShowcaseModeTests(unittest.TestCase):
    def test_showcase_module_groups_and_route_guard(self):
        from core.runtime_mode import SHOWCASE_ALLOWED_PAGES, is_showcase_mode
        from pages.home import DESKTOP_EXCLUSIVE_MODULES, SHOWCASE_MODULE_GROUPS

        keys = [item[0] for grp in SHOWCASE_MODULE_GROUPS for item in grp["items"]]
        self.assertEqual(len(keys), 11)
        self.assertEqual(len(DESKTOP_EXCLUSIVE_MODULES), 9)
        for blocked in ("Tool System", "Brain", "Builder", "Knowledge", "GitHub", "AI File Assistant"):
            self.assertNotIn(blocked, keys)
            self.assertNotIn(blocked, SHOWCASE_ALLOWED_PAGES)
        self.assertIn("Home", SHOWCASE_ALLOWED_PAGES)
        self.assertTrue(is_showcase_mode())

    def test_pretrained_dqn_fallback_loads(self):
        import numpy as np
        from nn_visualiser import forward_pass, load_dqn_weights

        weights = load_dqn_weights(path=str(Path(self.id()).parent / "__missing_dqn__.npz"))
        self.assertIsNotNone(weights)
        for key in ("W1", "b1", "W2", "b2", "W3", "b3"):
            self.assertIn(key, weights)
            self.assertTrue(np.isfinite(weights[key]).all(), f"{key} contains non-finite values")
        acts = forward_pass(weights, [0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0])
        self.assertEqual(len(acts), 4)
        self.assertEqual(len(acts[-1]), 3)
        self.assertTrue(np.isfinite(acts[-1]).all())

    def test_physics_nlp_command_parser(self):
        from physics_page import parse_physics_command

        self.assertEqual(parse_physics_command("make it rain balls"), "rain")
        self.assertEqual(parse_physics_command("add 25 boxes"), "add 25 boxes")
        self.assertEqual(parse_physics_command("simulate zero gravity"), "zero gravity")
        self.assertEqual(parse_physics_command("show a pendulum"), "pendulum")
        self.assertEqual(parse_physics_command("make everything explode"), "explode")

    def test_ops_hub_blocks_shell_task_on_cloud(self):
        from unittest.mock import patch

        from core.ops_hub import AIOperationsHub

        with tempfile.TemporaryDirectory() as tmpdir:
            hub = AIOperationsHub(db_path=Path(tmpdir) / "ops_test.db", max_workers=2)
            try:
                with patch("core.ops_hub.is_cloud_environment", return_value=True):
                    with self.assertRaises(PermissionError):
                        hub.submit_task("Unsafe Shell", "shell_task", {"command": "echo hi"})
                    with self.assertRaises(PermissionError):
                        hub.submit_task("Cloud Ollama", "ollama_infer", {"model": "mistral", "prompt": "hi"})
            finally:
                hub._pool.shutdown(wait=True)


if __name__ == "__main__":
    unittest.main()
