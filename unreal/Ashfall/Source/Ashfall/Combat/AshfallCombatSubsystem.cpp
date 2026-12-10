#include "Combat/AshfallCombatSubsystem.h"

#include "Combat/AshfallCombatData.h"
#include "Combat/AshfallCombatFx.h"
#include "Combat/AshfallCombatPlaces.h"
#include "Combat/AshfallDroid.h"
#include "Combat/AshfallDroidBolt.h"
#include "Combat/AshfallDroidEncounter.h"
#include "Combat/AshfallFirstPersonViewModel.h"
#include "Combat/AshfallHealthComponent.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Core/AshfallUnitySpace.h"
#include "Game/AshfallFieldOrders.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Loot/AshfallLootDrops.h"
#include "Loot/AshfallSalvageCache.h"
#include "Loot/AshfallSalvageNode.h"
#include "Player/AshfallCharacter.h"
#include "Player/AshfallPlayerController.h"
#include "UI/AshfallSettings.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallCombatSubsystem)

namespace AshfallCombatSubsystemLocal
{
	template <typename T>
	T* SpawnPlaced(UWorld* World, const TSharedPtr<FJsonObject>& Record, bool bFacing = true)
	{
		using FD = FAshfallCombatData;
		const FVector P = FD::Vec3(Record, TEXT("position"));
		const float Yaw = bFacing ? FAshfallCombatData::UnityYawOf(FD::Quat(Record, TEXT("rotation"))) : 0.f;
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Params.bDeferConstruction = true;
		T* A = World->SpawnActor<T>(T::StaticClass(), FTransform(FAshfallCombatData::ActorRotationForUnityYaw(Yaw), FAshfallUnitySpace::PositionToUnreal(P)), Params);
		return A;
	}
}

bool UAshfallCombatSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UAshfallCombatSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAshfallCombatSubsystem, STATGROUP_Tickables);
}

void UAshfallCombatSubsystem::Deinitialize()
{
	UnbindHooks();
	Super::Deinitialize();
}

FAshfallSessionCore* UAshfallCombatSubsystem::Core() const
{
	UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(GetWorld());
	return S && S->GetCore().IsReady() ? &S->GetCore() : nullptr;
}

FString UAshfallCombatSubsystem::Line(const TCHAR* Field) const
{
	return FAshfallCombatData::Str(FAshfallCombatData::Obj(FAshfallCombatData::Get().Tutorial(), TEXT("fields")), Field);
}

// ------------------------------------------------------------------------------------------------ binding

void UAshfallCombatSubsystem::Tick(float DeltaTime)
{
	UWorld* World = GetWorld();
	if (!World || !World->HasBegunPlay()) return;
	if (!bPlacesChecked) EnsurePlaces();
	if (!bBound) { BindClock += DeltaTime; if (!TryBind()) return; }
	if (!PlayerCombat.IsValid() || !Character.IsValid()) { bBound = false; UnbindHooks(); return; }
	// combat meshes and materials load (and compile) only once the player heads out past the gate
	if (!FAshfallCombatAssets::IsWarm() && PlayerCombat->FeetUnity().X < PlayerCombat->CityEdgeX + 25.f) FAshfallCombatAssets::Warm();
	PrimerTick();
	for (AAshfallWardenWaystation* W : AAshfallWardenWaystation::AllIn(GetWorld())) W->Discover();
}

