// Living City Smart Object bridge tests (Ashfall.LivingCity.*): weather-priority scoring, exclusive slot leasing
// and release, stale lease expiration, zero resident overlap, and look-target computation.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "AI/AshfallSmartObjectBridge.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

#define ASHFALL_LIVING_TEST(Class, Path) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(Class, Path, AshfallTests::Flags) \
	bool Class::RunTest(const FString& Parameters)

ASHFALL_LIVING_TEST(FAshfallLivingCityWeatherScoringTest, "Ashfall.LivingCity.WeatherPriorityScoring")
{
	TestFalse(TEXT("clear visibility 1.0 not inclement"), FAshfallSmartObjectMath::IsInclementWeather(1.0f, false));
	TestFalse(TEXT("borderline visibility 0.75 not inclement"), FAshfallSmartObjectMath::IsInclementWeather(0.75f, false));
	TestTrue(TEXT("dust front visibility 0.74 is inclement"), FAshfallSmartObjectMath::IsInclementWeather(0.74f, false));
	TestTrue(TEXT("storm flag forces inclement"), FAshfallSmartObjectMath::IsInclementWeather(1.0f, true));

	TArray<FAshfallSmartSlotDesc> Slots;
	{
		FAshfallSmartSlotDesc Market;
		Market.SlotId = 1;
		Market.Activity = EAshfallSmartActivity::MarketBrowse;
		Market.LocationUe = FVector(100.f, 0.f, 0.f);
		Market.WeatherPriority = 1.0f;
		Slots.Add(Market);

		FAshfallSmartSlotDesc Shelter;
		Shelter.SlotId = 2;
		Shelter.Activity = EAshfallSmartActivity::AwningShelter;
		Shelter.LocationUe = FVector(650.f, 0.f, 0.f);
		Shelter.WeatherPriority = 1.0f;
		Slots.Add(Shelter);

		FAshfallSmartSlotDesc Fire;
		Fire.SlotId = 3;
		Fire.Activity = EAshfallSmartActivity::CookfireWarm;
		Fire.LocationUe = FVector(120.f, 0.f, 0.f);
		Fire.WeatherPriority = 1.0f;
		Slots.Add(Fire);
	}

	const FVector ResidentPos(0.f, 0.f, 0.f);
	float BestScore = -1.f;

	// Clear weather prefers nearby Cookfire/Market over distant AwningShelter.
	const int32 ClearIdx = FAshfallSmartObjectMath::SelectBestSlotIndex(Slots, ResidentPos, 2000.f, /*bInclementWeather=*/false, BestScore);
	TestTrue(TEXT("clear weather picked a valid slot"), ClearIdx != INDEX_NONE);
	if (ClearIdx != INDEX_NONE)
	{
		TestNotEqual(TEXT("clear weather avoids low-priority awning when fire/market closer"), Slots[ClearIdx].Activity, EAshfallSmartActivity::AwningShelter);
	}

	// Inclement weather strongly prefers AwningShelter even when farther away within radius.
	const int32 StormIdx = FAshfallSmartObjectMath::SelectBestSlotIndex(Slots, ResidentPos, 2000.f, /*bInclementWeather=*/true, BestScore);
	TestEqual(TEXT("inclement weather selects AwningShelter"), StormIdx, 1);

	// Out-of-radius slots are ignored cleanly.
	const int32 OutOfRangeIdx = FAshfallSmartObjectMath::SelectBestSlotIndex(Slots, ResidentPos, 50.f, /*bInclementWeather=*/true, BestScore);
	TestEqual(TEXT("slots outside search radius are rejected"), OutOfRangeIdx, INDEX_NONE);

	// Look target projects forward along FacingYawUnreal at eye level.
	FAshfallSmartSlotLease Lease;
	Lease.Activity = EAshfallSmartActivity::CookfireWarm;
	Lease.SlotLocationUe = FVector(1000.f, 2000.f, 100.f);
	Lease.FacingYawUnreal = 90.f; // +Y
	Lease.LookDistanceCm = 150.f;
	const FVector LookTarget = UAshfallSmartObjectBridge::ComputeLookTarget(Lease);
	TestEqual(TEXT("look target X"), static_cast<float>(LookTarget.X), 1000.f, 0.1f);
	TestEqual(TEXT("look target Y"), static_cast<float>(LookTarget.Y), 2150.f, 0.1f);
	TestEqual(TEXT("look target Z"), static_cast<float>(LookTarget.Z), 240.f, 0.1f);

	return true;
}

