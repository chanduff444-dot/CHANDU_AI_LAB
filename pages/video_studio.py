"""
Chandu AI Lab — Advanced Video Studio & Non-Linear Editor (Phase 1 NLE)
=======================================================================
  - Tab 1: NLE Timeline Editor — mix uploaded videos, images & AI scenes on one timeline
           with Trim, Speed (0.25x-4x), Reverse, FFmpeg xfade Transitions, Color Grading LUTs,
           and Background Music Mixing
  - Tab 2: AI Storyboard Generator — generate scenes with Ollama & send directly to Timeline or render MP4
  - Tab 3: Video Gallery — preview, download, delete, or add existing videos to the Timeline
"""

from __future__ import annotations

import os
import tempfile
import uuid
from pathlib import Path

import streamlit as st
from PIL import Image

from config.models import MODEL_MAP
from core.olap_warehouse import log_feature_access
from core.runtime_mode import is_showcase_mode
from core.video_audio import (
    CAPTION_STYLES,
    build_srt_from_timeline,
    generate_tts_voiceover,
    list_windows_voices,
    transcribe_video_to_srt,
)
from core.video_engine import (
    THEMES,
    _fallback_storyboard,
    check_ffmpeg,
    generate_storyboard_ollama,
    list_generated_videos,
    render_mp4_video,
)
from core.video_fx import (
    check_comfyui_status,
    detect_best_video_encoder,
    export_mp4_to_gif,
    generate_ai_broll_image,
    list_video_projects,
    load_video_project,
    record_screen_to_mp4,
    save_video_project,
)
from core.video_project import (
    COLOR_PRESETS,
    MEDIA_CACHE_DIR,
    XFADE_TRANSITIONS,
    ensure_media_cache,
    extract_thumbnail,
    probe_video,
    render_timeline_project,
)


def _save_uploaded_media(uploaded_file, prefix: str = "clip") -> str:
    ensure_media_cache()
    suffix = Path(uploaded_file.name).suffix or ".mp4"
    dest = MEDIA_CACHE_DIR / f"{prefix}-{uuid.uuid4().hex[:8]}{suffix}"
    dest.write_bytes(uploaded_file.getvalue())
    return str(dest)


def _save_temp_audio(uploaded_audio) -> str | None:
    if uploaded_audio is None:
        return None
    suffix = Path(uploaded_audio.name).suffix or ".mp3"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_audio.getvalue())
        return tmp.name


