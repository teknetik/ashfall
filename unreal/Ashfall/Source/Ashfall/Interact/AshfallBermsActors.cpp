#include "Interact/AshfallBermsActors.h"

#include "Camera/AshfallCinematicSubsystem.h"
#include "Combat/AshfallDroidEncounter.h"
#include "Combat/AshfallHealthComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallFieldOrderProgress.h"
#include "Game/AshfallFieldOrders.h"
#include "Game/AshfallLatticeModel.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallShopModel.h"
#include "Game/AshfallStashModel.h"
#include "Interact/AshfallBermsWorldData.h"
#include "Kismet/GameplayStatics.h"
#include "Loot/AshfallLootDrops.h"
#include "Player/AshfallCharacter.h"
#include "UI/Anchor/AshfallAnchorDeviceApps.h"
#include "UI/AshfallInterfaceAudio.h"
#include "UI/AshfallUiSubsystem.h"

namespace AshfallBermsActorsLocal
{
	// FreightInvestigation flags (mirroring Unity FreightInvestigation.cs)
	const FString NotebookFlag = TEXT("freight:page");
	const FString SketchFlag = TEXT("freight:sketch");
	const FString ManifestFlag = TEXT("freight:manifest");
	const FString ConflictFlag = TEXT("freight:conflict");
	const FString WorkerDownFlag = TEXT("freight:worker_down");
	const FString SealsFlag = TEXT("freight:seals");
	const FString OrenHeardFlag = TEXT("freight:oren");
	const FString CaravanHeardFlag = TEXT("freight:caravan");
	const FString FirstWaterFlag = TEXT("freight:first_water");
	const FString FirstCaravanFlag = TEXT("freight:first_caravan");
	const FString ForemanReviewedFlag = TEXT("freight:foreman_reviewed");
	const FString MaintenanceFlag = TEXT("freight:maintenance");
	const FString ListeningFlag = TEXT("freight:listening");
	const FString SecondDeliveryFlag = TEXT("freight:second_delivery");
	const FName SealItemId(TEXT("freight_pump_seals"));

	// WardenRescue flags (mirroring Unity WardenRescue.cs)
	const FString RescueMissionId = TEXT("journey:warden_rescue");
	const FString RescueAccepted = TEXT("journey:warden_rescue:accepted");
	const FString RescueCleared = TEXT("journey:warden_rescue:cleared");
	const FString RescueRifle = TEXT("journey:warden_rescue:rifle");
	const FString RescueWave2Started = TEXT("journey:warden_rescue:wave2_started");
	const FString RescueWave2Cleared = TEXT("journey:warden_rescue:wave2");
	const FString KaraveenPaidFlag = TEXT("karaveen:mule:first:paid");

	FString RescueAided(int32 Index) { return FString::Printf(TEXT("journey:warden_rescue:aided:%d"), Index); }

	bool CampDone(const FAshfallSessionCore& Core)
	{
		return Core.HasFlag(NotebookFlag) || (Core.Orders() && Core.Orders()->Progress().Completed(TEXT("order_scavenger_camp")));
	}
	bool Delivered(const FAshfallSessionCore& Core) { return Core.HasFlag(FirstWaterFlag) || Core.HasFlag(FirstCaravanFlag); }
	bool CanChooseDelivery(const FAshfallSessionCore& Core) { return Core.HasFlag(SealsFlag) && Core.HasFlag(OrenHeardFlag) && Core.HasFlag(CaravanHeardFlag) && !Delivered(Core); }
	bool SecondChapter(const FAshfallSessionCore& Core) { return Delivered(Core) && Core.HasFlag(ForemanReviewedFlag); }
	bool CarriesSeals(const FAshfallSessionCore& Core) { return Core.Shop().Quantity(SealItemId) > 0; }
	bool StashedSeals(const FAshfallSessionCore& Core) { return Core.Stash().Quantity(SealItemId) > 0; }
	bool CanRecoverSeals(const FAshfallSessionCore& Core)
	{
		return Core.HasFlag(SealsFlag)
			&& (!Delivered(Core) || (!Core.HasFlag(SecondDeliveryFlag) && (Core.HasFlag(MaintenanceFlag) || Core.HasFlag(ListeningFlag))))
			&& !CarriesSeals(Core) && !StashedSeals(Core);
	}
}

// ==================================================================================================== FieldDataSlate

AAshfallFieldDataSlate::AAshfallFieldDataSlate()
{
	Prompt = TEXT("E · Read field data slate");
	RangeMetres = 2.4f;
	Tags.Add(TEXT("interact.slate"));
}

bool AAshfallFieldDataSlate::IsCollected() const
{
	const UAshfallSessionSubsystem* S = Session();
	return S && !SlateId.IsEmpty() && S->GetCore().HasFlag(TEXT("slate:") + SlateId);
}

void AAshfallFieldDataSlate::RefreshPrompt()
{
	Prompt = IsCollected() ? ReadPrompt : UnreadPrompt;
}

void AAshfallFieldDataSlate::BeginPlay()
{
	Super::BeginPlay();
	RefreshPrompt();
}

