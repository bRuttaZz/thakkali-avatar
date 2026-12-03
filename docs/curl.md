# Driving the avatar with curl

Start the service first (`make run` or `make headless`); it listens on `localhost:5055`.
Every `POST` returns `202 {"ok": true}`, or `400 {"ok": false, "error": "..."}` for a bad request.
Commands are queued and applied on the next animation frame (1/12 s).
If the service runs with `THAKKALI_SECRET` set, add `-H "Authorization: Bearer $THAKKALI_SECRET"` to
each command (`make check` does this for you); without it you get `401`.

## Status

```sh
curl -s localhost:5055/status
```

Returns `state`, `entries` (the text log as `[role, text]` pairs), `chair` (0 desk, 180 facing you),
`frame` and `thoughts` (size of the idle-thought pool).

## States

```sh
curl -s -X POST localhost:5055/state -H 'content-type: application/json' -d '{"state":"idle"}'         # back to work, typing
curl -s -X POST localhost:5055/state -H 'content-type: application/json' -d '{"state":"wakeword"}'     # peeks over its shoulder
curl -s -X POST localhost:5055/state -H 'content-type: application/json' -d '{"state":"listening"}'    # swivels round to face you
curl -s -X POST localhost:5055/state -H 'content-type: application/json' -d '{"state":"thinking"}'     # hand on chin, "..." under the question
curl -s -X POST localhost:5055/state -H 'content-type: application/json' -d '{"state":"talking"}'      # mouth moves, reply revealed word by word
curl -s -X POST localhost:5055/state -H 'content-type: application/json' -d '{"state":"interrupted"}'  # stops talking, listens again
curl -s -X POST localhost:5055/state -H 'content-type: application/json' -d '{"state":"sleeping"}'     # slows down, nods off at the desk, z's
```

Automatic transitions (seconds, set in `config.py`):

| from | to | after |
|---|---|---|
| wakeword | idle | `WAKE_TIMEOUT` 4 with nothing new |
| listening, interrupted | idle | `LISTEN_TIMEOUT` 10 with no new speech |
| thinking | idle | `THINK_TIMEOUT` 30 |
| talking | idle | `TALK_TIMEOUT` 60 with no updates |
| idle | sleeping | `SLEEP_AFTER` 300 |
| sleeping | idle | `WAKE_AFTER` 300: back to work, with thoughts again |

## Text

Three roles, each with its own colour: `user` (faded grey), `assistant` (bright), `thought` (dusty red).

```sh
# idle thought, replaces whatever is shown
curl -s -X POST localhost:5055/text -H 'content-type: application/json' -d '{"role":"thought","text":"should I water the plant today?"}'

# what was heard; replaces the current user line (full partial transcripts)
curl -s -X POST localhost:5055/text -H 'content-type: application/json' -d '{"role":"user","text":"hey what is the"}'
curl -s -X POST localhost:5055/text -H 'content-type: application/json' -d '{"role":"user","text":"hey what is the time"}'

# streaming words instead: append to the current user line
curl -s -X POST localhost:5055/text -H 'content-type: application/json' -d '{"role":"user","text":"in kochi","append":true}'

# the reply, shown under the question; revealed word by word while talking
curl -s -X POST localhost:5055/text -H 'content-type: application/json' -d '{"role":"assistant","text":"It is a quarter past ten at night in Kochi."}'
curl -s -X POST localhost:5055/text -H 'content-type: application/json' -d '{"role":"assistant","text":"Time for a cup of tea.","append":true}'

# a user line after a reply starts a new exchange (clears the old one)
curl -s -X POST localhost:5055/text -H 'content-type: application/json' -d '{"role":"user","text":"thanks!"}'
```

`role` defaults to `assistant`, `append` to `false`.

## Idle thoughts

While idle the avatar shows a random thought from a pool every `THOUGHT_EVERY` (20 s),
after holding the last exchange for `IDLE_TEXT_HOLD` (8 s).

```sh
curl -s -X POST localhost:5055/thoughts -H 'content-type: application/json' -d '{"thoughts":["one more line and then a tea break","is it raining outside?","I should tidy the desk"]}'
curl -s -X POST localhost:5055/thoughts -H 'content-type: application/json' -d '{"thoughts":[]}'   # no idle thoughts
```

## Commands

```sh
curl -s -X POST localhost:5055/command -H 'content-type: application/json' -d '{"name":"happy"}'  # ^ ^ squint, then back to work
curl -s -X POST localhost:5055/command -H 'content-type: application/json' -d '{"name":"sleep"}'  # skip straight to dozing
curl -s -X POST localhost:5055/command -H 'content-type: application/json' -d '{"name":"wake"}'   # jolt awake, back to idle
curl -s -X POST localhost:5055/command -H 'content-type: application/json' -d '{"name":"clear"}'  # clear the text log
```

## Errors

Each of these returns `400` with a message:

```sh
curl -s -X POST localhost:5055/state    -H 'content-type: application/json' -d '{"state":"dancing"}'
curl -s -X POST localhost:5055/text     -H 'content-type: application/json' -d '{"role":"robot","text":"hi"}'
curl -s -X POST localhost:5055/text     -H 'content-type: application/json' -d '{"role":"user"}'
curl -s -X POST localhost:5055/thoughts -H 'content-type: application/json' -d '{"thoughts":"not a list"}'
curl -s -X POST localhost:5055/command  -H 'content-type: application/json' -d '{"name":"explode"}'
```

## Scenarios

A full exchange:

```sh
P='curl -s -o /dev/null -X POST -H content-type:application/json localhost:5055'
$P/state -d '{"state":"wakeword"}';  sleep 1
$P/state -d '{"state":"listening"}'
for w in "what's" the weather like tomorrow; do
  $P/text -d "{\"role\":\"user\",\"text\":\"$w\",\"append\":true}"; sleep 0.4
done
$P/state -d '{"state":"thinking"}';  sleep 3
$P/text  -d '{"role":"assistant","text":"Light rain in the morning and a warm afternoon around 31 degrees."}'
$P/state -d '{"state":"talking"}';   sleep 6
$P/command -d '{"name":"happy"}'
```

Interrupted mid-reply:

```sh
P='curl -s -o /dev/null -X POST -H content-type:application/json localhost:5055'
$P/state -d '{"state":"listening"}'
$P/text  -d '{"role":"user","text":"tell me a long story"}'
$P/text  -d '{"role":"assistant","text":"Once upon a time, in a garden far away, there lived a very curious tomato who"}'
$P/state -d '{"state":"talking"}';   sleep 3
$P/state -d '{"state":"interrupted"}'
$P/text  -d '{"role":"user","text":"actually, never mind"}'
sleep 2
$P/state -d '{"state":"idle"}'
```

False wakeword (peeks, then goes back to work after `WAKE_TIMEOUT`):

```sh
curl -s -X POST localhost:5055/state -H 'content-type: application/json' -d '{"state":"wakeword"}'
sleep 5
curl -s localhost:5055/status
```

Sleep and wake:

```sh
P='curl -s -o /dev/null -X POST -H content-type:application/json localhost:5055'
$P/command -d '{"name":"sleep"}';  sleep 12
$P/state   -d '{"state":"wakeword"}'; sleep 1
$P/state   -d '{"state":"listening"}'
$P/text    -d '{"role":"user","text":"hey sleepyhead, are you awake?"}'
```

`make demo` runs a longer version of all this (`tools/demo.sh`).

## Seeing the result without the window

```sh
make snapshot   # saves the current frame to out/snapshot.png
```
