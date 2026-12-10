// Phase 0 NPC walking & pacing regression tests: people.json roles/speeds, ApplyConfig override, weather pacing,
// RoutineWalk cornering/easing, and offscreen anim-resume snap.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Game/AshfallJson.h"
#include "Npc/AshfallBarkDirector.h"
#include "Npc/AshfallPeopleAnimInstance.h"
#include "Npc/AshfallPerson.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/Package.h"

#define ASHFALL_PEOPLE_TEST(Class, Path) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(Class, Path, AshfallTests::Flags) \
	bool Class::RunTest(const FString& Parameters)

ASHFALL_PEOPLE_TEST(FAshfallPeopleJsonFixesTest, "Ashfall.People.PeopleJsonFixes")
{
	TSharedPtr<FJsonObject> Root;
	FString Error;
	if (!AshfallJson::LoadObjectFile(AshfallTests::PortData(TEXT("People/people.json")), Root, Error))
	{
		AddError(Error);
		return false;
	}
	const TArray<TSharedPtr<FJsonValue>>* People = nullptr;
	if (!Root->TryGetArrayField(TEXT("people"), People))
	{
		AddError(TEXT("people array missing"));
		return false;
	}

	int32 FoundTargets = 0;
	for (const TSharedPtr<FJsonValue>& Val : *People)
	{
		const TSharedPtr<FJsonObject> Obj = Val->AsObject();
		if (!Obj) { continue; }
		const FString Id = Obj->GetStringField(TEXT("id"));
		const TSharedPtr<FJsonObject>* Anim = nullptr;
		const TSharedPtr<FJsonObject>* Roles = nullptr;
		if (Id == TEXT("resident_1019") || Id == TEXT("resident_1022") || Id == TEXT("resident_1025"))
		{
			++FoundTargets;
			TestTrue(Id + TEXT(" has animation.roles"), Obj->TryGetObjectField(TEXT("animation"), Anim) && (*Anim)->TryGetObjectField(TEXT("roles"), Roles));
			if (Roles)
			{
				TestEqual(Id + TEXT(" walk role"), (*Roles)->GetStringField(TEXT("walk")), FString(TEXT("walk")));
			}
		}
		else if (Id == TEXT("npc_yard_mechanic"))
		{
			++FoundTargets;
			const TSharedPtr<FJsonObject>* Walker = nullptr;
			TestTrue(TEXT("npc_yard_mechanic has walker"), Obj->TryGetObjectField(TEXT("walker"), Walker));
			TestTrue(TEXT("npc_yard_mechanic has animation"), Obj->TryGetObjectField(TEXT("animation"), Anim));
			if (Walker && Anim)
			{
				const double Speed = (*Walker)->GetNumberField(TEXT("speed"));
				const double Stride = (*Anim)->GetNumberField(TEXT("walkStrideSpeed"));
				TestTrue(TEXT("npc_yard_mechanic speed >= 1.25"), Speed >= 1.25);
				TestTrue(TEXT("npc_yard_mechanic rate >= 0.78"), Speed / FMath::Max(0.01, Stride) >= 0.78);
			}
		}
		else if (Id == TEXT("resident_1016"))
		{
			++FoundTargets;
			const TSharedPtr<FJsonObject>* Routine = nullptr;
			TestTrue(TEXT("resident_1016 has routine"), Obj->TryGetObjectField(TEXT("routine"), Routine));
			TestTrue(TEXT("resident_1016 has animation"), Obj->TryGetObjectField(TEXT("animation"), Anim));
			if (Routine && Anim)
			{
				const double Speed = (*Routine)->GetNumberField(TEXT("speed"));
				const double Stride = (*Anim)->GetNumberField(TEXT("walkStrideSpeed"));
				TestTrue(TEXT("resident_1016 speed >= 1.25"), Speed >= 1.25);
				TestTrue(TEXT("resident_1016 rate >= 0.78"), Speed / FMath::Max(0.01, Stride) >= 0.78);
			}
		}
	}
	TestEqual(TEXT("all 5 target entries checked"), FoundTargets, 5);
	return true;
}