void UAshfallCombatSubsystem::EnsurePlaces()
{
	bPlacesChecked = true;
	UWorld* World = GetWorld();
	const FAshfallCombatData& Data = FAshfallCombatData::Get();
	if (!Data.World.IsValid()) { UE_LOG(LogTemp, Warning, TEXT("Ashfall combat: %s"), *Data.Error); return; }
	using namespace AshfallCombatSubsystemLocal;
	// The importer's `combat` step places these; a map that has not been re-placed gets them at run time (same records).
	if (AAshfallDroidEncounter::AllIn(World).Num() == 0)
	{
		int32 I = 0;
		for (const TSharedPtr<FJsonValue>& V : Data.WorldArray(TEXT("encounters")))
		{
			const TSharedPtr<FJsonObject> R = V->AsObject();
			if (!FAshfallCombatData::Bool(R, TEXT("active"), true)) continue;
			if (AAshfallDroidEncounter* E = SpawnPlaced<AAshfallDroidEncounter>(World, R, false)) { E->LoadRecord(R); E->Index = I; UGameplayStatics::FinishSpawningActor(E, E->GetActorTransform()); ++RuntimeSpawned; }
			++I;
		}
		for (const TSharedPtr<FJsonValue>& V : Data.WorldArray(TEXT("salvageNodes")))
		{
			const TSharedPtr<FJsonObject> R = V->AsObject();
			if (!FAshfallCombatData::Bool(R, TEXT("active"), true)) continue;
			if (AAshfallSalvageNode* N = SpawnPlaced<AAshfallSalvageNode>(World, R)) { N->UnityPath = FAshfallCombatData::Str(R, TEXT("path")); UGameplayStatics::FinishSpawningActor(N, N->GetActorTransform()); ++RuntimeSpawned; }
		}
		for (const TSharedPtr<FJsonValue>& V : Data.WorldArray(TEXT("waystations")))
		{
			const TSharedPtr<FJsonObject> R = V->AsObject();
			if (AAshfallWardenWaystation* W = SpawnPlaced<AAshfallWardenWaystation>(World, R)) { W->UnityPath = FAshfallCombatData::Str(R, TEXT("path")); UGameplayStatics::FinishSpawningActor(W, W->GetActorTransform()); ++RuntimeSpawned; }
		}
		for (const TSharedPtr<FJsonValue>& V : Data.WorldArray(TEXT("rangeTargets")))
		{
			const TSharedPtr<FJsonObject> R = V->AsObject();
			if (AAshfallRangeTarget* T = SpawnPlaced<AAshfallRangeTarget>(World, R)) { T->UnityPath = FAshfallCombatData::Str(R, TEXT("path")); UGameplayStatics::FinishSpawningActor(T, T->GetActorTransform()); ++RuntimeSpawned; }
		}
		for (const TSharedPtr<FJsonValue>& V : Data.WorldArray(TEXT("rangeResetStations")))
		{
			const TSharedPtr<FJsonObject> R = V->AsObject();
			if (AAshfallRangeResetStation* S = SpawnPlaced<AAshfallRangeResetStation>(World, R)) { S->UnityPath = FAshfallCombatData::Str(R, TEXT("path")); UGameplayStatics::FinishSpawningActor(S, S->GetActorTransform()); ++RuntimeSpawned; }
		}
	}
	// The ARMS LOCKER (BermsTutorial.locker): "Warden arms locker" prefab instance at (-72.3, -1.537, -4.36), yaw 180.
	if (TActorIterator<AAshfallArmsLocker> It(World); It) Locker = *It;
	if (!Locker.IsValid())
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Locker = World->SpawnActor<AAshfallArmsLocker>(AAshfallArmsLocker::StaticClass(),
			FTransform(FAshfallCombatData::ActorRotationForUnityYaw(180.f), FAshfallUnitySpace::PositionToUnreal(FVector(-72.3, -1.5367203, -4.36))), Params);
		++RuntimeSpawned;
	}
	const TSharedPtr<FJsonObject> Tut = Data.Tutorial();
	GateMarker = FAshfallCombatData::Vec3(FAshfallCombatData::Obj(Tut, TEXT("gateMarker")), TEXT("position"), GateMarker);
	StartRadius = FAshfallCombatData::Num(FAshfallCombatData::Obj(Tut, TEXT("fields")), TEXT("startRadius"), StartRadius);
	ShowWestOf = FAshfallCombatData::Num(FAshfallCombatData::Obj(Tut, TEXT("fields")), TEXT("showObjectiveWestOf"), ShowWestOf);
}

bool UAshfallCombatSubsystem::TryBind()
{
	UWorld* World = GetWorld();
	AAshfallCharacter* Ch = Cast<AAshfallCharacter>(UGameplayStatics::GetPlayerPawn(World, 0));
	FAshfallSessionCore* C = Core();
	if (!Ch || !C) return false;
	Character = Ch;
	UAshfallHealthComponent* Health = Ch->FindComponentByClass<UAshfallHealthComponent>();
	if (!Health)
	{
		Health = NewObject<UAshfallHealthComponent>(Ch, TEXT("AshfallHealth"));
		Health->RegisterComponent();
		Ch->AddInstanceComponent(Health);
	}
	UAshfallPlayerCombat* Combat = Ch->FindComponentByClass<UAshfallPlayerCombat>();
	if (!Combat)
	{
		Combat = NewObject<UAshfallPlayerCombat>(Ch, TEXT("AshfallPlayerCombat"));
		Combat->RegisterComponent();
		Ch->AddInstanceComponent(Combat);
	}
	Combat->Setup(Ch, Health);
	UAshfallFirstPersonViewModel* Fp = Ch->FindComponentByClass<UAshfallFirstPersonViewModel>();
	if (!Fp)
	{
		Fp = NewObject<UAshfallFirstPersonViewModel>(Ch, TEXT("AshfallFirstPersonViewModel"));
		Fp->RegisterComponent();
		Ch->AddInstanceComponent(Fp);
	}
	Fp->Setup(Ch, Combat);
	Combat->SetFirstPersonViewModel(Fp);
	PlayerCombat = Combat;
	Combat->Downed.AddUObject(this, &UAshfallCombatSubsystem::OnPlayerDowned);
	KnownStepName.Reset();   // PrimerTick restores the saved step (and the pistol) on the first frame
	BindHooks();
	bBound = true;
	return true;
}

