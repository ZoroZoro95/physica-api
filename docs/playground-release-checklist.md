# Physica release coverage and checkpoints

Updated: 2026-12-13. This is the current release ledger; dated checkpoints in
other documents remain historical evidence, not current acceptance claims.
Deployment remains disabled and requires explicit authorization.

## Release boundary

The product direction is a reusable kinematics playground, accessible manually
and through a validated AI API, with a connected solver and explainer. The
current engine is a narrower projectile simulator. Do not advertise it as a
general kinematics solver or count older tutor families as playground support.

Two distinct acceptance levels prevent scope from being silently reduced:

- Playground beta: validated construction and inspection of the bounded models
  below, reliable generation, usable rendering, storage and public safeguards.
- Kinematics tutor release: additionally requires general linear/relative
  solving, diagram interpretation, multi-unknown solutions and synchronized
  explanations. A beta does not complete this milestone.

Neither release needs voice, video export, all IIT-JEE physics, friction,
rolling, springs, fragmentation or collision response. Unsupported combinations
must be declined explicitly. The final advertised scope needs owner approval.

## Evidence rules

Track engine, live interpretation, browser and teaching acceptance separately.
Passing one does not pass another. Every accepted family needs changed numbers,
renamed bodies, translated origins, mirrored directions, boundary cases and
held-out questions. Reference answers must be independently derived, not loaded
from a DPP answer key. Test counts are not coverage percentages.

## Current model matrix

| Capability | Engine evidence | Remaining acceptance |
| --- | --- | --- |
| Ground projectile, vertical launch | `regress_playground_reliability.py` | Refresh held-out input and visual checks; inverse solving is separate |
| Elevated launch / cliff | `regress_playground_reliability.py` | Verify extracted height, launch level and requested unknown |
| Signed incline, normal/tangent launch | `regress_playground_reliability.py`, `regress_playground_provider_diagnostics.py` | Diagram angle reference and surface identity; not sliding motion |
| Finite staircase, tread/riser/corner contact | `regress_playground_stairs.py`, `regress_playground_reliability.py` | Held-out image acceptance and legible dimensions |
| Continuing staircase planning | `regress_playground_planning.py` | Preserve explicit finite extent; disclose planned extent |
| Independent particles and delayed starts | `regress_playground_ensemble.py`, `regress_playground_launch_times.py` | Renew live and visual acceptance for each admitted input pattern |
| Meetings, coincident intervals | `regress_playground_encounters.py` | Free-flight overlap only; no collision response or unknown-speed inference |
| Closest approach | `regress_playground_closest_approach.py` | Free-flight overlap only; disclose interval and endpoint minima |
| Distance and angle measurements | `regress_playground_measurements.py` | Labels, units and missing-contact state in the browser |
| Finite vertical walls | `regress_playground_walls.py` | Two-sided first touch only; target/pass-through events remain separate |
| Dedicated target primitive | Not present in current surface union | Typed semantics, analytical events and renderer acceptance |
| Arbitrary constant / piecewise acceleration | Not established | Shared motion model, segment transitions and graph agreement |
| Overtaking, finite train crossing, inverse interception | Not established as general families | Finite lengths, requested unknowns and independent references |
| Moving frames, river flow, circular motion | Not established | Explicit models and frame conventions before claiming support |

The current surface union is ground, wedge, staircase and wall. Mesh depth is visual:
it does not turn planar particle trajectories into unrestricted 3D physics.
Tracks stop at first surface contact or the requested horizon. A displayed
impact marker is not a simulated body continuing after impact.

## Deployment checkpoint index

No row below is a declaration of public readiness.

| ID | Checkpoint | Current status | Exit evidence |
| --- | --- | --- | --- |
| 01 | Release scope and coverage | Recorded; owner approval pending | Agreed beta/tutor boundary and explicit exclusions |
| 02 | Scene and action contract | Partial | Same validated operations for manual and AI construction; versioned round trips |
| 03 | Projectile certification | Partial | All admitted surfaces/events pass independent numerical and rendered-contact checks |
| 04 | Straight-line motion | Open for tutor release | Constant and piecewise motion, stopping and graphs verified |
| 05 | Relative / multiple-body motion | Partial | Meetings, minima and required inverse problems; finite-body semantics where needed |
| 06 | Text / image interpretation | Partial text; image not certified | Correct givens, axes and unknowns on held-out inputs; clarification and rejection tests |
| 07 | Generalized solving | Not certified end to end | Numeric, symbolic and multiple requested quantities; options matched only after solving |
| 08 | Simulation quality | Partial | Desktop/mobile geometry, labels, vectors, framing and playback acceptance |
| 09 | Teaching diagrams | Not certified | At most two object-specific diagrams plus full scene; relevant persistent annotations |
| 10 | Beat synchronization | Not certified | Every beat targets existing scene entities; static beats stay static; relevant motion plays |
| 11 | Solution quality | Not certified | Reasoning, parent equation, substitutions, algebra, units and final check; rendered math |
| 12 | End-to-end journey | Partial | Input, correction, solve/build, inspect/explain, retry, save and reload without stale results |
| 13 | Accounts / persistence | Current playground integration not certified | Ownership isolation, durable scenes, session expiry and restore tests |
| 14 | Failure feedback | Current playground integration not certified | Reproducible reports, reviewed fixes, regression tests and authorized notifications |
| 15 | Acceptance suite | Partial | Engine, browser, held-out provider and teaching results reported separately |
| 16 | Public safeguards | Not certified | Authentication policy, request/cost limits, upload validation, timeouts and safe logs |
| 17 | Release process | Open | Split-repo CI, host choice, configuration, migrations, staging and tested rollback |
| 18 | Pilot / deployment approval | Open | Users complete supported tasks unaided; known limits published; explicit go-live approval |

For a playground-only beta, checkpoints 04, 07 and 09-11 may be deferred only by
an explicit scope decision; the UI and marketing must then make no tutor or
all-kinematics promise. They remain requirements for the tutor milestone.

## Verification checkpoint: 2026-12-09

Executed from the API repository:

```bash
python -m unittest discover -s scripts -p 'regress_playground_*.py'
```

Result: 114 test methods passed. The API and staircase scripts additionally
reported 78 and 118 requests respectively; these are not additional question
counts. Tests exercise deterministic behavior and mocked provider contracts.
No new live model, image, browser, teaching or deployment acceptance was run.
The historical nine-case live text sweep in `playground-reliability.md` is not
evidence of arbitrary image or kinematics coverage.

## Next bounded implementation

Wall checkpoint (2026-12-13): 125 offline test methods passed, including wall
geometry/contact and generated-tool-contract checks. Two live text cases passed:
`wall_hit` report `5b4d620b-09fd-4779-879d-59f30f9a9618` and `wall_clear` report
`c573f503-6f3a-4678-8ee6-4098ca403b2f`. The frontend wall audit passed eight
desktop/mobile snapshots with canvas pixels, label overlap, playback/contact,
mirrored clearance and failed-edit preservation checks. The existing playground
browser audit also passed. These results do not certify images or targets.

Complete the remaining target scene primitive from Phase A. Finite walls now
have analytic earliest contact, no contact outside their endpoints, boundary,
translated/mirrored and sample-count checks, plus matching visible geometry.
Targets must have
explicit hit versus pass-through semantics rather than being decorative labels.
Do not expand into moving walls or collision response in this slice.

After engine acceptance, wire targets into manual construction and
the AI schema, then verify browser rendering and held-out generation. A physics
test pass alone must not close checkpoint 03 or 06.
