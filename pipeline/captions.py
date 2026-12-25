"""Title, description and 10-15 hashtags for each platform, built from the story.

description = the story's own one-line pitch (its title rewritten as a sentence)
            + for parts that are not the last: a call to comment "PART n"
            + for the last part of a series: a short "final part" line
hashtags    = channel tags + story-specific tags (from the story file) + format tags,
              deduplicated, 15 per platform: 5 in the text, 10 in an automatic first comment.
"""
import re

CHANNEL = ["#inthistown", "#rulesofeverything", "#animation", "#animatedstory", "#storytime", "#funny", "#comedy"]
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
    tags += [t for t in story if t and t not in ("#shorts", "#youtubeshorts", "#reels", "#reelsinstagram", "#fyp", "#foryou")]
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
    lines.append("A new magic rule every day. Follow Rules of Everything!")
    return "\n\n".join(lines)

IN_TEXT, IN_COMMENT = 5, 10  # TikTok and Instagram keep only 5 hashtags in the caption: the rest go in a comment

def build(meta, part_no, platform):
    """Everything a platform needs: {'title', 'description', 'hashtags', 'comment', 'caption'}.
    hashtags = the 5 that go in the text; comment = a first comment with 10 more."""
    part = meta["parts"][part_no - 1]; parts = len(meta["parts"])
    allt = hashtags(meta, part_no, parts, platform, part.get("mood"), n=15)
    for extra in FILLER + CHANNEL:  # make sure there are 15 for 5 + 10
        if len(allt) >= IN_TEXT + IN_COMMENT: break
        if extra not in allt: allt.append(extra)
    plat = PLATFORM.get(platform, [])[:1]
    generic = set(CHANNEL + FILLER + ["#story", "#shorts", "#youtubeshorts", "#reels", "#reelsinstagram", "#fyp", "#foryou"])
    story = [t for t in (_clean_tag(x) for x in meta.get("hashtags", [])) if t and t not in generic][:3]
    first = list(dict.fromkeys(plat + ["#inthistown"] + story))
    for t in allt:  # fill up to 5 if the story has few specific tags
        if len(first) >= IN_TEXT: break
        if t not in first: first.append(t)
    first = first[:IN_TEXT]
    others = [p for k, v in PLATFORM.items() if k != platform for p in v]
    rest = [t for t in allt if t not in first and t not in others]
    tg, more = first, rest[:IN_COMMENT]
    comment = " ".join(more)
    t = title(meta, part_no, parts); d = description(meta, part_no, parts)
    if platform == "youtube":
        yt_title = (t + " #shorts")[:100]
        return {"title": yt_title, "description": f"{d}\n\n{' '.join(tg)}", "hashtags": tg, "comment": comment,
                "tags": [x.lstrip("#") for x in allt], "caption": ""}
    caption = f"{t}\n\n{d}\n\n{' '.join(tg)}"
    return {"title": t, "description": d, "hashtags": tg, "comment": comment, "caption": caption[:2200]}
