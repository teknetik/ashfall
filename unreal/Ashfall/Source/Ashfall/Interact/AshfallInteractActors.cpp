#include "Interact/AshfallInteractActors.h"

#include "Combat/AshfallCombatData.h"
#include "Combat/AshfallCombatFx.h"
#include "Combat/AshfallCombatPlaces.h"
#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshfallColliderSet.h"
#include "Core/AshfallUnitySpace.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/AshfallJobBoard.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallShopModel.h"
#include "Interact/AshfallInteractData.h"
#include "Interact/AshfallInteractSubsystem.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "NavAreas/NavArea_Default.h"
#include "NavAreas/NavArea_Null.h"
#include "NavModifierComponent.h"
#include "Player/AshfallCharacter.h"
#include "Sound/SoundBase.h"
#include "UI/AshfallInterfaceAudio.h"
#include "UI/Stations/AshfallStations.h"

#if WITH_EDITOR
#include "AssetRegistry/AssetRegistryModule.h"
#include "MeshDescription.h"
#include "Misc/PackageName.h"
#include "StaticMeshAttributes.h"
#include "UObject/Package.h"
#include "UObject/SavePackage.h"
#endif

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
	NavModifier = CreateDefaultSubobject<UNavModifierComponent>(TEXT("NavModifier"));
	NavModifier->FailsafeExtent = FVector(80.f, 80.f, 100.f);
	NavModifier->bIncludeAgentHeight = true;
	NavModifier->AreaClass = UNavArea_Null::StaticClass();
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
	OpenSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/Ashfall/Ported/Audio/BurnZones/creak.creak"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	CloseSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/Ashfall/Ported/Audio/BurnZones/piece_drop.piece_drop"), nullptr, LOAD_NoWarn | LOAD_Quiet);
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
	if (LeafCollider.IsValid())
	{
		LeafCollider->SetCanEverAffectNavigation(false);
	}
	else UE_LOG(LogAshfallInteract, Warning, TEXT("Home door: no collider-set box at the leaf (%s)."), *Want.ToString());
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
	const bool bNowOpen = Model.OpenFraction > 0.15f;
	if (bNowOpen && !bDoorWasOpen)
	{
		bDoorWasOpen = true;
		bDoorAudioLatched = false;
		if (OpenSound) UGameplayStatics::PlaySoundAtLocation(this, OpenSound, DoorAt, 0.55f, 1.05f);
	}
	else if (!bNowOpen && bDoorWasOpen)
	{
		bDoorWasOpen = false;
	}
	if (!bDoorWasOpen && !bDoorAudioLatched && Model.OpenFraction <= 0.04f)
	{
		bDoorAudioLatched = true;
		if (CloseSound) UGameplayStatics::PlaySoundAtLocation(this, CloseSound, DoorAt, 0.5f, 1.15f);
	}
	const FQuat Delta(FVector::UpVector, FMath::DegreesToRadians(Model.Yaw() - Model.ClosedYaw));
	Hinge->SetWorldRotation(HingeClosed * Delta);
	const bool bNavBlocked = Model.LeafBlocks();
	if (LeafCollider.IsValid())
	{
		const ECollisionEnabled::Type Want = bNavBlocked ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision;
		if (LeafCollider->GetCollisionEnabled() != Want) LeafCollider->SetCollisionEnabled(Want);
	}
	if (NavModifier && bNavBlocked != bLastNavBlocked)
	{
		bLastNavBlocked = bNavBlocked;
		NavModifier->SetAreaClass(bNavBlocked ? UNavArea_Null::StaticClass() : UNavArea_Default::StaticClass());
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

// ---------------------------------------------------------------------------------------------------- shutter door
AAshfallShutterDoor::AAshfallShutterDoor()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent->SetMobility(EComponentMobility::Movable);
	RangeMetres = 2.5f;
	Tags.Add(TEXT("interact.shutterDoor"));

	SlatIsm = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("SlatIsm"));
	SlatIsm->SetupAttachment(RootComponent);
	SlatIsm->SetMobility(EComponentMobility::Movable);
	SlatIsm->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SlatIsm->SetCastShadow(true);
	SlatIsm->LDMaxDrawDistance = 5500.f;

	BackingMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BackingMesh"));
	BackingMesh->SetupAttachment(RootComponent);
	BackingMesh->SetMobility(EComponentMobility::Movable);
	BackingMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BackingMesh->SetCastShadow(true);
	BackingMesh->LDMaxDrawDistance = 5500.f;

	BottomBarMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BottomBarMesh"));
	BottomBarMesh->SetupAttachment(RootComponent);
	BottomBarMesh->SetMobility(EComponentMobility::Movable);
	BottomBarMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BottomBarMesh->SetCastShadow(true);
	BottomBarMesh->LDMaxDrawDistance = 5500.f;

	IndicatorMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("IndicatorMesh"));
	IndicatorMesh->SetupAttachment(RootComponent);
	IndicatorMesh->SetMobility(EComponentMobility::Movable);
	IndicatorMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	IndicatorMesh->SetCastShadow(false);
	IndicatorMesh->LDMaxDrawDistance = 4500.f;

	ShutterCollider = CreateDefaultSubobject<UBoxComponent>(TEXT("ShutterCollider"));
	ShutterCollider->SetupAttachment(RootComponent);
	ShutterCollider->SetMobility(EComponentMobility::Movable);
	ShutterCollider->SetRelativeLocation(FVector(0.f, 0.f, 170.f));
	ShutterCollider->SetBoxExtent(FVector(WidthCm * 0.5f + 12.f, 10.f, 170.f), false);
	ShutterCollider->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	ShutterCollider->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ShutterCollider->SetHiddenInGame(true);
	ShutterCollider->SetCastShadow(false);
	ShutterCollider->SetCanEverAffectNavigation(false);

	NavModifier = CreateDefaultSubobject<UNavModifierComponent>(TEXT("NavModifier"));
	NavModifier->FailsafeExtent = FVector(225.f, 45.f, 110.f);
	NavModifier->bIncludeAgentHeight = true;
	NavModifier->AreaClass = UNavArea_Default::StaticClass();

	Model.bWantOpen = bStartOpen;
	Model.OpenFraction = bStartOpen ? 1.f : 0.f;
	Model.OpenSpeed = OpenSpeed;
	Prompt = Model.PromptText(DoorLabel);
}

