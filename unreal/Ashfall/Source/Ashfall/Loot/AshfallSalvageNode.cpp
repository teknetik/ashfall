#include "Loot/AshfallSalvageNode.h"

#include "Combat/AshfallCombatData.h"
#include "Core/AshfallUnitySpace.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Loot/AshfallLootDrops.h"
#include "Player/AshfallCharacter.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallSalvageNode)

AAshfallSalvageNode* AAshfallSalvageNode::Searching = nullptr;
int32 AAshfallSalvageNode::Completed = 0;

namespace AshfallSalvageNodeLocal
{
	FString Clock(float Seconds)
	{
		const int32 S = FMath::Max(0, FMath::CeilToInt(Seconds));
		return FString::Printf(TEXT("%d:%02d"), S / 60, S % 60);
	}
}

AAshfallSalvageNode::AAshfallSalvageNode()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = .05f;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	HeapMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HeapMesh"));
	HeapMesh->SetupAttachment(RootComponent);
	HeapMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	HeapMesh->SetGenerateOverlapEvents(false);
	HeapMesh->SetCastShadow(true);
	if (UStaticMesh* CacheMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Ashfall/Ported/Combat/Props/SM_SalvageCache.SM_SalvageCache"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		HeapMesh->SetStaticMesh(CacheMesh);
		HeapMesh->SetRelativeScale3D(FVector(1.35f, 1.35f, 0.72f));
	}
	else if (UStaticMesh* CylMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		HeapMesh->SetStaticMesh(CylMesh);
		HeapMesh->SetRelativeScale3D(FVector(1.1f, 1.1f, 0.35f));
	}
	MarkerDisc = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("MarkerDisc"));
	MarkerDisc->SetupAttachment(RootComponent);
	MarkerDisc->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	MarkerDisc->SetGenerateOverlapEvents(false);
	MarkerDisc->SetCastShadow(false);
	if (UStaticMesh* RingMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		MarkerDisc->SetStaticMesh(RingMesh);
		MarkerDisc->SetRelativeLocation(FVector(0.f, 0.f, 36.f));
		MarkerDisc->SetRelativeScale3D(FVector(0.28f, 0.28f, 0.015f));
	}
	ReadyLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("ReadyLight"));
	ReadyLight->SetupAttachment(RootComponent);
	ReadyLight->SetRelativeLocation(FVector(0, 0, 60));
	ReadyLight->SetCastShadows(false);
	ReadyLight->SetIntensityUnits(ELightUnits::Candelas);
	ReadyLight->SetIntensity(12.f);
	ReadyLight->SetAttenuationRadius(180.f);
	ReadyLight->SetLightColor(FLinearColor(.35f, .85f, 1.f));
	Tags.Add(TEXT("ashfall.combat.salvage"));
}

bool AAshfallSalvageNode::LoadRecord(const TSharedPtr<FJsonObject>& Record)
{
	using FD = FAshfallCombatData;
	if (!Record.IsValid()) return false;
	UnityPath = FD::Str(Record, TEXT("path"), UnityPath);
	const TSharedPtr<FJsonObject> F = FD::Obj(Record, TEXT("fields"));
	DisplayName = FD::Str(F, TEXT("displayName"), DisplayName);
	LootTableId = FD::Str(F, TEXT("lootTableId"), LootTableId);
	SearchSeconds = FMath::Max(.1f, FD::Num(F, TEXT("searchSeconds"), SearchSeconds));
	RespawnSeconds = FMath::Max(1.f, FD::Num(F, TEXT("respawnSeconds"), RespawnSeconds));
	CancelDistance = FMath::Max(.05f, FD::Num(F, TEXT("cancelDistance"), CancelDistance));
	ReadyPrompt = FD::Str(F, TEXT("readyPrompt"), ReadyPrompt);
	SearchingPrompt = FD::Str(F, TEXT("searchingPrompt"), SearchingPrompt);
	DepletedPrompt = FD::Str(F, TEXT("depletedPrompt"), DepletedPrompt);
	ProgressLabel = FD::Str(F, TEXT("progressLabel"), ProgressLabel);
	return true;
}

