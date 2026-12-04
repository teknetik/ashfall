#include "Interact/AshfallInteractActors.h"

#include "Combat/AshfallCombatPlaces.h"
#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshfallColliderSet.h"
#include "Core/AshfallUnitySpace.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallShopModel.h"
#include "Interact/AshfallInteractData.h"
#include "Interact/AshfallInteractSubsystem.h"
#include "Kismet/GameplayStatics.h"
#include "Player/AshfallCharacter.h"
#include "UI/AshfallInterfaceAudio.h"
#include "UI/Stations/AshfallStations.h"

DEFINE_LOG_CATEGORY_STATIC(LogAshfallInteract, Log, All);

namespace
{
	double RealNow() { return FPlatformTime::Seconds(); }

	AAshfallCharacter* LocalPlayer(const UObject* Ctx)
	{
		return Ctx ? Cast<AAshfallCharacter>(UGameplayStatics::GetPlayerPawn(Ctx, 0)) : nullptr;
	}
}

// ---------------------------------------------------------------------------------------------------- base point
AAshfallInteractPointActor::AAshfallInteractPointActor()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	PrimaryActorTick.bCanEverTick = false;
	Tags.Add(TEXT("ashfall.interact"));
}

float AAshfallInteractPointActor::GetInteractionRadius() const
{
	if (!bUsable) return -1.f;
	const AAshfallCharacter* P = LocalPlayer(this);
	if (!P) return RangeMetres * 100.f;
	const float Dz = float(GetActorLocation().Z - P->GetFeetLocation().Z) / 100.f;
	const float R = AshfallInteractRules::HorizontalReach(RangeMetres, Dz);
	return R > 0.f ? R * 100.f : -1.f;
}

UAshfallSessionSubsystem* AAshfallInteractPointActor::Session() const
{
	return UAshfallSessionSubsystem::Get(this);
}

void AAshfallInteractPointActor::Cue(EAshfallCue Which) const
{
	AshfallInterfaceAudio::Play(this, Which);
}

// ---------------------------------------------------------------------------------------------------- Lattice Jack
AAshfallLatticeJack::AAshfallLatticeJack()
{
	Prompt = TEXT("E · Use Lattice Jack");
	RangeMetres = 3.15f;
	Tags.Add(TEXT("interact.latticeJack"));
}

void AAshfallLatticeJack::Interact(AAshfallCharacter* Instigator)
{
	UAshfallSessionSubsystem* S = Session();
	if (!S || S->IsModalOpen()) return;
	UAshfallStations* Stations = UAshfallStations::Get(this);
	if (!Stations || !Stations->OpenGrid())
	{
		S->GetCore().Notify(TEXT("The Lattice Jack does not answer."), TEXT("Lattice Jack"));
		Cue(EAshfallCue::Unavailable);
	}
}

// ---------------------------------------------------------------------------------------------------- Lattice Terminal
AAshfallLatticeTerminal::AAshfallLatticeTerminal()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.1f;
	Prompt = AshfallLatticeTerminal::PromptText(false, false, false);
	RangeMetres = 2.4f;
	Tags.Add(TEXT("interact.latticeTerminal"));
}

bool AAshfallLatticeTerminal::Unlocked() const
{
	const UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	return S && !TerminalId.IsEmpty() && S->GetCore().UnlockedTerminals.Contains(TerminalId);
}

bool AAshfallLatticeTerminal::HasKey() const
{
	const UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	return S && !RequiredKeyId.IsEmpty() && S->GetCore().Shop().Quantity(FName(*RequiredKeyId)) > 0;
}

bool AAshfallLatticeTerminal::TravelArmed() const
{
	return TravelArmUntil > RealNow();
}

AAshfallLatticeTerminal* AAshfallLatticeTerminal::FindById(const UWorld* World, const FString& Id)
{
	if (!World || Id.IsEmpty()) return nullptr;
	for (TActorIterator<AAshfallLatticeTerminal> It(const_cast<UWorld*>(World)); It; ++It)
	{
		if (It->TerminalId.Equals(Id, ESearchCase::CaseSensitive)) return *It;
	}
	return nullptr;
}

