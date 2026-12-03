# thakkali-avatar

[![GPLv3 License](https://img.shields.io/badge/License-GPL%20v3-yellow.svg)](https://opensource.org/licenses/)
![Workflow status](https://github.com/bruttazz/thakkali-avatar/actions/workflows/release.yml/badge.svg)
[![Release](https://img.shields.io/github/release/bruttazz/thakkali-avatar.svg?style=flat-square)](https://github.com/bruttazz/thakkali-avatar/releases/latest)

> Meant to work along with [bruttazz/thakkali](https://github.com/bruttazz/thakkali).
> Its client plugin `plugins/client/avatar.lua` drives the avatar over the HTTP API (`[plugin.avatar]` in `client.toml`).

A pixel-art tomato that sits at its desk on a small 320×240 screen. It reacts to the voice
pipeline: it peeks on a wakeword, swivels round to listen, thinks, talks, and dozes off when idle.
Rendered with Pillow; controlled over a small HTTP API.

![logo](assets/logo-160.png)

## Install

Each `v*` tag publishes a release with a wheel. On the machine with the screen:

```sh
uv tool install https://github.com/bRuttaZz/thakkali-avatar/releases/download/v0.1.0/thakkali_avatar-0.1.0-py3-none-any.whl
# or straight from the tag: uv tool install git+https://github.com/bRuttaZz/thakkali-avatar@v0.1.0
thakkali-avatar                 # service + demo window; --no-window for headless, --port to move it
thakkali-avatar-viewer          # another window on the running service's frame buffer
```

While the repo is private, fetch the wheel with `gh release download v0.1.0 -R bRuttaZz/thakkali-avatar`
and install the file, or use the `git+ssh://git@github.com/bRuttaZz/thakkali-avatar@v0.1.0` form.
Set `THAKKALI_SECRET` in its environment to require the token.

To release: `git tag v0.2.0 && git push origin v0.2.0`. The version comes from the tag.

## Develop

Needs [uv](https://docs.astral.sh/uv/) and Python ≥ 3.11 with Tk (`make help` lists targets).
Dependencies go in `.venv` (pinned in `uv.lock`), the uv cache in `.cache/`.

```sh
make sync       # create .venv
make run        # service + demo window, Ctrl-C to stop
make headless   # service only
make demo       # scripted interaction against the running service (another terminal)
make check      # run every example in docs/curl.md, check responses
make viewer     # extra viewer process on the shared frame buffer
make out        # regenerate out/ previews and assets/ logo
```

## Architecture

```mermaid
flowchart LR
    client[voice pipeline / curl] -- HTTP --> api[api thread<br/>Flask]
    api -- commands --> q[(queue)]
    q --> anim[animator thread<br/>state machine + Life]
    anim -- compose 320x240 RGB --> fb[(frame buffer<br/>mmap, double-buffered)]
    fb --> win[viewer<br/>Tk window, main thread]
    fb -. any process .-> ext[SPI driver / snapshot]
```

| file | role |
|---|---|
| `avatar/sprite.py` | the tomato and its room, drawn from a `Pose` |
| `avatar/scene.py` | full screen: text log, avatar, status line |
| `avatar/life.py` | random blinks and breathing |
| `avatar/animator.py` | states, timeouts, chair swivel, text reveal, sleep |
| `avatar/api.py` | HTTP API, queues commands for the animator |
| `avatar/framebuffer.py` | shared frame buffer |
| `avatar/viewer.py` | demo window (`python -m avatar.viewer` to run standalone) |
| `avatar/config.py` | sizes, colours, timings, paths |

## States

```mermaid
stateDiagram-v2
    idle --> wakeword: wakeword
    wakeword --> listening: listening
    wakeword --> idle: WAKE_TIMEOUT
    listening --> thinking
    listening --> idle: LISTEN_TIMEOUT
    thinking --> talking
    talking --> interrupted
    interrupted --> thinking
    interrupted --> idle: LISTEN_TIMEOUT
    talking --> happy: command happy
    happy --> idle: HAPPY_SECS
    talking --> idle
    idle --> sleeping: SLEEP_AFTER
    sleeping --> idle: WAKE_AFTER
    sleeping --> wakeword
```

Facing the desk: `idle`, `wakeword` (peeks over its shoulder), `sleeping`.
Facing the viewer: `listening`, `thinking`, `talking`, `interrupted`, `happy`.
The monitor only updates while working. Turning round to listen clears any idle thought from the screen.

## API

Every command with a curl example: [docs/curl.md](docs/curl.md) (`make check` runs them all against
the running service). All `POST` bodies are JSON. Responses are `202 {"ok": true}` or `400 {"ok": false, "error": ...}`.

**Auth.** When `THAKKALI_SECRET` is set in the service's environment, every request needs
`Authorization: Bearer $THAKKALI_SECRET`, or gets `401`. It is the same token thakkali's client and
server use. `make demo`, `make check` and `make status` send it from your environment.

| endpoint | body | effect |
|---|---|---|
| `GET /status` | | state, text entries, chair angle, frame |
| `POST /state` | `{"state": "idle\|wakeword\|listening\|thinking\|talking\|interrupted\|sleeping"}` | change state |
| `POST /text` | `{"role": "user\|assistant\|thought", "text": "...", "append": false}` | show text |
| `POST /thoughts` | `{"thoughts": ["...", ...]}` | pool of idle thoughts, rotated every `THOUGHT_EVERY` |
| `POST /command` | `{"name": "happy\|sleep\|wake\|clear"}` | one-off actions |

Text roles: `user` is faded grey (what was heard), `assistant` is bright (the reply, revealed word by
word while talking), `thought` is dusty red (idle musings). A `user` text after a reply starts a new
exchange. `append: true` adds to the latest entry of that role (streaming); otherwise it replaces it.
Only the newest wrapped lines are shown; the log scrolls up smoothly as it grows.

```sh
curl -X POST localhost:5055/state -H 'content-type: application/json' -d '{"state":"listening"}'
curl -X POST localhost:5055/text  -H 'content-type: application/json' -d '{"role":"user","text":"what time is it","append":true}'
```

## Frame buffer

`AVATAR_FRAME_PATH` (default `/dev/shm/thakkali-avatar.frame`), a little-endian header then two
RGB888 slots:

| offset | type | field |
|---|---|---|
| 0 | 4 bytes | magic `TKAV` |
| 4 | u16 | width |
| 6 | u16 | height |
| 8 | u32 | published slot |
| 12 | u64 | seq: odd while writing, even when published |
| 32 | w·h·3 | slot 0 |
| 32 + w·h·3 | w·h·3 | slot 1 |

Read `seq`, copy slot `(seq // 2) % 2`, re-read `seq`; if it moved by more than 1, retry.
`FrameBuffer.attach(path)` does this for Python readers.

## Licence

GPLv3. Font: GNU Unifont 15.1.01 (GPLv2+), bundled in `avatar/fonts/` with its copyright notice.

## Preview 
<img width="400px" src="assets/story.gif" >
