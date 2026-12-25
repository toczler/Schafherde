# Schafherde

*Schafherde* is German for "flock of sheep". This project shows Craig Reynolds' steering behaviors in Python: simple vector rules that add up to lifelike movement, from a single sheep to a whole flock chased by a dog.

[Deutsche Fassung](README.de.md). The notebook, the comments and the on-screen texts are in German.

![Flock and dog](assets/herde.gif)

## Contents

- `steuerungsverhalten.py`: all steering behaviors, independent of any graphics
- `Schafherde.ipynb`: notebook with explanations, plots and animations
- `pygame_herde.py`: flock of 30 sheep, you steer the dog with the mouse
- `pygame_suchen_fliehen.py`: arrive and flee with one sheep
- `pygame_verfolgen_ausweichen.py`: pursue, evade, wander and containment
- `zeichnen.py`: shared look of the demos
- `tests/`: small worked examples and edge cases

## Behaviors

| Function | What it does |
|---|---|
| `seek` | steer towards a point |
| `arrive` | like seek, but slow down near the target |
| `flee` | steer away from a threat within a panic radius |
| `pursue` | seek the predicted position of a moving target |
| `evade` | flee from the predicted position of a pursuer |
| `wander` | random walk of a target on a circle ahead, for smooth turns |
| `containment` | stay inside an area, based on the predicted position |
| `separation` | keep a distance from nearby sheep |
| `alignment` | head in the same direction as nearby sheep |
| `cohesion` | move towards the center of nearby sheep |

All forces are limited, added to the velocity, and the velocity is limited too (mass 1).

Differences from the paper: `flee` and `evade` only react within a radius, the prediction time is shortened when the other agent is approaching, and the chase demo adds its own `side_step` so the evader dodges sideways.

## Installation

Python 3.11 or 3.13 is recommended. On Python 3.14, installing `pygame` may fail if there is no matching wheel yet.

```bash
git clone https://github.com/toczler/Schafherde.git
cd Schafherde
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

```bash
python pygame_herde.py
python pygame_suchen_fliehen.py
python pygame_verfolgen_ausweichen.py
jupyter notebook Schafherde.ipynb
python -m unittest discover -s tests
```

`Esc` quits every demo.

- Flock: the mouse leads the dog, keys `1`, `2` and `3` switch separation, alignment and cohesion on and off, `Space` starts a new flock.
- Arrive and flee: a left click sets a new target for the sheep.

## More demos

### Arrive and flee

The sheep walks to the target and slows down there. When the dog comes closer than the circle, it flees first.

![Arrive and flee](assets/suchen_fliehen.gif)

### Pursue and evade

Both animals predict each other. The dog runs to the orange cross, where the sheep will be. The sheep flees from the white cross, where the dog will be. While the dog is far away, the sheep wanders towards the small white circle.

![Pursue and evade](assets/verfolgen_ausweichen.gif)

## Reference

Craig W. Reynolds, *Steering Behaviors For Autonomous Characters*, GDC 1999: [paper (PDF)](https://www.red3d.com/cwr/papers/1999/gdc99steer.pdf), [project page](https://www.red3d.com/cwr/steer/)

## License

MIT, see `LICENSE`.