void AAshfallFieldDataSlate::Interact(AAshfallCharacter* Instigator)
{
	UAshfallSessionSubsystem* S = Session();
	if (!S || S->IsModalOpen()) return;
	FAshfallSessionCore& Core = S->GetCore();
	const FAshfallFieldSlateEntry* Entry = FAshfallFieldSlateCatalog::Find(SlateId);
	if (!Entry)
	{
		Core.Notify(TEXT("The slate's memory crystal is unreadable."), TEXT("Ward Notes"));
		Cue(EAshfallCue::Unavailable);
		return;
	}
	const bool bNewly = !Core.HasFlag(Entry->Flag());
	Core.SetFlag(Entry->Flag());
	if (Entry->HasCipher()) Core.SetFlag(Entry->CipherFlag());
	const FString CipherNote = Entry->HasCipher() ? FString::Printf(TEXT(" [Warden cipher %s logged]"), *Entry->CipherCode) : FString();
	const FString Prefix = bNewly
		? FString::Printf(TEXT("Data slate logged: %s (%s). "), *Entry->Title, *Entry->Author)
		: FString::Printf(TEXT("%s: "), *Entry->Title);
	Core.Notify(Prefix + Entry->Body + CipherNote, TEXT("Ward Notes"));
	if (UAshfallUiSubsystem* Ui = UAshfallUiSubsystem::Get(GetWorld()))
	{
		const FString Footnote = FAshfallFieldSlateCatalog::ArchiveFootnote(
			Entry->Id,
			Core.HasFlag(TEXT("freight:conflict")),
			Core.HasFlag(TEXT("freight:listening")));
		Ui->OpenSlateDocument(Entry->Title, Entry->Author, Entry->LocationHint, Entry->Body, Entry->CipherCode, Footnote);
	}
	Cue(EAshfallCue::Trade);
	RefreshPrompt();
}

// ==================================================================================================== SurveyCairn

AAshfallSurveyCairn::AAshfallSurveyCairn()
{
	Prompt = TEXT("E · Survey the Berms from this ridge");
	RangeMetres = 2.4f;
	Tags.Add(TEXT("interact.cairn"));
}

bool AAshfallSurveyCairn::IsSurveyed() const
{
	const UAshfallSessionSubsystem* S = Session();
	return S && !CairnId.IsEmpty() && S->GetCore().HasFlag(TEXT("cairn:") + CairnId);
}

void AAshfallSurveyCairn::RefreshPrompt()
{
	Prompt = IsSurveyed() ? SurveyedPrompt : ReadyPrompt;
}

void AAshfallSurveyCairn::BeginPlay()
{
	Super::BeginPlay();
	RefreshPrompt();
}

void AAshfallSurveyCairn::Interact(AAshfallCharacter* Instigator)
{
	UAshfallSessionSubsystem* S = Session();
	if (!S || S->IsModalOpen()) return;
	FAshfallSessionCore& Core = S->GetCore();
	FAshfallWorldMap& Map = FAshfallWorldMap::Get();
	const FVector Origin = FAshfallUnitySpace::PositionToUnity(GetActorLocation());
	const bool bDepotAllowed = Core.PrimerComplete();
	TArray<FString> MarkedNames;
	const double R2 = double(SurveyRadius) * double(SurveyRadius);
	for (const FAshfallWorldMap::FPlace& P : Map.Places)
	{
		if (P.Kind != TEXT("Site") || P.Radius <= 0.f || Map.Found.Contains(P.Id)) continue;
		if (P.Id == TEXT("site:machine_depot") && !bDepotAllowed) continue;
		const double Dx = double(P.X) - Origin.X;
		const double Dz = double(P.Z) - Origin.Z;
		if (Dx * Dx + Dz * Dz <= R2)
		{
			Map.Found.Add(P.Id);
			MarkedNames.Add(P.Name);
		}
	}
	if (!CairnId.IsEmpty()) Core.SetFlag(TEXT("cairn:") + CairnId);
	if (MarkedNames.Num() > 0)
	{
		Core.Notify(FString::Printf(TEXT("%s: %d site%s marked on your map (%s) · M"),
			*DisplayName, MarkedNames.Num(), MarkedNames.Num() == 1 ? TEXT("") : TEXT("s"), *FString::Join(MarkedNames, TEXT(", "))), TEXT("Map"));
		Core.MarkDirty();
	}
	else
	{
		Core.Notify(FString::Printf(TEXT("%s: every landmark within %d m is already on your map."), *DisplayName, FMath::RoundToInt(SurveyRadius)), TEXT("Map"));
	}
	Cue(EAshfallCue::Trade);
	RefreshPrompt();
}

// ==================================================================================================== LockedSalvageCache

AAshfallLockedSalvageCache::AAshfallLockedSalvageCache()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.2f;
	Prompt = TEXT("E · Locked supply crate");
	RangeMetres = 2.4f;
	Tags.Add(TEXT("interact.lockedCache"));

	PadlockHitVolume = CreateDefaultSubobject<USphereComponent>(TEXT("PadlockHit"));
	PadlockHitVolume->SetupAttachment(RootComponent);
	PadlockHitVolume->InitSphereRadius(65.f);
	PadlockHitVolume->SetRelativeLocation(FVector(0.f, 0.f, 50.f));
	PadlockHitVolume->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	PadlockHitVolume->SetCollisionResponseToAllChannels(ECR_Ignore);
	PadlockHitVolume->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);

	PadlockMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PadlockMesh"));
	PadlockMesh->SetupAttachment(RootComponent);
	PadlockMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	PadlockMesh->SetGenerateOverlapEvents(false);
	PadlockMesh->SetCastShadow(true);
	PadlockMesh->SetVisibility(false);

	PadlockHealth = CreateDefaultSubobject<UAshfallHealthComponent>(TEXT("PadlockHealth"));
	PadlockHealth->bAimTarget = false;
	PadlockHealth->AimOffsetUnity = FVector(0.0, 0.5, 0.0);
}