void AAshfallShutterDoor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Model.bWantOpen = bStartOpen;
	Model.OpenFraction = bStartOpen ? 1.f : 0.f;
	Model.OpenSpeed = OpenSpeed;
	Prompt = Model.PromptText(DoorLabel);
	bVisualsBuilt = false;
	EnsureVisualsBuilt();
	ApplyState(true);
}

void AAshfallShutterDoor::BeginPlay()
{
	Super::BeginPlay();
	Model.bWantOpen = bStartOpen;
	Model.OpenFraction = bStartOpen ? 1.f : 0.f;
	Model.OpenSpeed = OpenSpeed;
	Prompt = Model.PromptText(DoorLabel);
	MoveSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/Ashfall/Ported/Audio/BurnZones/creak.creak"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	LatchSound = LoadObject<USoundBase>(nullptr, TEXT("/Game/Ashfall/Ported/Audio/BurnZones/piece_drop.piece_drop"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	EnsureVisualsBuilt();
	ApplyState(true);
}

void AAshfallShutterDoor::EnsureVisualsBuilt()
{
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	UMaterialInterface* BaseShapeMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"), nullptr, LOAD_NoWarn | LOAD_Quiet);

	if (BaseShapeMat && !FallbackMetalMid)
	{
		FallbackMetalMid = UMaterialInstanceDynamic::Create(BaseShapeMat, this);
		if (FallbackMetalMid)
		{
			FallbackMetalMid->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.14f, 0.15f, 0.17f, 1.f));
			FallbackMetalMid->SetScalarParameterValue(TEXT("Metallic"), 0.75f);
			FallbackMetalMid->SetScalarParameterValue(TEXT("Roughness"), 0.45f);
		}
	}
	if (BaseShapeMat && !IndicatorMid)
	{
		IndicatorMid = UMaterialInstanceDynamic::Create(BaseShapeMat, this);
	}

	UMaterialInterface* LoadedShutterMat = ShutterMaterial.LoadSynchronous();
	UMaterialInterface* LoadedRailMat = RailMaterial.LoadSynchronous();
	UMaterialInterface* SlatMat = LoadedShutterMat ? LoadedShutterMat : FallbackMetalMid.Get();
	UMaterialInterface* RailMat = LoadedRailMat ? LoadedRailMat : FallbackMetalMid.Get();

	if (Cube)
	{
		if (SlatIsm)
		{
			SlatIsm->SetStaticMesh(Cube);
			if (SlatMat) SlatIsm->SetMaterial(0, SlatMat);
		}
		if (BackingMesh)
		{
			BackingMesh->SetStaticMesh(Cube);
			if (FallbackMetalMid) BackingMesh->SetMaterial(0, FallbackMetalMid);
			else if (SlatMat) BackingMesh->SetMaterial(0, SlatMat);
		}
		if (BottomBarMesh)
		{
			BottomBarMesh->SetStaticMesh(Cube);
			if (RailMat) BottomBarMesh->SetMaterial(0, RailMat);
		}
		if (IndicatorMesh)
		{
			IndicatorMesh->SetStaticMesh(Cube);
			if (IndicatorMid) IndicatorMesh->SetMaterial(0, IndicatorMid);
			IndicatorMesh->SetRelativeLocation(FVector(-WidthCm * 0.5f - 8.f, 0.f, 135.f));
			IndicatorMesh->SetRelativeScale3D(FVector(0.08f, 0.26f, 0.18f));
		}
	}

	if (ShutterCollider)
	{
		ShutterCollider->SetRelativeLocation(FVector(0.f, 0.f, 170.f));
		ShutterCollider->SetBoxExtent(FVector(WidthCm * 0.5f + 12.f, 10.f, 170.f), false);
	}

	const float SafeSlatH = FMath::Max(2.f, SlatHeightCm);
	const int32 DesiredCount = FMath::Max(1, FMath::CeilToInt((TopHideZ - ClosedBottomZ) / SafeSlatH));
	if (SlatIsm && (!bVisualsBuilt || SlatIsm->GetInstanceCount() != DesiredCount))
	{
		SlatIsm->ClearInstances();
		for (int32 I = 0; I < DesiredCount; ++I)
		{
			SlatIsm->AddInstance(FTransform::Identity, false);
		}
	}
	bVisualsBuilt = true;
}

