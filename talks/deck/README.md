# Deck notes

For whoever edits `index.html`, me included after a context compact. Only the decisions the code
cannot explain: what we chose and why. The markup already says what each scene does.

## Add, never recompose

Every scene starts from a base and grows: the track never moves, the terminal window comes to rest
on top of it, the final piece with the buffer stop is appended after. Nothing is redrawn from
scratch.

States **accumulate**: an element that appears at step 2 must still be there at step 3, so the rules
are written like this

```css
[data-scene="gate"]:is([data-step="2"], [data-step="3"]) .stamp { opacity: 1; }
```

"Simplifying" that to `[data-step="2"]` makes the element vanish on the next step. That is the
easiest way to break the deck while everything still looks fine.

## `still`, and why animations freeze

A background browser tab throttles frames, so GSAP stalls halfway and a screenshot shows blurred
text. Hence `?still=1`, which puts everything in its final state with no animation.

Visual checks are done with `?slide=N&step=M&still=1`. The real presentation never uses `still`.

## Arrows only

Clicking advances nothing, by the owner's choice: he clicks to select things, and the deck must not
run away. Only arrows and PageUp/PageDown remain, which is what a presenter remote sends. Footer and
cover name the right key.

## The camera at the top

On the layout the camera sits bottom right. In the drawing it sits top right, because a camera above
reads as looking down, while one at the bottom looks like it is resting on the table. Deliberate.

## The stylised track

Not a line with ticks: the sleepers are segments perpendicular to the track (`rotate(63)` for a rail
sloped at 26 degrees), centred **between** the two rails rather than on one of them, and shrinking
towards the far end for perspective. Earlier versions were rotated along the track and sat on a
rail, which read as a ladder.

## The inner figure eight

In the plan view the inner track is a figure eight almost touching the oval, at 0.9 scale and in cool
white (`#d3d9e2`). Steel grey did not stand out against the background, and amber made the two
tracks look like one.

## The QR on the last slide

It encodes the repository URL and closes the talk, as the last reveal of the final slide: the
element sits after every other `data-reveal` there, so it cannot appear before the last line.

Amber modules on the deck's own dark plate, not the usual black on white: the plate carries the
quiet zone, so there is no white box, and level H error correction leaves room for the train badge
in the centre. Modules stay square and edge to edge, because rounded dots on a dark background
would eat the margin that makes the code read.

## URL parameters

Only useful while editing, and they need the local server:

- `?slide=N` opens slide N (0 is the cover)
- `?step=M` stops at step M
- `?still=1` no animations

## Words

These are for the talk itself, which is Italian:

- **plastico**: the whole diorama, tracks included
- **paesaggio**: only the scenery beyond the tracks
- **terminal**, never "terminale"
- numbers as digits: 28 registers, 200 milliseconds, the 90s
- "consist" only in the documents' glossary, never spoken

## How to view it

Open `index.html` in Chrome, straight from the file system, no server: the page needs nothing but
itself and `vendor/gsap.min.js`, both next to each other, and every path is relative. Then
`⌃⌘F` (macOS) or `F11` for full screen. That is the whole setup for the talk.

A local server is only needed for the URL parameters below, which are a work tool, not part of the
presentation:

```sh
cd talks/deck && python3 -m http.server 8899
# http://localhost:8899/index.html?slide=14&step=6
```

Stop it with `Ctrl+C` in the terminal that runs it, or `lsof -nP -iTCP:8899 -sTCP:LISTEN` to find
it and `kill <pid>`. Nothing else in the project depends on it.

The deck is designed for 16:9 full screen in Chrome. Below 760 px the scene stacks under the text
instead of disappearing, so it can be checked in the narrow panel too.

## What this is not

Not a generic framework: the navigation engine and the scenes live in the same file, and that is
fine for now. If it ever has to serve another presentation, split the engine first (slides, steps,
keyboard, pause, still) and leave each deck with its content and its scenes only.