bool AAshfallLockedSalvageCache::IsUnlocked() const
{
	const UAshfallSessionSubsystem* S = Session();
	if (!S || CacheId.IsEmpty()) return false;
	return S->GetCore().HasFlag(TEXT("cache_open:") + CacheId) || S->GetCore().HasFlag(TEXT("cache_looted:") + CacheId);
}

bool AAshfallLockedSalvageCache::IsLooted() const
{
	const UAshfallSessionSubsystem* S = Session();
	return S && !CacheId.IsEmpty() && S->GetCore().HasFlag(TEXT("cache_looted:") + CacheId);
}

void AAshfallLockedSalvageCache::ConfigureLock()
{
	const bool bNeedPadlock = LockType == 0 && !IsUnlocked();
	if (PadlockHitVolume)
	{
		PadlockHitVolume->SetCollisionEnabled(bNeedPadlock ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
	}
	if (PadlockMesh)
	{
		if (bNeedPadlock && !PadlockMesh->GetStaticMesh())
		{
			if (UStaticMesh* Sm = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Ashfall/Ported/RodinPrimitives/rusted_padlock/SM_rusted_padlock.SM_rusted_padlock"), nullptr, LOAD_NoWarn | LOAD_Quiet))
			{
				PadlockMesh->SetStaticMesh(Sm);
				const FBox Box = Sm->GetBoundingBox();
				const FVector Size = Box.GetSize();
				const float HeightCm = FMath::Max(1.f, static_cast<float>(Size.Z));
				const float Scale = 22.f / HeightCm;
				const float YawDeg = (Size.X > Size.Y) ? 90.f : 0.f;
				const FRotator RelRot(0.f, YawDeg, 0.f);
				const FVector RotCenter = RelRot.RotateVector(Box.GetCenter() * Scale);
				PadlockMesh->SetRelativeRotation(RelRot);
				PadlockMesh->SetRelativeScale3D(FVector(Scale));
				PadlockMesh->SetRelativeLocation(FVector(46.5f, 0.f, 46.f) - RotCenter);
			}
		}
		PadlockMesh->SetVisibility(bNeedPadlock && PadlockMesh->GetStaticMesh() != nullptr);
	}
	if (PadlockHealth)
	{
		PadlockHealth->Health.SetMaximum(FMath::Max(1.f, PadlockHealthValue));
		if (bNeedPadlock)
		{
			PadlockHealth->Health.Restore();
			PadlockHealth->bAimTarget = true;
			if (!bBoundPadlock)
			{
				bBoundPadlock = true;
				TWeakObjectPtr<AAshfallLockedSalvageCache> Weak(this);
				PadlockHealth->Health.Died.AddLambda([Weak]() { if (Weak.IsValid()) Weak->OnPadlockBroken(); });
			}
		}
		else
		{
			PadlockHealth->bAimTarget = false;
			PadlockHealth->Health.SetDead();
		}
	}
	RefreshPrompt();
}

void AAshfallLockedSalvageCache::BeginPlay()
{
	Super::BeginPlay();
	ConfigureLock();
}

void AAshfallLockedSalvageCache::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bSyncedInit)
	{
		const UAshfallSessionSubsystem* S = Session();
		if (S && S->IsDataLoaded())
		{
			bSyncedInit = true;
			ConfigureLock();
		}
	}
	else if (PadlockHealth && PadlockHealth->bAimTarget && IsUnlocked())
	{
		ConfigureLock();
	}
}

void AAshfallLockedSalvageCache::OnPadlockBroken()
{
	UAshfallSessionSubsystem* S = Session();
	if (S && !CacheId.IsEmpty())
	{
		S->GetCore().SetFlag(TEXT("cache_open:") + CacheId);
		S->GetCore().Notify(FString::Printf(TEXT("%s padlock shot off. Press E to loot."), *DisplayName), TEXT("Salvage"));
	}
	if (PadlockHitVolume) PadlockHitVolume->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (PadlockMesh) PadlockMesh->SetVisibility(false);
	if (PadlockHealth) PadlockHealth->bAimTarget = false;
	Cue(EAshfallCue::Trade);
	RefreshPrompt();
}

void AAshfallLockedSalvageCache::RefreshPrompt()
{
	const bool bLooted = IsLooted();
	SetUsable(!bLooted);
	if (bLooted)
	{
		Prompt = DisplayName + TEXT(" (empty)");
	}
	else if (IsUnlocked())
	{
		Prompt = TEXT("E · Open ") + DisplayName;
	}
	else
	{
		switch (LockType)
		{
		case 0: Prompt = TEXT("Shoot padlock · ") + DisplayName; break;
		case 1: Prompt = FString::Printf(TEXT("E · Power junction box (%d× capacitor)"), RequiredItemCount); break;
		case 2: Prompt = TEXT("E · Enter Warden cipher · ") + DisplayName; break;
		default: Prompt = TEXT("E · ") + DisplayName; break;
		}
	}
}