void AAshfallLatticeTerminal::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Prompt = AshfallLatticeTerminal::PromptText(Unlocked(), HasKey(), TravelArmed(), DisplayName);
	SyncVisuals();
}

void AAshfallLatticeTerminal::SyncVisuals()
{
	const int32 Online = Unlocked() ? 1 : 0;
	if (Online == LastOnline) return;
	LastOnline = Online;
	// Unity statusLights: the relay's own light, amber while locked (off), cyan once online.
	const FLinearColor C = Online ? FLinearColor(.35f, .84f, .84f) : FLinearColor(.83f, .60f, .29f);
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag(TEXT("StatusLight")) || FVector::Dist(It->GetActorLocation(), GetActorLocation()) > 400.0) continue;
		TArray<ULightComponent*> Lights;
		It->GetComponents(Lights);
		for (ULightComponent* L : Lights)
		{
			L->SetLightColor(C);
			L->SetVisibility(Online == 1);
		}
	}
}

AshfallLatticeTerminal::EOutcome AAshfallLatticeTerminal::Use()
{
	using namespace AshfallLatticeTerminal;
	UAshfallSessionSubsystem* S = Session();
	UAshfallInteractSubsystem* I = UAshfallInteractSubsystem::Get(this);
	FString Message;
	const EOutcome Outcome = EvaluateInteraction(Unlocked(), HasKey(), I && I->AnyDroidEngaged(), Message);
	if (!S) return Outcome;
	FAshfallSessionCore& Core = S->GetCore();
	if (Outcome != EOutcome::CombatBlocked && !TerminalId.IsEmpty() && Core.Device()) Core.Device()->Discover(TEXT("terminal:") + TerminalId);
	switch (Outcome)
	{
	case EOutcome::CombatBlocked:
		TravelArmUntil = -1.0;
		Core.Notify(Message, DisplayName);
		Cue(EAshfallCue::Unavailable);
		break;
	case EOutcome::MissingKey:
		Core.Notify(Message, DisplayName);
		Cue(EAshfallCue::Unavailable);
		if (!Core.HasFlag(TEXT("terminal_hint:") + TerminalId))
		{
			Core.SetFlag(TEXT("terminal_hint:") + TerminalId);
			Core.RadioSay(TEXT("That relay terminal's locked out. The patrol who held this post lost their Warden Relay Key in the inner Berms — recover it and you can bring the link back up."), TEXT("Warden Ossa"));
		}
		break;
	case EOutcome::Unlocked:
		TryUnlock();
		break;
	case EOutcome::Online:
		if (TravelArmed())
		{
			TravelArmUntil = -1.0;
			FastTravelToWard();
		}
		else if (ManualSave())
		{
			TravelArmUntil = RealNow() + TravelArmSeconds;
			Core.Notify(FString::Printf(TEXT("Progress saved at %s. Press E again within %.0f s to fast-travel to Ward's Lattice Jack."), *DisplayName, TravelArmSeconds), DisplayName);
		}
		break;
	}
	Prompt = PromptText(Unlocked(), HasKey(), TravelArmed(), DisplayName);
	return Outcome;
}

bool AAshfallLatticeTerminal::TryUnlock()
{
	UAshfallSessionSubsystem* S = Session();
	UAshfallInteractSubsystem* I = UAshfallInteractSubsystem::Get(this);
	if (!S || !I || TerminalId.IsEmpty()) return false;
	FAshfallSessionCore& Core = S->GetCore();
	FString Blocked;
	if (!AshfallLatticeTerminal::CanUseTerminal(I->AnyDroidEngaged(), Blocked))
	{
		Core.Notify(Blocked, DisplayName);
		Cue(EAshfallCue::Unavailable);
		return false;
	}
	if (Unlocked()) return true;
	if (!HasKey())
	{
		Core.Notify(TEXT("Lattice Terminal offline. Requires Warden Relay Key."), DisplayName);
		Cue(EAshfallCue::Unavailable);
		return false;
	}
	if (bConsumeKeyOnUnlock)
	{
		FString Why;
		Core.Shop().TryApply({ TPair<FName, int32>(FName(*RequiredKeyId), -1) }, 0, Why);
	}
	I->UnlockTerminal(TerminalId);
	I->SetLastTerminal(TerminalId);
	Core.SetFlag(TEXT("waystation:") + TerminalId);
	SyncVisuals();
	Core.SaveNow(TEXT("terminal"));
	Cue(EAshfallCue::LatticeWaypoint);
	Core.Notify(FString::Printf(TEXT("%s online. Manual save and Lattice fast travel to Ward are now active."), *DisplayName), DisplayName);
	Core.RadioSay(TEXT("Link confirmed on my board. You can save at that relay or jump straight back to Ward's Lattice Jack — as long as nothing's shooting at you."), TEXT("Warden Ossa"));
	return true;
}