ASHFALL_PEOPLE_TEST(FAshfallApplyConfigOverrideTest, "Ashfall.People.ApplyConfigOverridesBakedRoles")
{
	AAshfallPerson* Person = NewObject<AAshfallPerson>(GetTransientPackage());
	Person->PersonId = TEXT("resident_1019");
	Person->CharacterId = TEXT("brann");
	Person->WalkAnimation = TSoftObjectPtr<UAnimSequence>(FSoftObjectPath(TEXT("/Game/Ashfall/Ported/Characters/brann/A_brann_run.A_brann_run")));

	const FString JsonText = TEXT(R"({
		"id": "resident_1019",
		"kind": "resident",
		"character": "brann",
		"animation": {
			"walkStrideSpeed": 1.057743,
			"runStrideSpeed": 1.057743,
			"roles": {
				"idle": "idle",
				"walk": "walk",
				"run": "run",
				"talk": "talk"
			}
		}
	})");
	TSharedPtr<FJsonObject> Entry;
	TestTrue(TEXT("parse test json"), FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(JsonText), Entry) && Entry.IsValid());
	if (!Entry) { return false; }

	Person->ApplyConfig(*Entry);
	TestEqual(TEXT("WalkAnimation overridden from people.json"), Person->WalkAnimation.ToSoftObjectPath().GetAssetPathString(),
		FString(TEXT("/Game/Ashfall/Ported/Characters/brann/A_brann_walk.A_brann_walk")));
	TestEqual(TEXT("IdleAnimation populated"), Person->IdleAnimation.ToSoftObjectPath().GetAssetPathString(),
		FString(TEXT("/Game/Ashfall/Ported/Characters/brann/A_brann_idle.A_brann_idle")));
	TestEqual(TEXT("RunAnimation populated"), Person->RunAnimation.ToSoftObjectPath().GetAssetPathString(),
		FString(TEXT("/Game/Ashfall/Ported/Characters/brann/A_brann_run.A_brann_run")));
	TestEqual(TEXT("TalkAnimation populated"), Person->TalkAnimation.ToSoftObjectPath().GetAssetPathString(),
		FString(TEXT("/Game/Ashfall/Ported/Characters/brann/A_brann_talk.A_brann_talk")));
	return true;
}

ASHFALL_PEOPLE_TEST(FAshfallAmbientPacingTest, "Ashfall.People.AmbientPacingIgnoresCalmWind")
{
	float SpeedScale = 0.f, StopScale = 0.f;

	// Clear daytime: WindStrength defaults to 1.0 in calm weather and must NOT trigger hurried pacing.
	AAshfallPerson::ComputeAmbientPacing(1.0f, 1.0f, SpeedScale, StopScale);
	TestEqual(TEXT("calm day speedScale"), SpeedScale, 1.0f, 1e-4f);
	TestEqual(TEXT("calm day stopScale"), StopScale, 1.0f, 1e-4f);

	// Night calm: slower walk, longer stops.
	AAshfallPerson::ComputeAmbientPacing(0.90f, 0.05f, SpeedScale, StopScale);
	TestEqual(TEXT("night speedScale"), SpeedScale, 0.82f, 1e-4f);
	TestEqual(TEXT("night stopScale"), StopScale, 1.35f, 1e-4f);

	// Dust front mid-ramp: visibility = 0.525 -> lerp(1.25, 1.4, 0.5) = 1.325, stopScale = 1.5.
	AAshfallPerson::ComputeAmbientPacing(0.525f, 1.0f, SpeedScale, StopScale);
	TestEqual(TEXT("mid front speedScale"), SpeedScale, 1.325f, 1e-4f);
	TestEqual(TEXT("mid front stopScale"), StopScale, 1.5f, 1e-4f);

	// Peak dust front: visibility <= 0.30 -> 1.4, stopScale = 1.5.
	AAshfallPerson::ComputeAmbientPacing(0.25f, 0.0f, SpeedScale, StopScale);
	TestEqual(TEXT("peak front speedScale"), SpeedScale, 1.4f, 1e-4f);
	TestEqual(TEXT("peak front stopScale"), StopScale, 1.5f, 1e-4f);
	return true;
}

