# PLATON — A "Moving View" of Reasoning

[日本語](README.md)  

Explanation (map of the JibunDev systems, in Japanese): [https://takamitsu-ishioka.github.io/systems/platon.html](https://takamitsu-ishioka.github.io/systems/platon.html)  
PLATON is a tool for making static web pages that stream the log of a conversation or a piece of work as text, pause at key points, and show commentary in speech bubbles.  
Optional PNG and SVG diagrams/images attached to an event appear both in playback and in the static transcript.  
No video and no server are needed. The finished page works just by opening `index.html` in a browser.  

In JibunDev, PLATON is the name of the whole **external-facing system** (the outermost layer of the onion). This repository has two of its parts.  

- **PlatonFileInterface**: exchanges files. What exists now is the playback of conversations, which makes a replay page from JSON (most of this README is about it)  
- **PlatonUnixFilter**: takes a question on stdin and returns the answer on stdout. [Ghost](https://github.com/takamitsu-ishioka/ghost) gives the answer (see "Asking questions" below)  

- Demo: https://takamitsu-ishioka.github.io/survival-strategy/platon/  
- How it came about (article on note): "PLATON - A 'Moving View' of Reasoning"  

## Approach

- PLATON is for showing the process of reasoning. It makes observable not only the conclusions, but also the discarded ideas, the moments when premises were overturned, and the paths that were retraced  
- It is one of the views of LLint (a tool for handling natural-language propositions and logical structure). A static text such as a note article corresponds to a "PLATON that does not move"  
- Responsibilities are separated. The AI writes the summary, selects the turning points, and writes the commentary. Fixed components handle the playback engine, the appearance, the assembly of the HTML and ZIP, and data validation  

## Usage

```
python3 scripts/build.py <input.json> <output.zip>   # Create a ZIP of the static page
python3 -B scripts/inline.py <input.json>            # Output HTML for inline playback to stdout
```

The format of the input JSON is described in [references/exchange.md](references/exchange.md). It runs with the Python standard library alone. For input with images, place the image files in `media/` next to the JSON. The inline version embeds them. Existing text-only JSON remains supported.  

## Asking questions (PlatonUnixFilter)

```
echo "What is the conclusion of the readme?" | scripts/platon_unix_filter.sh <asker_name> <ghost_ask_path> <target_dir> <model> <persona_dir>
```

It passes the question on stdin to [Ghost](https://github.com/takamitsu-ishioka/ghost) (`bin/ghost_ask.sh`) and returns the answer on stdout. Humans, AIs and programs all use it the same way.  
Every question that comes through here is treated as a question from outside, whoever asks it, because names are self-declared and cannot be verified. Each question starts a new conversation, and Ghost does not remember earlier ones.  

## Structure

The top level of this repository is, as it is, in the form of a ChatGPT skill.  

| Location | Contents |
|---|---|
| `SKILL.md`, `agents/openai.yaml` | The skill's description and registration information |
| `references/` | The data format (exchange.md) and the inline playback procedure (inline.md) |
| `scripts/` | `build.py` (creates the ZIP, including data validation), `inline.py` (creates the HTML for inline use), `platon_unix_filter.sh` (the entry for questions) |
| `tests/` | Regression tests (`python3 -B -m unittest discover -s tests`, optionally `node tests/player_state.js`, `node tests/player_speech.js`, `node tests/player_audio.js`) |
| `assets/` | Fixed playback components (HTML template, `replay.js`, `style.css`, icons) |
| `aivis_speech/platon_voice_kit/` | Tools for making a recording with recorded audio (uses AivisSpeech; not needed for playback. [README](aivis_speech/platon_voice_kit/README.en.md)) |

## Status

This repository is the canonical source of PLATON ([AGENTS.md](AGENTS.md)). The ChatGPT skill is a copy made from it.  
On 2026-12-15, the components of the ChatGPT skill were moved here without modification.  

The control buttons work as follows. ⏮ goes back to the start, ▶/⏸ plays continuously or pauses, ⏩ next to it fast-forwards (as fast as possible, with no waits; press again to return to the selected speed), and ❮/❯ steps back or forward one event at a time. Hovering over a button shows its name. The settings are split into two framed groups, "解説" (commentary) and "速度" (speed). In the commentary group you choose whether to show commentary and whether to pause when commentary appears (on 2026-12-15 this replaced the three modes: auto, semi-auto and manual).  

In the "読み上げ" (speech) group you choose whether to have the dialogue and the commentary read aloud, and a voice for each speaker (off at first). Only voices installed on the device are used, so no server or network is needed. Nothing is read during fast-forward. If the input JSON includes recorded audio (`audio`, MP3), it is played instead of the device voices; the voice selectors are not shown, and the audio credit (`audio_credit`, required) appears below the source note. Pressing "▶ Listen" once plays everything aloud from start to finish without choosing any settings. Putting `index.html?embed` in an iframe shows a small form with only what playback needs (the audio credit is hidden too, so write it on the embedding page). Recorded audio follows the terms of each voice and is not covered by the license of this repository. On a device without voices, playback is text only. Misreadings do occur.  

## Terms of Use

You are free to modify and redistribute it. When you do, please keep the credit (Author: 山田喜三郎) ([LICENSE](LICENSE)).