ASHFALL_LIVING_TEST(FAshfallLivingCityExclusiveLeasingWorldTest, "Ashfall.LivingCity.ExclusiveSlotLeasingAndZeroOverlap")
{
	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false);
	if (!TestNotNull(TEXT("created transient world"), World))
	{
		return false;
	}

	FWorldContext& WorldCtx = GEngine->CreateNewWorldContext(EWorldType::Game);
	WorldCtx.SetCurrentWorld(World);
	World->InitializeActorsForPlay(FURL());

	bool bAllOk = true;
	UAshfallSmartObjectBridge* Bridge = UAshfallSmartObjectBridge::Get(World);
	bAllOk &= TestNotNull(TEXT("bridge subsystem available"), Bridge);

	AAshfallSmartSlotActor* SlotA = World->SpawnActor<AAshfallSmartSlotActor>(FVector(0.f, 0.f, 0.f), FRotator::ZeroRotator);
	AAshfallSmartSlotActor* SlotB = World->SpawnActor<AAshfallSmartSlotActor>(FVector(350.f, 0.f, 0.f), FRotator::ZeroRotator);
	AActor* Resident1 = World->SpawnActor<AActor>(FVector(20.f, 0.f, 0.f), FRotator::ZeroRotator);
	AActor* Resident2 = World->SpawnActor<AActor>(FVector(25.f, 0.f, 0.f), FRotator::ZeroRotator);
	AActor* Resident3 = World->SpawnActor<AActor>(FVector(30.f, 0.f, 0.f), FRotator::ZeroRotator);

	if (Bridge && SlotA && SlotB && Resident1 && Resident2 && Resident3)
	{
		SlotA->Activity = EAshfallSmartActivity::CookfireWarm;
		SlotA->FacingYawUnreal = 0.f;
		SlotA->InteractionDurationSeconds = 20.f;
		SlotB->Activity = EAshfallSmartActivity::AwningShelter;
		SlotB->FacingYawUnreal = 180.f;
		SlotB->InteractionDurationSeconds = 25.f;
		Bridge->RegisterSlot(SlotA);
		Bridge->RegisterSlot(SlotB);

		bAllOk &= TestEqual(TEXT("2 registered slots"), Bridge->GetSlotCount(), 2);

		FAshfallSmartSlotLease Lease1;
		const bool bClaim1 = Bridge->TryClaimBestSlot(Resident1, Resident1->GetActorLocation(), 1200.f, /*bInclementWeather=*/false, Lease1);
		bAllOk &= TestTrue(TEXT("resident 1 claims slot A"), bClaim1);
		bAllOk &= TestEqual(TEXT("resident 1 got SlotA"), Lease1.SlotActor.Get(), SlotA);

		// Resident 2 standing right next to Resident 1 must NOT overlap on SlotA; gets SlotB instead.
		FAshfallSmartSlotLease Lease2;
		const bool bClaim2 = Bridge->TryClaimBestSlot(Resident2, Resident2->GetActorLocation(), 1200.f, /*bInclementWeather=*/false, Lease2);
		bAllOk &= TestTrue(TEXT("resident 2 claims second slot without overlap"), bClaim2);
		bAllOk &= TestEqual(TEXT("resident 2 got SlotB"), Lease2.SlotActor.Get(), SlotB);
		bAllOk &= TestNotEqual(TEXT("distinct slots claimed"), Lease1.SlotActor.Get(), Lease2.SlotActor.Get());
		bAllOk &= TestEqual(TEXT("2 active leases"), Bridge->GetActiveLeaseCount(), 2);

		// Resident 3 cannot claim while both slots are occupied.
		FAshfallSmartSlotLease Lease3;
		const bool bClaim3 = Bridge->TryClaimBestSlot(Resident3, Resident3->GetActorLocation(), 1200.f, /*bInclementWeather=*/false, Lease3);
		bAllOk &= TestFalse(TEXT("third resident fails when all slots leased"), bClaim3);

		// Releasing Resident 1 makes SlotA immediately claimable by Resident 3.
		Bridge->ReleaseLease(Resident1);
		bAllOk &= TestEqual(TEXT("1 active lease after release"), Bridge->GetActiveLeaseCount(), 1);

		const bool bClaim3Retry = Bridge->TryClaimBestSlot(Resident3, Resident3->GetActorLocation(), 1200.f, /*bInclementWeather=*/false, Lease3);
		bAllOk &= TestTrue(TEXT("resident 3 claims freed SlotA"), bClaim3Retry);
		bAllOk &= TestEqual(TEXT("resident 3 got freed SlotA"), Lease3.SlotActor.Get(), SlotA);

		// Stale lease expiration frees slots cleanly once time advances past expiry.
		const double FutureTime = FMath::Max(Lease2.ExpireTimeSeconds, Lease3.ExpireTimeSeconds) + 1.0;
		const int32 Expired = Bridge->ExpireStaleLeases(FutureTime);
		bAllOk &= TestTrue(TEXT("stale leases expired"), Expired >= 2);
		bAllOk &= TestEqual(TEXT("0 active leases after expiry"), Bridge->GetActiveLeaseCount(), 0);
	}
	else
	{
		bAllOk = false;
	}

	GEngine->DestroyWorldContext(World);
	World->DestroyWorld(false);
	return bAllOk;
}