void AAshfallLockedSalvageCache::Interact(AAshfallCharacter* Instigator)
{
	UAshfallSessionSubsystem* S = Session();
	if (!S || S->IsModalOpen()) return;
	FAshfallSessionCore& Core = S->GetCore();
	if (IsLooted())
	{
		Core.Notify(DisplayName + TEXT(" is already empty."), TEXT("Salvage"));
		RefreshPrompt();
		return;
	}
	if (!IsUnlocked())
	{
		if (LockType == 0)
		{
			Core.Notify(DisplayName + TEXT(" is held by a rusted padlock. Shoot the lock off."), TEXT("Salvage"));
			Cue(EAshfallCue::Unavailable);
			return;
		}
		if (LockType == 1)
		{
			const FName ItemName(*RequiredItemId);
			FString Reason;
			if (Core.Shop().Quantity(ItemName) < RequiredItemCount
				|| !Core.Shop().TryApply({ FAshfallShopModel::FChange(ItemName, -RequiredItemCount) }, 0, Reason))
			{
				const FAshfallItemSpec* Spec = Core.Shop().Spec(ItemName);
				const FString Label = Spec && !Spec->Name.IsEmpty() ? Spec->Name : RequiredItemId;
				Core.Notify(FString::Printf(TEXT("Dead junction box. Requires %d × %s to power the latch."), RequiredItemCount, *Label), TEXT("Salvage"));
				Cue(EAshfallCue::Unavailable);
				return;
			}
			Core.SetFlag(TEXT("cache_open:") + CacheId);
		}
		else if (LockType == 2)
		{
			const FString CipherFlag = RequiredCipherCode.IsEmpty() ? FString() : TEXT("cipher:") + RequiredCipherCode;
			if (CipherFlag.IsEmpty() || !Core.HasFlag(CipherFlag))
			{
				Core.Notify(TEXT("Warden cipher lock. Find the matching 3-digit code on a nearby patrol slate."), TEXT("Salvage"));
				Cue(EAshfallCue::Unavailable);
				return;
			}
			Core.SetFlag(TEXT("cache_open:") + CacheId);
		}
	}
	if (!IsLooted())
	{
		Core.SetFlag(TEXT("cache_looted:") + CacheId);
		const FVector AtUnity = FAshfallUnitySpace::PositionToUnity(GetActorLocation());
		FAshfallLootDrops::SearchHeap(GetWorld(), LootTableId.IsEmpty() ? TEXT("loot_strongbox") : LootTableId, AtUnity, DisplayName);
		Cue(EAshfallCue::Trade);
		ConfigureLock();
	}
}

// ==================================================================================================== FreightPoint

AAshfallFreightPoint::AAshfallFreightPoint()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.25f;
	Prompt = TEXT("E · Use");
	RangeMetres = 2.4f;
	Tags.Add(TEXT("interact.freightPoint"));
}

bool AAshfallFreightPoint::IsAvailableNow() const
{
	using namespace AshfallBermsActorsLocal;
	const UAshfallSessionSubsystem* S = Session();
	if (!S) return false;
	const FAshfallSessionCore& C = S->GetCore();
	if (!CampDone(C)) return false;
	switch (Action)
	{
	case 0: return true;
	case 1: return C.HasFlag(NotebookFlag);
	case 2: return C.HasFlag(SketchFlag) && !C.HasFlag(ConflictFlag) && !C.HasFlag(WorkerDownFlag);
	case 3: return C.HasFlag(SketchFlag) && (C.HasFlag(WorkerDownFlag) || C.HasFlag(ManifestFlag) || C.HasFlag(ConflictFlag));
	case 4: return C.HasFlag(ConflictFlag) && (!C.HasFlag(SealsFlag) || CanRecoverSeals(C));
	case 5:
	case 6:
	{
		const bool bFirstOther = C.HasFlag(Action == 5 ? FirstCaravanFlag : FirstWaterFlag);
		return CanChooseDelivery(C)
			|| (SecondChapter(C) && !C.HasFlag(SecondDeliveryFlag) && (C.HasFlag(MaintenanceFlag) || C.HasFlag(ListeningFlag)) && bFirstOther);
	}
	case 7:
	case 8: return SecondChapter(C) && !C.HasFlag(MaintenanceFlag) && !C.HasFlag(ListeningFlag);
	default: return C.HasFlag(SketchFlag);
	}
}

void AAshfallFreightPoint::RefreshState()
{
	using namespace AshfallBermsActorsLocal;
	const bool bOpen = IsAvailableNow();
	SetUsable(bOpen);
	if (!bOpen) return;
	const UAshfallSessionSubsystem* S = Session();
	const FAshfallSessionCore* C = S ? &S->GetCore() : nullptr;
	switch (Action)
	{
	case 0: Prompt = TEXT("E · Read the scavenger's last page"); break;
	case 1: Prompt = TEXT("E · Compare the sketch at the cairn"); break;
	case 2: Prompt = TEXT("E · Read the freight worker"); break;
	case 3: Prompt = (C && C->HasFlag(WorkerDownFlag)) ? TEXT("E · Read cached worker report") : TEXT("E · Check the loading rail"); break;
	case 4: Prompt = (C && C->HasFlag(SealsFlag)) ? TEXT("E · Recover replacement pump seals") : TEXT("E · Collect pump seals"); break;
	case 5: Prompt = TEXT("E · Give pump seals to the ration court"); break;
	case 6: Prompt = TEXT("E · Give pump seals to the Karaveen"); break;
	case 7: Prompt = TEXT("E · Repair the freight relay and release cargo"); break;
	case 8: Prompt = TEXT("E · Listen for acknowledgements and release cargo"); break;
	default: Prompt = TEXT("E · Read freight lane conditions"); break;
	}
}