def show_video_studio_page(page_header, stat_card):
    page_header(
        "Video",
        "AI Video Studio & Pro NLE Editor",
        "Full 4-Phase Local NLE: Multi-Clip Timeline, xfade Transitions, Color LUTs, Offline Voiceover, Auto-Captions, Procedural Code/Chart Clips, Overlays, Save/Load Projects & GIF Export",
    )

    ffmpeg_ok = check_ffmpeg()
    videos = list_generated_videos()
    if "nle_timeline" not in st.session_state:
        st.session_state.nle_timeline = []
    timeline = st.session_state.nle_timeline

    total_est_sec = round(
        sum(
            (
                max(0.2, (c.get("end_sec", c.get("duration", 3.0)) - c.get("start_sec", 0.0)) / max(0.25, c.get("speed", 1.0)))
                if c["type"] == "video"
                else float(c.get("duration", 3.0))
            )
            for c in timeline
        ),
        1,
    )

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        stat_card("NLE Engine", "FFmpeg OK" if ffmpeg_ok else "Missing", color="#00897b" if ffmpeg_ok else "#d93025")
    with k2:
        stat_card("Timeline Clips", str(len(timeline)), color="#1a73e8")
    with k3:
        stat_card("Est. Duration", f"{total_est_sec}s", color="#f29900")
    with k4:
        stat_card("Rendered MP4s", str(len(videos)), color="#7c4dff")

    if not ffmpeg_ok:
        st.error("FFmpeg is not installed or not in PATH. Install FFmpeg to enable Video Studio.")
        return

    res_map = {
        "720p HD (1280×720)": (1280, 720),
        "1080p Full HD (1920×1080)": (1920, 1080),
        "Vertical Reel 9:16 (720×1280)": (720, 1280),
        "Square Social 1:1 (720×720)": (720, 720),
    }

    st.markdown("")
    tab_nle, tab_ai, tab_gallery = st.tabs([
        f"NLE Timeline Editor ({len(timeline)} clips)",
        "AI Storyboard Generator",
        f"Video Gallery ({len(videos)})",
    ])

    # =========================================================================
    # TAB 1: PHASE 1 NON-LINEAR VIDEO EDITOR (MULTI-CLIP TIMELINE)
    # =========================================================================
    with tab_nle:
        # Phase 4: Save & Reload Projects Bar
        saved_projs = list_video_projects()
        with st.expander(f"Project Save / Load (.ckvid.json) — {len(saved_projs)} saved", expanded=False):
            p1, p2, p3, p4 = st.columns([1.6, 1.0, 1.6, 1.0])
            save_name = p1.text_input("Project Name", value=st.session_state.get("nle_proj_title", "CK_Lab_Showcase"), key="proj_save_name")
            with p2:
                st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                if st.button("Save Project", use_container_width=True, disabled=(not timeline)):
                    p_out = save_video_project(
                        save_name.strip() or "CK_Project",
                        {"timeline": timeline, "srt": st.session_state.get("nle_srt_text", "")},
                    )
                    st.success(f"Saved `{p_out.name}`")
            if saved_projs:
                proj_opts = {f"{sp['name']} ({sp['clips']} clips)": sp["path"] for sp in saved_projs}
                pick_proj = p3.selectbox("Saved Projects", list(proj_opts.keys()), key="proj_load_sel")
                with p4:
                    st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                    if st.button("Load Project", use_container_width=True):
                        loaded = load_video_project(proj_opts[pick_proj])
                        st.session_state.nle_timeline = loaded.get("timeline", [])
                        st.session_state["nle_srt_text"] = loaded.get("srt", "")
                        st.toast(f"Loaded project: {loaded.get('name', pick_proj)}")
                        st.rerun()

        st.subheader("1. Add Media & Procedural Clips to Timeline")
        add_c1, add_c2, add_c3 = st.columns(3)

        with add_c1:
            up_vid = st.file_uploader("Upload Video Clip (MP4/MOV/MKV/WEBM)", type=["mp4", "mov", "mkv", "webm"], key="nle_up_vid")
            if st.button("Add Video to Timeline", use_container_width=True, disabled=(up_vid is None)):
                saved = _save_uploaded_media(up_vid, "vid")
                info = probe_video(saved)
                thumb = extract_thumbnail(saved, "video", at_sec=min(0.5, info["duration"] * 0.25))
                timeline.append({
                    "id": uuid.uuid4().hex[:6],
                    "type": "video",
                    "label": up_vid.name,
                    "path": saved,
                    "thumb": thumb,
                    "source_duration": info["duration"],
                    "start_sec": 0.0,
                    "end_sec": info["duration"],
                    "speed": 1.0,
                    "reverse": False,
                    "mute": False,
                    "transition": "Crossfade",
                    "transition_dur": 0.6,
                })
                st.toast(f"Added video clip: {up_vid.name} ({info['duration']}s)")
                st.rerun()

        with add_c2:
            up_img = st.file_uploader("Upload Image (PNG/JPG/WEBP)", type=["png", "jpg", "jpeg", "webp"], key="nle_up_img")
            img_cap = st.text_input("Optional Caption", placeholder="Overlay caption...", key="nle_img_cap")
            if st.button("Add Image (Ken Burns)", use_container_width=True, disabled=(up_img is None)):
                saved = _save_uploaded_media(up_img, "img")
                thumb = extract_thumbnail(saved, "image")
                timeline.append({
                    "id": uuid.uuid4().hex[:6],
                    "type": "image",
                    "label": up_img.name,
                    "path": saved,
                    "thumb": thumb,
                    "caption": img_cap,
                    "duration": 3.5,
                    "transition": "Crossfade",
                    "transition_dur": 0.6,
                })
                st.toast(f"Added Ken Burns image: {up_img.name}")
                st.rerun()

        with add_c3:
            ms_title = st.text_input("Motion Scene Title", placeholder="e.g. Chapter 1: Intro", key="nle_ms_title")
            ms_body = st.text_input("Motion Scene Body", placeholder="Short visual text...", key="nle_ms_body")
            ms_theme = st.selectbox("Card Theme", list(THEMES.keys()), index=0, key="nle_ms_theme")
            if st.button("Add AI Motion Card", use_container_width=True, disabled=(not ms_title.strip())):
                timeline.append({
                    "id": uuid.uuid4().hex[:6],
                    "type": "motion_scene",
                    "label": ms_title.strip()[:30],
                    "tag": "TITLE",
                    "title": ms_title.strip(),
                    "body": ms_body.strip() or "Chandu AI Lab — Video Studio",
                    "theme": ms_theme,
                    "duration": 3.0,
                    "transition": "Crossfade",
                    "transition_dur": 0.6,
                })
                st.toast(f"Added motion scene: {ms_title.strip()}")
                st.rerun()

        # Phase 5: Built-in Screen Recorder & ComfyUI Status
        with st.expander("Phase 5: Built-in Screen Recorder (Windows) & ComfyUI Local AI Video", expanded=False):
            sr1, sr2, sr3, sr4 = st.columns([1.2, 0.9, 1.3, 1.4])
            rec_sec = sr1.slider("Record Duration (s)", 3, 25, 5, key="p5_rec_sec")
            rec_fps = sr2.selectbox("Rec FPS", [12, 15, 24], index=1, key="p5_rec_fps")
            with sr3:
                st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                if st.button("● Record Screen → Timeline", use_container_width=True):
                    with st.spinner(f"Recording desktop for {rec_sec}s..."):
                        try:
                            rec_path = record_screen_to_mp4(duration_sec=rec_sec, fps=rec_fps)
                            info = probe_video(rec_path)
                            thumb = extract_thumbnail(rec_path, "video")
                            timeline.append({
                                "id": uuid.uuid4().hex[:6],
                                "type": "video",
                                "label": Path(rec_path).name,
                                "path": rec_path,
                                "thumb": thumb,
                                "source_duration": info["duration"],
                                "start_sec": 0.0,
                                "end_sec": info["duration"],
                                "speed": 1.0,
                                "reverse": False,
                                "mute": True,
                                "transition": "Crossfade",
                                "transition_dur": 0.6,
                            })
                            st.toast(f"Recorded {info['duration']}s screen clip & added to timeline!")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))
            with sr4:
                comfy_url = st.text_input("ComfyUI API URL", value="http://127.0.0.1:8188", key="p5_comfy_url")
                if st.button("Check ComfyUI Status", use_container_width=True):
                    ok, msg = check_comfyui_status(comfy_url)
                    (st.success if ok else st.info)(msg)

        # Phase 3: Procedural Motion Scenes & Local AI B-Roll
        with st.expander("Phase 3: Add Procedural Code Typing, Animated Chart, or Local AI B-Roll", expanded=False):
            pc1, pc2, pc3 = st.columns(3)
            with pc1:
                st.markdown("**Animated Code Typing Clip**")
                code_win = st.text_input("Window Title", value="chandu_ai_lab.py", key="p3_code_win")
                code_body = st.text_area(
                    "Code to Type",
                    value="from core.olap_warehouse import OLAPCube\n\ncube = OLAPCube.from_warehouse()\nprint(cube.pivot('feature_name', 'memory_layer'))",
                    height=85,
                    key="p3_code_body",
                )
                if st.button("Add Code Typing Clip", use_container_width=True):
                    timeline.append({
                        "id": uuid.uuid4().hex[:6],
                        "type": "code_typing",
                        "label": f"Code: {code_win}",
                        "window_title": code_win,
                        "code": code_body,
                        "duration": 4.0,
                        "transition": "Crossfade",
                        "transition_dur": 0.6,
                    })
                    st.toast("Added Animated Code Typing clip!")
                    st.rerun()

            with pc2:
                st.markdown("**Animated Growing Bar Chart**")
                ch_title = st.text_input("Chart Title", value="Chandu AI Lab Feature Usage", key="p3_ch_title")
                ch_spec = st.text_area(
                    "Label:Value pairs",
                    value="Brain:117, OLAP 3D:64, Game Lab:42, Video:31",
                    height=85,
                    key="p3_ch_spec",
                )
                if st.button("Add Animated Chart Clip", use_container_width=True):
                    timeline.append({
                        "id": uuid.uuid4().hex[:6],
                        "type": "metric_chart",
                        "label": f"Chart: {ch_title[:18]}",
                        "title": ch_title,
                        "metrics": ch_spec,
                        "duration": 3.5,
                        "transition": "Crossfade",
                        "transition_dur": 0.6,
                    })
                    st.toast("Added Animated Chart clip!")
                    st.rerun()

            with pc3:
                st.markdown("**Local AI B-Roll (Automatic1111)**")
                sd_url = st.text_input("A1111 URL", value="http://127.0.0.1:7860", key="p3_sd_url")
                sd_prompt = st.text_area("B-Roll Image Prompt", placeholder="Futuristic dark gold AI command center, cinematic lighting, 4k", height=85, key="p3_sd_prompt")
                if st.button("Generate AI B-Roll Clip", use_container_width=True, disabled=(not sd_prompt.strip())):
                    with st.spinner("Generating AI B-Roll via Automatic1111..."):
                        try:
                            broll_p = generate_ai_broll_image(sd_prompt.strip(), sd_url=sd_url)
                            thumb = extract_thumbnail(broll_p, "image")
                            timeline.append({
                                "id": uuid.uuid4().hex[:6],
                                "type": "image",
                                "label": f"B-Roll: {sd_prompt.strip()[:18]}",
                                "path": broll_p,
                                "thumb": thumb,
                                "caption": "",
                                "duration": 3.5,
                                "transition": "Crossfade",
                                "transition_dur": 0.6,
                            })
                            st.toast("Added AI B-Roll clip to timeline!")
                            st.rerun()
                        except Exception as exc:
                            st.warning(f"A1111 B-Roll unavailable: {exc}")

        st.divider()

        # --- TIMELINE FILMSTRIP & PER-CLIP CONTROLS ---
        if not timeline:
            st.info("Your timeline is empty. Upload a video/image above, add a Motion Card, or generate an AI Storyboard in Tab 2 and send it here!")
        else:
            st.subheader("2. Timeline Filmstrip & Clip Controls")

            # Visual Filmstrip Row
            strip_cols = st.columns(min(6, len(timeline)))
            for idx, clip in enumerate(timeline[:6]):
                with strip_cols[idx]:
                    if clip.get("thumb") and os.path.exists(clip["thumb"]):
                        st.image(clip["thumb"], use_container_width=True)
                    else:
                        st.markdown(
                            f"<div style='background:#162036; border:1px solid #f3c63f; border-radius:8px; padding:18px 8px; text-align:center; font-size:11px; color:#f3c63f; font-weight:700;'>{clip['type'].upper()}<br/>{clip['label'][:16]}</div>",
                            unsafe_allow_html=True,
                        )
                    st.caption(f"#{idx + 1} · {clip['label'][:18]}")

            # Per-clip editable inspector cards
            for idx, clip in enumerate(list(timeline)):
                cid = clip["id"]
                header_tag = f"Clip #{idx + 1} [{clip['type'].upper()}] — {clip['label']}"
                with st.expander(header_tag, expanded=(idx == len(timeline) - 1)):
                    # Reorder / Duplicate / Delete toolbar
                    b1, b2, b3, b4 = st.columns(4)
                    if b1.button("▲ Move Up", key=f"up_{cid}", disabled=(idx == 0), use_container_width=True):
                        timeline[idx - 1], timeline[idx] = timeline[idx], timeline[idx - 1]
                        st.rerun()
                    if b2.button("▼ Move Down", key=f"dn_{cid}", disabled=(idx == len(timeline) - 1), use_container_width=True):
                        timeline[idx + 1], timeline[idx] = timeline[idx], timeline[idx + 1]
                        st.rerun()
                    if b3.button("⧉ Duplicate", key=f"dup_{cid}", use_container_width=True):
                        clone = dict(clip)
                        clone["id"] = uuid.uuid4().hex[:6]
                        timeline.insert(idx + 1, clone)
                        st.rerun()
                    if b4.button("✕ Remove", key=f"del_{cid}", use_container_width=True):
                        timeline.pop(idx)
                        st.rerun()

                    if clip["type"] == "video":
                        max_d = max(0.5, float(clip.get("source_duration", 5.0)))
                        vc1, vc2, vc3 = st.columns([2.2, 1.0, 1.0])
                        with vc1:
                            trim_range = st.slider(
                                "Trim Start → End (sec)",
                                min_value=0.0,
                                max_value=max_d,
                                value=(float(clip.get("start_sec", 0.0)), min(max_d, float(clip.get("end_sec", max_d)))),
                                step=0.1,
                                key=f"trim_{cid}",
                            )
                            clip["start_sec"], clip["end_sec"] = trim_range[0], trim_range[1]
                        with vc2:
                            clip["speed"] = st.select_slider(
                                "Speed",
                                options=[0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0],
                                value=float(clip.get("speed", 1.0)),
                                key=f"spd_{cid}",
                            )
                        with vc3:
                            clip["reverse"] = st.checkbox("Reverse", value=bool(clip.get("reverse", False)), key=f"rev_{cid}")
                            clip["mute"] = st.checkbox("Mute Audio", value=bool(clip.get("mute", False)), key=f"mute_{cid}")

                    elif clip["type"] == "image":
                        ic1, ic2 = st.columns([1, 2])
                        clip["duration"] = ic1.slider("Duration (s)", 1.5, 10.0, float(clip.get("duration", 3.5)), 0.5, key=f"dur_{cid}")
                        clip["caption"] = ic2.text_input("Caption Overlay", value=clip.get("caption", ""), key=f"cap_{cid}")

                    elif clip["type"] == "motion_scene":
                        mc1, mc2, mc3 = st.columns([1, 2, 1])
                        clip["tag"] = mc1.text_input("Tag", value=clip.get("tag", "SCENE"), key=f"mtag_{cid}")
                        clip["title"] = mc2.text_input("Headline", value=clip.get("title", ""), key=f"mttl_{cid}")
                        clip["duration"] = mc3.slider("Duration (s)", 1.5, 12.0, float(clip.get("duration", 3.0)), 0.5, key=f"mdur_{cid}")
                        clip["body"] = st.text_area("Body Text", value=clip.get("body", ""), height=60, key=f"mbdy_{cid}")

                    elif clip["type"] == "code_typing":
                        cc1, cc2 = st.columns([2, 1])
                        clip["window_title"] = cc1.text_input("IDE Window Title", value=clip.get("window_title", "app.py"), key=f"cwin_{cid}")
                        clip["duration"] = cc2.slider("Duration (s)", 2.0, 12.0, float(clip.get("duration", 4.0)), 0.5, key=f"cdur_{cid}")
                        clip["code"] = st.text_area("Code", value=clip.get("code", ""), height=90, key=f"ccode_{cid}")

                    elif clip["type"] == "metric_chart":
                        ch1, ch2 = st.columns([2, 1])
                        clip["title"] = ch1.text_input("Chart Title", value=clip.get("title", "Metrics"), key=f"chttl_{cid}")
                        clip["duration"] = ch2.slider("Duration (s)", 2.0, 10.0, float(clip.get("duration", 3.5)), 0.5, key=f"chdur_{cid}")
                        clip["metrics"] = st.text_input("Label:Value pairs", value=clip.get("metrics", ""), key=f"chmet_{cid}")

                    # Phase 2: Per-clip Voiceover Narration
                    clip["narration"] = st.text_input(
                        "Voiceover Script (optional — defaults to Body/Caption)",
                        value=clip.get("narration", clip.get("body", clip.get("caption", ""))),
                        key=f"narr_{cid}",
                    )
                    if clip.get("voiceover_path") and os.path.exists(clip["voiceover_path"]):
                        vc_a, vc_b = st.columns([3, 1])
                        vc_a.audio(clip["voiceover_path"])
                        if vc_b.button("Clear Voiceover", key=f"clrvo_{cid}", use_container_width=True):
                            clip.pop("voiceover_path", None)
                            st.rerun()

                    # Transition to next clip
                    if idx < len(timeline) - 1:
                        tr1, tr2 = st.columns([1.6, 1])
                        trans_keys = list(XFADE_TRANSITIONS.keys())
                        cur_tr = clip.get("transition", "Crossfade")
                        clip["transition"] = tr1.selectbox(
                            "Transition to Next Clip",
                            trans_keys,
                            index=trans_keys.index(cur_tr) if cur_tr in trans_keys else 1,
                            key=f"tr_{cid}",
                        )
                        clip["transition_dur"] = tr2.slider(
                            "Transition Duration (s)",
                            0.2, 1.5,
                            float(clip.get("transition_dur", 0.6)),
                            0.1,
                            key=f"trd_{cid}",
                        )

            st.divider()

            # --- PHASE 2 & 3: AI VOICEOVER, AUTO-CAPTIONS & OVERLAYS ---
            st.subheader("3. Voiceover, Auto-Captions & Branding Overlays")
            vo_tab, cap_tab, ov_tab = st.tabs([
                "Offline AI Voiceover (TTS)",
                "Auto-Captions & Subtitle Burn-in",
                "Logo Watermark & Lower-Third",
            ])

            with vo_tab:
                win_voices = list_windows_voices()
                v1, v2, v3, v4 = st.columns([1.4, 1.6, 0.9, 1.3])
                tts_engine = v1.selectbox("TTS Engine", ["Windows Offline TTS", "Piper CLI", "Kokoro Local API"], index=0)
                if tts_engine == "Windows Offline TTS":
                    tts_voice = v2.selectbox("System Voice", ["(Default)"] + win_voices, index=0)
                    tts_voice = "" if tts_voice == "(Default)" else tts_voice
                elif tts_engine == "Piper CLI":
                    tts_voice = v2.text_input("Piper .onnx Model Path", value="en_US-lessac-medium.onnx")
                else:
                    tts_voice = v2.text_input("Kokoro Voice ID", value="af_heart")
                tts_rate = v3.slider("Speed", -3, 3, 0)
                auto_sync_dur = v4.checkbox("Auto-Sync Clip Duration", value=True)

                if st.button("Generate Voiceover for All Clips", use_container_width=True):
                    gen_count = 0
                    with st.spinner(f"Synthesizing narration with {tts_engine}..."):
                        for clip in timeline:
                            script = str(clip.get("narration") or clip.get("body") or clip.get("caption") or "").strip()
                            if not script:
                                continue
                            try:
                                wav_p, vo_dur = generate_tts_voiceover(
                                    script,
                                    engine=tts_engine,
                                    voice=tts_voice,
                                    rate=tts_rate,
                                )
                                clip["voiceover_path"] = wav_p
                                if auto_sync_dur and clip["type"] in ("motion_scene", "image"):
                                    clip["duration"] = round(max(float(clip.get("duration", 3.0)), vo_dur + 0.45), 1)
                                gen_count += 1
                            except Exception as exc:
                                st.warning(f"Voiceover skipped for {clip['label']}: {exc}")
                    if gen_count:
                        st.success(f"Generated voiceover for {gen_count} clip(s)!")
                        st.rerun()

            with cap_tab:
                cc1, cc2, cc3 = st.columns([1.4, 1.4, 1.4])
                if cc1.button("Auto-Generate .SRT from Timeline", use_container_width=True):
                    st.session_state["nle_srt_text"] = build_srt_from_timeline(timeline)
                    st.toast("Generated timed .srt captions from timeline!")

                last_for_whisper = st.session_state.get("vs_last_nle_video")
                if cc2.button("Transcribe Last Export (Whisper)", use_container_width=True, disabled=(not last_for_whisper)):
                    with st.spinner("Transcribing audio with local Whisper..."):
                        try:
                            srt_out, backend = transcribe_video_to_srt(last_for_whisper["path"])
                            st.session_state["nle_srt_text"] = srt_out
                            st.toast(f"Transcribed via {backend}!")
                        except Exception as exc:
                            st.warning(str(exc))

                caption_style = cc3.selectbox("Caption Style", list(CAPTION_STYLES.keys()), index=0)

                srt_text = st.text_area(
                    "Editable Subtitles (.SRT format)",
                    value=st.session_state.get("nle_srt_text", ""),
                    height=130,
                    placeholder="1\n00:00:00,000 --> 00:00:03,000\nWelcome to Chandu AI Lab!",
                )
                st.session_state["nle_srt_text"] = srt_text

                cb1, cb2, cb3 = st.columns([1.3, 1.5, 1.0])
                burn_captions = cb1.checkbox("Burn .SRT Captions", value=bool(srt_text.strip()))
                karaoke_captions = cb2.checkbox("Word-by-Word Gold Karaoke (CapCut Style)", value=False)
                if srt_text.strip():
                    cb3.download_button(
                        "Download .SRT",
                        data=srt_text.encode("utf-8"),
                        file_name="chandu_captions.srt",
                        mime="text/plain",
                        use_container_width=True,
                    )

            with ov_tab:
                o1, o2, o3, o4 = st.columns([1.6, 1.1, 0.9, 0.9])
                logo_file = o1.file_uploader("Logo / Watermark PNG", type=["png", "jpg", "webp"], key="nle_logo_up")
                logo_corner = o2.selectbox("Position", ["Top-Right", "Top-Left", "Bottom-Right", "Bottom-Left"], index=0)
                logo_width = o3.slider("Width (px)", 60, 260, 120, 10)
                logo_opacity = o4.slider("Opacity", 0.2, 1.0, 0.85, 0.05)

                lt1, lt2, lt3 = st.columns([1.4, 1.8, 0.9])
                lt_name = lt1.text_input("Lower-Third Name (optional)", placeholder="e.g. Chandrajit (CK Lab)", key="nle_lt_name")
                lt_sub = lt2.text_input("Lower-Third Role / Subtitle", placeholder="e.g. Creator of Chandu AI Lab", key="nle_lt_sub")
                lt_dur = lt3.slider("Show (sec)", 2.0, 12.0, 5.0, 0.5, key="nle_lt_dur")

                st.markdown("**Phase 5: Picture-in-Picture (PiP) / Split-Screen Overlay**")
                pp1, pp2, pp3 = st.columns([1.6, 1.5, 0.9])
                pip_file = pp1.file_uploader("Secondary Video Clip (Webcam/Demo MP4)", type=["mp4", "mov", "webm"], key="nle_pip_up")
                pip_layout = pp2.selectbox(
                    "Layout",
                    [
                        "Picture-in-Picture (Bottom-Right)",
                        "Picture-in-Picture (Top-Right)",
                        "Picture-in-Picture (Bottom-Left)",
                        "Picture-in-Picture (Top-Left)",
                        "Split-Screen (Left / Right)",
                    ],
                    index=0,
                    key="nle_pip_layout",
                )
                pip_scale = pp3.slider("PiP Size", 0.18, 0.45, 0.28, 0.02, key="nle_pip_scale")

            st.divider()

            # --- COLOR GRADING, AUDIO & EXPORT ---
            st.subheader("4. Color Grading, Music Mix & Export")
            g1, g2, g3, g4 = st.columns([1.5, 1, 1, 1])
            with g1:
                color_preset = st.selectbox("Cinema LUT Preset", list(COLOR_PRESETS.keys()), index=0)
            with g2:
                brightness = st.slider("Brightness", -0.25, 0.25, 0.0, 0.02)
            with g3:
                contrast = st.slider("Contrast", 0.6, 1.6, 1.0, 0.05)
            with g4:
                saturation = st.slider("Saturation", 0.0, 1.8, 1.0, 0.05)

            f1, f2, f3, f4, f5 = st.columns([0.9, 1.0, 1.4, 0.9, 0.9])
            sharpen = f1.checkbox("Sharpen", value=False)
            vignette = f2.checkbox("Cinema Vignette", value=False)
            bgm_file = f3.file_uploader("Background Music (MP3/WAV)", type=["mp3", "wav", "m4a"], key="nle_bgm")
            bgm_vol = f4.slider("Music Vol", 0.05, 1.0, 0.30, 0.05)
            auto_duck = f5.checkbox("Auto-Duck", value=True, help="Automatically lowers music while voiceover speaks")

            ex1, ex2, ex3, ex4 = st.columns([1.8, 1.3, 0.8, 1.3])
            proj_title = ex1.text_input("Project Export Name", value="CK_Lab_Showcase", key="nle_proj_title")
            exp_res = ex2.selectbox("Export Resolution", list(res_map.keys()), index=0, key="nle_res")
            exp_fps = ex3.selectbox("FPS", [24, 30], index=0, key="nle_fps")
            with ex4:
                st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                do_export = st.button("Export Timeline MP4", type="primary", use_container_width=True)

            if do_export:
                prog = st.progress(0.0, text="Starting NLE render...")
                tmp_bgm = _save_temp_audio(bgm_file)
                tmp_logo = _save_uploaded_media(logo_file, "logo") if logo_file is not None else None
                tmp_pip = _save_uploaded_media(pip_file, "pip") if pip_file is not None else None
                grade_cfg = {
                    "preset": color_preset,
                    "brightness": brightness,
                    "contrast": contrast,
                    "saturation": saturation,
                    "sharpen": sharpen,
                    "vignette": vignette,
                }
                ov_cfg = {
                    "logo_path": tmp_logo,
                    "logo_corner": logo_corner,
                    "logo_width": logo_width,
                    "logo_opacity": logo_opacity,
                    "lower_third_name": lt_name,
                    "lower_third_sub": lt_sub,
                    "lower_third_duration": lt_dur,
                }
                pip_cfg = {
                    "secondary_path": tmp_pip,
                    "layout": pip_layout,
                    "pip_scale": pip_scale,
                }
                try:
                    meta = render_timeline_project(
                        clips=timeline,
                        title=proj_title.strip() or "CK_Lab_Edit",
                        resolution=res_map[exp_res],
                        fps=exp_fps,
                        color_grade=grade_cfg,
                        bg_music_path=tmp_bgm,
                        bg_music_volume=bgm_vol,
                        auto_duck=auto_duck,
                        srt_content=srt_text if burn_captions else "",
                        caption_style=caption_style,
                        karaoke_captions=karaoke_captions,
                        overlays=ov_cfg,
                        pip_config=pip_cfg,
                        progress_callback=lambda p, msg: prog.progress(min(1.0, p), text=msg),
                    )
                    st.session_state["vs_last_nle_video"] = meta
                    log_feature_access(
                        feature_name="Video Studio",
                        action_type="nle_timeline_export",
                        session_id=st.session_state.get("olap_session_id", "default"),
                        duration_sec=meta["duration_sec"],
                        model_or_engine=f"ffmpeg_nle+{color_preset}",
                        payload_size=int(meta["size_kb"] * 1024),
                        memory_layer="Media & Video Store",
                        memory_kb=meta["size_kb"],
                        details=f"{meta['title']} ({meta['clips']} clips, {meta['resolution']})",
                    )
                    st.success(f"Exported **{meta['filename']}** — {meta['duration_sec']}s ({meta['size_kb']} KB)")
                except Exception as exc:
                    st.error(f"NLE Export failed: {exc}")
                finally:
                    if tmp_bgm and os.path.exists(tmp_bgm):
                        os.remove(tmp_bgm)

            last_nle = st.session_state.get("vs_last_nle_video")
            if last_nle and Path(last_nle["path"]).exists():
                st.divider()
                st.subheader("Exported NLE Video Preview")
                vbytes = Path(last_nle["path"]).read_bytes()
                st.video(vbytes)
                dl1, dl2 = st.columns(2)
                dl1.download_button(
                    "Download Exported MP4",
                    data=vbytes,
                    file_name=last_nle["filename"],
                    mime="video/mp4",
                    type="primary",
                    use_container_width=True,
                )
                if dl2.button("Export as Animated GIF", use_container_width=True):
                    with st.spinner("Generating palette-optimized GIF..."):
                        try:
                            gif_p = export_mp4_to_gif(last_nle["path"])
                            st.session_state["vs_last_gif"] = str(gif_p)
                        except Exception as exc:
                            st.error(str(exc))
                last_gif = st.session_state.get("vs_last_gif")
                if last_gif and Path(last_gif).exists():
                    st.download_button(
                        "Download Animated GIF",
                        data=Path(last_gif).read_bytes(),
                        file_name=Path(last_gif).name,
                        mime="image/gif",
                        use_container_width=True,
                    )

    # =========================================================================
    # TAB 2: AI STORYBOARD GENERATOR (CAN SEND DIRECTLY TO NLE TIMELINE!)
    # =========================================================================
    with tab_ai:
        showcase_vid = is_showcase_mode()
        if showcase_vid:
            st.subheader("Instant Motion Storyboard Generator")
        else:
            st.subheader("Generate AI Video Storyboard with Local Ollama")
        topic = st.text_area(
            "Video Prompt / Topic",
            value=st.session_state.get("vs_topic", ""),
            placeholder="e.g. Introducing CK Lab: A 100% Local Personal AI OS with 3D OLAP Cube, RL Game Lab & Video Studio...",
            height=90,
        )
        st.session_state["vs_topic"] = topic

        if showcase_vid:
            ac1, ac2, ac3 = st.columns(3)
            ai_theme = ac1.selectbox("Theme", list(THEMES.keys()), index=0, key="ai_theme")
            ai_scenes_n = ac2.slider("Scenes", 2, 6, 4, key="ai_scenes_n")
            ai_sec = ac3.slider("Sec / Scene", 2.0, 6.0, 3.5, 0.5, key="ai_sec")
            ai_model = ""
        else:
            ac1, ac2, ac3, ac4 = st.columns(4)
            ai_theme = ac1.selectbox("Theme", list(THEMES.keys()), index=0, key="ai_theme")
            ai_scenes_n = ac2.slider("Scenes", 2, 7, 5, key="ai_scenes_n")
            ai_sec = ac3.slider("Sec / Scene", 2.0, 6.0, 3.5, 0.5, key="ai_sec")
            model_opts = list(dict.fromkeys(["mistral:latest", "llama3:latest", "qwen3:14b", *MODEL_MAP.values()]))
            ai_model = ac4.selectbox("Ollama Model", model_opts, index=0, key="ai_model")

        ab1, ab2, ab3 = st.columns(3)
        if ab1.button("Generate Storyboard" if showcase_vid else "Generate AI Storyboard", use_container_width=True) and topic.strip():
            if showcase_vid:
                scenes = _fallback_storyboard(topic.strip(), num_scenes=ai_scenes_n)
                src = "Instant Motion Template Engine"
                st.session_state["vs_ai_scenes"] = scenes
                st.session_state["vs_ai_src"] = src
                st.toast(f"Storyboard ready via {src}")
            else:
                with st.spinner(f"Writing {ai_scenes_n}-scene script with {ai_model}..."):
                    scenes, src = generate_storyboard_ollama(topic.strip(), num_scenes=ai_scenes_n, model=ai_model)
                    st.session_state["vs_ai_scenes"] = scenes
                    st.session_state["vs_ai_src"] = src
                    st.toast(f"Storyboard generated via {src}")

        ai_scenes = st.session_state.get("vs_ai_scenes", [])
        if ab2.button("Send Scenes to NLE Timeline →", type="primary", use_container_width=True, disabled=(not ai_scenes)):
            for sc in ai_scenes:
                timeline.append({
                    "id": uuid.uuid4().hex[:6],
                    "type": "motion_scene",
                    "label": sc.get("title", "AI Scene")[:28],
                    "tag": sc.get("tag", "SCENE"),
                    "title": sc.get("title", ""),
                    "body": sc.get("body", ""),
                    "theme": ai_theme,
                    "duration": ai_sec,
                    "transition": "Crossfade",
                    "transition_dur": 0.6,
                })
            st.toast(f"Added {len(ai_scenes)} AI scenes to NLE Timeline!")
            st.rerun()

        if ab3.button("Quick Render MP4 Now", use_container_width=True, disabled=(not ai_scenes)):
            prog = st.progress(0.0, text="Rendering...")
            meta = render_mp4_video(
                scenes=ai_scenes,
                title=topic.strip()[:40] or "AI_Video",
                theme_name=ai_theme,
                resolution=(1280, 720),
                fps=24,
                seconds_per_scene=ai_sec,
                progress_callback=lambda p, msg: prog.progress(min(1.0, p), text=msg),
            )
            st.success(f"Rendered **{meta['filename']}** ({meta['size_kb']} KB)")
            st.video(Path(meta["path"]).read_bytes())

        if ai_scenes:
            st.divider()
            for idx, sc in enumerate(ai_scenes):
                with st.expander(f"Scene {idx + 1}: [{sc.get('tag', '')}] {sc.get('title', '')}", expanded=(idx == 0)):
                    sc["tag"] = st.text_input("Tag", value=sc.get("tag", ""), key=f"ais_t_{idx}")
                    sc["title"] = st.text_input("Headline", value=sc.get("title", ""), key=f"ais_h_{idx}")
                    sc["body"] = st.text_area("Body", value=sc.get("body", ""), height=64, key=f"ais_b_{idx}")

    # =========================================================================
    # TAB 3: VIDEO GALLERY (WITH "ADD TO TIMELINE")
    # =========================================================================
    with tab_gallery:
        videos = list_generated_videos()
        if not videos:
            st.info("No videos rendered yet.")
        else:
            for idx, v in enumerate(videos):
                with st.expander(f"{v['title']} — {v['filename']} ({v['size_kb']} KB)", expanded=(idx == 0)):
                    p = Path(v["path"])
                    if p.exists():
                        vbytes = p.read_bytes()
                        st.video(vbytes)
                        gc1, gc2, gc3 = st.columns([1.4, 1.4, 0.8])
                        gc1.download_button(
                            "Download MP4",
                            data=vbytes,
                            file_name=v["filename"],
                            mime="video/mp4",
                            key=f"gal_dl_{idx}",
                            use_container_width=True,
                        )
                        if gc2.button("+ Add to NLE Timeline", key=f"gal_add_{idx}", use_container_width=True):
                            info = probe_video(str(p))
                            thumb = extract_thumbnail(str(p), "video")
                            timeline.append({
                                "id": uuid.uuid4().hex[:6],
                                "type": "video",
                                "label": v["filename"],
                                "path": str(p),
                                "thumb": thumb,
                                "source_duration": info["duration"],
                                "start_sec": 0.0,
                                "end_sec": info["duration"],
                                "speed": 1.0,
                                "reverse": False,
                                "mute": False,
                                "transition": "Crossfade",
                                "transition_dur": 0.6,
                            })
                            st.toast(f"Added {v['filename']} to NLE Timeline!")
                            st.rerun()
                        if gc3.button("Delete", key=f"gal_del_{idx}", use_container_width=True):
                            p.unlink(missing_ok=True)
                            p.with_suffix(".json").unlink(missing_ok=True)
                            st.rerun()