bool AAshfallLatticeTerminal::ManualSave()
{
	UAshfallSessionSubsystem* S = Session();
	UAshfallInteractSubsystem* I = UAshfallInteractSubsystem::Get(this);
	if (!S || !I || !Unlocked()) return false;
	FAshfallSessionCore& Core = S->GetCore();
	FString Blocked;
	if (!AshfallLatticeTerminal::CanUseTerminal(I->AnyDroidEngaged(), Blocked))
	{
		Core.Notify(Blocked, DisplayName);
		Cue(EAshfallCue::Unavailable);
		return false;
	}
	I->SetLastTerminal(TerminalId);
	const bool bSaved = !Core.bStarted || Core.SaveNow(TEXT("terminal"));
	Cue(bSaved ? EAshfallCue::LatticeOpen : EAshfallCue::Unavailable);
	if (!bSaved) Core.Notify(TEXT("Could not save progress right now."), DisplayName);
	return bSaved;
}

bool AAshfallLatticeTerminal::FastTravelToWard()
{
	UAshfallSessionSubsystem* S = Session();
	UAshfallInteractSubsystem* I = UAshfallInteractSubsystem::Get(this);
	if (!S || !I || !Unlocked()) return false;
	FString Blocked;
	if (!AshfallLatticeTerminal::CanUseTerminal(I->AnyDroidEngaged(), Blocked))
	{
		S->GetCore().Notify(Blocked, DisplayName);
		Cue(EAshfallCue::Unavailable);
		return false;
	}
	I->SetLastTerminal(TerminalId);
	if (S->GetCore().bStarted) S->GetCore().SaveNow(TEXT("terminal"));
	return I->FastTravelToWard(this);
}

// ---------------------------------------------------------------------------------------------------- home locker / bunk
AAshfallHomeLocker::AAshfallHomeLocker()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.2f;
	Prompt = TEXT("E · Open the locker");
	RangeMetres = 1.6f;
	Tags.Add(TEXT("interact.homeLocker"));
}

void AAshfallHomeLocker::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const UAshfallSessionSubsystem* S = Session();
	SetUsable(S && S->GetCore().IsLeased());
}

void AAshfallHomeLocker::Interact(AAshfallCharacter* Instigator)
{
	if (UAshfallSessionSubsystem* S = Session()) S->OpenStash();
}

AAshfallHomeBunk::AAshfallHomeBunk()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.2f;
	Prompt = TEXT("E · Rest on the bunk");
	RangeMetres = 1.6f;
	Tags.Add(TEXT("interact.homeBunk"));
}

void AAshfallHomeBunk::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const UAshfallSessionSubsystem* S = Session();
	SetUsable(S && S->GetCore().IsLeased());
}

void AAshfallHomeBunk::Interact(AAshfallCharacter* Instigator)
{
	if (UAshfallSessionSubsystem* S = Session()) S->OpenRest();
}

// ---------------------------------------------------------------------------------------------------- home door
AAshfallHomeDoor::AAshfallHomeDoor()
{
	PrimaryActorTick.bCanEverTick = true;
	Prompt = TEXT("E · Locked door");
	RangeMetres = 2.f;
	Hinge = CreateDefaultSubobject<USceneComponent>(TEXT("Hinge"));
	Hinge->SetupAttachment(RootComponent);
	Hinge->SetMobility(EComponentMobility::Movable);
	RootComponent->SetMobility(EComponentMobility::Movable);
	Tags.Add(TEXT("interact.homeDoor"));
}