void AAshfallShutterDoor::UpdateIndicatorMaterial()
{
	if (!IndicatorMid) return;
	const FLinearColor GlowColor = Model.bWantOpen
		? FLinearColor(0.15f, 0.85f, 1.0f, 1.f)
		: FLinearColor(1.0f, 0.52f, 0.12f, 1.f);
	IndicatorMid->SetVectorParameterValue(TEXT("Color"), GlowColor);
	IndicatorMid->SetScalarParameterValue(TEXT("Metallic"), 0.1f);
	IndicatorMid->SetScalarParameterValue(TEXT("Roughness"), 0.25f);
}

void AAshfallShutterDoor::ApplyState(bool bForce)
{
	if (!bForce && FMath::IsNearlyEqual(LastAppliedFraction, Model.OpenFraction, 1e-4f))
	{
		return;
	}
	LastAppliedFraction = Model.OpenFraction;

	const float BottomZ = Model.BottomZ(ClosedBottomZ, OpenBottomZ);
	const float SafeSlatH = FMath::Max(2.f, SlatHeightCm);
	const float VisibleSlatH = FMath::Max(1.f, SafeSlatH - 0.9f);

	if (BottomBarMesh)
	{
		BottomBarMesh->SetRelativeLocation(FVector(0.f, 0.f, BottomZ + 5.f));
		BottomBarMesh->SetRelativeScale3D(FVector(WidthCm / 100.f, 0.075f, 0.10f));
	}

	if (BackingMesh)
	{
		const float BackingBottom = BottomZ + 5.f;
		const float BackingHeight = FMath::Max(0.f, TopHideZ - BackingBottom);
		if (BackingHeight > 1.f)
		{
			BackingMesh->SetVisibility(true);
			BackingMesh->SetRelativeLocation(FVector(0.f, -1.8f, BackingBottom + BackingHeight * 0.5f));
			BackingMesh->SetRelativeScale3D(FVector(WidthCm / 100.f, 0.015f, BackingHeight / 100.f));
		}
		else
		{
			BackingMesh->SetVisibility(false);
		}
	}

	if (SlatIsm)
	{
		const int32 Count = SlatIsm->GetInstanceCount();
		for (int32 I = 0; I < Count; ++I)
		{
			const float CenterZ = BottomZ + 10.f + (I + 0.5f) * SafeSlatH;
			const float TopZ = CenterZ + VisibleSlatH * 0.5f;
			FTransform T = FTransform::Identity;
			if (TopZ <= TopHideZ)
			{
				T.SetLocation(FVector(0.f, 0.f, CenterZ));
				T.SetScale3D(FVector(WidthCm / 100.f, SlatThicknessCm / 100.f, VisibleSlatH / 100.f));
			}
			else
			{
				T.SetLocation(FVector(0.f, 0.f, TopHideZ));
				T.SetScale3D(FVector::ZeroVector);
			}
			SlatIsm->UpdateInstanceTransform(I, T, false, I == Count - 1, true);
		}
	}

	const bool bBlocking = Model.BlocksPassage();
	if (bForce || bBlocking != bLastBlocking)
	{
		bLastBlocking = bBlocking;
		if (ShutterCollider)
		{
			ShutterCollider->SetCollisionEnabled(bBlocking ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		}
		if (NavModifier)
		{
			NavModifier->SetAreaClass(bBlocking ? UNavArea_Null::StaticClass() : UNavArea_Default::StaticClass());
		}
	}

	UpdateIndicatorMaterial();
}

FVector AAshfallShutterDoor::GetInteractionLocation() const
{
	const FTransform ActorXf = GetActorTransform();
	float ClampedX = 0.f;
	if (const AAshfallCharacter* P = LocalPlayer(this))
	{
		const FVector LocalFeet = ActorXf.InverseTransformPosition(P->GetFeetLocation());
		const float HalfW = FMath::Max(10.f, WidthCm * 0.5f);
		ClampedX = FMath::Clamp(static_cast<float>(LocalFeet.X), -HalfW, HalfW);
	}
	return ActorXf.TransformPosition(FVector(ClampedX, 0.f, 110.f));
}

void AAshfallShutterDoor::Interact(AAshfallCharacter* Instigator)
{
	Model.Toggle();
	Prompt = Model.PromptText(DoorLabel);
	Cue(EAshfallCue::SystemToggle);
	if (MoveSound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, MoveSound, GetActorLocation() + FVector(0.f, 0.f, 140.f), 0.65f, 0.78f);
	}

	// Keep the player capsule clear of the shutter plane when closing from directly underneath.
	if (Instigator && !Model.bWantOpen)
	{
		const FTransform ActorXf = GetActorTransform();
		const FVector LocalActor = ActorXf.InverseTransformPosition(Instigator->GetActorLocation());
		if (FMath::Abs(LocalActor.X) <= WidthCm * 0.52f && FMath::Abs(LocalActor.Y) < 55.f)
		{
			const float PushY = LocalActor.Y >= 0.f ? 62.f : -62.f;
			const FVector TargetWorld = ActorXf.TransformPosition(FVector(LocalActor.X, PushY, LocalActor.Z));
			Instigator->SetActorLocation(TargetWorld, true, nullptr, ETeleportType::TeleportPhysics);
		}
	}

	UpdateIndicatorMaterial();
	ApplyState(true);
}