void UAshfallCombatSubsystem::BindHooks()
{
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(GetWorld());
	FAshfallSessionCore* C = Core();
	if (!Session || !C) return;
	TWeakObjectPtr<UAshfallPlayerCombat> Weak = PlayerCombat;
	FAshfallSessionHooks& H = C->Hooks;
	H.Health = [Weak](float& OutCurrent, float& OutMax)
	{
		const UAshfallPlayerCombat* P = Weak.Get();
		if (!P || !P->GetHealthComp()) return false;
		OutCurrent = P->GetHealthComp()->Current(); OutMax = P->GetHealthComp()->Max();
		return P->IsAlive();
	};
	H.Heal = [Weak](float Amount) { UAshfallPlayerCombat* P = Weak.Get(); return P ? P->Heal(Amount) : 0.f; };
	H.RestoreHealth = [Weak]() { if (UAshfallPlayerCombat* P = Weak.Get()) P->RestoreHealth(); };
	H.HasNanoWeapon = [Weak]() { const UAshfallPlayerCombat* P = Weak.Get(); return P && P->HasPistol(); };
	H.Recharge = [Weak](float Nano, float Seconds, float Bonus) { UAshfallPlayerCombat* P = Weak.Get(); return P ? P->Recharge(Nano, Seconds, Bonus) : 0.f; };
	H.ToggleDraw = [Weak](const FString& Slot) { if (UAshfallPlayerCombat* P = Weak.Get()) P->ToggleDraw(Slot); };
	H.RunProgram = [Weak](const FString& ProgramId) { UAshfallPlayerCombat* P = Weak.Get(); return P && P->TryRunLatticeProgram(ProgramId); };
	if (FAshfallFieldOrders* Orders = C->Orders())
	{
		TWeakObjectPtr<UAshfallCombatSubsystem> Self = this;
		Orders->Hooks.ActivateEncounter = [Self](const FString& Key) { if (Self.IsValid()) if (AAshfallDroidEncounter* E = Self->EncounterForKey(Key)) E->Activate(); };
		Orders->Hooks.EncounterSpawned = [Self](const FString& Key) { const AAshfallDroidEncounter* E = Self.IsValid() ? Self->EncounterForKey(Key) : nullptr; return E && E->IsSpawned(); };
		Orders->Hooks.EncounterLeaderEngaged = [Self](const FString& Key)
		{
			const AAshfallDroidEncounter* E = Self.IsValid() ? Self->EncounterForKey(Key) : nullptr;
			const AAshfallDroid* L = E ? E->Leader() : nullptr;
			return L && L->IsAliveDroid() && L->Engaged();
		};
		Orders->Hooks.PlateCount = [Self]() { return Self.IsValid() ? Self->TargetsTotal() : 0; };
		Orders->Hooks.AllPlatesDown = [Self]() { return Self.IsValid() && Self->TargetsTotal() > 0 && Self->TargetsDown() == Self->TargetsTotal(); };
		Orders->Hooks.RaiseDownPlates = [Self]() { if (Self.IsValid()) for (AAshfallRangeTarget* T : AAshfallRangeTarget::AllIn(Self->GetWorld())) if (T->IsDown()) T->Raise(); };
	}
	if (!SnapshotHandle.IsValid()) SnapshotHandle = Session->QaSnapshotExtensions.AddUObject(this, &UAshfallCombatSubsystem::AppendSnapshot);
	if (!CommandHandle.IsValid()) CommandHandle = Session->QaCommandExtensions.AddUObject(this, &UAshfallCombatSubsystem::HandleQa);
	if (AAshfallCharacter* Ch = Character.Get())
	{
		if (AAshfallPlayerController* PC = Cast<AAshfallPlayerController>(Ch->GetController()); PC && !NumberHandle.IsValid())
			NumberHandle = PC->OnNumberKeyPressed.AddUObject(this, &UAshfallCombatSubsystem::OnNumberKey);
	}
}

void UAshfallCombatSubsystem::UnbindHooks()
{
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(GetWorld());
	if (Session)
	{
		FAshfallSessionHooks& H = Session->GetCore().Hooks;
		H.Health = nullptr; H.Heal = nullptr; H.RestoreHealth = nullptr; H.HasNanoWeapon = nullptr; H.Recharge = nullptr; H.ToggleDraw = nullptr; H.RunProgram = nullptr;
		if (FAshfallFieldOrders* Orders = Session->GetCore().Orders())
		{
			Orders->Hooks.ActivateEncounter = nullptr; Orders->Hooks.EncounterSpawned = nullptr; Orders->Hooks.EncounterLeaderEngaged = nullptr;
			Orders->Hooks.PlateCount = nullptr; Orders->Hooks.AllPlatesDown = nullptr; Orders->Hooks.RaiseDownPlates = nullptr;
		}
		Session->QaSnapshotExtensions.Remove(SnapshotHandle);
		Session->QaCommandExtensions.Remove(CommandHandle);
	}
	SnapshotHandle.Reset();
	CommandHandle.Reset();
	if (AAshfallCharacter* Ch = Character.Get())
	{
		if (AAshfallPlayerController* PC = Cast<AAshfallPlayerController>(Ch->GetController())) PC->OnNumberKeyPressed.Remove(NumberHandle);
	}
	NumberHandle.Reset();
}

AAshfallDroidEncounter* UAshfallCombatSubsystem::EncounterForKey(const FString& Key) const
{
	// FieldOrders encounter keys (Unity FieldOrderSet bindings): foreman -> the processing hall, caravan -> the caravan ambush.
	if (Key == TEXT("foreman")) return AAshfallDroidEncounter::FindByPath(GetWorld(), TEXT("Depot Foreman"));
	if (Key == TEXT("caravan")) return AAshfallDroidEncounter::FindByPath(GetWorld(), TEXT("Caravan"));
	return AAshfallDroidEncounter::FindByPath(GetWorld(), Key);
}

void UAshfallCombatSubsystem::OnNumberKey(int32 Number)
{
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(GetWorld());
	// Dialogue choices own 1-6 while a window is open; in play they are hotbar keys (C# GameSession.UseHotbar).
	if (Session && Session->GetModal() == EAshfallModal::None) Session->UseHotbar(Number);
}

