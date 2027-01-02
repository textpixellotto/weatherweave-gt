# WeatherWeave R2 | Finish receipt
- Base: official repository at pinned commit `292757f9bd169056e087dda07b2bce6b890babb0`, SHA256 `657f16960cda4c1c25186a452a17c630eeba687623f39e56b999e36e420aa239`.
- R2 native scene SHA256: `3f064bad598b802b5e274fdbeacbbe63de21ae7e5e6d4efbc4fdd226059944d7`.
- Display-only additive geometry: +54 objects, +6 original materials. Real machined column boots, fixings, eave fascia, instrument screen bezel, cable, procedural grain, light balance and full-frame camera.
- Original two weather GN stages, catchment state and runoff sampler remain native and unchanged, as do all control values, timeline and underlying point data. Reopened under Blender 4.5.3 LTS. See scope-original.json and scope-r2.json with matching invariant hash. The crop-cut draft was discarded; final camera encloses complete station.
- Original 9/9 weather, 6/6 ground and 8/8 full native ground validators pass. Native learner's separate saved inverse wind/half density sample passes 6/6; unchanged, wrong density and moved-seed versions are rejected. Eight weather and four independent ground faults, four ground model faults intentionally fail.
- The R2 video and PNG files are actual native render, without sound, no synthesized weather overlays or hand-created fake simulation outcomes. Exhibit surfaces and detail geometry do not introduce physical precipitation collisions (a known scope limitation of the original task). The snow depth roof readout remains analytical display.
- R2 source build from scratch was rerun: base → C1 → R2 polish; reopened 323 objects, 34 materials, 9/9 weather and 8/8 full ground, exact invariant digest match. See evidence/R2_SOURCE_REBUILD.json.
- Original prior validation receipts kept under prior-r1-evidence for explicit traceability only; they do not prove this R2 build.
- This is an internal candidate and does not represent customer or platform acceptance, payment, or submission.
