"""
CK LABS — Game Lab Engine Studio UI (AWSMD White Editorial)
=============================================================
Visual level editor, 22-component GameObject inspector, When->If->Do event system,
multi-scene & prefab manager, asset library, and standalone HTML5 exporter.
"""

from __future__ import annotations

import copy
import json
import uuid
from typing import Any, Dict, List

import streamlit as st

from core.game_lab_engine import (
    BEHAVIOR_PRESETS,
    COMPONENT_DEFAULTS,
    EVENT_ACTIONS,
    EVENT_CONDITIONS,
    EVENT_TRIGGERS,
    MESH_3D_MODELS,
    OBJECT_TAGS,
    PROJECTS_ROOT,
    SCENE_LAYERS,
    SCRIPT_TEMPLATES,
    UndoRedoStack,
    add_component,
    add_object_to_scene,
    apply_behavior_preset,
    create_prefab,
    delete_asset,
    delete_object_from_scene,
    delete_project,
    detect_missing_assets,
    duplicate_object_in_scene,
    duplicate_project,
    find_objects,
    get_active_scene,
    import_asset,
    instantiate_prefab,
    list_projects,
    load_project,
    make_game_object,
    make_scene,
    remove_component,
    rename_project,
    save_project,
    update_prefab_and_sync_instances,
    validate_events,
)
from core.game_lab_runtime import (
    export_playable_html,
    render_game_lab_viewport,
    save_exported_build,
)
from core.game_lab_templates import TEMPLATE_CATALOG, build_template_project


def _ensure_state() -> Dict[str, Any]:
    if "gle_undo" not in st.session_state:
        st.session_state.gle_undo = UndoRedoStack(max_depth=40)
    if "gle_autosave" not in st.session_state:
        st.session_state.gle_autosave = True
    if "gle_project" not in st.session_state:
        existing = list_projects()
        p3d = next((p for p in existing if str(p.get("mode", "")).upper() == "3D"), None)
        target = p3d or (existing[0] if existing else None)
        if p3d is not None:
            try:
                st.session_state.gle_project = load_project(p3d["slug"])
            except Exception:
                proj = build_template_project("3D Cyber Parkour", "3D Cyber Parkour")
                save_project(proj)
                st.session_state.gle_project = proj
        elif target is None or len(existing) <= 1:
            # Seed the flagship 3D game so first-time & single-project upgrades launch directly in 3D World Engine
            proj = build_template_project("3D Cyber Parkour", "3D Cyber Parkour")
            save_project(proj)
            st.session_state.gle_project = proj
        else:
            try:
                st.session_state.gle_project = load_project(target["slug"])
            except Exception:
                proj = build_template_project("3D Cyber Parkour", "3D Cyber Parkour")
                save_project(proj)
                st.session_state.gle_project = proj
    return st.session_state.gle_project


def _commit_change(project: Dict[str, Any], push_undo: bool = True) -> None:
    if push_undo and "gle_prev_snap" in st.session_state:
        st.session_state.gle_undo.push(st.session_state.gle_prev_snap)
    st.session_state.gle_prev_snap = copy.deepcopy(project)
    if st.session_state.get("gle_autosave", True):
        save_project(project, autosave=True)


def _switch_active_project(new_proj: Dict[str, Any]) -> None:
    """Switch active project cleanly and reset cached widget picker keys."""
    st.session_state.gle_project = new_proj
    st.session_state.pop("gle_selected_obj_id", None)
    st.session_state.pop("gle_proj_picker", None)
    st.session_state.pop("gle_scene_picker", None)


def _snapshot_for_undo(project: Dict[str, Any]) -> None:
    st.session_state.gle_undo.push(copy.deepcopy(project))