void AAshfallHomeDoor::BeginPlay()
{
	Super::BeginPlay();
	const FAshfallInteractData& D = FAshfallInteractData::Get();
	Model.ClosedYaw = D.ClosedYaw;
	Model.OpenYaw = D.OpenYaw;
	Model.DegreesPerSecond = D.DegreesPerSecond;
	Model.OpenDistance = D.OpenDistance;
	LockedNotice = D.LockedNotice;
	if (D.Leaf.bValid)
	{
		Hinge->SetWorldLocationAndRotation(D.Leaf.Location(), FAshfallUnitySpace::RotationToUnreal(D.Leaf.Rotation));
	}
	HingeClosed = Hinge->GetComponentQuat();
	TakeOverLeaf();
	FindLeafCollider();
}

void AAshfallHomeDoor::TakeOverLeaf()
{
	const FAshfallInteractData& D = FAshfallInteractData::Get();
	if (bTookOver || D.LeafMesh.IsEmpty() || !GetWorld()) return;
	++Attempts;
	const FString AssetName = FString(TEXT("SM_")) + D.LeafMesh.Replace(TEXT("-"), TEXT("n"));
	const FVector Want = FAshfallUnitySpace::PositionToUnreal(FVector(D.LeafMatrix.M[0][3], D.LeafMatrix.M[1][3], D.LeafMatrix.M[2][3]));
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!D.LeafRoot.IsEmpty() && !It->ActorHasTag(FName(*D.LeafRoot))) continue;
		TArray<UInstancedStaticMeshComponent*> Isms;
		It->GetComponents(Isms);
		for (UInstancedStaticMeshComponent* Ism : Isms)
		{
			if (!Ism->GetStaticMesh() || Ism->GetStaticMesh()->GetName() != AssetName) continue;
			for (int32 I = 0; I < Ism->GetInstanceCount(); ++I)
			{
				FTransform T;
				if (!Ism->GetInstanceTransform(I, T, true) || FVector::Dist(T.GetLocation(), Want) > 10.0) continue;
				LeafMesh = NewObject<UStaticMeshComponent>(this, TEXT("DoorLeaf"));
				LeafMesh->SetMobility(EComponentMobility::Movable);
				LeafMesh->SetStaticMesh(Ism->GetStaticMesh());
				for (int32 M = 0; M < Ism->GetNumMaterials(); ++M) LeafMesh->SetMaterial(M, Ism->GetMaterial(M));
				LeafMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				LeafMesh->SetCastShadow(Ism->CastShadow);
				LeafMesh->SetupAttachment(Hinge);
				LeafMesh->RegisterComponent();
				LeafMesh->SetWorldTransform(T);
				if (Ism->GetInstanceCount() == 1) Ism->SetVisibility(false);
				else Ism->RemoveInstance(I);
				bTookOver = true;
				UE_LOG(LogAshfallInteract, Log, TEXT("Home door: took over the leaf instance of %s in %s."), *AssetName, *It->GetName());
				return;
			}
		}
	}
	if (Attempts == 1) UE_LOG(LogAshfallInteract, Warning, TEXT("Home door: the leaf instance %s at %s was not found; the door swings without a leaf."), *AssetName, *Want.ToString());
}

void AAshfallHomeDoor::FindLeafCollider()
{
	const FAshfallInteractData& D = FAshfallInteractData::Get();
	if (LeafCollider.IsValid() || D.LeafColliderSize.IsNearlyZero() || !GetWorld()) return;
	// LeafMatrix is stored row-major from Unity, so transpose before FMatrix::TransformPosition.
	const FVector CentreUnity = D.LeafMatrix.GetTransposed().TransformPosition(D.LeafColliderCenter);
	const FVector Want = FAshfallUnitySpace::PositionToUnreal(CentreUnity);
	double Best = 30.0;
	for (TActorIterator<AAshfallColliderSet> It(GetWorld()); It; ++It)
	{
		TArray<UBoxComponent*> Boxes;
		It->GetComponents(Boxes);
		for (UBoxComponent* B : Boxes)
		{
			const double Dist = FVector::Dist(B->GetComponentLocation(), Want);
			if (Dist < Best) { Best = Dist; LeafCollider = B; }
		}
	}
	if (!LeafCollider.IsValid()) UE_LOG(LogAshfallInteract, Warning, TEXT("Home door: no collider-set box at the leaf (%s)."), *Want.ToString());
}