void UAshfallCombatSubsystem::OnPlayerDowned()
{
	for (AAshfallDroidEncounter* E : AAshfallDroidEncounter::AllIn(GetWorld())) E->OnPlayerDowned();
}

// ------------------------------------------------------------------------------------------------ primer

int32 UAshfallCombatSubsystem::TargetsTotal() const { return AAshfallRangeTarget::AllIn(GetWorld()).Num(); }

int32 UAshfallCombatSubsystem::TargetsDown() const
{
	int32 N = 0;
	for (const AAshfallRangeTarget* T : AAshfallRangeTarget::AllIn(GetWorld())) { if (T->IsDown()) ++N; }
	return N;
}

FString UAshfallCombatSubsystem::Objective() const
{
	const AAshfallDroidEncounter* D = Depot.Get();
	return FAshfallPrimerRules::Objective(PrimerStep, TargetsDown(), TargetsTotal(), D ? D->Remaining() : 0);
}

void UAshfallCombatSubsystem::PrimerTick()
{
	FAshfallSessionCore* C = Core();
	UAshfallPlayerCombat* P = PlayerCombat.Get();
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(GetWorld());
	if (!C || !P || !Session) return;
	if (!FirstContact.IsValid()) FirstContact = AAshfallDroidEncounter::FindByPath(GetWorld(), TEXT("First contact"));
	if (!Depot.IsValid())
	{
		Depot = AAshfallDroidEncounter::FindByPath(GetWorld(), TEXT("Machine depot nest"));
		if (AAshfallDroidEncounter* D = Depot.Get())
		{
			D->WasCleared.AddWeakLambda(this, [this](AAshfallDroidEncounter*) { if (PrimerStep == EAshfallBermsStep::Depot) Finish(); });
		}
		if (AAshfallDroidEncounter* F = FirstContact.Get())
			F->WasCleared.AddWeakLambda(this, [this](AAshfallDroidEncounter*) { if (PrimerStep == EAshfallBermsStep::FirstContact) Advance(EAshfallBermsStep::Depot, Line(TEXT("lineDepot"))); });
	}
	if (!bTargetsBound)
	{
		const TArray<AAshfallRangeTarget*> Targets = AAshfallRangeTarget::AllIn(GetWorld());
		for (AAshfallRangeTarget* T : Targets) T->KnockedDown.AddWeakLambda(this, [this](AAshfallRangeTarget*) { OnTargetDown(); });
		bTargetsBound = Targets.Num() > 0;
	}
	// The save (or a new game) moved the step: restore the world state for it (C# BermsTutorial.Restore, RestorePistol).
	if (C->BermsStep != KnownStepName)
	{
		const EAshfallBermsStep Saved = FAshfallPrimerRules::Parse(C->BermsStep);
		KnownStepName = C->BermsStep;
		if (Saved != PrimerStep || !bTargetsBound || P->HasPistol() != FAshfallPrimerRules::CarriesPistol(Saved))
		{
			RestoreStep(Saved);
			P->RestorePistol(FAshfallPrimerRules::CarriesPistol(Saved));
		}
	}
	if (Session->GetModal() != EAshfallModal::None) return;
	if (PrimerStep == EAshfallBermsStep::Approach && FVector::Dist(P->FeetUnity(), GateMarker) < StartRadius)
	{
		Advance(EAshfallBermsStep::TakePistol, Line(TEXT("lineStart")));
		if (Locker.IsValid()) Locker->SetUsable(true);
	}
	if (PrimerStep == EAshfallBermsStep::Draw && P->IsArmed()) Advance(EAshfallBermsStep::Targets, Line(TEXT("lineTargets")));
	if (Locker.IsValid()) Locker->SetUsable(PrimerStep == EAshfallBermsStep::TakePistol);
}

void UAshfallCombatSubsystem::Advance(EAshfallBermsStep NewStep, const FString& RadioLine)
{
	PrimerStep = NewStep;
	if (NewStep == EAshfallBermsStep::Depot && Depot.IsValid()) Depot->Activate();
	FAshfallSessionCore* C = Core();
	if (!C) return;
	KnownStepName = FAshfallPrimerRules::Name(NewStep);
	C->SetBermsStep(KnownStepName);
	const FString Speaker = Line(TEXT("radioSpeaker"));
	if (!RadioLine.IsEmpty()) C->RadioSay(RadioLine, Speaker.IsEmpty() ? FString(TEXT("Warden Ossa")) : Speaker);
}

void UAshfallCombatSubsystem::TakePistol()
{
	if (PrimerStep != EAshfallBermsStep::TakePistol) return;
	if (UAshfallPlayerCombat* P = PlayerCombat.Get()) P->GivePistol();
	if (Locker.IsValid()) Locker->SetUsable(false);
	Advance(EAshfallBermsStep::Draw, Line(TEXT("lineDraw")));
}

void UAshfallCombatSubsystem::OnTargetDown()
{
	if (PrimerStep == EAshfallBermsStep::Targets && TargetsDown() == TargetsTotal())
	{
		Advance(EAshfallBermsStep::FirstContact, Line(TEXT("lineFirstContact")));
		if (FirstContact.IsValid()) FirstContact->Activate();
	}
}

