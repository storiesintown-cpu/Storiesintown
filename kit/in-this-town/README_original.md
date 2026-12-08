# In This Town: a Claude skill

Type one rule ("In this town, every lie makes your nose glow") and Claude makes the whole "In This Town" short:
the 12-beat story (you approve it first), the voice, about 60 shots of blocky 3D characters in a bright town,
karaoke captions, music and sound effects, rendered to a 9:16 MP4 on your own computer.

## What you need

- Claude Code (it needs a paid Claude plan). Tested on Windows; Mac and Linux should work the same.
- Node.js 22 or newer and FFmpeg.
- Python 3.10 or newer, then: `pip install numpy scipy soundfile pillow`
- A computer with a graphics card: a 2-minute short renders in about 2-3 minutes.
  Without one it should still work, but far slower (not tested).
- A voice, one of:
  - ElevenLabs (best): set `ELEVENLABS_API_KEY` and `ELEVENLABS_VOICE_ID` on your computer. A short uses about
    1,200-1,700 characters of your plan.
  - A free voice on your computer (Kokoro, through HyperFrames): `pip install kokoro-onnx soundfile`.
  - Your own recorded voice.
- HyperFrames (free, open source) installs itself the first time it runs.

## Install

1. Unzip. Copy the `in-this-town` folder into your Claude skills folder:
   - Windows: `C:\Users\<you>\.claude\skills\in-this-town`
   - Mac / Linux: `~/.claude/skills/in-this-town`
2. Open Claude Code in an empty folder and type:
   `Make an In This Town short. The rule: in this town, ...`
3. Claude writes the story and shows it to you. Say what to change, or OK.
4. It makes the voice, the shots, checks every shot, renders, adds the sound and tells you where the MP4 is.
5. Notes in plain words ("make the mayor angrier", "I can't see her face") get fixed and rendered again.

## Good to know

- Write your own rule and story: copied stories get noticed. The skill writes the story with you; it never copies a channel.
- The look comes from code (Three.js), not an AI video model: same characters in every shot, no morphing.
- Time: our recorded run took about 8 minutes from the prompt to a finished, checked short (Opus 5.5, a PC with a graphics
  card), and about 6 minutes more for a round of two notes. The story comes back first, in under a minute, for your OK.
- Included open source parts: three.js (MIT, `assets/starter/assets/lib/three.LICENSE.txt`) and the Inter Display font
  (SIL Open Font License, `assets/starter/assets/fonts/Inter-OFL.txt`).