void AAshfallShutterDoor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Model.OpenSpeed = OpenSpeed;
	const int32 EndpointCue = Model.Step(DeltaSeconds);
	if (EndpointCue != 0 && LatchSound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, LatchSound, GetActorLocation() + FVector(0.f, 0.f, 120.f), 0.6f, 0.85f);
	}
	ApplyState(false);
}

#if WITH_EDITOR
UStaticMesh* AAshfallShutterDoor::CreatePrunedStaticMeshCopy(
	UStaticMesh* SourceMesh,
	const FString& DestPackagePath,
	FVector PruneMin,
	FVector PruneMax,
	int32& OutRemovedPolygons,
	UMaterialInterface*& OutFirstPrunedMaterial)
{
	OutRemovedPolygons = 0;
	OutFirstPrunedMaterial = nullptr;
	if (!SourceMesh || DestPackagePath.IsEmpty())
	{
		return nullptr;
	}

	SourceMesh->ConditionalPostLoad();
	FString PackageName = DestPackagePath;
	if (PackageName.Contains(TEXT(".")))
	{
		PackageName = PackageName.Left(PackageName.Find(TEXT(".")));
	}
	const FString AssetName = FPackageName::GetShortName(PackageName);
	if (AssetName.IsEmpty())
	{
		return nullptr;
	}

	UPackage* Pkg = CreatePackage(*PackageName);
	if (!Pkg)
	{
		return nullptr;
	}
	Pkg->FullyLoad();

	UStaticMesh* Copy = DuplicateObject<UStaticMesh>(SourceMesh, Pkg, FName(*AssetName));
	if (!Copy)
	{
		return nullptr;
	}
	Copy->SetFlags(RF_Public | RF_Standalone);

	const FVector MinPt(
		FMath::Min(PruneMin.X, PruneMax.X),
		FMath::Min(PruneMin.Y, PruneMax.Y),
		FMath::Min(PruneMin.Z, PruneMax.Z));
	const FVector MaxPt(
		FMath::Max(PruneMin.X, PruneMax.X),
		FMath::Max(PruneMin.Y, PruneMax.Y),
		FMath::Max(PruneMin.Z, PruneMax.Z));

	const int32 NumLods = Copy->GetNumSourceModels();
	for (int32 Lod = 0; Lod < NumLods; ++Lod)
	{
		FMeshDescription* MD = Copy->GetMeshDescription(Lod);
		if (!MD)
		{
			continue;
		}
		const TVertexAttributesConstRef<FVector3f> Positions = MD->GetVertexPositions();
		const FStaticMeshConstAttributes ConstAttrs(*MD);
		const TPolygonGroupAttributesConstRef<FName> SlotNames = ConstAttrs.GetPolygonGroupMaterialSlotNames();

		TArray<FPolygonID> ToDelete;
		TArray<FVertexID> PolyVerts;
		for (const FPolygonID PolyId : MD->Polygons().GetElementIDs())
		{
			PolyVerts.Reset();
			MD->GetPolygonPerimeterVertices(PolyId, PolyVerts);
			if (PolyVerts.Num() == 0)
			{
				continue;
			}
			FVector Centroid = FVector::ZeroVector;
			for (const FVertexID Vid : PolyVerts)
			{
				Centroid += FVector(Positions[Vid]);
			}
			Centroid /= static_cast<double>(PolyVerts.Num());
			if (Centroid.X >= MinPt.X && Centroid.X <= MaxPt.X
				&& Centroid.Y >= MinPt.Y && Centroid.Y <= MaxPt.Y
				&& Centroid.Z >= MinPt.Z && Centroid.Z <= MaxPt.Z)
			{
				if (!OutFirstPrunedMaterial && Lod == 0)
				{
					const FPolygonGroupID GroupId = MD->GetPolygonPolygonGroup(PolyId);
					const FName SlotName = SlotNames.IsValid() ? SlotNames[GroupId] : NAME_None;
					const int32 MatIdx = SlotName != NAME_None ? Copy->GetMaterialIndexFromImportedMaterialSlotName(SlotName) : INDEX_NONE;
					if (MatIdx != INDEX_NONE)
					{
						OutFirstPrunedMaterial = Copy->GetMaterial(MatIdx);
					}
				}
				ToDelete.Add(PolyId);
			}
		}

		if (ToDelete.Num() > 0)
		{
			MD->DeletePolygons(ToDelete);
			OutRemovedPolygons += ToDelete.Num();
			Copy->CommitMeshDescription(Lod);
		}
	}

	Copy->Build(false);
	Copy->PostEditChange();
	FAssetRegistryModule::AssetCreated(Copy);
	Pkg->MarkPackageDirty();

	const FString FilePath = FPackageName::LongPackageNameToFilename(PackageName, FPackageName::GetAssetPackageExtension());
	FSavePackageArgs SaveArgs;
	SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
	UPackage::SavePackage(Pkg, Copy, *FilePath, SaveArgs);
	return Copy;
}
#endif