void AAshfallSalvageNode::BeginPlay()
{
	Super::BeginPlay();
	if (!UnityPath.IsEmpty())
	{
		for (const TSharedPtr<FJsonValue>& V : FAshfallCombatData::Get().WorldArray(TEXT("salvageNodes")))
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			if (O.IsValid() && O->GetStringField(TEXT("path")) == UnityPath) { LoadRecord(O); break; }
		}
	}
	SearchPtr = MakeUnique<FAshfallSalvageSearch>(SearchSeconds, RespawnSeconds, CancelDistance);
	Present();
}

void AAshfallSalvageNode::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Searching == this) Searching = nullptr;
	Super::EndPlay(Reason);
}

float AAshfallSalvageNode::Now() const { return GetWorld() ? float(GetWorld()->GetTimeSeconds()) : 0.f; }

FVector AAshfallSalvageNode::PlayerUnity() const
{
	const APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0);
	const AAshfallCharacter* C = Cast<AAshfallCharacter>(Pawn);
	return C ? FAshfallUnitySpace::PositionToUnity(C->GetFeetLocation()) : FAshfallUnitySpace::PositionToUnity(GetActorLocation());
}

float AAshfallSalvageNode::Progress() const { return SearchPtr ? SearchPtr->Progress(Now()) : 0.f; }

FText AAshfallSalvageNode::GetInteractionPrompt() const
{
	if (!SearchPtr) return FText::FromString(ReadyPrompt);
	switch (SearchPtr->State())
	{
	case EAshfallSalvageNodeState::Searching: return FText::FromString(SearchingPrompt);
	case EAshfallSalvageNodeState::Ready: return FText::FromString(ReadyPrompt);
	default: return FText::FromString(DepletedPrompt.Replace(TEXT("{0}"), *AshfallSalvageNodeLocal::Clock(SearchPtr->RespawnRemaining(Now()))));
	}
}

void AAshfallSalvageNode::Interact(AAshfallCharacter* Instigator)
{
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	if (!SearchPtr || !Session || !Session->GetCore().IsReady()) return;
	if (SearchPtr->State() == EAshfallSalvageNodeState::Depleted)
	{
		Session->GetCore().Notify(FString::Printf(TEXT("This %s is picked clean. More scrap settles in about %s."), *DisplayName.ToLower(),
			*AshfallSalvageNodeLocal::Clock(SearchPtr->RespawnRemaining(Now()))), TEXT("Field Pack"));
		return;
	}
	if (Searching && Searching != this) return;
	if (SearchPtr->Begin(Now(), PlayerUnity())) { Searching = this; Present(); }
}

void AAshfallSalvageNode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!SearchPtr) return;
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	const bool bPlaying = Session && !Session->IsModalOpen();
	switch (SearchPtr->Tick(Now(), PlayerUnity(), bPlaying))
	{
	case EAshfallSalvageTick::Cancelled:
		if (Searching == this) Searching = nullptr;
		if (Session) Session->GetCore().Notify(FString::Printf(TEXT("Search interrupted. Stay close to the %s until it finishes."), *DisplayName.ToLower()), TEXT("Field Pack"));
		Present();
		break;
	case EAshfallSalvageTick::Completed:
		if (Searching == this) Searching = nullptr;
		++Completed;
		FAshfallLootDrops::SearchHeap(GetWorld(), LootTableId, FAshfallUnitySpace::PositionToUnity(GetActorLocation()), DisplayName);
		Present();
		break;
	case EAshfallSalvageTick::Respawned:
		Present();
		break;
	default: break;
	}
}

void AAshfallSalvageNode::Present()
{
	const bool bReady = SearchPtr && SearchPtr->State() == EAshfallSalvageNodeState::Ready;
	ReadyLight->SetVisibility(bReady);
	if (MarkerDisc) MarkerDisc->SetVisibility(bReady);
	if (HeapMesh) HeapMesh->SetRelativeScale3D(bReady ? FVector(1.35f, 1.35f, 0.72f) : FVector(1.25f, 1.25f, 0.52f));
}
