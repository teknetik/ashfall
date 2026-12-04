#include "UI/Anchor/AshfallAnchorWristRig.h"

#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Player/AshfallCharacter.h"
#include "UI/AshfallStyle.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallAnchorWristRig)

namespace AshfallAnchorWristLocal
{
	constexpr float RaiseSeconds = 0.22f;
	// Camera-space poses (+X forward, +Y right, +Z up) so the raised left wrist sits in the lower-left under SHOT-v2
	// while its emitter bar aims upward toward the tilted projection panel.
	const FVector LoweredPos(24.0, -4.0, -36.0);
	const FRotator LoweredRot(28.0, 56.0, -22.0);
	const FVector RaisedPos(42.0, 2.8, -16.8);
	const FRotator RaisedRot(10.0, 42.0, -14.0);

	UMaterialInstanceDynamic* MakeTint(UObject* Outer, const FLinearColor& Color, float EmissiveBoost = 0.f)
	{
		UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
		if (!Base) return nullptr;
		UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(Base, Outer);
		if (!Mid) return nullptr;
		Mid->SetVectorParameterValue(TEXT("Color"), FLinearColor(
			Color.R * (1.f + EmissiveBoost),
			Color.G * (1.f + EmissiveBoost),
			Color.B * (1.f + EmissiveBoost),
			1.f));
		return Mid;
	}
}

UAshfallAnchorWristRig::UAshfallAnchorWristRig()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

void UAshfallAnchorWristRig::Setup(AAshfallCharacter* InCharacter)
{
	Character = InCharacter;
}

void UAshfallAnchorWristRig::SetOpen(bool bInOpen)
{
	bWantOpen = bInOpen;
	if (bWantOpen)
	{
		EnsureVisuals();
		if (AshfallStyle::ReducedMotion())
		{
			RaiseBlend = 1.f;
		}
	}
	else if (AshfallStyle::ReducedMotion())
	{
		RaiseBlend = 0.f;
		bVisible = false;
		if (WristRoot)
		{
			WristRoot->SetVisibility(false, true);
		}
	}
}

FTransform UAshfallAnchorWristRig::ComputePose(float Blend, float TimeSeconds) const
{
	const float B = FMath::Clamp(Blend, 0.f, 1.f);
	const float Ease = B * B * (3.f - 2.f * B);
	FVector Pos = FMath::Lerp(AshfallAnchorWristLocal::LoweredPos, AshfallAnchorWristLocal::RaisedPos, Ease);
	const FQuat Rot = FQuat::Slerp(
		AshfallAnchorWristLocal::LoweredRot.Quaternion(),
		AshfallAnchorWristLocal::RaisedRot.Quaternion(),
		Ease);
	if (B > 0.05f && !AshfallStyle::ReducedMotion())
	{
		Pos.Z += FMath::Sin(TimeSeconds * 1.6f) * 0.22f * Ease;
		Pos.Y += FMath::Cos(TimeSeconds * 1.15f) * 0.14f * Ease;
	}
	return FTransform(Rot, Pos, FVector::OneVector);
}

FTransform UAshfallAnchorWristRig::DeviceRelativeTransform()
{
	// Interchange imports glTF meshes in cm (~11.7 x 12.2 x 13.3 cm). Align the strap cradle along the forearm
	// with the angled projector lens facing upper-right toward the holographic canvas.
	return FTransform(FRotator(0.0, -90.0, 0.0), FVector(0.0, 0.0, 0.0), FVector(0.95));
}

FVector UAshfallAnchorWristRig::EmitterRelativeLocation()
{
	return FVector(2.8, 0.2, 2.1);
}

bool UAshfallAnchorWristRig::ProjectEmitterToViewport(const APlayerController* PC, FVector2f& OutViewportPx) const
{
	if (!PC || !bVisible || RaiseBlend < 0.15f || !EmitterAnchor)
	{
		return false;
	}
	FVector2D ScreenPos = FVector2D::ZeroVector;
	if (!PC->ProjectWorldLocationToScreen(EmitterAnchor->GetComponentLocation(), ScreenPos, true))
	{
		return false;
	}
	OutViewportPx = FVector2f(float(ScreenPos.X), float(ScreenPos.Y));
	return FMath::IsFinite(OutViewportPx.X) && FMath::IsFinite(OutViewportPx.Y);
}

void UAshfallAnchorWristRig::EndPlay(const EEndPlayReason::Type Reason)
{
	DestroyVisuals();
	Super::EndPlay(Reason);
}

void UAshfallAnchorWristRig::DestroyVisuals()
{
	if (EmitterLight) EmitterLight->DestroyComponent();
	if (EmitterAnchor) EmitterAnchor->DestroyComponent();
	if (EmitterStripMesh) EmitterStripMesh->DestroyComponent();
	if (DeviceMesh) DeviceMesh->DestroyComponent();
	if (GloveMesh) GloveMesh->DestroyComponent();
	if (ForearmMesh) ForearmMesh->DestroyComponent();
	if (WristRoot) WristRoot->DestroyComponent();
	EmitterLight = nullptr;
	EmitterAnchor = nullptr;
	EmitterStripMesh = nullptr;
	DeviceMesh = nullptr;
	GloveMesh = nullptr;
	ForearmMesh = nullptr;
	WristRoot = nullptr;
	bDeviceMeshLoaded = false;
	bVisible = false;
}

