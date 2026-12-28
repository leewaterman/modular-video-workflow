#!/bin/zsh
# Prepare layers and render every beat (or the ids given) to working/beats/<id>.mp4. Run from the project root.
set -e
mkdir -p working/beats
uv run tools/track.py working/beats.json working/track.json
uv run tools/prep.py working/beats.json working/track.json working/hf/assets/beats "$@"
uv run tools/hfbeat.py working/beats.json working/hf
ids=("$@"); [ ${#ids} -eq 0 ] && ids=($(python3 -c "import json;print(' '.join(b['id'] for b in json.load(open('working/beats.json'))))"))
cd working/hf
for id in $ids; do
  npx hyperframes render -c $id.html -o ../beats/$id.mp4 -f 24000/1001 -q standard --quiet >/dev/null 2>&1 && echo "rendered $id" || echo "FAILED $id"
done