void UAshfallCombatSubsystem::Finish()
{
	FAshfallSessionCore* C = Core();
	PrimerStep = EAshfallBermsStep::Complete;
	if (C)
	{
		KnownStepName = FAshfallPrimerRules::Name(PrimerStep);
		C->SetBermsStep(KnownStepName);
		const TSharedPtr<FJsonObject> F = FAshfallCombatData::Obj(FAshfallCombatData::Get().Tutorial(), TEXT("fields"));
		C->Reward(FAshfallCombatData::Int(F, TEXT("rewardCredits"), 15), FName(*FAshfallCombatData::Str(F, TEXT("rewardItem"), TEXT("scrap_coil"))),
			FAshfallCombatData::Int(F, TEXT("rewardScrap"), 2), FAshfallCombatData::Str(F, TEXT("radioSpeaker"), TEXT("Warden Ossa")), Line(TEXT("lineComplete")));
	}
	for (AAshfallRangeTarget* T : AAshfallRangeTarget::AllIn(GetWorld())) T->Raise();
	ApplyRepeatRule();
}

void UAshfallCombatSubsystem::ApplyRepeatRule()
{
	// retireAfterPrimer (on in the scene): the gate nests never come back once the primer is done.
	const bool bRetire = FAshfallCombatData::Bool(FAshfallCombatData::Obj(FAshfallCombatData::Get().Tutorial(), TEXT("fields")), TEXT("retireAfterPrimer"), true);
	for (AAshfallDroidEncounter* E : { Depot.Get(), FirstContact.Get() })
	{
		if (!E) continue;
		if (bRetire) E->RespawnSeconds = 0.f;
		else E->RespawnSeconds = 120.f;
	}
}

void UAshfallCombatSubsystem::RestoreStep(EAshfallBermsStep NewStep)
{
	PrimerStep = NewStep;
	if (Locker.IsValid()) Locker->SetUsable(NewStep == EAshfallBermsStep::TakePistol);
	for (AAshfallRangeTarget* T : AAshfallRangeTarget::AllIn(GetWorld())) T->Raise();
	if (NewStep == EAshfallBermsStep::FirstContact && FirstContact.IsValid()) FirstContact->Activate();
	if (NewStep == EAshfallBermsStep::Depot && Depot.IsValid()) Depot->Activate();
	if (NewStep == EAshfallBermsStep::Complete) ApplyRepeatRule();
}

void UAshfallCombatSubsystem::ResetRange()
{
	FAshfallSessionCore* C = Core();
	if (!C) return;
	if (PrimerStep != EAshfallBermsStep::Targets && PrimerStep != EAshfallBermsStep::Complete)
	{
		C->Notify(TEXT("Finish Ossa's field primer before resetting the range for practice."), TEXT("Warden range"));
		return;
	}
	for (AAshfallRangeTarget* T : AAshfallRangeTarget::AllIn(GetWorld())) T->Raise();
	C->Notify(TEXT("Three plates raised. Stand behind the firing line and keep your shots toward the berm."), TEXT("Warden range"));
}

// ------------------------------------------------------------------------------------------------ QA

