# Schafherde

Steering Behaviors nach Craig Reynolds in Python: einfache Vektorregeln, aus denen lebendig wirkende Bewegung entsteht, vom einzelnen Schaf bis zur Herde mit Hund.

[English version](README.md)

![Herde und Hund](assets/herde.gif)

- `steuerungsverhalten.py`: alle Verhaltensweisen, unabhängig von der Darstellung
- `Schafherde.ipynb`: Notebook mit Erklärungen, Grafiken und Animationen
- `pygame_herde.py`: 30 Schafe, die Maus führt den Hund. Tasten `1`, `2`, `3` schalten Abstand, Ausrichtung und Zusammenhalt um, die Leertaste startet eine neue Herde
- `pygame_suchen_fliehen.py`: Ankommen und Fliehen, ein Linksklick setzt das Ziel
- `pygame_verfolgen_ausweichen.py`: Verfolgen, Ausweichen, Wandern und Begrenzung. Die Kreuze zeigen die vorhergesagten Positionen
- `zeichnen.py`: gemeinsames Aussehen der Demos
- `tests/`: Rechenbeispiele und Grenzfälle

`Esc` beendet jede Demo.

## Installation

Python 3.11 oder 3.13 empfohlen. Mit Python 3.14 kann die Installation von `pygame` fehlschlagen.

```bash
git clone https://github.com/toczler/Schafherde.git
cd Schafherde
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python pygame_herde.py
```

Paper: Craig W. Reynolds, *Steering Behaviors For Autonomous Characters*, GDC 1999, [PDF](https://www.red3d.com/cwr/papers/1999/gdc99steer.pdf). Lizenz: MIT.
