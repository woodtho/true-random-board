# True Random Board

![The finished box: a beige 1980s-style case with coloured stripes, a blue two-line screen, three brown keys and a red ROLL key](docs/img/case-front.jpg)

**[Try the simulation and read the build guide](https://woodtho.github.io/true-random-board/)** · [Watch a roll travel through the board](https://woodtho.github.io/true-random-board/#watch) · [How the random numbers work](https://woodtho.github.io/true-random-board/#random) · [Download the guide as a PDF](https://woodtho.github.io/true-random-board/True-Random-Build-Guide.pdf)

A pocket box that rolls dice and picks numbers using real electrical noise. Two transistors are run backwards until they
hiss, a small controller listens to both, and each press of ROLL turns fresh noise into a fair result.

- D4, D6, D8, D10, D12, D20, D100, a coin, and plain numbers up to 1,000,000
- Ranges with minus numbers, and numbers as long as the screen (16 digits)
- Random dates, times, weekdays and months
- Random words (from a list of 2,938 you can change), letters, and codes of letters, digits and symbols
- Playing cards dealt from one deck, names from a hat, lottery numbers and 8 ball answers
- A "no repeats" setting for numbers, dates and words
- 1 to 20 dice at once, with a total
- A MODIFY key: advantage and disadvantage for dice, one deck or a new one for cards, capitals, small letters or symbols for codes
- On the v1.3 board itself, two buttons have older names: WHAT is printed DICE, and MODIFY is printed ADV/DIS
- Runs on a rechargeable battery, charged over USB-C
- Checks its own noise before every roll, and shows no number if something's wrong
- Bluetooth is off, and each roll is cleared from its working memory

> **Not built yet.** The circuit, board, software and case have been checked by computer only. The guide's meter checks are there to
> catch surprises. It hasn't been tested to a security standard, so use it for games, not passwords.

| | |
|---|---|
| `docs/` | The web page and PDFs: build guide, simulation, shopping list, full-size paper print, schematic |
| `pcb/` | The circuit and board (KiCad 10), and `trng-gerbers.zip` for the board factory |
| `software/` | `code.py`, `settings.toml` (turns Bluetooth off), `words.txt` and `names.txt` for the XIAO (CircuitPython, no extra libraries), and a test that runs it on a PC |
| `cad/` | The 3D-printed case. Print files are in `cad/out/` |
| `guide/` | What the web page is made from, including the simulation |
| [`SHOPPING.md`](SHOPPING.md) | Every part and where to buy it in Canada |

## How it was checked

| What | How | Run it |
|---|---|---|
| Circuit and board | KiCad's own checks, plus a list of connections written by hand from the datasheets | `pcb/check.py` |
| Noise amplifier and power | A circuit simulation. The strength of the transistors' noise is assumed | `pcb/simulate.py` |
| Software | Run against a pretend board, with eight kinds of fault | `software/test_code.py` |
| Web simulation | Compared with `code.py`: 3,840 rolls and lists, 25,686 dates, times, words and minus numbers, 500 draws from a hat, 40 rolls from the same readings, 120 noise checks, 140 battery levels | `guide/test_sim.py` |
| Dates | Every day from 2000 to 2099, against Python's own calendar | `software/test_code.py` |
| Signal view | Every route is traced along the board's real copper. A route that isn't there is an error | `guide/signals.py` |
| Case | Every part against every other and the board, with the keys pressed and the switch both ways | `cad/case.py` |

## Changing it

- **Dice:** edit the `DICE` list near the top of `software/code.py`. `YEARS` and `CLOCK` set the range of dates and 12 or 24 hour time, `CHARS` is what codes are made of, and `LOTTO` is your lottery.
- **Words:** edit `software/words.txt`, one on each line, up to 16 characters. `names.txt` is the same, for the hat.
- **Board:** `pcb/make_schematic.py`, `pcb/make_board.py`, then `pcb/check.py`, all with KiCad's own Python.
- **Case:** `cad/case.py` (needs [build123d](https://build123d.readthedocs.io/)).
- **Guide:** the words are in `guide/parts.py`. If the board changes, run `guide/positions.py` and `guide/signals.py` with KiCad's Python. Run `cad/parts/render.sh`, then `guide/build_guide.py`.
