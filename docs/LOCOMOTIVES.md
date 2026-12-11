# Locomotives

The history of faults, repairs and corrections of each locomotive, with the cause written down. The
current values (addresses, CVs, speed tables) live in the database; see
[Postgres on the pi4](DATABASE_POSTGRES.md).

## Loco 7, E656 239

Hornby TXS Class 91 Electric, sound, address 7.

- **The fault.** A detached SMD capacitor, about 0.5 mm, for motor power smoothing, on the side of
  the board opposite the decoder. The speed drifts at constant DCC speed.
- **Why it stays.** The part is too small to solder by hand, and the sound decoder cannot be
  swapped on a whim. Nothing was done on the hardware.
- **What was done instead.** Virtual Mode compensation. It is the reason YOLO tracking and
  automatic speed compensation exist: a consist that uses this locomotive without compensation
  runs out of sync. In the sessions before a couple of CV corrections it was consistently slower
  than loco 8 at 60, 70 and 80 per cent; after the corrections it tracks loco 8 almost exactly.
- **What remains.** Its behaviour stays erratic with load. Lights on or off, some or all, and sound
  on or off change how much current it draws, and the capacitor cannot smooth it, so it runs
  sometimes a little slower and sometimes a little faster. The corrections removed the average
  offset, not the cause.
- **Reading its CVs.** Not in operations mode. Read them on the programming track with the Hornby
  app closed (the decoder's acknowledge pulse is too long, so it often takes several attempts, and
  a decoder connected to the app may ignore DCC commands), or from the app screens. If its decoder
  type is not set in the configuration, the speed-table code treats it as NMRA by default.
- **To remember.** A single reading varies with lights, sound and lubrication; the trend across
  sessions does not.
- **Sounds.** The Hornby profile of the class E656, function list SD500 (`MANUALS.md`). CV205 picks the
  whistles of F2 and CV207 the horns of F3, adding 1, 2, 4, 8... in the order of the list; CV206 and
  CV208 choose in sequence (0) or random (1). Read in the Hornby app on 2026-12-11: CV205=18, CV206=0,
  CV207=1, CV208=0. The JMRI roster holds an older reading.

## Loco 1, Gr.675 017

ESU LokSound V4.0, steam, sound, address 1.

- **The failure.** A piece of artificial grass jammed between a wheel and its connecting rod and
  broke the pin, so the wheels stopped turning. A hobbyist repaired it. The locomotive then sat for
  about two months, probably idle, and came back lubricated.
- **After the repair.** It ran much slower than loco 5, the other locomotive of its consist. Vhigh
  (CV5), originally 133, was raised, at first to almost 160. Within a day of running it settled. It
  was run at every speed from 100 down to 50 per cent in steps of 10 and back, and Vhigh was
  brought down step by step to 137.
- **Afterwards.** After about an hour more of running it was already slightly faster than loco 5 at
  60 and 70 per cent. The next step expected from there was a couple of points down, to 135, with a
  possible return to 133 after more running; the repair may have changed something in the running
  gear, so the old value is not guaranteed. The current value is in the speed table in the
  database, which keeps the last modification time and one level of previous value.
- **To remember.** After a repair or a long rest, judge the speed only after the run-in. A speed
  table tuned earlier compensates a state that is still changing.