// ---------------------------------------------------------------------------------------------------- Job Terminal
AAshfallJobTerminal::AAshfallJobTerminal()
{
	RangeMetres = 2.8f;
	Prompt = TEXT("E · Job Terminal");
	Tags.Add(TEXT("interact.jobTerminal"));
}

FText AAshfallJobTerminal::GetInteractionPrompt() const
{
	const UAshfallSessionSubsystem* S = Session();
	const FAshfallJobBoardModel* Jobs = S && S->GetCore().IsReady() ? S->GetCore().Jobs() : nullptr;
	const FString Label = TerminalLabel.IsEmpty() ? FString(TEXT("Job Terminal")) : TerminalLabel;
	if (Jobs && S && Jobs->AnyReadyToTurnIn(S->GetCore().Shop()))
	{
		return FText::FromString(FString::Printf(TEXT("E · %s (Turn-In Ready)"), *Label));
	}
	return FText::FromString(FString::Printf(TEXT("E · %s"), *Label));
}

void AAshfallJobTerminal::Interact(AAshfallCharacter* Instigator)
{
	UAshfallSessionSubsystem* S = Session();
	if (!S || !S->GetCore().IsReady()) return;
	if (S->IsModalOpen()) return;
	UAshfallStations* Stations = UAshfallStations::Get(this);
	if (!Stations || !Stations->OpenJobTerminal(TerminalId, TerminalLabel))
	{
		S->GetCore().Notify(TEXT("The Job Terminal screen is unresponsive."), TerminalLabel);
		Cue(EAshfallCue::Unavailable);
		return;
	}
	Cue(EAshfallCue::LatticeOpen);
}