ASHFALL_PEOPLE_TEST(FAshfallRoutineWalkEaseAndCornerTest, "Ashfall.People.RoutineWalkCorneringAndEase")
{
	TestEqual(TEXT("small yaw error full speed"), AAshfallPerson::ComputeRoutineCornerTurnScale(10.f), 1.0f, 1e-4f);
	TestEqual(TEXT("60 deg yaw error throttled"), AAshfallPerson::ComputeRoutineCornerTurnScale(60.f), 0.6f, 1e-4f);
	TestEqual(TEXT("reversal pivots before striding"), AAshfallPerson::ComputeRoutineCornerTurnScale(120.f), 0.0f, 1e-4f);

	const float Base = 1.32f;
	TestEqual(TEXT("cruise speed"), AAshfallPerson::ComputeRoutineTargetSpeed(Base, 5.0f, false, 0.f, 0.95f, 0.95f), Base, 1e-4f);
	TestEqual(TEXT("final arrival mid-ease"), AAshfallPerson::ComputeRoutineTargetSpeed(Base, 0.45f, true, 0.f, 0.95f, 0.95f), Base * 0.725f, 1e-3f);
	TestEqual(TEXT("final arrival end-ease"), AAshfallPerson::ComputeRoutineTargetSpeed(Base, 0.0f, true, 0.f, 0.95f, 0.95f), Base * 0.45f, 1e-4f);
	TestEqual(TEXT("brake zone half clear"), AAshfallPerson::ComputeRoutineTargetSpeed(Base, 5.0f, false, 0.f, 0.65f, 0.95f), Base * 0.5f, 1e-3f);
	TestEqual(TEXT("hard stop threshold"), AAshfallPerson::ComputeRoutineTargetSpeed(Base, 5.0f, false, 0.f, 0.35f, 0.95f), 0.0f, 1e-4f);
	return true;
}

ASHFALL_PEOPLE_TEST(FAshfallOffscreenAnimSnapTest, "Ashfall.People.OffscreenResumeSnapsGait")
{
	UAnimSequence* Idle = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Ashfall/Ported/Characters/brann/A_brann_idle.A_brann_idle"));
	UAnimSequence* Walk = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Ashfall/Ported/Characters/brann/A_brann_walk.A_brann_walk"));
	TestNotNull(TEXT("A_brann_idle loaded"), Idle);
	TestNotNull(TEXT("A_brann_walk loaded"), Walk);
	if (!Idle || !Walk) { return false; }

	USkeletalMeshComponent* SkelComp = NewObject<USkeletalMeshComponent>(GetTransientPackage());
	UAshfallPeopleAnimInstance* Anim = NewObject<UAshfallPeopleAnimInstance>(SkelComp);
	Anim->WalkStrideSpeed = 1.0f;
	Anim->BlendSeconds = 0.15f;
	Anim->SetClips(Idle, Walk, Walk, Idle);

	// 1. Rendered idle tick at t = 1.0 s.
	Anim->SetMotion(0.0f, false, false, 0.0f);
	Anim->StepAnimation(0.016f, 1.0f, true);
	TestEqual(TEXT("starts in idle"), Anim->GetCurrentClip(), EAshfallMotionClip::Idle);
	TestEqual(TEXT("single idle layer"), Anim->GetLayers().Num(), 1);

	// 2. Simulate 2.0 s offscreen while walking (Travelled = 2.5 m -> phase frac(2.5 / 1.0) = 0.5), then re-enter frustum.
	const float Speed = 1.2f;
	const float Dt = 0.016f;
	Anim->SetMotion(Speed, false, false, 2.5f);
	Anim->StepAnimation(Dt, 3.0f, true);

	TestEqual(TEXT("immediately switches to walk"), Anim->GetCurrentClip(), EAshfallMotionClip::Walk);
	TestEqual(TEXT("no idle blend layer left"), Anim->GetLayers().Num(), 1);
	if (Anim->GetLayers().Num() == 1)
	{
		const FAshfallClipLayer& L = Anim->GetLayers()[0];
		TestEqual(TEXT("walk layer weight snapped to 1"), L.Weight, 1.0f, 1e-4f);
		const float WalkLen = Walk->GetPlayLength();
		const float ExpectedTime = FMath::Fmod(0.5f * WalkLen + (Speed / 1.0f) * Dt, WalkLen);
		TestEqual(TEXT("walk phase pre-advanced from Travelled/Stride"), L.Time, ExpectedTime, 1e-3f);
	}
	return true;
}