void UAshfallCombatSubsystem::AppendSnapshot(const TSharedRef<FJsonObject>& Snapshot)
{
	using namespace AshfallCombatSubsystemLocal;
	UWorld* World = GetWorld();
	const UAshfallPlayerCombat* P = PlayerCombat.Get();
	const TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetBoolField(TEXT("bound"), P != nullptr);
	O->SetNumberField(TEXT("runtimeSpawned"), RuntimeSpawned);
	O->SetBoolField(TEXT("assetsWarm"), FAshfallCombatAssets::IsWarm());
	O->SetNumberField(TEXT("assetsPending"), FAshfallCombatAssets::IsWarm() ? FAshfallCombatAssets::Pending() : -1);
	{
		TArray<TSharedPtr<FJsonValue>> Names;
		if (FAshfallCombatAssets::IsWarm()) for (const FString& N : FAshfallCombatAssets::PendingNames()) Names.Add(MakeShared<FJsonValueString>(N));
		O->SetArrayField(TEXT("assetsPendingNames"), Names);
	}
	O->SetStringField(TEXT("dataError"), FAshfallCombatData::Get().Error);
	if (P)
	{
		O->SetBoolField(TEXT("hasPistol"), P->HasPistol());
		O->SetBoolField(TEXT("armed"), P->IsArmed());
		O->SetBoolField(TEXT("aiming"), P->IsAiming());
		O->SetBoolField(TEXT("overcharged"), P->IsOvercharged());
		O->SetNumberField(TEXT("dodges"), P->Dodges);
		O->SetNumberField(TEXT("shoves"), P->Shoves);
		O->SetNumberField(TEXT("empPulses"), P->EmpPulses);
		O->SetNumberField(TEXT("snares"), P->Snares);
		O->SetNumberField(TEXT("overcharges"), P->Overcharges);
		O->SetNumberField(TEXT("shieldsCast"), P->ShieldsCast);
		O->SetNumberField(TEXT("hotsCast"), P->HotsCast);
		O->SetBoolField(TEXT("selfTargeted"), P->IsSelfTargeted());
		O->SetBoolField(TEXT("shieldActive"), P->ShieldRemaining() > 0.f);
		O->SetNumberField(TEXT("shieldRemaining"), P->ShieldRemaining());
		O->SetBoolField(TEXT("hotActive"), P->HotRemaining() > 0.f);
		O->SetNumberField(TEXT("hotRemaining"), P->HotRemaining());
		const AAshfallDroid* Pri = P->GetPrimaryTarget();
		const AAshfallDroid* Sec = P->GetSecondaryTarget();
		O->SetStringField(TEXT("primaryTarget"), Pri ? (Pri->GetDisplayName().IsEmpty() ? Pri->GetDroidId() : Pri->GetDisplayName()) : FString());
		O->SetStringField(TEXT("secondaryTarget"), Sec ? (Sec->GetDisplayName().IsEmpty() ? Sec->GetDroidId() : Sec->GetDisplayName()) : FString());
		O->SetStringField(TEXT("castingProgram"), P->CastingProgramId());
		O->SetNumberField(TEXT("castProgress"), P->NanoCastProgress());
		O->SetNumberField(TEXT("castRemaining"), P->NanoCastRemaining());
		if (const UAshfallFirstPersonViewModel* Fp = P->GetFirstPersonViewModel())
		{
			O->SetBoolField(TEXT("fpViewVisible"), Fp->IsVisible());
			O->SetNumberField(TEXT("fpDrawBlend"), Fp->GetDrawBlend());
			O->SetNumberField(TEXT("fpAimBlend"), Fp->GetAimBlend());
			O->SetStringField(TEXT("fpWeapon"), Fp->ActiveWeaponName());
		}
		O->SetBoolField(TEXT("inBerms"), P->InBerms());
		O->SetStringField(TEXT("activeSlot"), P->ActiveSlot());
		O->SetNumberField(TEXT("nano"), P->GetLatticeNano());
		O->SetNumberField(TEXT("weaponNano"), P->GetWeaponNano());
		O->SetNumberField(TEXT("health"), P->GetHealthComp() ? P->GetHealthComp()->Current() : 0.f);
		O->SetNumberField(TEXT("healthMax"), P->GetHealthComp() ? P->GetHealthComp()->Max() : 0.f);
		O->SetNumberField(TEXT("shotsFired"), P->ShotsFired);
		O->SetNumberField(TEXT("hits"), P->Hits);
		O->SetNumberField(TEXT("kills"), P->Kills);
		O->SetNumberField(TEXT("criticalHits"), P->CriticalHits);
		O->SetNumberField(TEXT("weakPointHits"), P->WeakPointHits);
		O->SetNumberField(TEXT("experienceEarned"), P->ExperienceEarned);
		O->SetNumberField(TEXT("downs"), P->Downs);
		O->SetNumberField(TEXT("blockedInputs"), P->BlockedInputs);
		O->SetNumberField(TEXT("lastCone"), P->LastCone);
		O->SetArrayField(TEXT("lastShotEnd"), AshfallJson::MakeVector3Array(P->LastShotEnd, 3));
		O->SetStringField(TEXT("lastShotActor"), P->LastShotActor);
		O->SetNumberField(TEXT("shotIgnores"), UAshfallPlayerCombat::ShotIgnores().Num());
		O->SetStringField(TEXT("lastKillTier"), P->LastKillTier == EAshfallThreatTier::Easy ? TEXT("Easy") : P->LastKillTier == EAshfallThreatTier::Danger ? TEXT("Danger") : TEXT("Normal"));
		if (P->bHasLastHit)
		{
			const TSharedRef<FJsonObject> H = MakeShared<FJsonObject>();
			H->SetStringField(TEXT("target"), P->LastHit.Target);
			H->SetArrayField(TEXT("point"), AshfallJson::MakeVector3Array(P->LastHit.Point, 3));
			H->SetNumberField(TEXT("dealt"), P->LastHit.Dealt);
			H->SetBoolField(TEXT("critical"), P->LastHit.bCritical);
			H->SetBoolField(TEXT("weakPoint"), P->LastHit.bWeakPoint);
			H->SetBoolField(TEXT("killed"), P->LastHit.bKilled);
			H->SetStringField(TEXT("zone"), P->LastHit.Zone);
			O->SetObjectField(TEXT("lastHit"), H);
		}
		else O->SetField(TEXT("lastHit"), MakeShared<FJsonValueNull>());
	}
	const TSharedRef<FJsonObject> Primer = MakeShared<FJsonObject>();
	Primer->SetStringField(TEXT("step"), FAshfallPrimerRules::Name(PrimerStep));
	Primer->SetStringField(TEXT("objective"), Objective());
	Primer->SetNumberField(TEXT("targetsDown"), TargetsDown());
	Primer->SetNumberField(TEXT("targetsTotal"), TargetsTotal());
	Primer->SetBoolField(TEXT("lockerUsable"), Locker.IsValid() && !Locker->IsHidden());
	if (Locker.IsValid()) Primer->SetArrayField(TEXT("locker"), AshfallJson::MakeVector3Array(FAshfallUnitySpace::PositionToUnity(Locker->GetActorLocation()), 3));
	O->SetObjectField(TEXT("primer"), Primer);

	TArray<TSharedPtr<FJsonValue>> Droids;
	for (AAshfallDroid* D : AAshfallDroid::ActiveIn(World))
	{
		const TSharedRef<FJsonObject> J = MakeShared<FJsonObject>();
		J->SetStringField(TEXT("id"), D->GetDroidId());
		J->SetStringField(TEXT("name"), D->GetName());
		J->SetStringField(TEXT("state"), AAshfallDroid::StateName(D->GetState()));
		J->SetNumberField(TEXT("health"), D->GetHealth() ? D->GetHealth()->Current() : 0.f);
		J->SetArrayField(TEXT("position"), AshfallJson::MakeVector3Array(D->PositionUnity(), 3));
		J->SetArrayField(TEXT("aim"), AshfallJson::MakeVector3Array(D->GetHealth() ? D->GetHealth()->AimPointUnity() : D->PositionUnity(), 3));
		J->SetArrayField(TEXT("weakPoint"), AshfallJson::MakeVector3Array(D->WeakPointCentre(), 3));
		J->SetBoolField(TEXT("farIdle"), D->IsFarIdle());
		J->SetNumberField(TEXT("boltsFired"), D->BoltsFired);
		J->SetNumberField(TEXT("voices"), D->VoicesPlayed);
		J->SetBoolField(TEXT("lootPaid"), D->bLootPaid);
		Droids.Add(MakeShared<FJsonValueObject>(J));
	}
	O->SetArrayField(TEXT("droids"), Droids);
	TArray<TSharedPtr<FJsonValue>> Encounters;
	for (AAshfallDroidEncounter* E : AAshfallDroidEncounter::AllIn(World))
	{
		if (!E->IsSpawned()) continue;
		const TSharedRef<FJsonObject> J = MakeShared<FJsonObject>();
		J->SetStringField(TEXT("path"), E->UnityPath);
		J->SetNumberField(TEXT("remaining"), E->Remaining());
		J->SetNumberField(TEXT("total"), E->Total());
		J->SetBoolField(TEXT("parked"), E->IsParked());
		Encounters.Add(MakeShared<FJsonValueObject>(J));
	}
	O->SetArrayField(TEXT("encounters"), Encounters);
	O->SetNumberField(TEXT("encounterActors"), AAshfallDroidEncounter::AllIn(World).Num());
	TArray<TSharedPtr<FJsonValue>> Caches;
	for (AAshfallSalvageCache* Ca : AAshfallSalvageCache::ActiveIn(World))
	{
		const TSharedRef<FJsonObject> J = MakeShared<FJsonObject>();
		J->SetStringField(TEXT("source"), Ca->Source());
		J->SetNumberField(TEXT("stacks"), Ca->Contents() ? Ca->Contents()->Stacks().Num() : 0);
		J->SetArrayField(TEXT("position"), AshfallJson::MakeVector3Array(Ca->PositionUnity(), 3));
		J->SetNumberField(TEXT("rarity"), int32(Ca->Rarity()));
		J->SetBoolField(TEXT("recovery"), Ca->NeverExpires());
		Caches.Add(MakeShared<FJsonValueObject>(J));
	}
	O->SetArrayField(TEXT("caches"), Caches);
	TArray<TSharedPtr<FJsonValue>> Plates;
	for (AAshfallRangeTarget* T : AAshfallRangeTarget::AllIn(World))
	{
		const TSharedRef<FJsonObject> J = MakeShared<FJsonObject>();
		J->SetBoolField(TEXT("down"), T->IsDown());
		J->SetArrayField(TEXT("aim"), AshfallJson::MakeVector3Array(T->GetHealth()->AimPointUnity(), 3));
		Plates.Add(MakeShared<FJsonValueObject>(J));
	}
	O->SetArrayField(TEXT("plates"), Plates);
	TArray<TSharedPtr<FJsonValue>> Stations;
	for (AAshfallWardenWaystation* W : AAshfallWardenWaystation::AllIn(World))
	{
		const TSharedRef<FJsonObject> J = MakeShared<FJsonObject>();
		J->SetStringField(TEXT("id"), W->StationId);
		J->SetBoolField(TEXT("found"), W->Found());
		J->SetArrayField(TEXT("position"), AshfallJson::MakeVector3Array(W->PositionUnity(), 3));
		J->SetArrayField(TEXT("respawn"), AshfallJson::MakeVector3Array(W->RespawnUnity, 3));
		J->SetNumberField(TEXT("checks"), W->Checks);
		J->SetNumberField(TEXT("lastDistance"), W->LastDistance);
		Stations.Add(MakeShared<FJsonValueObject>(J));
	}
	O->SetArrayField(TEXT("waystations"), Stations);
	int32 Nodes = 0;
	for (TActorIterator<AAshfallSalvageNode> It(World); It; ++It) ++Nodes;
	O->SetNumberField(TEXT("salvageNodes"), Nodes);
	O->SetNumberField(TEXT("salvageSearches"), AAshfallSalvageNode::Completed);
	O->SetBoolField(TEXT("searching"), AAshfallSalvageNode::Searching != nullptr);
	O->SetNumberField(TEXT("cachesCollected"), AAshfallSalvageCache::Collected);
	O->SetNumberField(TEXT("lootEvents"), FAshfallLootDrops::LootEvents);
	O->SetStringField(TEXT("lastLoot"), FAshfallLootDrops::LastLoot);
	const TSharedRef<FJsonObject> Bolts = MakeShared<FJsonObject>();
	Bolts->SetNumberField(TEXT("inFlight"), AAshfallDroidBolt::InFlight(World));
	Bolts->SetNumberField(TEXT("launched"), AAshfallDroidBolt::Launched);
	Bolts->SetNumberField(TEXT("playerHits"), AAshfallDroidBolt::PlayerHits);
	Bolts->SetNumberField(TEXT("flybys"), AAshfallDroidBolt::Flybys);
	Bolts->SetNumberField(TEXT("impacts"), AAshfallDroidBolt::Impacts);
	O->SetObjectField(TEXT("bolts"), Bolts);
	const TSharedRef<FJsonObject> Fx = MakeShared<FJsonObject>();
	Fx->SetNumberField(TEXT("spawned"), AAshfallCombatFx::Spawned);
	Fx->SetNumberField(TEXT("tracers"), AAshfallCombatFx::TracersShown);
	Fx->SetNumberField(TEXT("flashes"), AAshfallCombatFx::FlashesShown);
	Fx->SetNumberField(TEXT("sparks"), AAshfallCombatFx::SparksShown);
	Fx->SetNumberField(TEXT("sounds"), FAshfallCombatSound::Played);
	O->SetObjectField(TEXT("fx"), Fx);
	O->SetBoolField(TEXT("reducedMotion"), FAshfallSettings::Get().bReducedMotion);
	Snapshot->SetObjectField(TEXT("combat"), O);
}

