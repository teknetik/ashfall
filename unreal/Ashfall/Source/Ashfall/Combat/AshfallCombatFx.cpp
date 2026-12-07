#include "Combat/AshfallCombatFx.h"

#include "Combat/AshfallCombatData.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Effects/AshfallNiagaraTools.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "UI/AshfallSettings.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallCombatFx)

int32 AAshfallCombatFx::Spawned = 0;
int32 AAshfallCombatFx::TracersShown = 0;
int32 AAshfallCombatFx::FlashesShown = 0;
int32 AAshfallCombatFx::SparksShown = 0;
int32 AAshfallCombatFx::NiagaraShown = 0;

namespace AshfallCombatFxLocal
{
	constexpr int32 MaxPool = 96;

	TArray<TWeakObjectPtr<AAshfallCombatFx>>& Pool()
	{
		static TArray<TWeakObjectPtr<AAshfallCombatFx>> List;
		return List;
	}

}

AAshfallCombatFx::AAshfallCombatFx()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	Shape = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Shape"));
	RootComponent = Shape;
	Shape->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Shape->SetCastShadow(false);
	Shape->SetMobility(EComponentMobility::Movable);
	Shape->bReceivesDecals = false;
	Shape->SetVisibility(false);
	Niagara = CreateDefaultSubobject<UNiagaraComponent>(TEXT("Niagara"));
	Niagara->SetupAttachment(Shape);
	Niagara->SetAutoActivate(false);
	Niagara->SetAutoDestroy(false);
	Niagara->SetCastShadow(false);
	Niagara->bReceivesDecals = false;
	Niagara->SetVisibility(false);
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Shape);
	Light->SetCastShadows(false);
	Light->SetVisibility(false);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	SetActorHiddenInGame(true);
}

bool AAshfallCombatFx::Ready()
{
	if (!FAshfallCombatAssets::IsWarm()) return false;
	return FAshfallCombatAssets::StaticReady(SphereMesh()) && FAshfallCombatAssets::StaticReady(CylinderMesh()) && FAshfallCombatAssets::MaterialReady(AdditiveMaterial())
		&& AdditiveMaterial() != nullptr;
}

UStaticMesh* AAshfallCombatFx::SphereMesh() { return FAshfallCombatAssets::Static(TEXT("/Engine/BasicShapes/Sphere.Sphere")); }
UStaticMesh* AAshfallCombatFx::CylinderMesh() { return FAshfallCombatAssets::Static(TEXT("/Engine/BasicShapes/Cylinder.Cylinder")); }
UMaterialInterface* AAshfallCombatFx::AdditiveMaterial()
{
	return FAshfallCombatAssets::Material(TEXT("/Game/Ashfall/Ported/Combat/FX/M_CombatFX_Additive"));
}

UNiagaraSystem* AAshfallCombatFx::MuzzleSystem()
{
	static TWeakObjectPtr<UNiagaraSystem> Cached;
	if (!Cached.IsValid()) Cached = AshfallNiagara::LoadSystem(AshfallNiagara::CombatMuzzlePath);
	return Cached.Get();
}

UNiagaraSystem* AAshfallCombatFx::ImpactSystem()
{
	static TWeakObjectPtr<UNiagaraSystem> Cached;
	if (!Cached.IsValid()) Cached = AshfallNiagara::LoadSystem(AshfallNiagara::CombatImpactPath);
	return Cached.Get();
}

UNiagaraSystem* AAshfallCombatFx::BoltRibbonSystem()
{
	static TWeakObjectPtr<UNiagaraSystem> Cached;
	if (!Cached.IsValid()) Cached = AshfallNiagara::LoadSystem(AshfallNiagara::BoltRibbonPath);
	return Cached.Get();
}

UMaterialInstanceDynamic* AAshfallCombatFx::MakeGlow(UObject* Outer, const FLinearColor& Colour, float Intensity)
{
	UMaterialInterface* Base = AdditiveMaterial();
	if (!Base || !Ready()) return nullptr;
	UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(Base, Outer);
	SetGlow(Mid, Colour, Intensity);
	return Mid;
}

void AAshfallCombatFx::SetGlow(UMaterialInstanceDynamic* Mid, const FLinearColor& Colour, float Intensity)
{
	if (!Mid) return;
	Mid->SetVectorParameterValue(TEXT("Color"), FLinearColor(Colour.R, Colour.G, Colour.B, 1.f));
	Mid->SetScalarParameterValue(TEXT("Intensity"), Intensity);
}

