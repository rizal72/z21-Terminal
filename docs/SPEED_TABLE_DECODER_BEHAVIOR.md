# Speed table behaviour in decoders

Not every DCC decoder implements the speed table the same way, and the difference decides how the
Speed Table Viewer is used and how speed matching is done:

1. **NMRA standard**: the CV67-94 values are the speed, full stop.
2. **ESU mfx (LokSound, LokPilot)**: CV67-94 are a percentage curve scaled between CV2 (Vstart) and CV5 (Vhigh).

Each locomotive's decoder type is not written here: it lives in the configuration (the locomotive's `decoder`
field, Locomotives tab of the settings) and is mapped in `backend/services/decoder_helpers.py`
(`DECODER_TYPE_MAP`, decoder name substring, default NMRA).

## ESU mfx

**How it works**:

- CV2 (Vstart) is the minimum speed, CV5 (Vhigh) the maximum one.
- CV67 (step 1) is **fixed at 1**, CV94 (step 28) **fixed at 255**, not editable.
- CV68-93 (step 2-27) define the shape of the curve.

```
velocità effettiva = Vstart + (CV[step] / 255) * (Vhigh - Vstart)
```

Example with CV2=3, CV5=91, CV80 (step 14)=128: step 1 is about 3.3, step 14 about 47, step 28 is 91. The
same CV80 in an NMRA decoder would give a completely different speed.

**Why the order matters**: CV2/CV5 define the range, CV68-93 the shape inside the range. If the endpoints
are changed after the curve has been tuned, the curve has to be redone: every value gets rescaled.

The guidance from JMRI DecoderPro is the same: "When speed matching to a loco the Minimum and Maximum speeds MUST
be matched first using CVs 2 and 5 ONLY, then use CVs 68 to 93 to match the remaining 26 speed steps."

## NMRA standard

CV67-94 are direct speeds, all 28 editable; with CV29 bit 4 active CV2 and CV5 are ignored. There is no
scaling and no mandatory order: every step is independent. A linear starting table is CV67=9,
CV68=18, and so on up to CV94=255.

## Speed matching method

It applies to both types, only which CV gets touched changes:

1. **Start from the maximum speed (CV5)**, not from the minimum: it is the point where the difference between the two
   locomotives shows best and where a scale error falsifies everything else. On an ESU decoder you adjust CV5,
   on an NMRA one CV94. If the decoder is ESU, CV2 is then also fixed, since it is the other endpoint.
2. **Then tune the curve**, step by step, on the points actually used (typically the tenths of a
   percent, i.e. the viewer checkpoints).
3. **It is accepted when the same reference point on the layout repeats the same gap**: the
   consist is sent past the same point two or three times and you check whether the gap between the two locomotives is always
   the same, not whether it is zero. A constant gap is a correct curve; one that changes from lap to lap is still a curve
   to work on. The comparison is always between the two locomotives of the same consist, at the same point, at the
   same speed.

The Δt measured by tracking is the numerical version of that observation ([COMPUTER_VISION.md](COMPUTER_VISION.md)),
and the recommendations are its translation into CVs ([SPEED_TABLE_RECOMMENDATIONS.md](SPEED_TABLE_RECOMMENDATIONS.md)).

## Mixed consist (ESU + NMRA)

A consist with an ESU locomotive and an NMRA one is not matched with the CVs alone, because the two decoders read the
same value differently. Two routes:

* **A: force the NMRA style onto the ESU** (endpoints at extreme values, then match CV67-94). Not recommended: the ESU
  scales anyway, the behaviour stays non-linear.
* **B: match the ESU endpoints to the other one's NMRA values and leave the rest to the Virtual Consist Mode**,
  which compensates in real time. This is the chosen route: tracking adjusts what the CVs cannot.

The consist configuration (Virtual Mode, auto compensation) lives in the database and is changed from the Consist
Manager; details in [VIRTUAL_CONSIST_MODE.md](VIRTUAL_CONSIST_MODE.md).

## Zimo MX630

The Zimo decoder is treated as NMRA (`MX630` in `DECODER_TYPE_MAP`). If one day one of its
extended speed table modes were to be used, it must first be checked in DecoderPro which curve it really uses: the value of CV29
bit 4 and the behaviour of the endpoints. Until then the NMRA mapping is the safe one.

## References

- JMRI DecoderPro, ESU LokSound decoder definition.
- LokProgrammer manual, mfx speed table section.
- NMRA S-9.2.2, Speed Table Configuration Variables.
