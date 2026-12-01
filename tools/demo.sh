#!/bin/sh
# Drive a running avatar service through a full interaction using the HTTP API.
URL=${URL:-http://localhost:5055}
post() { curl -s -X POST "$URL/$1" -H 'content-type: application/json' -H "Authorization: Bearer $THAKKALI_SECRET" -d "$2" >/dev/null; }

post text '{"role":"thought","text":"hmm, maybe the wakeword model needs more negative samples..."}'
sleep 4
post state '{"state":"wakeword"}'; sleep 1
post state '{"state":"listening"}'
for w in hey "what's" the weather like in kochi tomorrow; do
  post text "{\"role\":\"user\",\"text\":\"$w\",\"append\":true}"; sleep 0.4
done
sleep 1
post state '{"state":"thinking"}'; sleep 3
post text '{"role":"assistant","text":"Tomorrow in Kochi expect light rain in the morning and a warm afternoon around 31 degrees. Carry an umbrella if you head out early."}'
post state '{"state":"talking"}'; sleep 9
post command '{"name":"happy"}'; sleep 6
post command '{"name":"sleep"}'; sleep 14
post state '{"state":"wakeword"}'; sleep 1
post state '{"state":"listening"}'
post text '{"role":"user","text":"hey sleepyhead, are you awake?"}'
