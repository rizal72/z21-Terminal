# Deck notes

For whoever edits `index.html`, `deck.css`, `deck.js`, me included after a context compact.
Only the decisions the code cannot explain: what we chose and why. The markup already says
what each scene does.

## One file became three

`index.html` is the slides and their markup, `deck.css` the style, `deck.js` the engine:
navigation, reveals, the WebGL rails, the railway line at the bottom. The engine knows
nothing about a particular slide: it reads `data-slide`, `data-scene`, `data-step` and
`data-reveal` from the markup. A new scene is markup plus its rules, never a change to the
engine.

The first deck had engine and content in one file; it is in the git history, before the
ctrlalt folder, and nothing here imports from it.

## The talk is a train journey

The thread of the talk runs from the terminal on the first slide to the station at the
end, so the deck travels: the rails of the WebGL background never switch off, the progress
bar is a railway line with one station per slide, and the train glyph moves from station to
station, a little further at every reveal step. The last station is **BiancAlice**, the
name of the layout, and the train stops there at the terminus.

The rails are driven by a uniform, never by hiding the canvas:

- `u_dim` is 1 on the cover and on the arrival slide, about 0.3 everywhere else, so the
  background never competes with the reading.
- `u_tie` is the sleeper phase. On a slide change it takes a short surge and eases back
  over about 0.8 s, like a train leaving the platform; backwards navigation surges
  backwards.

Reduced motion turns the surge off and freezes the shader. `?still=1` does the same for
visual checks.

On the cover and on the arrival slide the rails read **over** the photo: the canvas is
blended with `mix-blend-mode: screen`, so its black background adds nothing to the image
and only the amber light reaches it.

## Media read in place, never copied

The photos and the footage are the sibling project's, under
`../../../../z21-motion/public/`, loaded with a relative path: `photos/wide.jpg`,
`photos/d2.jpg`, `photos/z21-front.png` (the Z21 on slide 1, a manufacturer's product image, so
it stays out of this public repository), `footage/dashboard-live.mp4`. One copy only, the one the project already
publishes; the deck follows it if it changes, and there is nothing to sync by hand.

The video plays muted and loops the segment where a locomotive runs through the curve (from
3.6 s to the end), only while its slide is the active one, and it is paused otherwise. In
`still` mode it stays on a fixed frame.

The recording is the whole dashboard window, so the wrapper crops it to the camera image:
the feed's rectangle was measured on an extracted frame and expressed as percentages of the
video's size. That way the drawing's frame around it holds only the layout and its tracking
boxes, never the dashboard's header, buttons or side panel.

This is why the deck opens by double click from `file://`: the paths are relative and
nothing needs a server.

## The comment line

Every technical slide ends with one last reveal, a mono line in dim steel written as a code
comment: `// in un impianto: ...`. It is the parallel with an industrial plant, and it stays
low key on purpose: it is a note for the people who work with plants, not a claim the slide
is making. It is always the final `data-reveal` there, so it cannot appear before the scene
has said what it has to say.

## Add, never recompose

Every scene starts from a base and grows: the track never moves, the terminal window comes
to rest on top of it, the final piece with the buffer stop is appended after. Nothing is
redrawn from scratch.

States **accumulate**: an element that appears at step 2 must still be there at step 3, so
the rules are written like this

```css
[data-scene="gate"]:is([data-step="2"], [data-step="3"]) .stamp { opacity: 1; }
```

"Simplifying" that to `[data-step="2"]` makes the element vanish on the next step. That is
the easiest way to break the deck while everything still looks fine.

## `still`, and why animations freeze

A background browser tab throttles frames, so GSAP stalls halfway and a screenshot shows
blurred text. Hence `?still=1`, which puts everything in its final state with no animation.

Visual checks are done with `?slide=N&step=M&still=1`. The real presentation never uses
`still`.

## Arrows only

Clicking advances nothing, by the owner's choice: he clicks to select things, and the deck
must not run away. Only arrows and PageUp/PageDown remain, which is what a presenter remote
sends. `p` pauses and resumes. The footer and the cover name the right key.

The one exception is the railway line: each station is a button that jumps to its slide, at step
0, because a jump is a deliberate act while a stray click on the slide is not. The dots get a wider
invisible hit area, since a 5 px dot is too small to aim at.

## The camera at the top

On the layout the camera sits bottom right. In the drawing it sits top right, because a
camera above reads as looking down, while one at the bottom looks like it is resting on the
table. Deliberate.

## The stylised track

Not a line with ticks: the sleepers are segments perpendicular to the track (`rotate(63)`
for a rail sloped at 26 degrees), centred **between** the two rails rather than on one of
them, and shrinking towards the far end for perspective. Earlier versions were rotated
along the track and sat on a rail, which read as a ladder.

The sleeper block is defined once, as `<g>` in the sprite at the top of `index.html`, and
every scene pulls it in with `<use>`. The stroke is set on the `<use>` and inherits into
the copy; the geometry lives in one place. Two variants: `#sleepers-diag` for the sloped
track and `#sleepers-straight` for the flat bus.

## Fonts

SF Pro Display for titles and body. JetBrains Mono for every mono element: eyebrows,
labels, terminals, the station line, the comment lines. The stack prefers the presenting
Mac's "JetBrainsMonoNL Nerd Font", then the plain JetBrains Mono, then the system mono.

## The inner figure eight

In the plan view the inner track is a figure eight almost touching the oval, at 0.9 scale
and in cool white (`#d3d9e2`). Steel grey did not stand out against the background, and
amber made the two tracks look like one.

## The QR on the last slide

It encodes the repository URL and closes the talk, as the last reveal of the final slide:
the element sits after every other `data-reveal` there, so it cannot appear before the last
line. The station sign on that slide is the reveal just before it.

Amber modules on the deck's own dark plate, not the usual black on white: the plate carries
the quiet zone, so there is no white box, and level H error correction leaves room for the
train badge in the centre. Modules stay square and edge to edge, because rounded dots on a
dark background would eat the margin that makes the code read.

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

Open `index.html` in Chrome, straight from the file system, no server: the page needs
nothing but itself and `vendor/gsap.min.js`, both next to each other, and every path is
relative. Then `⌃⌘F` (macOS) or `F11` for full screen. That is the whole setup for the talk.

A local server is only needed for the URL parameters above, which are a work tool, not part
of the presentation. From the PROJECTS folder, so that the photos and footage resolve:

```sh
cd /Users/riccardosallusti/Documents/_PROGETTI && python3 -m http.server 8899
# http://localhost:8899/z21-Terminal/talks/ctrlalt/deck/index.html?slide=12&step=8
```

Stop it with `Ctrl+C` in the terminal that runs it, or `lsof -nP -iTCP:8899 -sTCP:LISTEN` to
find it and `kill <pid>`. Nothing else in the project depends on it.

The deck is designed for 16:9 full screen in Chrome. Below 760 px the scene stacks under the
text instead of disappearing, so it can be checked in the narrow panel too.

## What this is not

Not a generic framework: the engine is split out, but it still knows the deck's own
vocabulary (`data-scene`, `data-step`) and carries the crash timing. If another
presentation needs it, the engine moves first, and each deck keeps its content and its
scenes only.