AAshfallCombatFx* AAshfallCombatFx::Acquire(UWorld* World)
{
	if (!World || !Ready()) return nullptr;
	TArray<TWeakObjectPtr<AAshfallCombatFx>>& Pool = AshfallCombatFxLocal::Pool();
	Pool.RemoveAll([](const TWeakObjectPtr<AAshfallCombatFx>& W) { return !W.IsValid(); });
	AAshfallCombatFx* Oldest = nullptr;
	int32 InWorld = 0;
	for (const TWeakObjectPtr<AAshfallCombatFx>& W : Pool)
	{
		AAshfallCombatFx* Fx = W.Get();
		if (Fx->GetWorld() != World) continue;
		++InWorld;
		if (!Fx->bBusy) return Fx;
		if (!Oldest || Fx->Age / FMath::Max(.01f, Fx->Life) > Oldest->Age / FMath::Max(.01f, Oldest->Life)) Oldest = Fx;
	}
	if (InWorld >= AshfallCombatFxLocal::MaxPool && Oldest) { Oldest->Finish(); return Oldest; }
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	AAshfallCombatFx* Fx = World->SpawnActor<AAshfallCombatFx>(AAshfallCombatFx::StaticClass(), FTransform::Identity, Params);
	if (Fx) Pool.Add(Fx);
	return Fx;
}

void AAshfallCombatFx::Start(float Seconds, const FLinearColor& InColour, float Intensity)
{
	Age = 0.f;
	Life = FMath::Max(.01f, Seconds);
	Colour = InColour;
	PeakIntensity = Intensity;
	bBusy = true;
	if (Niagara)
	{
		Niagara->DeactivateImmediate();
		Niagara->SetVisibility(false);
	}
	if (!Glow) Glow = MakeGlow(this, Colour, Intensity);
	else SetGlow(Glow, Colour, Intensity);
	if (Glow) Shape->SetMaterial(0, Glow);
	Shape->SetVisibility(true);
	StartScale = GetActorScale3D();
	SetActorHiddenInGame(false);
	SetActorTickEnabled(true);
	++Spawned;
}

void AAshfallCombatFx::StartNiagara(UNiagaraSystem* System, float Seconds, const FLinearColor& InColour, float Intensity, float SizeCm, const FVector& EndPoint)
{
	Age = 0.f;
	Life = FMath::Max(.01f, Seconds);
	Colour = InColour;
	PeakIntensity = Intensity;
	bBusy = true;
	Shape->SetVisibility(false);
	StartScale = GetActorScale3D();
	if (Niagara && System)
	{
		if (Niagara->GetAsset() != System) Niagara->SetAsset(System);
		Niagara->SetVariableLinearColor(AshfallNiagara::ParamColor, FLinearColor(InColour.R, InColour.G, InColour.B, 1.f));
		Niagara->SetVariableFloat(AshfallNiagara::ParamSize, FMath::Max(0.5f, SizeCm));
		Niagara->SetVariableVec3(AshfallNiagara::ParamEndPoint, EndPoint);
		const AshfallNiagara::EEmitterRole Role = (System == ImpactSystem())
			? AshfallNiagara::EEmitterRole::CombatImpact
			: AshfallNiagara::EEmitterRole::AmbientDust;
		AshfallNiagara::ApplyLiveWeather(Niagara, GetWorld(), Intensity, Role);
		Niagara->SetVisibility(true);
		Niagara->Activate(true);
		++NiagaraShown;
	}
	SetActorHiddenInGame(false);
	SetActorTickEnabled(true);
	++Spawned;
}

void AAshfallCombatFx::Finish()
{
	bBusy = false;
	Velocity = FVector::ZeroVector;
	bGravity = false;
	PeakLight = 0.f;
	if (Niagara)
	{
		Niagara->DeactivateImmediate();
		Niagara->SetVisibility(false);
	}
	Shape->SetVisibility(false);
	Light->SetVisibility(false);
	SetActorHiddenInGame(true);
	SetActorTickEnabled(false);
}

void AAshfallCombatFx::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bBusy) return;
	Age += DeltaSeconds;
	if (Age >= Life) { Finish(); return; }
	const float K = 1.f - Age / Life;
	if (Shape && Shape->IsVisible()) SetGlow(Glow, Colour, PeakIntensity * K);
	if (Niagara && Niagara->IsVisible())
	{
		Niagara->SetVariableFloat(AshfallNiagara::ParamIntensity, PeakIntensity * K);
	}
	if (PeakLight > 0.f) Light->SetIntensity(PeakLight * K);
	if (!Velocity.IsNearlyZero())
	{
		if (bGravity) Velocity.Z -= 980.f * DeltaSeconds;
		SetActorLocation(GetActorLocation() + Velocity * DeltaSeconds);
		SetActorScale3D(StartScale * FMath::Max(.2f, K));
	}
}