ASHFALL_PEOPLE_TEST(FAshfallBarkAndConversationSlideFixTest, "Ashfall.People.BarkWhileWalkingAndConversationHold")
{
	// 1. ShouldPlayTalkClip keeps walking gait while barking mid-stride, and enters Talk when stationary or in conversation.
	TestFalse(TEXT("walking bark does not force stationary Talk clip"), AAshfallPerson::ShouldPlayTalkClip(false, false, true, 1.25f));
	TestFalse(TEXT("borderline walking bark (>0.05) stays in gait"), AAshfallPerson::ShouldPlayTalkClip(false, true, true, 0.06f));
	TestTrue(TEXT("stationary bark plays Talk clip"), AAshfallPerson::ShouldPlayTalkClip(false, false, true, 0.0f));
	TestTrue(TEXT("near-stop (<=0.05) talk motion plays Talk clip"), AAshfallPerson::ShouldPlayTalkClip(false, true, false, 0.04f));
	TestTrue(TEXT("active conversation always plays Talk clip"), AAshfallPerson::ShouldPlayTalkClip(true, false, false, 0.0f));

	// 2. Live AAshfallPerson + UAshfallPersonAnimInstance with bBarking while moving preserves Walk clip.
	UAnimSequence* Idle = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Ashfall/Ported/Characters/brann/A_brann_idle.A_brann_idle"));
	UAnimSequence* Walk = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Ashfall/Ported/Characters/brann/A_brann_walk.A_brann_walk"));
	UAnimSequence* Talk = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Ashfall/Ported/Characters/brann/A_brann_talk.A_brann_talk"));
	if (!Idle || !Walk || !Talk)
	{
		AddError(TEXT("Missing brann test sequences"));
		return false;
	}

	USkeletalMeshComponent* SkelComp = NewObject<USkeletalMeshComponent>(GetTransientPackage());
	UAshfallPeopleAnimInstance* Anim = NewObject<UAshfallPeopleAnimInstance>(SkelComp);
	Anim->WalkStrideSpeed = 1.6f;
	Anim->SetClips(Idle, Walk, Walk, Talk);

	const bool bTalkMoving = AAshfallPerson::ShouldPlayTalkClip(false, false, true, 1.2f);
	Anim->SetMotion(1.2f, false, bTalkMoving, 0.5f);
	Anim->StepAnimation(0.016f, 1.0f, true);
	TestEqual(TEXT("barking while moving at 1.2 m/s selects Walk clip"), Anim->GetCurrentClip(), EAshfallMotionClip::Walk);

	const bool bTalkHeld = AAshfallPerson::ShouldPlayTalkClip(true, false, false, 0.f);
	Anim->SetMotion(0.f, false, bTalkHeld, 0.5f);
	Anim->StepAnimation(0.016f, 1.016f, true);
	TestEqual(TEXT("conversation hold selects Talk clip"), Anim->GetCurrentClip(), EAshfallMotionClip::Talk);
	return true;
}

