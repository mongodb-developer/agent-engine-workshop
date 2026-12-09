# Workshop

| Path | What it is |
|---|---|
| `starter/` | The agent before the migration. The lab copies it over `travel-agent/`. |
| `solutions/` | The agent after challenges 2, 3, and 6. Generated; don't edit. |
| `generate_solutions.py` | Regenerates `solutions/` from `travel-agent/` and `starter/`. |

The starter replaces four files: `main.py`, `tools.py`, `agent.yaml`, and
`project-config.yaml`. Attendees fill in `TODO(challenge N)` comments and
`<PLACEHOLDER>` values. Code the migration doesn't touch must match
`travel-agent/`.

After changing `travel-agent/` or `starter/`, run:

```bash
python3 workshop/generate_solutions.py
```

CI fails if `solutions/` is stale or the starter loses a marker.

The lab image clones this repo at a tag. To release a change, tag it and bump
`WORKSHOP_REF` in the image's `setup.sh`.
