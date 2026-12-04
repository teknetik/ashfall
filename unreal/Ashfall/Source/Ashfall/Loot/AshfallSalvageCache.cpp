#include "Loot/AshfallSalvageCache.h"

#include "Combat/AshfallCombatData.h"
#include "Combat/AshfallCombatFx.h"
#include "Core/AshfallUnitySpace.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Loot/AshfallLootDrops.h"
#include "UI/AshfallSettings.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallSalvageCache)

int32 AAshfallSalvageCache::Collected = 0;

namespace AshfallSalvageCacheLocal
{
	TArray<TWeakObjectPtr<AAshfallSalvageCache>>& Registry()
	{
		static TArray<TWeakObjectPtr<AAshfallSalvageCache>> List;
		return List;
	}
	// SalvageCache glow by rarity (HDR core), light intensity (Unity units, scaled) and range (m)
	const FLinearColor Common(.8f, .72f, .58f), Uncommon(.3f, 1.35f, 1.45f), Rare(5.f, 2.f, .15f);
}

AAshfallSalvageCache::AAshfallSalvageCache()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = .05f;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Box = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Box"));
	Box->SetupAttachment(RootComponent);
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));
	CoreGlow = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Core"));
	CoreGlow->SetupAttachment(RootComponent);
	CoreGlow->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	CoreGlow->SetCastShadow(false);
	CoreGlow->SetRelativeLocation(FVector(0, 0, 30));
	CoreGlow->SetRelativeScale3D(FVector(.12));
	Pool = CreateDefaultSubobject<UPointLightComponent>(TEXT("Pool"));
	Pool->SetupAttachment(RootComponent);
	Pool->SetRelativeLocation(FVector(0, 0, 40));
	Pool->SetCastShadows(false);
	Pool->SetIntensityUnits(ELightUnits::Candelas);
	Tags.Add(TEXT("ashfall.combat.cache"));
}

void AAshfallSalvageCache::BeginPlay()
{
	Super::BeginPlay();
	AshfallSalvageCacheLocal::Registry().Add(this);
	SpawnedAtValue = float(GetWorld()->GetTimeSeconds());
}

void AAshfallSalvageCache::EndPlay(const EEndPlayReason::Type Reason)
{
	AshfallSalvageCacheLocal::Registry().RemoveAll([this](const TWeakObjectPtr<AAshfallSalvageCache>& W) { return !W.IsValid() || W.Get() == this; });
	Super::EndPlay(Reason);
}

TArray<AAshfallSalvageCache*> AAshfallSalvageCache::ActiveIn(const UWorld* World)
{
	TArray<AAshfallSalvageCache*> Out;
	for (const TWeakObjectPtr<AAshfallSalvageCache>& W : AshfallSalvageCacheLocal::Registry())
	{
		if (W.IsValid() && W->GetWorld() == World && !W->IsActorBeingDestroyed()) Out.Add(W.Get());
	}
	return Out;
}

FVector AAshfallSalvageCache::PositionUnity() const { return FAshfallUnitySpace::PositionToUnity(GetActorLocation()); }

void AAshfallSalvageCache::Fill(const TArray<FAshfallItemStack>& Items, const FString& InSource, float LifetimeSeconds, bool bInNeverExpires)
{
	ContentsPtr = MakeUnique<FAshfallSalvageContents>(Items);
	SourceName = InSource;
	Lifetime = FMath::Max(30.f, LifetimeSeconds);
	bNeverExpires = bInNeverExpires;
	SpawnedAtValue = GetWorld() ? float(GetWorld()->GetTimeSeconds()) : 0.f;
	Refresh();
}

FLinearColor AAshfallSalvageCache::GlowColour() const
{
	using namespace AshfallSalvageCacheLocal;
	return RarityValue == EAshfallItemRarity::Rare ? Rare : RarityValue == EAshfallItemRarity::Uncommon ? Uncommon : Common;
}