ASHFALL_LIVING_TEST(FAshfallLivingCityArrivalRadiusTest, "Ashfall.LivingCity.SlotClaimRespectsRadiusAndReleasesCleanly")
{
	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false);
	if (!TestNotNull(TEXT("created transient world"), World))
	{
		return false;
	}

	FWorldContext& WorldCtx = GEngine->CreateNewWorldContext(EWorldType::Game);
	WorldCtx.SetCurrentWorld(World);
	World->InitializeActorsForPlay(FURL());

	bool bAllOk = true;
	UAshfallSmartObjectBridge* Bridge = UAshfallSmartObjectBridge::Get(World);
	AAshfallSmartSlotActor* Slot = World->SpawnActor<AAshfallSmartSlotActor>(FVector(900.f, 0.f, 0.f), FRotator::ZeroRotator);
	AActor* Resident = World->SpawnActor<AActor>(FVector(0.f, 0.f, 0.f), FRotator::ZeroRotator);

	if (Bridge && Slot && Resident)
	{
		Slot->Activity = EAshfallSmartActivity::MarketBrowse;
		Bridge->RegisterSlot(Slot);

		FAshfallSmartSlotLease Lease;
		// Out of immediate arrival radius (350 cm), resident cannot claim directly at arrival.
		bAllOk &= TestFalse(TEXT("distant slot not claimed within arrival radius"),
			Bridge->TryClaimBestSlot(Resident, Resident->GetActorLocation(), 350.f, false, Lease));
		// Within smart-slot browse radius (1800 cm), resident can select slot as navigation goal and lease carries SlotLocationUe.
		bAllOk &= TestTrue(TEXT("slot claimed within navigation search radius"),
			Bridge->TryClaimBestSlot(Resident, Resident->GetActorLocation(), 1800.f, false, Lease));
		bAllOk &= TestTrue(TEXT("lease location matches slot"), Lease.SlotLocationUe.Equals(FVector(900.f, 0.f, 0.f), 1.f));
		Bridge->ReleaseLease(Resident);
		bAllOk &= TestEqual(TEXT("lease released cleanly"), Bridge->GetActiveLeaseCount(), 0);
	}
	else
	{
		bAllOk = false;
	}

	GEngine->DestroyWorldContext(World);
	World->DestroyWorld(false);
	return bAllOk;
}

#endif