void UAshfallCombatSubsystem::HandleQa(const FString& Name, const TSharedPtr<FJsonObject>& Args, bool& bHandled, FString& OutError)
{
	if (bHandled || !Name.StartsWith(TEXT("dev.combat."))) return;
	bHandled = true;
	OutError.Reset();
	UAshfallPlayerCombat* P = PlayerCombat.Get();
	FAshfallSessionCore* C = Core();
	if (!P || !C) { OutError = TEXT("invalid_state: combat not bound to a player yet"); return; }
	const FString Op = Name.RightChop(11);
	if (Op == TEXT("state")) return;
	if (Op == TEXT("grantPistol"))
	{
		P->GivePistol();
		if (PrimerStep < EAshfallBermsStep::Draw) Advance(EAshfallBermsStep::Draw, FString());
		return;
	}
	if (Op == TEXT("setStep"))
	{
		FString S;
		if (Args.IsValid()) Args->TryGetStringField(TEXT("step"), S);
		const EAshfallBermsStep NewStep = FAshfallPrimerRules::Parse(S);
		KnownStepName = FAshfallPrimerRules::Name(NewStep);
		C->SetBermsStep(KnownStepName);
		RestoreStep(NewStep);
		P->RestorePistol(FAshfallPrimerRules::CarriesPistol(NewStep));
		return;
	}
	if (Op == TEXT("draw"))
	{
		FString Slot = TEXT("secondary");
		if (Args.IsValid()) Args->TryGetStringField(TEXT("slot"), Slot);
		P->ToggleDraw(Slot);
		return;
	}
	if (Op == TEXT("fire")) { P->bQaFire = true; return; }
	if (Op == TEXT("targetSelf")) { P->SelectSelfTarget(); return; }
	if (Op == TEXT("runProgram"))
	{
		FString ProgramId;
		if (Args.IsValid()) Args->TryGetStringField(TEXT("programId"), ProgramId);
		P->TryRunLatticeProgram(ProgramId);
		return;
	}
	if (Op == TEXT("health"))
	{
		double V = 100;
		if (Args.IsValid()) Args->TryGetNumberField(TEXT("value"), V);
		P->GetHealthComp()->Health.SetCurrent(float(V));
		return;
	}
	if (Op == TEXT("damage"))
	{
		double V = 10;
		if (Args.IsValid()) Args->TryGetNumberField(TEXT("amount"), V);
		P->TakeHit(float(V), P->FeetUnity() + FVector(0, 0, 1));
		return;
	}
	if (Op == TEXT("activate"))
	{
		FString Path;
		if (Args.IsValid()) Args->TryGetStringField(TEXT("path"), Path);
		AAshfallDroidEncounter* E = Path.IsEmpty() ? nullptr : AAshfallDroidEncounter::FindByPath(GetWorld(), Path);
		if (!E) { OutError = TEXT("not_found: no encounter with that path"); return; }
		E->Activate();
		return;
	}
	if (Op == TEXT("discover"))
	{
		for (AAshfallWardenWaystation* W : AAshfallWardenWaystation::AllIn(GetWorld())) C->SetFlag(W->Flag());
		return;
	}
	if (Op == TEXT("dropCache"))
	{
		TArray<FAshfallItemStack> Items;
		FString Item = TEXT("scrap_metal");
		if (Args.IsValid()) Args->TryGetStringField(TEXT("itemId"), Item);
		Items.Emplace(FName(*Item), 2);
		FAshfallLootDrops::SpawnCache(GetWorld(), P->FeetUnity() + FAshfallCombatData::UnityForward(0.f) * 1.5, Items, TEXT("QA cache"));
		return;
	}
	if (Op == TEXT("reload")) { FAshfallCombatData::Reload(); return; }
	OutError = TEXT("unknown: ") + Name;
}