// ---------------------------------------------------------------------------------------------------- Job Objective Pickup
AAshfallJobObjectivePickup::AAshfallJobObjectivePickup()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.05f;
	RangeMetres = 2.4f;
	Prompt = TEXT("E · Recover contract part");
	Tags.Add(TEXT("interact.jobPickup"));

	Box = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Box"));
	Box->SetupAttachment(RootComponent);
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));

	CoreGlow = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CoreGlow"));
	CoreGlow->SetupAttachment(RootComponent);
	CoreGlow->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	CoreGlow->SetCastShadow(false);
	CoreGlow->SetRelativeLocation(FVector(0.0, 0.0, 32.0));
	CoreGlow->SetRelativeScale3D(FVector(0.14));

	Pool = CreateDefaultSubobject<UPointLightComponent>(TEXT("Pool"));
	Pool->SetupAttachment(RootComponent);
	Pool->SetRelativeLocation(FVector(0.0, 0.0, 44.0));
	Pool->SetCastShadows(false);
	Pool->SetIntensityUnits(ELightUnits::Candelas);
	Pool->SetLightColor(FLinearColor(1.0f, 0.65f, 0.15f));
	Pool->SetIntensity(26.f);
	Pool->SetAttenuationRadius(150.f);
}

FText AAshfallJobObjectivePickup::GetInteractionPrompt() const
{
	const FString What = ItemDisplayName.IsEmpty() ? FString(TEXT("contract part")) : ItemDisplayName;
	return FText::FromString(FString::Printf(TEXT("E · Recover %s"), *What));
}

void AAshfallJobObjectivePickup::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Box->GetStaticMesh())
	{
		FAshfallCombatAssets::Warm();
		UStaticMesh* M = FAshfallCombatAssets::Static(TEXT("/Game/Ashfall/Ported/Combat/Props/SM_SalvageCache"));
		if (FAshfallCombatAssets::StaticReady(M) && AAshfallCombatFx::Ready())
		{
			Box->SetStaticMesh(M);
			CoreGlow->SetStaticMesh(AAshfallCombatFx::SphereMesh());
			GlowMid = AAshfallCombatFx::MakeGlow(this, FLinearColor(4.5f, 2.0f, 0.25f), 1.f);
			if (GlowMid) CoreGlow->SetMaterial(0, GlowMid);
		}
	}
	if (GlowMid && GetWorld())
	{
		const float Pulse = 1.f + 0.35f * FMath::Sin(float(GetWorld()->GetTimeSeconds()) * 3.5f);
		AAshfallCombatFx::SetGlow(GlowMid, FLinearColor(4.5f, 2.0f, 0.25f) * Pulse, 1.f);
	}
}

void AAshfallJobObjectivePickup::Interact(AAshfallCharacter* Instigator)
{
	UAshfallSessionSubsystem* S = Session();
	if (!S || !S->GetCore().IsReady() || ItemId.IsNone()) return;
	FAshfallSessionCore& Core = S->GetCore();
	const FString What = ItemDisplayName.IsEmpty() ? ItemId.ToString() : ItemDisplayName;
	if (Core.Shop().Room(ItemId) < 1)
	{
		Core.Notify(FString::Printf(TEXT("Your pack has no room for %s."), *What), TEXT("Field Pack"));
		Cue(EAshfallCue::Unavailable);
		return;
	}
	FString Msg;
	if (!Core.Shop().Grant(ItemId, 1, 0, Msg))
	{
		Core.Notify(Msg.IsEmpty() ? FString(TEXT("Cannot pick up contract part right now.")) : Msg, TEXT("Field Pack"));
		Cue(EAshfallCue::Unavailable);
		return;
	}
	if (Core.Jobs())
	{
		Core.Jobs()->MarkPickupCollected(JobId);
	}
	Core.RebuildJournal();
	Core.MarkDirty();
	Cue(EAshfallCue::Trade);
	Core.Notify(FString::Printf(TEXT("Recovered %s. Return to any Ward Job Terminal to claim your payout."), *What), TEXT("Job Terminal"));
	Destroy();
}