void AAshfallFreightPoint::BeginPlay()
{
	Super::BeginPlay();
	RefreshState();
}

void AAshfallFreightPoint::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	RefreshState();
}

void AAshfallFreightPoint::Interact(AAshfallCharacter* Instigator)
{
	using namespace AshfallBermsActorsLocal;
	UAshfallSessionSubsystem* S = Session();
	if (!S || S->IsModalOpen() || !IsAvailableNow()) return;
	FAshfallSessionCore& C = S->GetCore();

	auto TakeSeals = [&C](const FString& Flag) -> bool
	{
		if (C.HasFlag(Flag) || CarriesSeals(C) || StashedSeals(C)) return false;
		FString Reason;
		if (!C.Shop().Grant(SealItemId, 1, 0, Reason)) { C.Notify(Reason, TEXT("Freight")); return false; }
		C.SetFlag(Flag);
		return true;
	};
	auto MakeDelivery = [&C](bool bWater)
	{
		const bool bFirst = CanChooseDelivery(C);
		const bool bSecond = SecondChapter(C) && (C.HasFlag(MaintenanceFlag) || C.HasFlag(ListeningFlag)) && !C.HasFlag(SecondDeliveryFlag)
			&& C.HasFlag(bWater ? FirstCaravanFlag : FirstWaterFlag);
		if (!bFirst && !bSecond) return;
		FString Reason;
		if (!C.Shop().TryApply({ FAshfallShopModel::FChange(SealItemId, -1) }, 0, Reason))
		{
			C.Notify(StashedSeals(C) ? TEXT("The seals are in your home locker.") : TEXT("Recover replacement seals from the freight box at the loading rail."), TEXT("Freight"));
			return;
		}
		C.SetFlag(bFirst ? (bWater ? FirstWaterFlag : FirstCaravanFlag) : SecondDeliveryFlag);
		const FString Remaining = bSecond ? TEXT("Both consignments are now accounted for.")
			: bWater ? TEXT("The next seals still owe the Karaveen a delivery.") : TEXT("The next seals still owe the ration court a delivery.");
		C.Notify(FString(bWater ? TEXT("That's water on the standpipe again. ") : TEXT("The cart's loaded. We can take the south road. ")) + Remaining,
			bWater ? TEXT("Oren") : TEXT("Daro"));
	};

	switch (Action)
	{
	case 0:
		C.SetFlag(NotebookFlag);
		C.Notify(TEXT("Sera Venn's last page: Third night at the cairn. Two strokes for the leaning spar, one for the notch in the wash. The worker walks where its shadow crosses the old loading rail. Pell's books might still have the consignment. Check J → Ward Notes."), TEXT("Sera Venn's notebook"));
		if (UAshfallUiSubsystem* Ui = UAshfallUiSubsystem::Get(GetWorld()))
		{
			Ui->OpenSlateDocument(
				TEXT("Sera Venn · Last Page"),
				TEXT("Sera Venn (Scavenger)"),
				TEXT("Outer Berms · abandoned camp"),
				TEXT("Third night watching from the cairn. Two pencil strokes for the leaning spar, one for the notch in the dry wash. The same worker walks where its shadow crosses the old loading rail—carrying freight on a shift nobody ordered.\n\nIf I don't make it back before the dust settles, check Pell's tally books at Node 07 for the mark beside this sketch."),
				FString(),
				TEXT("WARD NOTES · FREIGHT INVESTIGATION TRAIL OPENED"));
		}
		break;
	case 1:
		C.SetFlag(SketchFlag);
		C.Notify(TEXT("The drawing matches the leaning spar and wash notch. Follow the worker's trail west from here, or show Pell the mark beside the sketch."), TEXT("Freight survey"));
		break;
	case 2:
	case 3:
	{
		const bool bFirstConflict = !C.HasFlag(ConflictFlag);
		C.SetFlag(ConflictFlag);
		if (C.Device()) C.Device()->Discover(TEXT("signal:identity_conflict"));
		C.Notify(TEXT("IDENTITY CONFLICT. Consignment accepted. Receiver name rejected. Awaiting acknowledgement. The worker logged a loose sidearm as return freight and took it to the depot while its old shift was still running. Manual release at the seal box."),
			Action == 2 ? TEXT("Freight worker") : TEXT("Loading rail"));
		if (bFirstConflict)
		{
			if (UAshfallCinematicSubsystem* Cine = UAshfallCinematicSubsystem::Get(GetWorld()))
			{
				Cine->StartSequence(TEXT("identity_conflict"), false, FAshfallUnitySpace::PositionToUnity(GetActorLocation()));
			}
		}
		break;
	}
	case 4:
		if (C.HasFlag(SealsFlag))
		{
			if (CanRecoverSeals(C) && !CarriesSeals(C) && !StashedSeals(C))
			{
				FString Reason;
				if (C.Shop().Grant(SealItemId, 1, 0, Reason))
				{
					C.Notify(TEXT("A replacement set of pump seals was issued against the outstanding consignment."), TEXT("Freight"));
					S->SaveNow(TEXT("freight seal replacement"));
				}
				else C.Notify(Reason, TEXT("Freight"));
			}
		}
		else if (TakeSeals(SealsFlag))
		{
			C.Notify(TEXT("One set of pump seals. Hear Oren at the ration court and Daro of the Karaveen before you decide where it goes."), TEXT("Freight"));
		}
		break;
	case 5:
	case 6:
		MakeDelivery(Action == 5);
		break;
	case 7:
		if (TakeSeals(MaintenanceFlag))
			C.Notify(TEXT("Local bypass holding. The loading worker is back on its circuit. The relay released a second set of seals."), TEXT("Waystation freight relay"));
		break;
	case 8:
		if (TakeSeals(ListeningFlag))
			C.Notify(TEXT("A return pulse came back without a station signature. The local latch opened on the next retry. Take the second set of seals."), TEXT("Waystation freight relay"));
		break;
	default:
		C.Notify(C.HasFlag(MaintenanceFlag)
			? TEXT("Freight lane · the repaired loading rail has a worker on its loading circuit.")
			: TEXT("Freight lane · the loading spar's shadow points along the worker trail."), TEXT("Freight lane"));
		break;
	}
	Cue(EAshfallCue::Trade);
	RefreshState();
}

