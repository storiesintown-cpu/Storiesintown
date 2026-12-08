"""Title, description and 10-15 hashtags for each platform, built from the story.

description = the story's own one-line pitch (its title rewritten as a sentence)
            + for parts that are not the last: a call to comment "PART n"
            + for the last part of a series: a short "final part" line
hashtags    = channel tags + story-specific tags (from the story file) + format tags,
              deduplicated, 12-15 per platform, with each platform's own discovery tag.
"""
import re

CHANNEL = ["#inthistown", "#storiesintown", "#animation", "#animatedstory", "#storytime", "#funny", "#comedy"]
FILLER = ["#cartoon", "#3danimation", "#blockyworld", "#shortstory", "#viral", "#funnyvideos", "#story", "#relatable"]
PLATFORM = {"youtube": ["#shorts", "#youtubeshorts"], "instagram": ["#reels", "#reelsinstagram"],
            "tiktok": ["#fyp", "#foryou"]}
MOOD = {"mystery": "#mystery", "tense": "#suspense", "chill": "#chill", "upbeat": "#lol"}

def _clean_tag(t):
    t = "#" + re.sub(r"[^0-9a-zA-Z_]", "", t.lstrip("#")).lower()
    return t if len(t) > 2 else ""

def _pitch(meta):
    """The story's description without hashtags, ending with punctuation."""
    text = re.sub(r"\s*#\w+", "", meta.get("description") or meta["title"]).strip()
    return text if text.endswith((".", "!", "?", "…")) else text + "."

def title(meta, part_no, parts):
    t = meta["title"].rstrip(".")
    if parts > 1: t += f" (Part {part_no}/{parts})"
    return t

def hashtags(meta, part_no, parts, platform, mood=None, n=14):
    tags = list(PLATFORM.get(platform, []))
    story = [_clean_tag(t) for t in meta.get("hashtags", [])]
    tags += [t for t in story if t and t not in ("#shorts",)]
    tags += CHANNEL
    if parts > 1:
        tags += ["#series", f"#part{part_no}"] + (["#tobecontinued"] if part_no < parts else ["#finale"])
    if mood in MOOD: tags.append(MOOD[mood])
    tags += FILLER
    out = []
    for t in tags:
        if t and t not in out: out.append(t)
    return out[:max(10, min(15, n))]

def description(meta, part_no, parts):
    lines = [_pitch(meta)]
    if parts > 1:
        if part_no < parts:
            lines.append(f"💬 Comment \"PART {part_no + 1}\" and part {part_no + 1} drops next!")
        else:
            lines.append(f"This is the final part ({part_no}/{parts}). Watch the full story on our profile!")
    lines.append("A new town rule every day. Follow Stories In Town!")
    return "\n\n".join(lines)

def build(meta, part_no, platform):
    """Everything a platform needs: {'title', 'description', 'hashtags', 'caption'}."""
    part = meta["parts"][part_no - 1]; parts = len(meta["parts"])
    tg = hashtags(meta, part_no, parts, platform, part.get("mood"))
    t = title(meta, part_no, parts); d = description(meta, part_no, parts)
    if platform == "youtube":
        yt_title = (t + " #shorts")[:100]
        return {"title": yt_title, "description": f"{d}\n\n{' '.join(tg)}", "hashtags": tg,
                "tags": [x.lstrip("#") for x in tg], "caption": ""}
    caption = f"{t}\n\n{d}\n\n{' '.join(tg)}"
    return {"title": t, "description": d, "hashtags": tg, "caption": caption[:2200]}
