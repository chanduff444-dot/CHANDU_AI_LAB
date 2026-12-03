"""
Chandu AI Lab — Video Studio Page
=================================
Local HD MP4 video generation studio supporting:
  1. Prompt -> AI Storyboard -> Motion Graphics HD MP4 (Ollama + PIL + FFmpeg)
  2. Images -> Ken Burns Pan & Zoom HD MP4
  3. Local Video Gallery (Play, Download, Delete)
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import streamlit as st
from PIL import Image

from config.models import MODEL_MAP
from core.olap_warehouse import log_feature_access
from core.video_engine import (
    THEMES,
    check_ffmpeg,
    generate_storyboard_ollama,
    list_generated_videos,
    render_images_to_mp4,
    render_mp4_video,
)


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
        "AI Video Studio",
        "Generate real HD MP4 videos locally from text prompts or images with Ollama + FFmpeg",
    )

    ffmpeg_ok = check_ffmpeg()
    videos = list_generated_videos()
    total_mb = round(sum(v.get("size_kb", 0.0) for v in videos) / 1024.0, 2)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        stat_card("Engine", "FFmpeg OK" if ffmpeg_ok else "Missing", color="#00897b" if ffmpeg_ok else "#d93025")
    with k2:
        stat_card("Videos Rendered", str(len(videos)), color="#1a73e8")
    with k3:
        stat_card("Storage (MB)", f"{total_mb:.2f}", color="#7c4dff")
    with k4:
        stat_card("Visual Themes", str(len(THEMES)), color="#f29900")

    if not ffmpeg_ok:
        st.error("FFmpeg is not installed or not in PATH. Install FFmpeg to enable MP4 video rendering.")
        return

    st.markdown("")
    tab_t2v, tab_i2v, tab_gallery = st.tabs([
        "Prompt → AI Video (MP4)",
        "Images → Ken Burns Video",
        f"Video Gallery ({len(videos)})",
    ])

    res_map = {
        "720p HD (1280×720)": (1280, 720),
        "1080p Full HD (1920×1080)": (1920, 1080),
        "Square Social (720×720)": (720, 720),
        "Vertical Reel (720×1280)": (720, 1280),
    }

    # =========================================================================
    # TAB 1: TEXT-TO-VIDEO AI STORYBOARD + MOTION GRAPHICS MP4
    # =========================================================================
    with tab_t2v:
        st.subheader("1. Describe Your Video")
        topic = st.text_input(
            "Video Topic / Prompt",
            value=st.session_state.get("vs_topic", ""),
            placeholder="e.g. How OLAP Data Cubes Power Big Data Analytics in 20 Seconds",
        )
        st.session_state["vs_topic"] = topic

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            theme_name = st.selectbox("Visual Theme", list(THEMES.keys()), index=0)
        with c2:
            res_label = st.selectbox("Resolution", list(res_map.keys()), index=0)
        with c3:
            num_scenes = st.slider("Scenes", 2, 7, 4)
        with c4:
            sec_per_scene = st.slider("Sec / Scene", 2.0, 6.0, 3.0, step=0.5)

        c5, c6, c7 = st.columns([1.2, 0.8, 1.4])
        with c5:
            model_opts = list(dict.fromkeys(["mistral:latest", "llama3:latest", "qwen3:14b", *MODEL_MAP.values()]))
            llm_model = st.selectbox("Ollama Script Model", model_opts, index=0)
        with c6:
            fps = st.selectbox("FPS", [24, 30], index=0)
        with c7:
            audio_file = st.file_uploader("Optional Audio / Voiceover (MP3/WAV)", type=["mp3", "wav", "m4a"], key="t2v_audio")

        btn_col1, btn_col2 = st.columns(2)
        if btn_col1.button("Generate AI Storyboard", use_container_width=True) and topic.strip():
            with st.spinner(f"Writing {num_scenes}-scene storyboard with {llm_model}..."):
                scenes, source = generate_storyboard_ollama(topic.strip(), num_scenes=num_scenes, model=llm_model)
                st.session_state["vs_scenes"] = scenes
                st.session_state["vs_storyboard_source"] = source
                st.toast(f"Storyboard ready via {source}")

        scenes = st.session_state.get("vs_scenes", [])
        if scenes:
            st.divider()
            st.subheader(f"2. Review & Edit Storyboard ({st.session_state.get('vs_storyboard_source', 'Custom')})")
            edited_scenes = []
            for idx, sc in enumerate(scenes):
                with st.expander(f"Scene {idx + 1}: [{sc.get('tag', '')}] {sc.get('title', '')}", expanded=(idx == 0)):
                    ec1, ec2 = st.columns([1, 2.5])
                    tag = ec1.text_input("Tag", value=sc.get("tag", f"SCENE {idx + 1}"), key=f"vs_tag_{idx}")
                    title = ec2.text_input("Headline", value=sc.get("title", ""), key=f"vs_title_{idx}")
                    body = st.text_area("Visual Text / Narration", value=sc.get("body", ""), height=68, key=f"vs_body_{idx}")
                    edited_scenes.append({"tag": tag, "title": title, "body": body})
            st.session_state["vs_scenes"] = edited_scenes

        if btn_col2.button("Render HD MP4 Video", type="primary", use_container_width=True):
            if not topic.strip() and not scenes:
                st.warning("Enter a video topic or generate a storyboard first.")
            else:
                render_scenes = st.session_state.get("vs_scenes")
                if not render_scenes:
                    with st.spinner("Generating storyboard automatically..."):
                        render_scenes, _ = generate_storyboard_ollama(topic.strip(), num_scenes=num_scenes, model=llm_model)
                        st.session_state["vs_scenes"] = render_scenes

                prog_bar = st.progress(0, text="Initializing FFmpeg encoder...")
                tmp_audio = _save_temp_audio(audio_file)
                try:
                    meta = render_mp4_video(
                        scenes=render_scenes,
                        title=topic.strip() or "Chandu AI Video",
                        theme_name=theme_name,
                        resolution=res_map[res_label],
                        fps=fps,
                        seconds_per_scene=sec_per_scene,
                        audio_path=tmp_audio,
                        progress_callback=lambda p, msg: prog_bar.progress(min(1.0, p), text=msg),
                    )
                    prog_bar.progress(1.0, text="Render complete!")
                    st.session_state["vs_last_video"] = meta
                    log_feature_access(
                        feature_name="Video Studio",
                        action_type="render_text_to_video",
                        session_id=st.session_state.get("olap_session_id", "default"),
                        duration_sec=meta["duration_sec"],
                        model_or_engine=f"ffmpeg+{llm_model}",
                        payload_size=int(meta["size_kb"] * 1024),
                        memory_layer="Media & Video Store",
                        memory_kb=meta["size_kb"],
                        details=f"{meta['title']} ({meta['resolution']}, {meta['fps']}fps)",
                    )
                    st.success(f"Rendered **{meta['filename']}** ({meta['size_kb']} KB, {meta['duration_sec']}s)")
                except Exception as exc:
                    st.error(f"Video render failed: {exc}")
                finally:
                    if tmp_audio and os.path.exists(tmp_audio):
                        os.remove(tmp_audio)

        last_vid = st.session_state.get("vs_last_video")
        if last_vid and Path(last_vid["path"]).exists():
            st.divider()
            st.subheader("Generated Video Preview")
            video_bytes = Path(last_vid["path"]).read_bytes()
            st.video(video_bytes)
            st.download_button(
                "Download MP4 Video",
                data=video_bytes,
                file_name=last_vid["filename"],
                mime="video/mp4",
                type="primary",
                use_container_width=True,
            )

    # =========================================================================
    # TAB 2: IMAGES -> KEN BURNS PAN & ZOOM VIDEO
    # =========================================================================
    with tab_i2v:
        st.subheader("Turn Images into a Smooth Ken Burns MP4 Video")
        uploaded_imgs = st.file_uploader(
            "Upload 1 or more images (PNG/JPG/WEBP)",
            type=["png", "jpg", "jpeg", "webp"],
            accept_multiple_files=True,
            key="i2v_imgs",
        )
        ic1, ic2, ic3 = st.columns(3)
        with ic1:
            i2v_title = st.text_input("Video Title", value="Chandu Visual Reel", key="i2v_title")
        with ic2:
            i2v_res = st.selectbox("Resolution", list(res_map.keys()), index=0, key="i2v_res")
        with ic3:
            i2v_sec = st.slider("Seconds per Image", 2.0, 6.0, 3.0, step=0.5, key="i2v_sec")

        i2v_audio = st.file_uploader("Optional Audio Track (MP3/WAV)", type=["mp3", "wav", "m4a"], key="i2v_audio")

        captions = []
        if uploaded_imgs:
            st.markdown("**Optional Captions**")
            for idx, uf in enumerate(uploaded_imgs):
                cap = st.text_input(f"Caption for {uf.name}", value="", key=f"i2v_cap_{idx}")
                captions.append(cap)

            if st.button("Render Ken Burns MP4", type="primary", use_container_width=True):
                prog = st.progress(0, text="Preparing images...")
                tmp_audio = _save_temp_audio(i2v_audio)
                try:
                    items = [(Image.open(uf), captions[i]) for i, uf in enumerate(uploaded_imgs)]
                    meta = render_images_to_mp4(
                        image_items=items,
                        title=i2v_title.strip() or "Image Reel",
                        resolution=res_map[i2v_res],
                        fps=24,
                        seconds_per_image=i2v_sec,
                        audio_path=tmp_audio,
                        progress_callback=lambda p, msg: prog.progress(min(1.0, p), text=msg),
                    )
                    prog.progress(1.0, text="Render complete!")
                    log_feature_access(
                        feature_name="Video Studio",
                        action_type="render_image_to_video",
                        session_id=st.session_state.get("olap_session_id", "default"),
                        duration_sec=meta["duration_sec"],
                        model_or_engine="ffmpeg+ken_burns",
                        payload_size=int(meta["size_kb"] * 1024),
                        memory_layer="Media & Video Store",
                        memory_kb=meta["size_kb"],
                        details=f"{meta['title']} ({len(items)} images)",
                    )
                    video_bytes = Path(meta["path"]).read_bytes()
                    st.success(f"Rendered **{meta['filename']}** ({meta['size_kb']} KB)")
                    st.video(video_bytes)
                    st.download_button(
                        "Download Ken Burns MP4",
                        data=video_bytes,
                        file_name=meta["filename"],
                        mime="video/mp4",
                        use_container_width=True,
                    )
                except Exception as exc:
                    st.error(f"Ken Burns render failed: {exc}")
                finally:
                    if tmp_audio and os.path.exists(tmp_audio):
                        os.remove(tmp_audio)

    # =========================================================================
    # TAB 3: GENERATED VIDEO GALLERY
    # =========================================================================
    with tab_gallery:
        videos = list_generated_videos()
        if not videos:
            st.info("No videos rendered yet. Create your first HD MP4 in the tabs above!")
        else:
            for idx, v in enumerate(videos):
                with st.expander(f"{v['title']} — {v['filename']} ({v['size_kb']} KB)", expanded=(idx == 0)):
                    p = Path(v["path"])
                    if p.exists():
                        vbytes = p.read_bytes()
                        st.video(vbytes)
                        gc1, gc2 = st.columns([2, 1])
                        gc1.download_button(
                            "Download MP4",
                            data=vbytes,
                            file_name=v["filename"],
                            mime="video/mp4",
                            key=f"gal_dl_{idx}",
                            use_container_width=True,
                        )
                        if gc2.button("Delete", key=f"gal_del_{idx}", use_container_width=True):
                            p.unlink(missing_ok=True)
                            p.with_suffix(".json").unlink(missing_ok=True)
                            st.rerun()