// ==================================================================================================== WorldNotice

AAshfallWorldNotice::AAshfallWorldNotice()
{
	Prompt = TEXT("E · Read notice");
	RangeMetres = 2.4f;
	Tags.Add(TEXT("interact.notice"));
}

void AAshfallWorldNotice::Interact(AAshfallCharacter* Instigator)
{
	UAshfallSessionSubsystem* S = Session();
	if (!S || S->IsModalOpen() || Message.IsEmpty()) return;
	S->GetCore().Notify(Message, Speaker);
	Cue(EAshfallCue::Trade);
}

// ==================================================================================================== WardenRescuePoint

AAshfallWardenRescuePoint::AAshfallWardenRescuePoint()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.25f;
	Prompt = TEXT("E · Warden outpost");
	RangeMetres = 3.f;
	Tags.Add(TEXT("interact.wardenRescue"));
}

AAshfallDroidEncounter* AAshfallWardenRescuePoint::FindEncounter(const FString& Path) const
{
	if (Path.IsEmpty() || !GetWorld()) return nullptr;
	for (TActorIterator<AAshfallDroidEncounter> It(GetWorld()); It; ++It)
	{
		if (It->UnityPath.Equals(Path, ESearchCase::CaseSensitive)) return *It;
	}
	return nullptr;
}

bool AAshfallWardenRescuePoint::RescueAvailable() const
{
	using namespace AshfallBermsActorsLocal;
	const UAshfallSessionSubsystem* S = Session();
	if (!S) return false;
	const FAshfallSessionCore& C = S->GetCore();
	if (!C.HasFlag(KaraveenPaidFlag)) return false;
	if (!C.Orders()) return false;
	for (const FString& Ord : RequiredOrders)
	{
		if (!C.Orders()->Progress().Completed(Ord)) return false;
	}
	return true;
}

bool AAshfallWardenRescuePoint::AllSafe() const
{
	using namespace AshfallBermsActorsLocal;
	const UAshfallSessionSubsystem* S = Session();
	if (!S) return false;
	const FAshfallSessionCore& C = S->GetCore();
	return C.HasFlag(RescueAided(0)) && C.HasFlag(RescueAided(1)) && C.HasFlag(RescueAided(2));
}

bool AAshfallWardenRescuePoint::OwnsFieldRifleAnywhere() const
{
	const UAshfallSessionSubsystem* S = Session();
	if (!S) return true;
	const FAshfallSessionCore& C = S->GetCore();
	const FName RifleItem(TEXT("field_rifle"));
	if (C.Shop().Quantity(RifleItem) > 0) return true;
	if (C.Character() && C.Character()->IsEquipped(RifleItem)) return true;
	if (C.Stash().Quantity(RifleItem) > 0) return true;
	if (C.Crafting() && C.Crafting()->OnBench(TEXT("weapon_field_rifle"))) return true;
	return false;
}

bool AAshfallWardenRescuePoint::Wave1Cleared() const
{
	using namespace AshfallBermsActorsLocal;
	const UAshfallSessionSubsystem* S = Session();
	if (!S) return false;
	if (S->GetCore().HasFlag(RescueCleared)) return true;
	const AAshfallDroidEncounter* Enc = FindEncounter(AttackersPath);
	return Enc && Enc->Cleared();
}

void AAshfallWardenRescuePoint::RefreshState()
{
	using namespace AshfallBermsActorsLocal;
	const UAshfallSessionSubsystem* S = Session();
	if (!S) return;
	const FAshfallSessionCore& C = S->GetCore();
	const bool bAccepted = C.HasFlag(RescueAccepted);
	const bool bClear = Wave1Cleared();
	const bool bRifle = C.HasFlag(RescueRifle);
	const bool bComplete = bRifle && (!C.HasFlag(RescueWave2Started) || C.HasFlag(RescueWave2Cleared));
	if (RescueRole == EWardenRescueRole::DistressPost)
	{
		const bool bReissue = bComplete && !OwnsFieldRifleAnywhere();
		SetUsable(!bComplete || bReissue);
		Prompt = bReissue ? TEXT("E · Reissue lost patrol rifle (Ossa's spare)")
			: bAccepted ? TEXT("E · Review Warden distress call")
			: TEXT("E · Take Warden outpost rescue");
	}
	else if (RescueRole == EWardenRescueRole::Warden)
	{
		const bool bAided = C.HasFlag(RescueAided(WardenIndex));
		SetUsable(bAccepted);
		Prompt = !bClear ? FString::Printf(TEXT("E · %s · pinned down · clear the machines"), *WardenName)
			: !bAided ? FString::Printf(TEXT("E · Check on %s"), *WardenName)
			: FString::Printf(TEXT("E · Speak with %s"), *WardenName);
	}
	else
	{
		SetUsable(bAccepted && !bRifle);
		Prompt = AllSafe() ? TEXT("E · Recover the fallen Warden's rifle") : TEXT("E · Fallen Warden · check the survivors first");
	}
}

