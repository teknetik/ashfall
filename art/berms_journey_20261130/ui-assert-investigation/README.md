# Fabricator opening assertion

R2's complete rifle bench attempt manufactured, fitted, rewarded and restored the
barrel, but failed log acceptance. Three attempts retain a Unity UI renderer
assertion; they are not clean native passes.

The normal-motion diagnostic at
`unity/evidence/berms_journey/20261130/native-rifle-20261130T174609/report.json`
records zero assertions before opening Fabricator and one immediately after it
opens. Selecting the rifle and entering Assembly add none. The reduced-motion
diagnostic `native-rifle-20261130T175200` records zero at all four points and a
clean closed log. Snapshot data confirms the respective motion setting.
Neither diagnostic claims to manufacture the rifle barrel.

The installed 6000.6.0f1 Linux player module's own symbols map line 107 to the
transform-allocation assertion. `InspectUiIl.cs` reads that local metadata with
Unity's bundled Mono.Cecil; the relevant output is retained here. The corresponding
[Unity reference source](https://github.com/Unity-Technologies/UnityCsReference/blob/6000.6.0f1/Modules/UIElements/Core/Renderer/UIRVisualChangesProcessor.cs)
documents the renderer's transform checks. The shipped module's sequence points,
rather than current web line numbers, identify this particular assertion.

`BenchStationChrome.PlayOpenUnfold` animates the modal's scale. Its UXML declared
only DynamicColor. R3 adds DynamicTransform in UXML, before panel attachment, so
the renderer can retain a transform allocation throughout the animation. The
normal-motion native retest `native-rifle-20261130T182858` passes the complete
manufacture, fitting, reward and real Continue. All four diagnostic points have
zero assertions, its snapshot confirms reduced motion is off, and both complete
closed player logs have no runtime exception or assertion. This confirms the
repair in the tested fabrication flow.

One intervening reduced-motion startup, `native-rifle-20261130T174957`, was killed
by the existing watchdog following kernel NVKMS allocation failures. Its wrapper
exit is 247; sampled scope counters have zero max/OOM/kill events. The watchdog's
matching named-scope record is stored with that attempt. It is not a native pass.
Later QA starts with mip limit 1 to bound the upload peak, restores limit 0 through
the existing video settings, and asserts that restoration before gameplay. Its
private 3,072 MB streaming target is unchanged. Shipping graphics settings are
unchanged; no default-budget or full-residency performance claim follows.
