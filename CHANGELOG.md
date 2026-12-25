# Changelog

## Unreleased

- New: flocking with `separation`, `alignment` and `cohesion`, the demo `pygame_herde.py` and a notebook section.
- Changed: all demos share one look (`zeichnen.py`), and the chase demo shows the predicted positions. New recordings.
- Fixed: in the arrive and flee demo, a target clicked near the edge could never be reached.
- New: tests, English README, German README in `README.de.md`.
- Fixed: `evade` ignored a nearby pursuer when its predicted position was outside the panic radius.
- Fixed: `pursue` and `evade` steered the wrong way when the other agent approached quickly.
- Fixed: `arrive` did not brake exactly at the target, `flee` did nothing exactly on top of the threat.
- Fixed: the `wander` angle is now relative to the heading, as in the paper.
- Fixed: the seek and flee simulation exceeded `max_force`; it now uses `arrive` and reaches the target.
- Fixed: notebook animations were cut off at 20 MB.