void AAshfallWardenRescuePoint::BeginPlay()
{
	Super::BeginPlay();
	RefreshState();
}

void AAshfallWardenRescuePoint::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	using namespace AshfallBermsActorsLocal;
	UAshfallSessionSubsystem* S = Session();
	if (S && S->GetCore().HasFlag(RescueAccepted) && RescueRole == EWardenRescueRole::Warden && WardenIndex == 0 && !S->GetCore().HasFlag(TEXT("cine:rescue_arrival")))
	{
		if (const APawn* P = UGameplayStatics::GetPlayerPawn(GetWorld(), 0))
		{
			if (FVector::Dist2D(P->GetActorLocation(), GetActorLocation()) <= 2600.f)
			{
				if (UAshfallCinematicSubsystem* Cine = UAshfallCinematicSubsystem::Get(GetWorld()); Cine && !Cine->IsActive())
				{
					Cine->StartSequence(TEXT("warden_rescue_arrival"), false, FAshfallUnitySpace::PositionToUnity(GetActorLocation()));
				}
			}
		}
	}
	if (S && S->GetCore().HasFlag(RescueAccepted) && !S->GetCore().HasFlag(RescueCleared))
	{
		if (const AAshfallDroidEncounter* Enc = FindEncounter(AttackersPath); Enc && Enc->Cleared())
		{
			S->GetCore().SetFlag(RescueCleared);
		}
	}
	if (S && S->GetCore().HasFlag(RescueWave2Started) && !S->GetCore().HasFlag(RescueWave2Cleared))
	{
		if (const AAshfallDroidEncounter* W2 = FindEncounter(Wave2AttackersPath); W2 && W2->Cleared())
		{
			S->GetCore().SetFlag(RescueWave2Cleared);
			S->GetCore().Notify(TEXT("Relay outpost held. The surviving Wardens salute you \u2014 Kell's rifle is yours for the road."), TEXT("Warden outpost"));
			if (UAshfallCinematicSubsystem* Cine = UAshfallCinematicSubsystem::Get(GetWorld()); Cine && !Cine->IsActive())
			{
				Cine->StartSequence(TEXT("warden_rescue_salute"), false, FAshfallUnitySpace::PositionToUnity(GetActorLocation()));
			}
		}
	}
	RefreshState();
}