void AAshfallCombatFx::Tracer(UWorld* World, const FVector& From, const FVector& To, const FLinearColor& InColour, float WidthCm, float Seconds)
{
	const FVector D = To - From;
	const double Len = D.Size();
	if (Len < 1.0) return;
	AAshfallCombatFx* Fx = Acquire(World);
	if (!Fx) return;
	if (UNiagaraSystem* Sys = BoltRibbonSystem())
	{
		const FRotator R = FRotationMatrix::MakeFromX(D / Len).Rotator();
		Fx->SetActorTransform(FTransform(R, From, FVector::OneVector));
		Fx->StartNiagara(Sys, Seconds, InColour, FMath::Clamp(float(Len) / 800.f, 0.6f, 2.5f), WidthCm, D);
	}
	else
	{
		Fx->Shape->SetStaticMesh(CylinderMesh());
		const FRotator R = FRotationMatrix::MakeFromZ(D / Len).Rotator();
		Fx->SetActorTransform(FTransform(R, (From + To) * .5, FVector(WidthCm / 100.0, WidthCm / 100.0, Len / 100.0)));
		Fx->Start(Seconds, InColour, 1.f);
	}
	++TracersShown;
}

void AAshfallCombatFx::Flash(UWorld* World, const FVector& At, const FLinearColor& InColour, float SizeCm, float Seconds, float LightIntensity, float LightRadiusCm)
{
	AAshfallCombatFx* Fx = Acquire(World);
	if (!Fx) return;
	if (UNiagaraSystem* Sys = MuzzleSystem())
	{
		Fx->SetActorTransform(FTransform(FRotator::ZeroRotator, At, FVector::OneVector));
		Fx->StartNiagara(Sys, Seconds, InColour, FMath::Clamp(SizeCm / 12.f, 0.5f, 3.f), SizeCm, FVector::ZeroVector);
	}
	else
	{
		Fx->Shape->SetStaticMesh(SphereMesh());
		Fx->SetActorTransform(FTransform(FRotator::ZeroRotator, At, FVector(SizeCm / 100.0)));
		Fx->Start(Seconds, InColour, 1.f);
	}
	if (LightIntensity > 0.f && LightRadiusCm > 0.f)
	{
		Fx->PeakLight = LightIntensity;
		Fx->Light->SetLightColor(FLinearColor(InColour.R, InColour.G, InColour.B).GetClamped(0.f, 1.f));
		Fx->Light->SetAttenuationRadius(LightRadiusCm);
		Fx->Light->SetIntensity(LightIntensity);
		Fx->Light->SetVisibility(true);
	}
	++FlashesShown;
}

void AAshfallCombatFx::Sparks(UWorld* World, const FVector& At, const FVector& Normal, const FLinearColor& InColour, int32 Count, float SizeCm)
{
	const FVector N = Normal.IsNearlyZero() ? FVector::UpVector : Normal.GetSafeNormal();
	if (UNiagaraSystem* Sys = ImpactSystem())
	{
		AAshfallCombatFx* Fx = Acquire(World);
		if (!Fx) return;
		const FRotator R = FRotationMatrix::MakeFromZ(N).Rotator();
		Fx->SetActorTransform(FTransform(R, At + N * 2.0, FVector::OneVector));
		const float Intensity = FMath::Clamp(float(Count) / 8.f, 0.4f, 3.f) * (FAshfallSettings::Get().bReducedMotion ? 0.5f : 1.f);
		Fx->StartNiagara(Sys, 0.5f, InColour, Intensity, SizeCm, N * 100.f);
		++SparksShown;
		return;
	}
	for (int32 I = 0; I < FMath::Clamp(Count, 0, 24); ++I)
	{
		AAshfallCombatFx* Fx = Acquire(World);
		if (!Fx) return;
		Fx->Shape->SetStaticMesh(SphereMesh());
		const float S = SizeCm * FMath::FRandRange(.6f, 1.2f);
		Fx->SetActorTransform(FTransform(FRotator::ZeroRotator, At + N * 2.0, FVector(S / 100.0)));
		Fx->Start(FMath::FRandRange(.18f, .45f), InColour, 1.f);
		Fx->Velocity = (N + FMath::VRand() * .8).GetSafeNormal() * FMath::FRandRange(150.f, 420.f);
		Fx->bGravity = true;
	}
	++SparksShown;
}