def _render_component_editor(obj: Dict[str, Any], cname: str, cvals: Dict[str, Any], project: Dict[str, Any] | None = None) -> bool:
    """Render dynamic inspector fields for a single component. Returns True if modified."""
    changed = False
    oid = obj["id"]
    with st.expander(f"🧩 {cname}", expanded=(cname in ("Transform", "MeshRenderer", "SpriteRenderer", "CharacterController", "EnemyController", "TriggerZone"))):
        h1, h2 = st.columns([3, 1])
        enabled = h1.checkbox("Enabled", value=bool(cvals.get("enabled", True)), key=f"cmp_en_{oid}_{cname}")
        if enabled != bool(cvals.get("enabled", True)):
            cvals["enabled"] = enabled
            changed = True
        if cname != "Transform":
            if h2.button("Remove", key=f"cmp_rm_{oid}_{cname}", use_container_width=True):
                remove_component(obj, cname)
                return True

        # Reset transform helper
        if cname == "Transform":
            rc1, rc2, rc3 = st.columns(3)
            if rc1.button("Reset Pos/Rot", key=f"tr_rst_{oid}", use_container_width=True):
                cvals.update({"x": 100.0, "y": 100.0, "rotation": 0.0, "scale_x": 1.0, "scale_y": 1.0})
                return True
            if rc2.button("Copy Transform", key=f"tr_cp_{oid}", use_container_width=True):
                st.session_state.gle_copied_transform = copy.deepcopy(cvals)
                st.toast("Transform copied!")
            if rc3.button("Paste Transform", key=f"tr_ps_{oid}", use_container_width=True):
                copied = st.session_state.get("gle_copied_transform")
                if copied:
                    cvals.update(copy.deepcopy(copied))
                    return True

        # Script template helper
        if cname == "Script":
            tpl = st.selectbox("Script Template", ["None"] + list(SCRIPT_TEMPLATES.keys()), key=f"scr_tpl_{oid}")
            if tpl != "None" and st.button("Apply Script Template", key=f"scr_apply_{oid}"):
                cvals["template"] = tpl
                cvals["code"] = SCRIPT_TEMPLATES[tpl]
                return True

        # MeshRenderer 3D model + .OBJ selector helper
        if cname == "MeshRenderer":
            cur_mod = str(cvals.get("model", "box"))
            mod_opts = list(MESH_3D_MODELS)
            if cur_mod not in mod_opts:
                mod_opts.append(cur_mod)
            nv_mod = st.selectbox("3D Model Mesh", mod_opts, index=mod_opts.index(cur_mod), key=f"mr_mod_{oid}")
            if nv_mod != cur_mod:
                cvals["model"] = nv_mod
                changed = True
            obj_assets = [""] + [
                a["name"] for a in (project or {}).get("assets", []) if a.get("category") == "model3d"
            ]
            cur_obj = str(cvals.get("custom_obj_asset", ""))
            if cur_obj and cur_obj not in obj_assets:
                obj_assets.append(cur_obj)
            nv_obj = st.selectbox("Custom .OBJ Asset", obj_assets, index=obj_assets.index(cur_obj), key=f"mr_obj_{oid}")
            if nv_obj != cur_obj:
                cvals["custom_obj_asset"] = nv_obj
                changed = True

        # Generic dynamic fields
        for k, v in list(cvals.items()):
            if k in ("enabled", "template", "vars", "clips") or (cname == "MeshRenderer" and k in ("model", "custom_obj_asset")):
                continue
            wkey = f"fld_{oid}_{cname}_{k}"
            if k in ("color", "accent_color", "top_color", "bg_color", "hover_color", "text_color"):
                hex_val = v if isinstance(v, str) and v.startswith("#") and len(v) == 7 else "#2563eb"
                nv = st.color_picker(k, value=hex_val, key=wkey)
                if nv != v:
                    cvals[k] = nv
                    changed = True
            elif k == "code":
                nv = st.text_area("Script Code (JS api)", value=str(v), height=110, key=wkey)
                if nv != v:
                    cvals[k] = nv
                    changed = True
            elif k == "points":
                nv = st.text_input("Waypoint offsets JSON", value=json.dumps(v), key=wkey)
                try:
                    parsed = json.loads(nv)
                    if parsed != v and isinstance(parsed, list):
                        cvals[k] = parsed
                        changed = True
                except Exception:
                    pass
            elif isinstance(v, bool):
                nv = st.checkbox(k, value=v, key=wkey)
                if nv != v:
                    cvals[k] = nv
                    changed = True
            elif isinstance(v, (int, float)):
                nv = st.number_input(k, value=float(v), step=1.0 if abs(v) >= 5 or v == 0 else 0.1, key=wkey)
                new_typed = int(nv) if isinstance(v, int) and not isinstance(v, bool) else float(nv)
                if new_typed != v:
                    cvals[k] = new_typed
                    changed = True
            elif isinstance(v, str):
                nv = st.text_input(k, value=v, key=wkey)
                if nv != v:
                    cvals[k] = nv
                    changed = True
    return changed


