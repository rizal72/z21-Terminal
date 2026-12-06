# CV3/CV4 Acceleration and Deceleration Editor

Editor for the momentum values, in Settings, Locomotives tab, inside each locomotive accordion, above the
functions list.

## Why

Speed table tuning runs with CV3=CV4=0: the curve is judged at constant speed, and long acceleration turns a
comparison between two locomotives into a measure of the delay rather than of the speed. Once the curve is
right the momentum goes back on, and momentum changes behaviour: a consist that speeds up and brakes differently
can reopen a problem the bench test had closed. The values need to change quickly, without JMRI, to try several
in one session.

## How it works

The values live in the configuration, under `locomotives.<address>.cv_profiles`, in two profiles:

```json
"normal":  { "cv3": 78, "cv4": 58 },
"testing": { "cv3": 0,  "cv4": 0 }
```

`normal` is the one the UI edits; `testing` is always zero and is not editable. The UI saves **to the
configuration only**, it does not write the decoder: the write happens when the `T` hotkey switches from TEST to
NORMAL, and at that moment CV3/CV4 go to the decoder by POM. Keeping `T` as the single write point for this pair
is what stops the decoder and the configuration from drifting apart silently.

A locomotive without the profile has no values there; the decoder then uses its own default.

## The trap: a decoder left in TEST

The switch to NORMAL is what writes the momentum, and nothing restores it. Shutting the backend down,
cutting power or closing the browser with a locomotive in TEST leaves the decoder at CV3=CV4=0 while the
configuration says otherwise, and nothing reports the disagreement. Before ending a tuning session, bring the
consist back to NORMAL with `T`, then stop.

## Ideas not built

None of these is planned:

* a direct write button, to try CV3/CV4 without toggling the mode;
* multiple profiles (for example "quick", "slow", "realistic") with a selector, instead of the single pair;
* an editor for CV23/CV24 (decay rate) on ESU decoders.

## See also

* [SPEED_TABLE_VIEWER.md](SPEED_TABLE_VIEWER.md): the CV67-94 speed table editor.
* [SPEED_TABLE_RECOMMENDATIONS.md](SPEED_TABLE_RECOMMENDATIONS.md): how the curve gets tuned.
* [JMRI_INTEGRATION.md](JMRI_INTEGRATION.md): the independence from JMRI.
* [FUTURE_IDEAS.md](FUTURE_IDEAS.md): the open list of ideas.