ASHFALL_PEOPLE_TEST(FAshfallPlayerBumpReactionTest, "Ashfall.People.PlayerBumpAndHeyBark")
{
	// 1. Proximity, speed & approach direction gating
	TestFalse(TEXT("far player does not trigger bump"),
		AAshfallPerson::ShouldTriggerPlayerBump(FVector::ZeroVector, FVector(120.f, 0.f, 0.f), FVector(-220.f, 0.f, 0.f)));
	TestFalse(TEXT("standing still beside NPC does not trigger bump"),
		AAshfallPerson::ShouldTriggerPlayerBump(FVector::ZeroVector, FVector(45.f, 0.f, 0.f), FVector(-25.f, 0.f, 0.f)));
	TestFalse(TEXT("moving away from NPC does not trigger bump"),
		AAshfallPerson::ShouldTriggerPlayerBump(FVector::ZeroVector, FVector(50.f, 0.f, 0.f), FVector(180.f, 0.f, 0.f)));
	TestTrue(TEXT("moving player brushing into NPC within 72 cm triggers bump"),
		AAshfallPerson::ShouldTriggerPlayerBump(FVector::ZeroVector, FVector(50.f, 0.f, 0.f), FVector(-180.f, 0.f, 0.f)));

	// 2. Bump state, recoil alpha & anti-spam cooldown + casual "Hey!" bark in a game world
	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false);
	if (!TestNotNull(TEXT("Game UWorld created"), World)) { return false; }
	FWorldContext& WorldCtx = GEngine->CreateNewWorldContext(EWorldType::Game);
	WorldCtx.SetCurrentWorld(World);

	AAshfallPerson* Person = World->SpawnActor<AAshfallPerson>();
	if (!TestNotNull(TEXT("Spawned AAshfallPerson"), Person))
	{
		GEngine->DestroyWorldContext(World);
		World->DestroyWorld(false);
		return false;
	}
	Person->PersonId = TEXT("resident_bump_test");
	Person->DisplayNameFromBarks = TEXT("TestResident");

	UAshfallBarkDirector* Director = UAshfallBarkDirector::Get(World);
	TestNotNull(TEXT("BarkDirector subsystem active"), Director);
	int32 LinesBroadcast = 0;
	FString LastText;
	if (Director)
	{
		Director->OnCaption.AddLambda([&](const FString& Speaker, const FString& Text, int32 Side)
		{
			++LinesBroadcast;
			LastText = Text;
			(void)Speaker;
			(void)Side;
		});
	}

	Person->TriggerPlayerBump(FVector(-60.f, 0.f, 0.f), false);
	TestTrue(TEXT("IsBumped becomes true"), Person->IsBumped());
	TestTrue(TEXT("BumpRecoilAlpha rises > 0"), Person->GetBumpRecoilAlpha() > 0.f);
	TestTrue(TEXT("BumpCooldown set > 0"), Person->GetBumpCooldown() > 0.f);

	if (Director)
	{
		TestEqual(TEXT("TriggerPlayerBump broadcasts 1 bump caption"), LinesBroadcast, 1);
		TestFalse(TEXT("caption text is non-empty"), LastText.IsEmpty());
		TestFalse(TEXT("immediate second TriggerBumpBark suppressed by cooldown"), Director->TriggerBumpBark(Person));
	}

	GEngine->DestroyWorldContext(World);
	World->DestroyWorld(false);
	return true;
}

ASHFALL_PEOPLE_TEST(FAshfallWardRobotsAnimBlueprintBypassTest, "Ashfall.People.WardRobotsAnimBlueprintBypass")
{
	TestEqual(TEXT("ward_bot_roller bypasses human ABP"),
		AAshfallPerson::ResolveFamilyAnimBlueprintPath(TEXT("ward_bot_roller"), nullptr), FString());
	TestEqual(TEXT("ward_bot_steward bypasses human ABP"),
		AAshfallPerson::ResolveFamilyAnimBlueprintPath(TEXT("ward_bot_steward"), nullptr), FString());
	TestEqual(TEXT("ward_bot_loader bypasses human ABP"),
		AAshfallPerson::ResolveFamilyAnimBlueprintPath(TEXT("ward_bot_loader"), nullptr), FString());

	TestTrue(TEXT("mira resolves meshy_hero ABP"),
		AAshfallPerson::ResolveFamilyAnimBlueprintPath(TEXT("mira"), nullptr).Contains(TEXT("ABP_AshfallPerson_meshy_hero")));
	TestTrue(TEXT("colonist resolves default ABP"),
		AAshfallPerson::ResolveFamilyAnimBlueprintPath(TEXT("colonist"), nullptr).Contains(TEXT("ABP_AshfallPerson")));
	TestTrue(TEXT("rodin_nadje resolves rodin ABP"),
		AAshfallPerson::ResolveFamilyAnimBlueprintPath(TEXT("rodin_nadje"), nullptr).Contains(TEXT("ABP_AshfallPerson_rodin_hyper3d")));
	return true;
}