def show_game_lab_engine_page(page_header, stat_card) -> None:
    page_header(
        "🕹️",
        "Game Lab Engine — 3D & 2D Multi-Game Studio",
        "True 3D Modelled Engine + 2D Canvas Engine · 12 3D Models & .OBJ Import · 12 Game Genres · 22 Components · Standalone HTML5 Export",
    )

    project = _ensure_state()
    scene = get_active_scene(project)
    undo_stack: UndoRedoStack = st.session_state.gle_undo

    # ── MULTI-GAME GENRE & 3D/2D ENGINE LAUNCHER BAR ───────────────────────
    cur_engine_mode = str(project.get("mode", scene.get("mode", "3D"))).upper()
    st.markdown(
        '<div style="background:#ffffff; border:1px solid #e5e7eb; border-radius:12px; padding:10px 14px; margin-bottom:10px; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px;">'
        '<div><span style="font-family:\'JetBrains Mono\',monospace; font-size:10px; font-weight:700; color:#2563eb; letter-spacing:0.9px;">MULTI-GAME ENGINE HUB</span>'
        f'<div style="font-size:13px; font-weight:700; color:#0f172a;">Active Runtime: {cur_engine_mode} Engine · Template: {project.get("template", "Custom")}</div></div>'
        '<span style="font-size:11px; color:#64748b;">Switch instantly between 3D Parkour, 3D Racing, 3D FPS, 3D Tower Defense, or 2D Classics</span>'
        '</div>',
        unsafe_allow_html=True,
    )
    quick_genres = [
        ("🧊 3D Parkour", "3D Cyber Parkour"),
        ("🏎️ 3D Racing", "3D Apex Racing"),
        ("🎯 3D FPS Arena", "3D Mech Arena FPS"),
        ("🗼 3D Defense", "3D Bastion Defense"),
        ("🌐 Blank 3D", "Blank 3D World"),
        ("🏃 2D Platformer", "Skyline Platformer"),
        ("🔫 2D Shooter", "Neon Top-Down Shooter"),
        ("🧩 2D Maze/Puzzle", "Crate & Switch Puzzle"),
    ]
    for row_start in (0, 4):
        gcols = st.columns(4, gap="small")
        for col_i, (glabel, gtpl) in enumerate(quick_genres[row_start : row_start + 4]):
            gi = row_start + col_i
            is_cur_tpl = project.get("template") == gtpl
            if gcols[col_i].button(glabel, key=f"gle_qg_{gi}", type="primary" if is_cur_tpl else "secondary", use_container_width=True):
                target_slug = gtpl.lower().replace(" ", "_").replace("-", "_")
                try:
                    loaded_p = load_project(target_slug)
                except Exception:
                    loaded_p = build_template_project(gtpl, gtpl)
                    save_project(loaded_p)
                _switch_active_project(loaded_p)
                st.rerun()

    # ── TOP STUDIO PROJECT & TRANSPORT BAR ─────────────────────────────────
    projects_meta = list_projects()
    slug_list = [p["slug"] for p in projects_meta]
    if project["slug"] not in slug_list:
        slug_list.insert(0, project["slug"])

    tb1, tb2, tb3, tb4, tb5, tb6, tb7 = st.columns([1.8, 1.5, 0.7, 0.7, 0.7, 0.7, 1.3])
    with tb1:
        chosen_slug = st.selectbox(
            "Active Project",
            options=slug_list,
            index=slug_list.index(project["slug"]) if project["slug"] in slug_list else 0,
            key="gle_proj_picker",
            label_visibility="collapsed",
        )
        if chosen_slug != project["slug"]:
            try:
                _switch_active_project(load_project(chosen_slug))
                st.rerun()
            except Exception:
                pass

    with tb2:
        scenes = project.get("scenes", [])
        s_names = [s["name"] for s in scenes]
        cur_idx = next((i for i, s in enumerate(scenes) if s["id"] == scene["id"]), 0)
        picked_scene_name = st.selectbox(
            "Active Scene",
            options=s_names,
            index=cur_idx,
            key="gle_scene_picker",
            label_visibility="collapsed",
        )
        if picked_scene_name != scene["name"]:
            for s in scenes:
                if s["name"] == picked_scene_name:
                    project["active_scene_id"] = s["id"]
                    st.session_state.pop("gle_selected_obj_id", None)
                    st.rerun()

    if tb3.button("💾 Save", key="gle_btn_save", use_container_width=True):
        save_project(project)
        st.toast(f"Saved '{project['name']}'!")

    autosave_on = tb4.toggle("Auto", value=st.session_state.gle_autosave, key="gle_auto_tgl")
    st.session_state.gle_autosave = autosave_on

    if tb5.button("↶ Undo", key="gle_btn_undo", disabled=not undo_stack.can_undo, use_container_width=True):
        prev = undo_stack.undo(project)
        if prev:
            st.session_state.gle_project = prev
            st.rerun()

    if tb6.button("↷ Redo", key="gle_btn_redo", disabled=not undo_stack.can_redo, use_container_width=True):
        nxt = undo_stack.redo(project)
        if nxt:
            st.session_state.gle_project = nxt
            st.rerun()

    with tb7:
        st.download_button(
            "⬇ Export HTML",
            data=export_playable_html(project),
            file_name=f"{project['slug']}_playable.html",
            mime="text/html",
            use_container_width=True,
            key="gle_top_export",
        )

    # New Project Quick Creator Bar
    with st.expander("✨ New Game Project (3D / 2D / 2.5D + 12 Playable Templates)", expanded=False):
        nc1, nc2, nc3, nc4 = st.columns([2, 1.2, 2, 1.2])
        new_pname = nc1.text_input("Project Name", value="My 3D World", key="gle_new_pname")
        new_pmode = nc2.selectbox("Dimension Mode", ["3D", "2D", "2.5D"], key="gle_new_pmode")
        new_ptpl = nc3.selectbox("Starter Template", list(TEMPLATE_CATALOG.keys()), key="gle_new_ptpl")
        if nc4.button("Create Project", type="primary", use_container_width=True, key="gle_btn_create_proj"):
            created = build_template_project(new_ptpl, new_pname.strip() or "New Game")
            if new_pmode != created.get("mode"):
                created["mode"] = new_pmode
                for sc in created.get("scenes", []):
                    sc["mode"] = new_pmode
            save_project(created)
            _switch_active_project(created)
            st.rerun()

    # Live KPI Metrics Strip
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        stat_card("Active Scene", scene["name"], f"{len(project.get('scenes', []))} scene(s) · {project.get('mode', '2D')}")
    with k2:
        stat_card("GameObjects", str(len(scene.get("objects", []))), f"Gravity {int(scene.get('gravity', 980))} px/s²")
    with k3:
        stat_card("Visual Rules", str(len(scene.get("events", []))), f"Win: {scene.get('rules', {}).get('win_condition', 'reach_goal')}")
    with k4:
        stat_card("Prefabs & Assets", f"{len(project.get('prefabs', {}))} / {len(project.get('assets', []))}", "Standalone HTML5 Ready")

    st.markdown('<div style="height:0.65rem;"></div>', unsafe_allow_html=True)

    # ── 60FPS INTERACTIVE SCENE EDITOR & PLAY-TEST VIEWPORT ────────────────
    render_game_lab_viewport(project, height=665)

    with st.expander("🔄 Sync Canvas Drag / Toolbar Edits Back to Saved Project", expanded=False):
        st.caption(
            "Moved, resized, or added objects directly inside the 60fps Canvas above? Click **Copy JSON** in the viewport toolbar, paste below, and click **Apply Canvas JSON**."
        )
        pasted_json = st.text_area("Viewport Project JSON", value="", height=120, key="gle_sync_json_box")
        if st.button("Apply Canvas JSON & Save", key="gle_apply_canvas_json"):
            if pasted_json.strip():
                try:
                    parsed = json.loads(pasted_json)
                    if isinstance(parsed, dict) and "scenes" in parsed:
                        _snapshot_for_undo(project)
                        st.session_state.gle_project = parsed
                        save_project(parsed)
                        st.success("Synced canvas edits to disk!")
                        st.rerun()
                    else:
                        st.error("Invalid project JSON: missing 'scenes'.")
                except Exception as exc:
                    st.error(f"JSON parse error: {exc}")

    # ── 5 STUDIO DOCK TABS ─────────────────────────────────────────────────
    tab_hier, tab_events, tab_scenes, tab_assets, tab_tpl = st.tabs(
        [
            "🗂️ Hierarchy & Inspector",
            "⚡ Visual Events (When → If → Do)",
            "🎬 Scenes, Rules & Prefabs",
            "📦 Assets & Audio",
            "🚀 Templates, Projects & Export",
        ]
    )

    # ═══════════════════════════════════════════════════════════════════════
    # TAB 1: HIERARCHY & 22-COMPONENT INSPECTOR
    # ═══════════════════════════════════════════════════════════════════════
    with tab_hier:
        h_col, i_col = st.columns([1.05, 1.45], gap="large")
        with h_col:
            st.markdown("#### Scene Hierarchy & Object Library")
            qa1, qa2 = st.columns([2, 1])
            is_3d_sc = str(project.get("mode", scene.get("mode", "2D"))).upper() == "3D"
            add_choices = (
                [
                    "block_3d",
                    "pillar_3d",
                    "sphere_3d",
                    "pyramid_3d",
                    "torus_3d",
                    "tree_3d",
                    "player_3d",
                    "car_3d",
                    "enemy_3d",
                    "tower_3d",
                    "pad_3d",
                    "coin_3d",
                    "checkpoint_3d",
                    "portal_3d",
                ]
                if is_3d_sc
                else [
                    "platform",
                    "moving_platform",
                    "one_way_platform",
                    "wall",
                    "player",
                    "enemy",
                    "coin",
                    "medkit",
                    "hazard",
                    "checkpoint",
                    "trigger",
                    "door",
                    "goal",
                    "light",
                    "particles",
                    "spawner",
                    "camera",
                    "text",
                    "button",
                ]
            )
            add_kind = qa1.selectbox(
                "Add Object Type",
                add_choices,
                key="gle_add_kind",
            )
            if qa2.button("+ Add Object", type="primary", use_container_width=True, key="gle_btn_add_obj"):
                _snapshot_for_undo(project)
                new_obj = make_game_object(
                    f"{add_kind.replace('_', ' ').title()} {len(scene['objects']) + 1}",
                    obj_type=add_kind,
                    x=0.0 if is_3d_sc else 220.0,
                    y=0.0 if is_3d_sc else 260.0,
                    z=0.0,
                )
                add_object_to_scene(scene, new_obj)
                st.session_state.gle_selected_obj_id = new_obj["id"]
                _commit_change(project, push_undo=False)
                st.rerun()

            f1, f2, f3 = st.columns([1.4, 1, 1])
            search_q = f1.text_input("Search Objects", placeholder="Name, tag...", key="gle_obj_search")
            filter_tag = f2.selectbox("Tag", ["All"] + OBJECT_TAGS, key="gle_filter_tag")
            filter_layer = f3.selectbox("Layer", ["All"] + SCENE_LAYERS, key="gle_filter_layer")

            filtered = find_objects(scene, query=search_q, tag=filter_tag, layer=filter_layer)
            if not filtered:
                st.info("No GameObjects match the current filter.")
            else:
                if "gle_selected_obj_id" not in st.session_state or not any(
                    o["id"] == st.session_state.gle_selected_obj_id for o in scene["objects"]
                ):
                    st.session_state.gle_selected_obj_id = filtered[0]["id"]

                for idx, o in enumerate(filtered):
                    is_sel = o["id"] == st.session_state.get("gle_selected_obj_id")
                    prefix = "▶ " if is_sel else ""
                    vis_badge = "" if o.get("visible", True) else " [Hidden]"
                    lock_badge = " 🔒" if o.get("locked", False) else ""
                    if st.button(
                        f"{prefix}{o['name']}  ({o['tag']} · {o['layer']}){vis_badge}{lock_badge}",
                        key=f"hier_sel_{o['id']}_{idx}",
                        type="primary" if is_sel else "secondary",
                        use_container_width=True,
                    ):
                        st.session_state.gle_selected_obj_id = o["id"]
                        st.rerun()

        with i_col:
            sel_id = st.session_state.get("gle_selected_obj_id")
            sel_obj = next((o for o in scene.get("objects", []) if o["id"] == sel_id), None)
            if not sel_obj:
                st.info("Select a GameObject from the Hierarchy to inspect and attach components.")
            else:
                st.markdown(f"#### Inspector — `{sel_obj['name']}`")
                act1, act2, act3, act4 = st.columns(4)
                if act1.button("Duplicate", key=f"insp_dup_{sel_obj['id']}", use_container_width=True):
                    _snapshot_for_undo(project)
                    c = duplicate_object_in_scene(scene, sel_obj["id"])
                    if c:
                        st.session_state.gle_selected_obj_id = c["id"]
                        _commit_change(project, push_undo=False)
                        st.rerun()
                if act2.button("Save Prefab", key=f"insp_prefab_{sel_obj['id']}", use_container_width=True):
                    _snapshot_for_undo(project)
                    pf = create_prefab(project, sel_obj, f"{sel_obj['name']} Prefab")
                    _commit_change(project, push_undo=False)
                    st.success(f"Saved Prefab '{pf['name']}'!")
                if act3.button("Layer Front", key=f"insp_front_{sel_obj['id']}", use_container_width=True):
                    sr = sel_obj.setdefault("components", {}).setdefault("SpriteRenderer", copy.deepcopy(COMPONENT_DEFAULTS["SpriteRenderer"]))
                    sr["sorting_order"] = int(sr.get("sorting_order", 0)) + 1
                    _commit_change(project)
                    st.rerun()
                if act4.button("Delete Object", key=f"insp_del_{sel_obj['id']}", use_container_width=True):
                    _snapshot_for_undo(project)
                    delete_object_from_scene(scene, sel_obj["id"])
                    st.session_state.pop("gle_selected_obj_id", None)
                    _commit_change(project, push_undo=False)
                    st.rerun()

                # Basic metadata
                m1, m2, m3 = st.columns([1.4, 1, 1])
                new_oname = m1.text_input("Name", value=sel_obj["name"], key=f"meta_name_{sel_obj['id']}")
                new_tag = m2.selectbox(
                    "Tag",
                    OBJECT_TAGS,
                    index=OBJECT_TAGS.index(sel_obj["tag"]) if sel_obj.get("tag") in OBJECT_TAGS else 0,
                    key=f"meta_tag_{sel_obj['id']}",
                )
                new_layer = m3.selectbox(
                    "Layer",
                    SCENE_LAYERS,
                    index=SCENE_LAYERS.index(sel_obj["layer"]) if sel_obj.get("layer") in SCENE_LAYERS else 1,
                    key=f"meta_layer_{sel_obj['id']}",
                )

                t1, t2, t3, t4 = st.columns([1, 1, 1, 1.6])
                new_active = t1.checkbox("Active", value=bool(sel_obj.get("active", True)), key=f"meta_act_{sel_obj['id']}")
                new_vis = t2.checkbox("Visible", value=bool(sel_obj.get("visible", True)), key=f"meta_vis_{sel_obj['id']}")
                new_lock = t3.checkbox("Locked", value=bool(sel_obj.get("locked", False)), key=f"meta_lck_{sel_obj['id']}")
                parent_opts = ["None"] + [o["id"] for o in scene.get("objects", []) if o["id"] != sel_obj["id"]]
                cur_par = sel_obj.get("parent_id") or "None"
                new_par = t4.selectbox("Parent ID", parent_opts, index=parent_opts.index(cur_par) if cur_par in parent_opts else 0, key=f"meta_par_{sel_obj['id']}")

                if (
                    new_oname != sel_obj["name"]
                    or new_tag != sel_obj["tag"]
                    or new_layer != sel_obj["layer"]
                    or new_active != sel_obj.get("active", True)
                    or new_vis != sel_obj.get("visible", True)
                    or new_lock != sel_obj.get("locked", False)
                    or (None if new_par == "None" else new_par) != sel_obj.get("parent_id")
                ):
                    sel_obj["name"] = new_oname
                    sel_obj["tag"] = new_tag
                    sel_obj["layer"] = new_layer
                    sel_obj["active"] = new_active
                    sel_obj["visible"] = new_vis
                    sel_obj["locked"] = new_lock
                    sel_obj["parent_id"] = None if new_par == "None" else new_par
                    _commit_change(project)

                # Ready-Made Behavior Presets
                bp1, bp2 = st.columns([2.2, 1])
                chosen_preset = bp1.selectbox("Behavior Library Preset (No-Code)", list(BEHAVIOR_PRESETS.keys()), key=f"beh_sel_{sel_obj['id']}")
                if bp2.button("Apply Behavior", key=f"beh_apply_{sel_obj['id']}", use_container_width=True):
                    _snapshot_for_undo(project)
                    apply_behavior_preset(sel_obj, chosen_preset)
                    _commit_change(project, push_undo=False)
                    st.success(f"Applied '{chosen_preset}'!")
                    st.rerun()

                # Add Component (22 total)
                attached = set(sel_obj.get("components", {}).keys())
                available_cmps = [c for c in COMPONENT_DEFAULTS.keys() if c not in attached]
                if available_cmps:
                    ac1, ac2 = st.columns([2.2, 1])
                    pick_cmp = ac1.selectbox("Attach Component (22 Available)", available_cmps, key=f"add_cmp_sel_{sel_obj['id']}")
                    if ac2.button("+ Attach", key=f"add_cmp_btn_{sel_obj['id']}", use_container_width=True):
                        _snapshot_for_undo(project)
                        add_component(sel_obj, pick_cmp)
                        _commit_change(project, push_undo=False)
                        st.rerun()

                st.divider()
                comp_changed = False
                for cname in list(sel_obj.get("components", {}).keys()):
                    cvals = sel_obj["components"][cname]
                    if _render_component_editor(sel_obj, cname, cvals, project=project):
                        comp_changed = True
                if comp_changed:
                    _commit_change(project)
                    st.rerun()

    # ═══════════════════════════════════════════════════════════════════════
    # TAB 2: VISUAL EVENTS ("When -> If -> Do")
    # ═══════════════════════════════════════════════════════════════════════
    with tab_events:
        st.markdown("#### Visual Event Logic System (`When → If → Do`)")
        issues = validate_events(scene)
        for iss in issues:
            if iss["severity"] == "error":
                st.error(iss["message"])
            else:
                st.warning(iss["message"])

        ev_left, ev_right = st.columns([1.2, 1.0], gap="large")
        with ev_left:
            st.markdown("**Active Scene Rules**")
            events = scene.setdefault("events", [])
            if not events:
                st.info("No visual events yet. Add a rule on the right!")
            for ei, ev in enumerate(list(events)):
                w = ev.get("when", {})
                c = ev.get("if_cond", {})
                d = ev.get("do", [])
                actions_txt = ", ".join(f"{a.get('action')}({a.get('value', '')})" for a in d)
                ec1, ec2, ec3 = st.columns([3.2, 0.9, 0.8])
                ec1.markdown(
                    f"**{ev.get('name', 'Rule')}** — `When {w.get('trigger')} ({w.get('subject_tag')} → {w.get('target_tag')})` "
                    f"| `If {c.get('type')} {c.get('value', '')}` → `Do: {actions_txt}`"
                )
                en = ec2.checkbox("On", value=ev.get("enabled", True), key=f"ev_en_{ev['id']}_{ei}")
                if en != ev.get("enabled", True):
                    ev["enabled"] = en
                    _commit_change(project)
                if ec3.button("Del", key=f"ev_del_{ev['id']}_{ei}"):
                    _snapshot_for_undo(project)
                    events.pop(ei)
                    _commit_change(project, push_undo=False)
                    st.rerun()

        with ev_right:
            st.markdown("**Create New Rule**")
            r_name = st.text_input("Rule Name", value="Collect Coin Milestone", key="ev_new_name")
            r_trig = st.selectbox("When (Trigger)", EVENT_TRIGGERS, index=3, key="ev_new_trig")
            rt1, rt2 = st.columns(2)
            r_subj = rt1.selectbox("Subject Tag", ["Any"] + OBJECT_TAGS, index=1, key="ev_new_subj")
            r_targ = rt2.selectbox("Target Tag", ["Any"] + OBJECT_TAGS, index=4, key="ev_new_targ")
            rc1, rc2 = st.columns(2)
            r_cond = rc1.selectbox("If (Condition)", EVENT_CONDITIONS, key="ev_new_cond")
            r_cval = rc2.text_input("Condition Value", value="0", key="ev_new_cval")
            ra1, ra2, ra3 = st.columns(3)
            r_act = ra1.selectbox("Do (Action)", EVENT_ACTIONS, key="ev_new_act")
            r_atarg = ra2.text_input("Target Object Name", value="", key="ev_new_atarg")
            r_aval = ra3.text_input("Action Value", value="25", key="ev_new_aval")
            if st.button("+ Add Visual Event Rule", type="primary", use_container_width=True, key="ev_add_btn"):
                _snapshot_for_undo(project)
                scene.setdefault("events", []).append(
                    {
                        "id": f"ev_{uuid.uuid4().hex[:6]}",
                        "name": r_name.strip() or "New Rule",
                        "enabled": True,
                        "group": "Custom",
                        "when": {"trigger": r_trig, "subject_tag": r_subj, "target_tag": r_targ},
                        "if_cond": {"type": r_cond, "value": r_cval},
                        "do": [{"action": r_act, "target": r_atarg, "value": r_aval}],
                    }
                )
                _commit_change(project, push_undo=False)
                st.rerun()

            st.divider()
            st.markdown("**Scene Variables**")
            st.json(scene.get("variables", {}))
            vn1, vn2, vn3 = st.columns([1.2, 1.2, 0.8])
            vname = vn1.text_input("Var Name", placeholder="keys_collected", key="var_n")
            vval = vn2.text_input("Initial Value", placeholder="0", key="var_v")
            if vn3.button("Set Var", key="var_set_btn", use_container_width=True) and vname.strip():
                scene.setdefault("variables", {})[vname.strip()] = vval
                _commit_change(project)
                st.rerun()

    # ═══════════════════════════════════════════════════════════════════════
    # TAB 3: SCENES, GAME RULES & PREFABS
    # ═══════════════════════════════════════════════════════════════════════
    with tab_scenes:
        sc_left, sc_right = st.columns([1.15, 1.15], gap="large")
        with sc_left:
            st.markdown("#### Scene Settings & Game Rules")
            rs1, rs2, rs3 = st.columns(3)
            nw = rs1.number_input("World Width", value=int(scene.get("width", 1280)), step=64, key="sc_w")
            nh = rs2.number_input("World Height", value=int(scene.get("height", 640)), step=64, key="sc_h")
            ngrav = rs3.number_input("Gravity", value=float(scene.get("gravity", 980.0)), step=40.0, key="sc_grav")

            rg1, rg2, rg3 = st.columns(3)
            bg_top = rg1.color_picker("Sky Top", value=scene.get("bg_top", "#f8fafc"), key="sc_bg_t")
            bg_bot = rg2.color_picker("Sky Bottom", value=scene.get("bg_bottom", "#e2e8f0"), key="sc_bg_b")
            mode_opts = ["3D", "2D", "2.5D"]
            cur_sm = str(scene.get("mode", project.get("mode", "2D")))
            sc_mode = rg3.selectbox("Render Mode", mode_opts, index=mode_opts.index(cur_sm) if cur_sm in mode_opts else 1, key="sc_mode")

            rules = scene.setdefault("rules", {})
            rl1, rl2, rl3 = st.columns(3)
            win_c = rl1.selectbox(
                "Win Condition",
                ["reach_goal", "collect_all", "eliminate_all", "survive_timer"],
                index=["reach_goal", "collect_all", "eliminate_all", "survive_timer"].index(rules.get("win_condition", "reach_goal")),
                key="sc_win_c",
            )
            lose_c = rl2.selectbox(
                "Lose Condition",
                ["zero_lives", "timer_expired"],
                index=0 if rules.get("lose_condition", "zero_lives") == "zero_lives" else 1,
                key="sc_lose_c",
            )
            tlim = rl3.number_input("Timer (s)", value=int(rules.get("time_limit", 90)), step=10, key="sc_tlim")

            rl4, rl5, rl6 = st.columns(3)
            s_hp = rl4.number_input("Start Health", value=int(rules.get("starting_health", 5)), min_value=1, max_value=99, key="sc_hp")
            s_lives = rl5.number_input("Start Lives", value=int(rules.get("starting_lives", 3)), min_value=1, max_value=20, key="sc_lives")
            bgm_on = rl6.checkbox("Looping BGM", value=bool(rules.get("bgm_enabled", True)), key="sc_bgm")

            if st.button("Apply Scene & Rule Changes", type="primary", key="sc_apply_btn"):
                _snapshot_for_undo(project)
                scene["width"] = int(nw)
                scene["height"] = int(nh)
                scene["gravity"] = float(ngrav)
                scene["bg_top"] = bg_top
                scene["bg_bottom"] = bg_bot
                scene["mode"] = sc_mode
                project["mode"] = sc_mode
                rules["win_condition"] = win_c
                rules["lose_condition"] = lose_c
                rules["time_limit"] = int(tlim)
                rules["starting_health"] = int(s_hp)
                rules["starting_lives"] = int(s_lives)
                rules["bgm_enabled"] = bgm_on
                _commit_change(project, push_undo=False)
                st.success("Scene settings updated!")

            st.divider()
            st.markdown("**Multi-Scene Manager**")
            ns1, ns2 = st.columns([2, 1])
            new_sc_name = ns1.text_input("New Scene Name", value=f"Level {len(project['scenes']) + 1}", key="ns_name")
            if ns2.button("+ Empty Scene", use_container_width=True, key="ns_add_btn"):
                _snapshot_for_undo(project)
                nsc = make_scene(new_sc_name.strip() or "New Scene", objects=[make_game_object("Player", "player", x=80, y=440), make_game_object("Floor", "platform", x=0, y=520, w=960, h=50)])
                project["scenes"].append(nsc)
                project["active_scene_id"] = nsc["id"]
                _commit_change(project, push_undo=False)
                st.rerun()

        with sc_right:
            st.markdown("#### Prefab Library (Edit Once -> Sync All Instances)")
            prefabs = project.get("prefabs", {})
            if not prefabs:
                st.info("No Prefabs saved yet. Select any GameObject in Tab 1 and click **Save Prefab**.")
            else:
                for pid, pf in list(prefabs.items()):
                    with st.expander(f"📦 {pf['name']} (`{pid}`)", expanded=True):
                        bp = pf["blueprint"]
                        sr = bp.get("components", {}).get("SpriteRenderer", {})
                        pc1, pc2, pc3 = st.columns([1.2, 1.2, 1.2])
                        p_col = pc1.color_picker("Prefab Color", value=sr.get("color", "#f59e0b"), key=f"pf_col_{pid}")
                        if pc2.button("Instantiate in Scene", key=f"pf_inst_{pid}", use_container_width=True):
                            _snapshot_for_undo(project)
                            instantiate_prefab(project, scene, pid, x=260, y=260)
                            _commit_change(project, push_undo=False)
                            st.toast(f"Spawned {pf['name']}!")
                            st.rerun()
                        if pc3.button("Sync All Instances", type="primary", key=f"pf_sync_{pid}", use_container_width=True):
                            _snapshot_for_undo(project)
                            cnt = update_prefab_and_sync_instances(project, pid, {"SpriteRenderer": {"color": p_col}})
                            _commit_change(project, push_undo=False)
                            st.success(f"Synced {cnt} instance(s) across all scenes!")
                            st.rerun()

    # ═══════════════════════════════════════════════════════════════════════
    # TAB 4: ASSETS, AUDIO & INPUT
    # ═══════════════════════════════════════════════════════════════════════
    with tab_assets:
        as_l, as_r = st.columns([1.3, 1.0], gap="large")
        with as_l:
            st.markdown("#### Project Asset Library (Offline-First)")
            uploaded = st.file_uploader(
                "Import 3D .OBJ Models, Sprites, Audio Clips, Fonts or JSON Data",
                type=["obj", "png", "jpg", "jpeg", "gif", "webp", "mp3", "wav", "ogg", "ttf", "json"],
                accept_multiple_files=True,
                key="gle_asset_uploader",
            )
            if uploaded:
                for uf in uploaded:
                    import_asset(project, uf.name, uf.getvalue())
                save_project(project)
                st.success(f"Imported {len(uploaded)} asset(s)!")

            missing = detect_missing_assets(project)
            if missing:
                for m in missing:
                    st.warning(m)
            else:
                st.caption("✅ All referenced assets verified present.")

            aq = st.text_input("Search Assets", placeholder="Filter by name or tag...", key="gle_asset_q")
            assets = project.get("assets", [])
            if aq.strip():
                assets = [a for a in assets if aq.lower() in f"{a['name']} {' '.join(a.get('tags', []))}".lower()]
            if not assets:
                st.info("No imported assets yet — procedural vector sprites & WebAudio synth work automatically out of the box!")
            else:
                for a in assets:
                    ac1, ac2, ac3 = st.columns([1.5, 2, 0.8])
                    ac1.markdown(f"**{a['name']}** (`{a['category']}` · {round(a['size_bytes']/1024, 1)} KB)")
                    if a["category"] == "image" and a.get("data_uri"):
                        ac2.image(a["data_uri"], width=64)
                    elif a["category"] == "audio" and a.get("data_uri"):
                        ac2.audio(a["data_uri"])
                    elif a["category"] == "model3d" and a.get("mesh_data"):
                        md = a["mesh_data"]
                        ac2.caption(f"🧊 3D Mesh · {md.get('vertex_count', 0)} verts · {md.get('face_count', 0)} tris")
                    if ac3.button("Delete", key=f"as_del_{a['id']}"):
                        delete_asset(project, a["id"])
                        save_project(project)
                        st.rerun()

        with as_r:
            st.markdown("#### Audio Mixer & Input Controls")
            settings = project.setdefault("settings", {})
            mvol = st.slider("Music Volume", 0.0, 1.0, float(settings.get("audio_music_vol", 0.45)), 0.05, key="set_mvol")
            svol = st.slider("SFX Volume", 0.0, 1.0, float(settings.get("audio_sfx_vol", 0.75)), 0.05, key="set_svol")
            ipreset = st.selectbox(
                "Input Preset",
                ["PC Keyboard", "Mobile Touch", "Gamepad Controller"],
                index=["PC Keyboard", "Mobile Touch", "Gamepad Controller"].index(settings.get("input_preset", "PC Keyboard")),
                key="set_ipreset",
            )
            if mvol != settings.get("audio_music_vol") or svol != settings.get("audio_sfx_vol") or ipreset != settings.get("input_preset"):
                settings["audio_music_vol"] = mvol
                settings["audio_sfx_vol"] = svol
                settings["input_preset"] = ipreset
                _commit_change(project)

            st.markdown("**Active Control Bindings**")
            st.json(settings.get("keybindings", {}))

    # ═══════════════════════════════════════════════════════════════════════
    # TAB 5: TEMPLATES, PROJECTS & EXPORT
    # ═══════════════════════════════════════════════════════════════════════
    with tab_tpl:
        tp_l, tp_r = st.columns([1.35, 1.0], gap="large")
        with tp_l:
            st.markdown("#### Playable Sample Games & Templates")
            for tname, tinfo in TEMPLATE_CATALOG.items():
                with st.expander(f"🎮 {tname} — {tinfo['genre']}", expanded=(tname == project.get("template"))):
                    st.write(tinfo["description"])
                    st.caption("Features: " + " · ".join(tinfo["tags"]))
                    if st.button(f"Load '{tname}' Template", key=f"tpl_launch_{tname}", type="primary"):
                        new_proj = build_template_project(tname, tname)
                        save_project(new_proj)
                        _switch_active_project(new_proj)
                        st.rerun()

            if project.get("tutorial"):
                st.markdown("#### Built-In Step-by-Step Tutorial")
                st.info(project["tutorial"])

        with tp_r:
            st.markdown("#### Workspace & Standalone Build Export")
            rname = st.text_input("Rename Active Project", value=project["name"], key="wk_rname")
            w1, w2, w3 = st.columns(3)
            if w1.button("Rename", key="wk_btn_ren", use_container_width=True) and rname.strip():
                _switch_active_project(rename_project(project["slug"], rname.strip()))
                st.rerun()
            if w2.button("Duplicate", key="wk_btn_dup", use_container_width=True):
                _switch_active_project(duplicate_project(project["slug"], f"{project['name']} Copy"))
                st.rerun()
            if w3.button("Delete", key="wk_btn_del", use_container_width=True):
                delete_project(project["slug"])
                st.session_state.pop("gle_project", None)
                st.rerun()

            st.divider()
            if st.button("📦 Build & Save Standalone HTML5 Game to Disk", type="primary", use_container_width=True, key="wk_save_build"):
                out_p = save_exported_build(project)
                st.success(f"Build saved to `{out_p}`!")

            st.download_button(
                "⬇ Download Project Backup (.json)",
                data=json.dumps(project, indent=2),
                file_name=f"{project['slug']}.ckgame.json",
                mime="application/json",
                use_container_width=True,
                key="wk_dl_json",
            )
            imp_json = st.file_uploader("Import Project JSON (.json)", type=["json"], key="wk_imp_json")
            if imp_json is not None:
                try:
                    loaded = json.loads(imp_json.getvalue().decode("utf-8"))
                    if isinstance(loaded, dict) and "scenes" in loaded:
                        save_project(loaded)
                        st.session_state.gle_project = loaded
                        st.success("Project imported!")
                        st.rerun()
                except Exception as exc:
                    st.error(f"Import failed: {exc}")
