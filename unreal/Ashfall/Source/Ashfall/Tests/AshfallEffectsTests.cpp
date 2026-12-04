// The sprite-cloud translation of the Unity particle systems (Ashfall.Effects.*).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Core/AshfallUnitySpace.h"
#include "Effects/AshfallSpriteEmitter.h"
#include "Game/AshfallJson.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallEffectsSlots, "Ashfall.Effects.SlotsCoverTheSteadyStateWithinUnityMaxParticles", AshfallTests::Flags)
bool FAshfallEffectsSlots::RunTest(const FString&)
{
	FAshfallSpriteEmitter E;
	E.Rate = 32; E.LifeMin = .35f; E.LifeMax = .7f; E.MaxParticles = 56;   // barrel flames
	const int32 Slots = E.SlotCount();
	TestTrue(FString::Printf(TEXT("slots %d >= rate x life"), Slots), Slots >= 32 * .7f);
	TestTrue(TEXT("within maxParticles"), Slots <= 56);
	TestEqual(TEXT("expected alive = rate x mean life"), E.ExpectedAlive(), 32 * .525f, 1.f);
	// A capped system (rate x life above maxParticles) keeps maxParticles slots and stretches the period.
	FAshfallSpriteEmitter Cap;
	Cap.Rate = 100; Cap.LifeMin = Cap.LifeMax = 10; Cap.MaxParticles = 64;
	TestEqual(TEXT("capped slots"), Cap.SlotCount(), 64);
	TestEqual(TEXT("period at least the life"), FAshfallSpriteEmitter::Period(64, 100, 10), 10.f);
	// Weather headroom doubles the slots for the dust systems.
	FAshfallSpriteEmitter Dust;
	Dust.Rate = 9; Dust.LifeMin = 9; Dust.LifeMax = 14; Dust.MaxParticles = 110;
	TestTrue(TEXT("x2 headroom"), Dust.SlotCount(2.f) > Dust.SlotCount(1.f));
	TestTrue(TEXT("never above the mesh"), Dust.SlotCount(2.f) <= 512);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallEffectsData, "Ashfall.Effects.AmbientLifeSystemsLoadAtTheirUnityPositions", AshfallTests::Flags)
bool FAshfallEffectsData::RunTest(const FString&)
{
	TSharedPtr<FJsonObject> Root;
	FString Error;
	if (!AshfallJson::LoadObjectFile(AshfallTests::PortData(TEXT("atmosphere_effects.json")), Root, Error)) { AddError(Error); return false; }
	TMap<FString, FAshfallSpriteEmitter> ByName;
	int32 Groups = 0, Lights = 0;
	for (const TSharedPtr<FJsonObject>& G : AshfallJson::GetObjectArray(Root, TEXT("groups")))
	{
		++Groups;
		if (AshfallJson::GetObject(G, TEXT("fireLight")).IsValid()) ++Lights;
		for (const TSharedPtr<FJsonObject>& S : AshfallJson::GetObjectArray(G, TEXT("systems")))
		{
			FAshfallSpriteEmitter E;
			TestTrue(TEXT("parses"), FAshfallSpriteEmitter::FromJson(S, E, Error));
			ByName.Add(AshfallJson::GetString(G, TEXT("name")) + TEXT("/") + E.Name, E);
		}
	}
	TestTrue(TEXT("five AmbientLife groups + dust"), Groups >= 7);
	TestEqual(TEXT("one fire light (the barrel fire)"), Lights, 1);
	const FAshfallSpriteEmitter* Flames = ByName.Find(TEXT("Barrel fire/Barrel flames"));
	if (TestNotNull(TEXT("barrel flames"), Flames))
	{
		const FVector Unity = FAshfallUnitySpace::PositionToUnity(Flames->Position);
		TestTrue(TEXT("at the barrel (-32.2, 0.74, -9.2)"), Unity.Equals(FVector(-32.2, .7356, -9.2), .02));
		TestTrue(TEXT("additive"), Flames->Blend == EAshfallSpriteBlend::Additive);
		TestTrue(TEXT("stretched"), Flames->bStretched);
		TestTrue(TEXT("cone points up (shape rotated -90 about X)"), Flames->Axis.Z > .99);
		TestTrue(TEXT("lifetime"), FMath::IsNearlyEqual(Flames->LifeMin, .35f) && FMath::IsNearlyEqual(Flames->LifeMax, .7f));
		TestTrue(TEXT("sizes in cm"), FMath::IsNearlyEqual(Flames->SizeMax, 38.f, .1f));
	}
	const FAshfallSpriteEmitter* Steam = ByName.Find(TEXT("Air + Water relief steam/Relief steam"));
	if (TestNotNull(TEXT("relief steam"), Steam))
	{
		TestTrue(TEXT("lit alpha"), Steam->Blend == EAshfallSpriteBlend::AlphaLit);
		TestTrue(TEXT("drifts up"), Steam->VelMax.Z > 0);
	}
	TestNotNull(TEXT("generator haze"), ByName.Find(TEXT("Generator exhaust haze/Exhaust haze")));
	TestNotNull(TEXT("salvage stovepipe"), ByName.Find(TEXT("Salvage stovepipe smoke/Flue smoke")));
	TestNotNull(TEXT("repairs flue"), ByName.Find(TEXT("Repairs flue smoke/Flue smoke")));
	TestNotNull(TEXT("plaza dust"), ByName.Find(TEXT("City Atmosphere/Drifting plaza dust")));
	return true;
}

#endif
