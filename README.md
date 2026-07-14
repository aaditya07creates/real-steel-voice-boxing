# Real Steel Voice Boxing Controller

Fight with your voice. This listens to your microphone and turns spoken words into
punches in a Real Steel style boxing game, in real time.

Say **"right"** and it throws a right. Say **"heavy upper"** and it throws a heavy
uppercut. Shout **"destroyer"** and it rips off a five-hit combo.

I built this because I grew up on *Real Steel*, got hooked on a Roblox game based on it,
and figured the best fighters in the movie don't mash buttons, they *command* their robot.

## How it works

- **Offline speech recognition** with [Vosk](https://alphacephei.com/vosk/) — no network round-trip, no API cost.
- Recognised words are mapped to key presses via `pydirectinput`, which works with games
  that ignore normal synthetic input.
- It acts on **partial results** — the punch fires the instant Vosk thinks it heard the
  word, before you've even finished saying it.
- A small **debounce system** stops a single word from firing ten times as the recogniser
  keeps re-reporting it mid-phrase.
- Blocks and combos run on their own threads, so holding a guard never deafens the
  listener.

## Commands

| Say | Does |
|-----|------|
| `right` / `left` / `upper` / `hook` | Basic punches |
| `heavy` + punch | Heavy variant (e.g. `heavy upper`) |
| `body` + punch | Body variant (e.g. `body left`) |
| `block` / `guard` | Holds guard for 2 seconds |
| `back` / `forward` | Movement |
| `fire` | 4-hit speed combo |
| `destroyer` | 5-hit finisher |

## A note on the command names

The names aren't arbitrary. A small, fast Vosk model buys speed by giving up accuracy, so
it would mishear me mid-fight or confuse similar-sounding commands. The fix was mostly
linguistic: short, punchy, phonetically distinct words. "Jab" became `right`, "uppercut"
became `upper` — chosen as much for how cleanly they get recognised as for what they mean.

Designing a good voice interface turns out to be half engineering, half picking words that
don't sound like each other.

## Setup

```bash
pip install vosk sounddevice pydirectinput
python bottalk.py
```

The Vosk model downloads on first run. Keybindings at the top of `bottalk.py` are set for
the game I played — remap `BASE_COMMANDS` and `MODIFIERS` to match yours.

## Write-up

Full story here: [Boxing a robot with my voice](https://aaditya07creates.github.io/2026-02-14-RealSteel-Voice/)