bool AAshfallHomeDoor::LeafColliderOn() const
{
	return LeafCollider.IsValid() && LeafCollider->GetCollisionEnabled() != ECollisionEnabled::NoCollision;
}

float AAshfallHomeDoor::LeafYaw() const
{
	return Model.Yaw();
}

void AAshfallHomeDoor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const UAshfallSessionSubsystem* S = Session();
	Model.bLocked = !(S && S->GetCore().IsLeased());
	SetUsable(Model.bLocked);
	if (!bTookOver && (RetryTimer -= DeltaSeconds) <= 0.f && Attempts < 20) { RetryTimer = 1.f; TakeOverLeaf(); FindLeafCollider(); }
	const AAshfallCharacter* P = LocalPlayer(this);
	const FAshfallInteractData& D = FAshfallInteractData::Get();
	const FVector DoorAt = D.Door.bValid ? D.Door.Location() : GetActorLocation();
	const bool bNear = P && FVector::DistSquared(P->GetFeetLocation(), DoorAt) < FMath::Square(Model.OpenDistance * 100.0);
	Model.Step(bNear, DeltaSeconds);
	const FQuat Delta(FVector::UpVector, FMath::DegreesToRadians(Model.Yaw() - Model.ClosedYaw));
	Hinge->SetWorldRotation(HingeClosed * Delta);
	if (LeafCollider.IsValid())
	{
		const ECollisionEnabled::Type Want = Model.LeafBlocks() ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision;
		if (LeafCollider->GetCollisionEnabled() != Want) LeafCollider->SetCollisionEnabled(Want);
	}
}

void AAshfallHomeDoor::Interact(AAshfallCharacter* Instigator)
{
	if (!Model.bLocked) return;
	if (UAshfallSessionSubsystem* S = Session()) S->GetCore().Notify(LockedNotice, TEXT("Ward"));
}

// ---------------------------------------------------------------------------------------------------- confine zone
AAshfallCameraConfineZone::AAshfallCameraConfineZone()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	Tags.Add(TEXT("ashfall.interact"));
	Tags.Add(TEXT("interact.confineZone"));
}

void AAshfallCameraConfineZone::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	AAshfallCharacter* P = LocalPlayer(this);
	if (!P) return;
	const FVector ChestUnity = FAshfallUnitySpace::PositionToUnity(P->GetFeetLocation()) + FVector(0, ChestHeight, 0);
	const FVector Local = RotationUnity.Inverse().RotateVector(ChestUnity - OriginUnity);
	const bool bNow = AshfallInteractRules::InsideBox(Local, CenterUnity, SizeUnity);
	if (bNow != bInside)
	{
		bInside = bNow;
		P->SetCameraConfined(bNow);
	}
}

void AAshfallCameraConfineZone::EndPlay(const EEndPlayReason::Type Reason)
{
	if (bInside)
	{
		if (AAshfallCharacter* P = LocalPlayer(this)) P->SetCameraConfined(false);
	}
	bInside = false;
	Super::EndPlay(Reason);
}

// ---------------------------------------------------------------------------------------------------- dropped pack
AAshfallDroppedPack::AAshfallDroppedPack()
{
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(RootComponent);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Prompt = TEXT("E · Pick up your pack");
	RangeMetres = 3.5f;
	Tags.Add(TEXT("interact.droppedPack"));
}

void AAshfallDroppedPack::Interact(AAshfallCharacter* Instigator)
{
	if (UAshfallInteractSubsystem* I = UAshfallInteractSubsystem::Get(this)) I->PickUpPack(FString());
}
