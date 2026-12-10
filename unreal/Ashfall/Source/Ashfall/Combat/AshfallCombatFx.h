// Combat presentation from engine basic shapes and the two combat FX masters (M_CombatFX_Additive: Color, Intensity):
// shot tracers, muzzle flashes, impact sparks and hit flashes. Stand-ins for Unity's LineRenderer tracer, MuzzleFlash
// card, light and ParticleSystem bursts (Unity CombatFx / FxBurst / MuzzleFlash). Pooled transient actors; no Niagara.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AshfallCombatFx.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UNiagaraComponent;
class UNiagaraSystem;
class UStaticMesh;

UCLASS(Transient, NotPlaceable)
class ASHFALL_API AAshfallCombatFx : public AActor
{
	GENERATED_BODY()

public:
	AAshfallCombatFx();

	/** Unreal space (cm). Shapes: a stretched cylinder from A to B. */
	static void Tracer(UWorld* World, const FVector& From, const FVector& To, const FLinearColor& Colour, float WidthCm, float Seconds);
	/** A glowing sphere (and optionally a short point light) at a point. */
	static void Flash(UWorld* World, const FVector& At, const FLinearColor& Colour, float SizeCm, float Seconds, float LightIntensity = 0.f, float LightRadiusCm = 0.f);
	/** Small sparks thrown off a surface (Normal: Unreal direction). */
	static void Sparks(UWorld* World, const FVector& At, const FVector& Normal, const FLinearColor& Colour, int32 Count, float SizeCm = 3.f);
	/** Layered Lattice nano beam/pulse/magic burst from wrist emitter to target. */
	static void NanoPulse(UWorld* World, const FVector& From, const FVector& To, const FLinearColor& Colour, float DurationSeconds = 0.28f);
	/** Expanding glowing ground/aura ring for AoE or self-cast Lattice nanos. */
	static void NanoRingWave(UWorld* World, const FVector& Center, const FLinearColor& Colour, float MaxRadiusCm, float DurationSeconds = 0.32f);
	/** FX started since load (QA). */
	static int32 Spawned;
	static int32 TracersShown;
	static int32 FlashesShown;
	static int32 SparksShown;
	static int32 NiagaraShown;

	/** Shared assets (engine basic shapes, additive combat FX master, and Niagara combat systems). */
	/** The shapes and the additive master are loaded and compiled (FAshfallCombatAssets); nothing is drawn before. */
	static bool Ready();
	static UStaticMesh* SphereMesh();
	static UStaticMesh* CylinderMesh();
	static UStaticMesh* CubeMesh();
	static UMaterialInterface* AdditiveMaterial();
	static UMaterialInterface* SnareGridMaterial();
	static UNiagaraSystem* MuzzleSystem();
	static UNiagaraSystem* ImpactSystem();
	static UNiagaraSystem* BoltRibbonSystem();
	/** A dynamic instance of the additive master with Color/Intensity set (Color.a ignored). */
	static UMaterialInstanceDynamic* MakeGlow(UObject* Outer, const FLinearColor& Colour, float Intensity);
	/** Sets Color/Intensity on a glow instance. */
	static void SetGlow(UMaterialInstanceDynamic* Mid, const FLinearColor& Colour, float Intensity);

	virtual void Tick(float DeltaSeconds) override;

private:
	static AAshfallCombatFx* Acquire(UWorld* World);
	void Start(float Seconds, const FLinearColor& Colour, float Intensity);
	void StartNiagara(UNiagaraSystem* System, float Seconds, const FLinearColor& InColour, float Intensity, float SizeCm, const FVector& EndPoint);
	void Finish();

	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Shape;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UNiagaraComponent> Niagara;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Light;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Glow;
	float Age = 0.f, Life = .1f, PeakIntensity = 1.f, PeakLight = 0.f;
	FLinearColor Colour = FLinearColor::White;
	FVector Velocity = FVector::ZeroVector;
	FVector StartScale = FVector::OneVector;
	float RingStartRadiusCm = 35.f;
	float RingEndRadiusCm = 160.f;
	bool bGravity = false;
	bool bPulseTravel = false;
	bool bRingExpand = false;
	bool bBusy = false;
};