void UAshfallAnchorWristRig::EnsureVisuals()
{
	if (WristRoot) return;
	AAshfallCharacter* Ch = Character.Get();
	UCameraComponent* Cam = Ch ? Ch->GetFollowCamera() : nullptr;
	if (!Ch || !Cam) return;

	WristRoot = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
	WristRoot->SetupAttachment(Cam);
	WristRoot->SetRelativeTransform(ComputePose(RaiseBlend, 0.f));
	WristRoot->SetVisibility(false, true);
	WristRoot->RegisterComponent();

	UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	UStaticMesh* Sph = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UStaticMesh* Box = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));

	auto MakeLimb = [&](UStaticMesh* MeshAsset, const FTransform& Rel, const FLinearColor& Tint, float Glow) -> UStaticMeshComponent*
	{
		UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(Ch, NAME_None, RF_Transient);
		Comp->SetupAttachment(WristRoot);
		Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Comp->SetGenerateOverlapEvents(false);
		Comp->SetCastShadow(false);
		Comp->bCastDynamicShadow = false;
		if (MeshAsset) Comp->SetStaticMesh(MeshAsset);
		Comp->SetRelativeTransform(Rel);
		if (UMaterialInstanceDynamic* Mat = AshfallAnchorWristLocal::MakeTint(Comp, Tint, Glow))
		{
			Comp->SetMaterial(0, Mat);
		}
		Comp->RegisterComponent();
		return Comp;
	};

	// Tapered dark linear-tinted forearm sleeve extending cleanly behind the wrist housing cuff.
	if (Cyl)
	{
		ForearmMesh = MakeLimb(Cyl, FTransform(FRotator(90.0, 0.0, 0.0), FVector(-13.5, 0.0, -3.8), FVector(0.068, 0.064, 0.22)), FLinearColor(0.014f, 0.018f, 0.016f), 0.f);
	}
	// Contoured dark glove palm tucked inside the front strap of the Anchor housing (no protruding box corners).
	if (Sph)
	{
		GloveMesh = MakeLimb(Sph, FTransform(FRotator(0.0, 0.0, 0.0), FVector(4.8, 0.0, -3.4), FVector(0.088, 0.064, 0.042)), FLinearColor(0.018f, 0.020f, 0.022f), 0.f);
	}

	// Ported SM_AnchorDevice static mesh with its cradle, amber status lamp, webbing strap and emitter bar.
	UStaticMesh* AnchorSm = LoadObject<UStaticMesh>(nullptr, DeviceAssetPath());
	if (!AnchorSm)
	{
		AnchorSm = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Ashfall/Ported/Anchor/SM_AnchorDevice.SM_AnchorDevice"));
	}
	DeviceMesh = NewObject<UStaticMeshComponent>(Ch, NAME_None, RF_Transient);
	DeviceMesh->SetupAttachment(WristRoot);
	DeviceMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	DeviceMesh->SetGenerateOverlapEvents(false);
	DeviceMesh->SetCastShadow(false);
	DeviceMesh->bCastDynamicShadow = false;
	if (AnchorSm)
	{
		DeviceMesh->SetStaticMesh(AnchorSm);
		bDeviceMeshLoaded = true;
	}
	DeviceMesh->SetRelativeTransform(DeviceRelativeTransform());
	DeviceMesh->RegisterComponent();

	// Glowing cyan emitter lens strip anchored on top of the housing so the projection beam origin always reads brightly.
	if (Box)
	{
		EmitterStripMesh = MakeLimb(
			Box,
			FTransform(FRotator(-12.0, 0.0, 0.0), EmitterRelativeLocation() - FVector(0.2, 0.0, 0.3), FVector(0.048, 0.016, 0.010)),
			FLinearColor(0.08f, 0.90f, 1.0f),
			3.2f);
	}

	EmitterAnchor = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
	EmitterAnchor->SetupAttachment(WristRoot);
	EmitterAnchor->SetRelativeLocation(EmitterRelativeLocation());
	EmitterAnchor->RegisterComponent();

	EmitterLight = NewObject<UPointLightComponent>(Ch, NAME_None, RF_Transient);
	EmitterLight->SetupAttachment(EmitterAnchor);
	EmitterLight->SetRelativeLocation(FVector(0.0, 0.0, 3.0));
	EmitterLight->SetLightColor(FLinearColor(0.16f, 0.88f, 1.0f));
	EmitterLight->SetIntensity(0.f);
	EmitterLight->SetAttenuationRadius(45.f);
	EmitterLight->SetCastShadows(false);
	EmitterLight->RegisterComponent();

	WristRoot->SetVisibility(bVisible, true);
}

void UAshfallAnchorWristRig::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (bWantOpen && !WristRoot)
	{
		EnsureVisuals();
	}
	if (!WristRoot)
	{
		bVisible = false;
		return;
	}
	if (DeltaTime > 1e-6f)
	{
		const float Rate = AshfallStyle::ReducedMotion() ? 100.f : (1.f / AshfallAnchorWristLocal::RaiseSeconds);
		RaiseBlend = FMath::FInterpConstantTo(RaiseBlend, bWantOpen ? 1.f : 0.f, DeltaTime, Rate);
	}
	const bool bShow = RaiseBlend > 0.01f;
	if (bVisible != bShow)
	{
		bVisible = bShow;
		WristRoot->SetVisibility(bVisible, true);
	}
	if (!bVisible)
	{
		return;
	}
	const float TimeNow = GetWorld() ? float(GetWorld()->GetTimeSeconds()) : 0.f;
	WristRoot->SetRelativeTransform(ComputePose(RaiseBlend, TimeNow));
	if (EmitterLight)
	{
		const float Flicker = AshfallStyle::ReducedMotion() ? 1.f : (0.94f + 0.06f * FMath::Sin(TimeNow * 9.5f));
		EmitterLight->SetIntensity(75.f * RaiseBlend * Flicker);
	}
}
