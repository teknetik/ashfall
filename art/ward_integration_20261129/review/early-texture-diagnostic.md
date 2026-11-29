# Private startup texture diagnostic

The first native startup stopped at the additional11000MiB ceiling (observed11083MiB), before menu/assertions. The private video mip limit was previously applied in GameSettings.Start, after scene objects loaded. This motivates an early opt-in clamp; its effectiveness must be measured, not assumed.

The development-only probe now requires all three: --athen-qa, ATHEN_TEXSTREAM_PROBE=1 and a valid ATHEN_QA_STARTUP_MIP_LIMIT=0..2. BeforeSplashScreen applies that private limit and the explicitly bounded streaming budget; normal play and release builds retain shipping quality. The native harness still verifies its later video setting matches. The11000MiB ceiling and shared watchdog remain active.

Unity documents that [BeforeSplashScreen](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/RuntimeInitializeLoadType.BeforeSplashScreen.html) runs before first-scene objects are loaded. [globalTextureMipmapLimit](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/QualitySettings-globalTextureMipmapLimit.html) controls mip uploads and changing it after loading can cause reuploads. These are reasons to test the early clamp, not proof that it resolves this startup's memory use.
