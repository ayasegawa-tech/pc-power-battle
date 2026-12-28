"""GIF animation exporter for Tag Battle matches."""

from typing import Dict, Any, List, Tuple, Optional
import os
import math
from PIL import Image, ImageDraw, ImageFont


def export_gif(
    match_data: Dict[str, Any],
    output_path: str,
    img_size: int = 600,
    fps: int = 30,
    max_frames: int = 400,
    trail_length: int = 6,
) -> str:
    """
    Render a match history to an animated GIF.

    Args:
        match_data: Match dictionary returned by Game.run()
        output_path: Target path for the .gif file
        img_size: Dimension of the square GIF in pixels
        fps: Target frames per second
        max_frames: Maximum number of frames in GIF to control file size
        trail_length: Number of past steps to render movement trails

    Returns:
        Absolute path to the created GIF.
    """
    frames_data = match_data.get("frames", [])
    if not frames_data:
        raise ValueError("Match data has no frames.")

    # Calculate frame skip to keep GIF responsive and compact
    total_turns = len(frames_data)
    skip = max(1, math.ceil(total_turns / max_frames))

    selected_frames = frames_data[::skip]
    # Ensure final frame is included
    if frames_data[-1] not in selected_frames:
        selected_frames.append(frames_data[-1])

    # UI constants
    margin = 40
    field_size = img_size - margin * 2
    bg_color = (15, 23, 42)        # Slate 900
    field_bg = (30, 41, 59)        # Slate 800
    border_color = (71, 85, 105)   # Slate 600
    grid_color = (51, 65, 85)      # Slate 700

    chaser_color = (244, 63, 94)    # Rose 500
    chaser_glow = (244, 63, 94, 60)
    runner_color = (6, 182, 212)    # Cyan 500
    runner_glow = (6, 182, 212, 60)
    capture_color = (250, 204, 21) # Yellow 400

    text_color = (241, 245, 249)   # Slate 100
    subtext_color = (148, 163, 184)# Slate 400

    def to_canvas_coord(x: float, y: float) -> Tuple[float, float]:
        # y is flipped in standard canvas if 0 is top, but here [0,1] is standard
        # let's map [0,1] to [margin, margin + field_size]
        cx = margin + x * field_size
        cy = margin + (1.0 - y) * field_size  # (0,0) is bottom-left
        return (cx, cy)

    # Position histories for trails
    chaser_histories: Dict[int, List[Tuple[float, float]]] = {}
    runner_histories: Dict[int, List[Tuple[float, float]]] = {}

    rendered_images: List[Image.Image] = []

    # Map all captured turns
    captures_by_turn: Dict[int, List[Dict[str, Any]]] = {}
    for ev in match_data.get("capture_events", []):
        t = ev.get("turn", 0)
        captures_by_turn.setdefault(t, []).append(ev)

    for idx, f in enumerate(selected_frames):
        turn = f.get("turn", 0)
        chasers = f.get("chasers", {})
        runners = f.get("runners", {})

        # Base Image
        img = Image.new("RGBA", (img_size, img_size), bg_color)
        draw = ImageDraw.Draw(img)

        # Field Background
        draw.rectangle(
            [margin, margin, margin + field_size, margin + field_size],
            fill=field_bg,
            outline=border_color,
            width=2,
        )

        # Subtle Grid Lines
        for g in range(1, 5):
            gx = margin + (field_size * g) / 5
            gy = margin + (field_size * g) / 5
            draw.line([(gx, margin), (gx, margin + field_size)], fill=grid_color, width=1)
            draw.line([(margin, gy), (margin + field_size, gy)], fill=grid_color, width=1)

        # Update History for active Chasers
        active_cids = {int(cid_str) for cid_str in chasers.keys()}
        for cid in list(chaser_histories.keys()):
            if cid not in active_cids:
                del chaser_histories[cid]

        for cid_str, pos in chasers.items():
            cid = int(cid_str)
            chaser_histories.setdefault(cid, []).append(tuple(pos))
            if len(chaser_histories[cid]) > trail_length:
                chaser_histories[cid].pop(0)

        # Update History for active Runners (prune captured runners so no leftover trails remain)
        active_rids = {int(rid_str) for rid_str in runners.keys()}
        for rid in list(runner_histories.keys()):
            if rid not in active_rids:
                del runner_histories[rid]

        for rid_str, pos in runners.items():
            rid = int(rid_str)
            runner_histories.setdefault(rid, []).append(tuple(pos))
            if len(runner_histories[rid]) > trail_length:
                runner_histories[rid].pop(0)

        # Draw Chaser Trails
        for cid, history in chaser_histories.items():
            if len(history) >= 2:
                pts = [to_canvas_coord(px, py) for px, py in history]
                draw.line(pts, fill=(244, 63, 94, 120), width=2)

        # Draw Runner Trails (active runners only)
        for rid, history in runner_histories.items():
            if len(history) >= 2:
                pts = [to_canvas_coord(px, py) for px, py in history]
                draw.line(pts, fill=(6, 182, 212, 120), width=2)

        # Draw Runners (Cyan circles)
        r_radius = 5
        for rid_str, pos in runners.items():
            cx, cy = to_canvas_coord(pos[0], pos[1])
            # Glow circle
            draw.ellipse(
                [cx - r_radius - 3, cy - r_radius - 3, cx + r_radius + 3, cy + r_radius + 3],
                fill=runner_glow,
            )
            # Solid entity
            draw.ellipse(
                [cx - r_radius, cy - r_radius, cx + r_radius, cy + r_radius],
                fill=runner_color,
            )

        # Draw Chasers (Rose circles)
        c_radius = 6
        for cid_str, pos in chasers.items():
            cx, cy = to_canvas_coord(pos[0], pos[1])
            # Glow circle
            draw.ellipse(
                [cx - c_radius - 4, cy - c_radius - 4, cx + c_radius + 4, cy + c_radius + 4],
                fill=chaser_glow,
            )
            # Solid entity
            draw.ellipse(
                [cx - c_radius, cy - c_radius, cx + c_radius, cy + c_radius],
                fill=chaser_color,
            )

        # Draw Captures on this frame (Burst effect)
        captured_events = f.get("captured_this_turn", [])
        for ev in captured_events:
            cx, cy = to_canvas_coord(ev["x"], ev["y"])
            draw.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], outline=capture_color, width=2)
            draw.line([(cx - 8, cy - 8), (cx + 8, cy + 8)], fill=capture_color, width=2)
            draw.line([(cx - 8, cy + 8), (cx + 8, cy - 8)], fill=capture_color, width=2)

        # Top Header HUD
        draw.text((margin, 12), f"Turn: {turn}", fill=text_color)
        active_runners = f.get("active_runners_count", len(runners))
        total_r = match_data.get("total_runners", 10)
        draw.text(
            (margin + 120, 12),
            f"Runners Alive: {active_runners} / {total_r}",
            fill=runner_color,
        )
        draw.text(
            (margin + field_size - 90, 12),
            f"Chasers: {len(chasers)}",
            fill=chaser_color,
        )

        # Bottom Status HUD
        if f.get("is_finished"):
            status_text = f"FINISHED! Final Score: {match_data.get('score', turn)} turns"
            draw.text((margin, img_size - 28), status_text, fill=capture_color)
        else:
            draw.text((margin, img_size - 28), "Tag Battle Simulation", fill=subtext_color)

        rendered_images.append(img.convert("RGB"))

    # Save animated GIF
    duration = int(1000 / fps)
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    rendered_images[0].save(
        output_path,
        save_all=True,
        append_images=rendered_images[1:],
        duration=duration,
        loop=0,
        optimize=True,
    )
    return os.path.abspath(output_path)