ASHFALL_PEOPLE_TEST(FAshfallWardRobotsCatalogAndBarksTest, "Ashfall.People.WardRobotsCatalogAndBarks")
{
	TSharedPtr<FJsonObject> Root;
	FString Error;
	if (!AshfallJson::LoadObjectFile(AshfallTests::PortData(TEXT("People/people.json")), Root, Error))
	{
		AddError(Error);
		return false;
	}
	const TArray<TSharedPtr<FJsonValue>>* People = nullptr;
	if (!Root->TryGetArrayField(TEXT("people"), People))
	{
		AddError(TEXT("people array missing"));
		return false;
	}

	const TArray<FString> ExpectedBots = {
		TEXT("ward_bot_roller_01"), TEXT("ward_bot_roller_02"),
		TEXT("ward_bot_steward_01"), TEXT("ward_bot_steward_02"),
		TEXT("ward_bot_loader_01"), TEXT("ward_bot_loader_02")
	};
	int32 FoundBots = 0;
	for (const TSharedPtr<FJsonValue>& Val : *People)
	{
		const TSharedPtr<FJsonObject> Obj = Val->AsObject();
		if (!Obj) { continue; }
		const FString Id = Obj->GetStringField(TEXT("id"));
		if (!ExpectedBots.Contains(Id)) { continue; }
		++FoundBots;
		const TSharedPtr<FJsonObject>* Routine = nullptr;
		const TSharedPtr<FJsonObject>* Barker = nullptr;
		TestTrue(Id + TEXT(" has routine"), Obj->TryGetObjectField(TEXT("routine"), Routine));
		TestTrue(Id + TEXT(" has barker"), Obj->TryGetObjectField(TEXT("barker"), Barker));
		TestEqual(Id + TEXT(" variant is original"), Obj->GetStringField(TEXT("variant")), FString(TEXT("original")));
	}
	TestEqual(TEXT("all 6 loyal Ward robots present in people.json"), FoundBots, ExpectedBots.Num());

	for (const TCHAR* SetName : { TEXT("barks_ward_bot_roller.json"), TEXT("barks_ward_bot_steward.json"), TEXT("barks_ward_bot_loader.json") })
	{
		FAshfallBarkSet Set;
		FString BarkErr;
		const FString Path = FPaths::ProjectContentDir() / TEXT("Ashfall/Data/Json") / SetName;
		TestTrue(FString(SetName) + TEXT(" loads cleanly"), FAshfallBarkSet::Load(Path, Set, BarkErr));
		TestTrue(FString(SetName) + TEXT(" has Passing"), Set.Has(EAshfallBarkTrigger::Passing));
		TestTrue(FString(SetName) + TEXT(" has Weapon"), Set.Has(EAshfallBarkTrigger::Weapon));
		TestTrue(FString(SetName) + TEXT(" has Bump"), Set.Has(EAshfallBarkTrigger::Bump));
		for (const FAshfallBarkLine& L : Set.Lines)
		{
			TestFalse(FString(SetName) + TEXT(" caption free of '['"), L.Text.Contains(TEXT("[")));
			TestFalse(FString(SetName) + TEXT(" caption free of ']'"), L.Text.Contains(TEXT("]")));
		}
	}
	return true;
}

#endif