void AAshfallSalvageCache::Refresh()
{
	if (!ContentsPtr) return;
	const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	RarityValue = Session ? ContentsPtr->BestRarity(Session->GetShop()) : EAshfallItemRarity::Common;
	const FLinearColor G = GlowColour();
	const float Peak = FMath::Max3(G.R, G.G, FMath::Max(G.B, .001f));
	Pool->SetLightColor(FLinearColor(G.R / Peak, G.G / Peak, G.B / Peak));
	Pool->SetAttenuationRadius(100.f * (RarityValue == EAshfallItemRarity::Rare ? 1.25f : RarityValue == EAshfallItemRarity::Uncommon ? .95f : .8f));
	ApplyGlow(1.f);
}

void AAshfallSalvageCache::ApplyGlow(float Scale)
{
	const FLinearColor G = GlowColour() * Scale;
	AAshfallCombatFx::SetGlow(GlowMid, G, 1.f);
	// Unity light intensity .15 / .3 / .55 (a soft pool); about 40 candela per Unity unit here
	const float Unity = RarityValue == EAshfallItemRarity::Rare ? .55f : RarityValue == EAshfallItemRarity::Uncommon ? .3f : .15f;
	Pool->SetIntensity(Unity * 40.f * Scale);
}

void AAshfallSalvageCache::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Now = float(GetWorld()->GetTimeSeconds());
	if (!Box->GetStaticMesh())
	{
		FAshfallCombatAssets::Warm();
		UStaticMesh* M = FAshfallCombatAssets::Static(TEXT("/Game/Ashfall/Ported/Combat/Props/SM_SalvageCache"));
		if (FAshfallCombatAssets::StaticReady(M) && AAshfallCombatFx::Ready())
		{
			Box->SetStaticMesh(M);
			CoreGlow->SetStaticMesh(AAshfallCombatFx::SphereMesh());
			GlowMid = AAshfallCombatFx::MakeGlow(this, GlowColour(), 1.f);
			if (GlowMid) CoreGlow->SetMaterial(0, GlowMid);
			ApplyGlow(1.f);
		}
	}
	if (!bNeverExpires && Now - SpawnedAtValue > Lifetime) { Despawn(); return; }
	if (RarityValue == EAshfallItemRarity::Rare && ContentsPtr && !FAshfallSettings::Get().bReducedMotion)
		ApplyGlow(1.f + .25f * FMath::Sin(Now * .6f * PI * 2.f));
}

FText AAshfallSalvageCache::GetInteractionPrompt() const
{
	const int32 N = ContentsPtr ? ContentsPtr->Stacks().Num() : 0;
	return FText::FromString(bNeverExpires ? FString::Printf(TEXT("E \u00B7 Recover dropped gear (%d)"), N) : FString::Printf(TEXT("E \u00B7 Collect salvage (%d)"), N));
}

void AAshfallSalvageCache::Interact(AAshfallCharacter* Instigator)
{
	if (!ContentsPtr) return;
	if (FAshfallLootDrops::bLootWindow && FAshfallLootDrops::OpenLootWindow && FAshfallLootDrops::OpenLootWindow(this)) return;
	TakeAll();
}

int32 AAshfallSalvageCache::TakeAll()
{
	if (!ContentsPtr) return 0;
	const FAshfallLootPickup P = FAshfallLootDrops::Collect(GetWorld(), *ContentsPtr, SourceName, PositionUnity());
	int32 Units = 0;
	for (const FAshfallItemStack& S : P.Taken) Units += S.Quantity;
	if (Units > 0) ++Collected;
	AfterTake();
	return Units;
}

int32 AAshfallSalvageCache::Take(FName ItemId, int32 Count, FString& OutReason)
{
	if (!ContentsPtr) return 0;
	const FAshfallLootPickup P = FAshfallLootDrops::Take(GetWorld(), *ContentsPtr, ItemId, Count, SourceName, PositionUnity(), OutReason);
	int32 Units = 0;
	for (const FAshfallItemStack& S : P.Taken) Units += S.Quantity;
	if (Units > 0) ++Collected;
	AfterTake();
	return Units;
}

void AAshfallSalvageCache::AfterTake()
{
	if (!ContentsPtr) return;
	if (ContentsPtr->Empty()) Despawn();
	else Refresh();
}

void AAshfallSalvageCache::Despawn()
{
	if (IsActorBeingDestroyed()) return;
	AshfallSalvageCacheLocal::Registry().RemoveAll([this](const TWeakObjectPtr<AAshfallSalvageCache>& W) { return !W.IsValid() || W.Get() == this; });
	Destroy();
}