void AAshfallWardenRescuePoint::Interact(AAshfallCharacter* Instigator)
{
	using namespace AshfallBermsActorsLocal;
	UAshfallSessionSubsystem* S = Session();
	if (!S || S->IsModalOpen()) return;
	FAshfallSessionCore& C = S->GetCore();
	const bool bAccepted = C.HasFlag(RescueAccepted);
	const bool bRifle = C.HasFlag(RescueRifle);
	const bool bComplete = bRifle && (!C.HasFlag(RescueWave2Started) || C.HasFlag(RescueWave2Cleared));

	if (RescueRole == EWardenRescueRole::DistressPost)
	{
		if (bComplete && !OwnsFieldRifleAnywhere())
		{
			TArray<FAshfallShopModel::FChange> Items = { FAshfallShopModel::FChange(FName(TEXT("field_rifle")), 1) };
			if (!C.Character() || (C.Character()->Equipped(TEXT("sling")) != FName(TEXT("rifle_sling"))
				&& C.Shop().Quantity(FName(TEXT("rifle_sling"))) == 0 && C.Stash().Quantity(FName(TEXT("rifle_sling"))) == 0))
			{
				Items.Emplace(FName(TEXT("rifle_sling")), 1);
			}
			FString Reason;
			if (!C.Shop().TryApply(Items, 0, Reason))
			{
				C.Notify(Reason + TEXT(" Make room in your pack, then return for the spare patrol rifle."), TEXT("Warden outpost"));
				return;
			}
			C.Notify(TEXT("Warden Ossa's spare patrol rifle issued from the checkpoint locker."), TEXT("Warden outpost"));
			Cue(EAshfallCue::Trade);
			return;
		}
		if (!RescueAvailable() && !bAccepted)
		{
			C.Notify(TEXT("Search the scavenger\u2019s camp for Ossa and deliver the provision load from Karaveen dispatch to Growers. Then return for the outpost call."), TEXT("Warden outpost"));
			Cue(EAshfallCue::Unavailable);
			return;
		}
		if (!bAccepted)
		{
			C.SetFlag(RescueAccepted);
			C.RadioSay(TEXT("Three Wardens are pinned behind the old relay outpost. A fourth is down. Clear the machines, check each survivor, then recover the fallen Warden's rifle. Bring it back into service; we need it on the road."), TEXT("Warden Ossa"));
		}
		else if (bComplete)
		{
			C.Notify(TEXT("All three Wardens are safe. The recovered rifle is yours."), TEXT("Warden outpost"));
		}
		else if (C.HasFlag(RescueWave2Started) && !C.HasFlag(RescueWave2Cleared))
		{
			C.Notify(TEXT("A second machine pack is hitting the relay outpost! Use Kell's rifle and help the Wardens hold the line."), TEXT("Warden outpost"));
		}
		else
		{
			C.Notify(TEXT("The relay outpost is west of the waystation. Clear its attackers, then check all three Wardens."), TEXT("Warden outpost"));
		}
		if (AAshfallDroidEncounter* Enc = FindEncounter(AttackersPath)) Enc->Activate();
		Cue(EAshfallCue::Trade);
	}
	else if (RescueRole == EWardenRescueRole::Warden)
	{
		if (!bAccepted) return;
		if (!Wave1Cleared())
		{
			C.Notify(TEXT("The Wardens are pinned down. Clear the outpost's attacking machines first."), TEXT("Warden outpost"));
			Cue(EAshfallCue::Unavailable);
			return;
		}
		C.SetFlag(RescueCleared);
		const FString Flag = RescueAided(WardenIndex);
		if (!C.HasFlag(Flag))
		{
			C.SetFlag(Flag);
			int32 AidedCount = 0;
			for (int32 I = 0; I < 3; ++I) if (C.HasFlag(RescueAided(I))) ++AidedCount;
			if (AllSafe())
			{
				C.Notify(TEXT("All three are safe. Their fallen patrol mate's rifle is beside the east barrier. Take it with their blessing."), TEXT("Warden outpost"));
			}
			else
			{
				C.Notify(FString::Printf(TEXT("%s checked and safe · %d/3."), *WardenName, AidedCount), TEXT("Warden outpost"));
			}
			if (UAshfallCinematicSubsystem* Cine = UAshfallCinematicSubsystem::Get(GetWorld()); Cine && !Cine->IsActive())
			{
				static const TCHAR* WardenSeqs[] = { TEXT("warden_rescue_hale"), TEXT("warden_rescue_maren"), TEXT("warden_rescue_corv") };
				if (WardenIndex >= 0 && WardenIndex < 3)
				{
					Cine->StartSequence(WardenSeqs[WardenIndex], false, FAshfallUnitySpace::PositionToUnity(GetActorLocation()));
				}
			}
		}
		else if (bComplete)
		{
			C.Notify(FString::Printf(TEXT("%s: \"We owe you our lives out here. Keep Kell's rifle oiled \u2014 the road west gets rougher.\""), *WardenName), TEXT("Warden outpost"));
		}
		else
		{
			C.Notify(FString::Printf(TEXT("%s: \"%s\""), *WardenName, AllSafe() ? TEXT("Kell's rifle is beside the east barrier \u2014 take it.") : TEXT("Check the others when you can.")), TEXT("Warden outpost"));
		}
		Cue(EAshfallCue::Trade);
	}
	else // FallenRifle
	{
		if (!bAccepted || bRifle || !Wave1Cleared() || !AllSafe()) return;
		const bool bOwns = C.Crafting() && C.Crafting()->HasWeapon(TEXT("weapon_field_rifle"));
		TArray<FAshfallShopModel::FChange> Items = { FAshfallShopModel::FChange(FName(TEXT("ammo_rifle_standard")), RewardRounds) };
		if (!bOwns) Items.Emplace(FName(TEXT("field_rifle")), 1);
		if (!C.Character() || (C.Character()->Equipped(TEXT("sling")) != FName(TEXT("rifle_sling")) && C.Shop().Quantity(FName(TEXT("rifle_sling"))) == 0))
		{
			Items.Emplace(FName(TEXT("rifle_sling")), 1);
		}
		FString Reason;
		if (!C.Shop().TryApply(Items, RewardCredits, Reason))
		{
			C.Notify(Reason + TEXT(" Make room for the patrol kit, then return."), TEXT("Warden outpost"));
			Cue(EAshfallCue::Unavailable);
			return;
		}
		if (C.Crafting()) C.Crafting()->Unlock(TEXT("recipe_rifle_precision_barrel"));
		C.SetFlag(RescueRifle);
		if (AAshfallDroidEncounter* W2 = FindEncounter(Wave2AttackersPath); W2 && W2->Total() > 0)
		{
			C.SetFlag(RescueWave2Started);
			W2->Activate();
			C.Notify(FString::Printf(TEXT("Kell's patrol rifle is yours (%d rounds, %d cr). Second wave incoming!"), RewardRounds, RewardCredits), TEXT("Warden outpost"));
			if (UAshfallCinematicSubsystem* Cine = UAshfallCinematicSubsystem::Get(GetWorld()); Cine && !Cine->IsActive())
			{
				Cine->StartSequence(TEXT("warden_rescue_rifle"), false, FAshfallUnitySpace::PositionToUnity(GetActorLocation()));
			}
		}
		else
		{
			C.Notify(bOwns
				? FString::Printf(TEXT("Patrol recovered. %d rounds and %d credits received; your field rifle is already in service."), RewardRounds, RewardCredits)
				: FString::Printf(TEXT("The patrol rifle is yours, with %d rounds and %d credits. Equip it in Primary with a rifle sling."), RewardRounds, RewardCredits),
				TEXT("Warden outpost"));
		}
		Cue(EAshfallCue::Trade);
	}
	RefreshState();
}
