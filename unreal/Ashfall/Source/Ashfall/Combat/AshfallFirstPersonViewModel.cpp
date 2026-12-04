#include "Combat/AshfallFirstPersonViewModel.h"

#include "Camera/CameraComponent.h"
#include "Combat/AshfallCombatData.h"
#include "Combat/AshfallCombatFx.h"
#include "Combat/AshfallCombatRules.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallWeaponLoadout.h"
#include "Player/AshfallCharacter.h"
#include "UI/AshfallSettings.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallFirstPersonViewModel)

namespace AshfallFpViewLocal
{
	constexpr float FpScale = 0.65f;
	constexpr float DrawSeconds = 0.28f;
	constexpr float AimSeconds = 0.16f;
	constexpr float SwayAmount = 0.012f;
	constexpr float SwayRotation = 2.5f;
	constexpr float SwaySmoothing = 8.f;
	constexpr float BobAmount = 0.008f;
	constexpr float RecoilBack = 0.05f;
	constexpr float RecoilPitch = 6.f;
	constexpr float AimSwayShare = 0.8f;
	constexpr float ReducedSwayShare = 0.3f;
	constexpr float SideKickYaw = 1.6f;
	constexpr float StrafeRollDegrees = 1.6f;

	const FVector PistolHipOffset(0.14, -0.15, 0.38);
	const FVector PistolAimOffset(0.0, -0.075, 0.30);
	const FVector RifleHipOffset(0.16, -0.17, 0.44);
	const FVector RifleAimOffset(0.0, -0.09, 0.34);
	const FVector HipEuler(-1.5, -3.5, -4.0);
	const FVector AimEuler(0.0, 0.0, 0.0);
	const FVector HolsterOffset(0.05, -0.32, 0.10);
	const FVector HolsterEuler(35.0, -10.0, -20.0);

	FTransform UnityLocalToUnreal(const TSharedPtr<FJsonObject>& T)
	{
		using FD = FAshfallCombatData;
		const FVector P = FD::Vec3(T, TEXT("position"));
		const FQuat Q = FD::Quat(T, TEXT("rotation"));
		const FVector S = FD::Vec3(T, TEXT("scale"), FVector::OneVector);
		return FTransform(FAshfallUnitySpace::RotationToUnreal(Q), FAshfallUnitySpace::PositionToUnreal(P), S);
	}
}

UAshfallFirstPersonViewModel::UAshfallFirstPersonViewModel()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

void UAshfallFirstPersonViewModel::Setup(AAshfallCharacter* InCharacter, UAshfallPlayerCombat* InCombat)
{
	Character = InCharacter;
	Combat = InCombat;
}

void UAshfallFirstPersonViewModel::EndPlay(const EEndPlayReason::Type Reason)
{
	DestroyVisuals();
	Super::EndPlay(Reason);
}

FTransform UAshfallFirstPersonViewModel::CameraRelativeTransform(const FVector& OffsetUnityMetres, const FVector& EulerUnityDegrees, float Scale)
{
	// Unity camera space (+X right, +Y up, +Z forward) -> Unreal camera space (+X forward, +Y right, +Z up).
	const FVector PosCm(OffsetUnityMetres.Z * 100.0 * Scale, OffsetUnityMetres.X * 100.0 * Scale, OffsetUnityMetres.Y * 100.0 * Scale);
	const FRotator Rot(-EulerUnityDegrees.X, EulerUnityDegrees.Y, -EulerUnityDegrees.Z);
	return FTransform(Rot, PosCm, FVector(Scale));
}

bool UAshfallFirstPersonViewModel::GetMuzzleWorld(FVector& OutWorld) const
{
	const USceneComponent* M = bShowingRifle ? RifleMuzzle.Get() : PistolMuzzle.Get();
	const USceneComponent* H = bShowingRifle ? RifleHolder.Get() : PistolHolder.Get();
	if (bVisible && M && H && H->IsVisible())
	{
		OutWorld = M->GetComponentLocation();
		return true;
	}
	return false;
}

void UAshfallFirstPersonViewModel::DestroyVisuals()
{
	if (PistolHolder) PistolHolder->DestroyComponent();
	if (RifleHolder) RifleHolder->DestroyComponent();
	if (FpRig) FpRig->DestroyComponent();
	PistolHolder = nullptr;
	RifleHolder = nullptr;
	PistolMuzzle = nullptr;
	RifleMuzzle = nullptr;
	FpRig = nullptr;
}

void UAshfallFirstPersonViewModel::EnsureVisuals()
{
	if (FpRig) return;
	AAshfallCharacter* Ch = Character.Get();
	UCameraComponent* Cam = Ch ? Ch->GetFollowCamera() : nullptr;
	if (!Ch || !Cam) return;

	const TSharedPtr<FJsonObject> Ws = FAshfallCombatData::Obj(FAshfallCombatData::Get().Weapons, TEXT("weapons"));
	if (!Ws.IsValid()) return;
	FAshfallCombatAssets::Warm();
	for (const TCHAR* Key : { TEXT("ScrapPistol"), TEXT("FieldRifle") })
	{
		if (!FAshfallCombatAssets::StaticReady(FAshfallCombatAssets::Static(FAshfallCombatData::Str(FAshfallCombatData::Obj(Ws, Key), TEXT("unrealStaticMesh")))))
		{
			return;
		}
	}

	FpRig = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
	FpRig->SetupAttachment(Cam);
	FpRig->SetRelativeTransform(FTransform::Identity);
	FpRig->RegisterComponent();

	auto MakeWeapon = [&](const TCHAR* Key, TObjectPtr<USceneComponent>& OutHolder, TObjectPtr<USceneComponent>& OutMuzzle)
	{
		const TSharedPtr<FJsonObject> W = FAshfallCombatData::Obj(Ws, Key);
		OutHolder = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
		OutHolder->SetupAttachment(FpRig);
		// Converted Unity local (+Y forward, -X right, +Z up) rotated -90 yaw -> (+X forward, +Y right, +Z up) camera axes.
		OutHolder->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));
		OutHolder->SetVisibility(false);
		OutHolder->RegisterComponent();

		UStaticMeshComponent* Mesh = NewObject<UStaticMeshComponent>(Ch, NAME_None, RF_Transient);
		Mesh->SetupAttachment(OutHolder);
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mesh->SetGenerateOverlapEvents(false);
		Mesh->SetCastShadow(false);
		Mesh->bCastDynamicShadow = false;
		Mesh->SetVisibility(false);
		if (UStaticMesh* SM = FAshfallCombatAssets::Static(FAshfallCombatData::Str(W, TEXT("unrealStaticMesh"))))
		{
			Mesh->SetStaticMesh(SM);
		}
		Mesh->SetRelativeTransform(AshfallFpViewLocal::UnityLocalToUnreal(FAshfallCombatData::Obj(W, TEXT("meshLocal"))));
		Mesh->RegisterComponent();

		OutMuzzle = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
		OutMuzzle->SetupAttachment(OutHolder);
		OutMuzzle->SetRelativeTransform(AshfallFpViewLocal::UnityLocalToUnreal(FAshfallCombatData::Obj(W, TEXT("muzzleLocal"))));
		OutMuzzle->RegisterComponent();
		OutHolder->SetVisibility(false, true);
	};

	MakeWeapon(TEXT("ScrapPistol"), PistolHolder, PistolMuzzle);
	MakeWeapon(TEXT("FieldRifle"), RifleHolder, RifleMuzzle);
}

void UAshfallFirstPersonViewModel::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	AAshfallCharacter* Ch = Character.Get();
	UAshfallPlayerCombat* Pc = Combat.Get();
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(GetWorld());
	if (!Ch || !Pc || !Session) return;

	if (Pc->IsArmed() && Ch->IsFirstPerson()) EnsureVisuals();

	const bool bWant = Ch->IsFirstPerson() && Pc->IsArmed() && Pc->IsAlive() && Session->GetModal() == EAshfallModal::None;
	if (bWant) bShowingRifle = Pc->RifleActive();

	if (DeltaTime > 1e-6f)
	{
		DrawBlend = FMath::FInterpConstantTo(DrawBlend, bWant ? 1.f : 0.f, DeltaTime, 1.f / AshfallFpViewLocal::DrawSeconds);
	}
	bVisible = DrawBlend > 0.f && FpRig != nullptr;

	if (!bVisible)
	{
		bLooked = false;
		bHaveLastPos = false;
		LastShotsFired = Pc->ShotsFired;
		LastShoves = Pc->Shoves;
		LastEmpPulses = Pc->EmpPulses;
		LastOvercharges = Pc->Overcharges;
		DodgeBlend = ShoveImpulse = EmpImpulse = OverchargeSurge = StrafeRoll = 0.f;
		if (PistolHolder && PistolHolder->IsVisible()) PistolHolder->SetVisibility(false, true);
		if (RifleHolder && RifleHolder->IsVisible()) RifleHolder->SetVisibility(false, true);
		return;
	}

	const float TimeNow = GetWorld() ? float(GetWorld()->GetTimeSeconds()) : 0.f;
	const FAshfallWeaponStats WStats = Pc->Stats();

	if (LastShotsFired < 0) LastShotsFired = Pc->ShotsFired;
	else if (Pc->ShotsFired > LastShotsFired)
	{
		LastShotsFired = Pc->ShotsFired;
		LastShotTime = TimeNow;
		RecoilValue = 1.f;
		ShotSide = Pc->LastSideKick;
		ShotRecover = FAshfallWeaponHandlingRules::RecoverySeconds(WStats);
		ShotOvershoot = FAshfallWeaponHandlingRules::OvershootFraction(ShotRecover);
	}
	else if (Pc->ShotsFired < LastShotsFired) LastShotsFired = Pc->ShotsFired;

	if (LastShoves < 0) LastShoves = Pc->Shoves;
	else if (Pc->Shoves > LastShoves) { LastShoves = Pc->Shoves; ShoveImpulse = 1.f; }
	if (LastEmpPulses < 0) LastEmpPulses = Pc->EmpPulses;
	else if (Pc->EmpPulses > LastEmpPulses) { LastEmpPulses = Pc->EmpPulses; EmpImpulse = 1.f; }
	if (LastOvercharges < 0) LastOvercharges = Pc->Overcharges;
	else if (Pc->Overcharges > LastOvercharges) { LastOvercharges = Pc->Overcharges; OverchargeSurge = 1.f; }

	const bool bReduced = FAshfallSettings::Get().bReducedMotion;
	const float CurSpeed = Ch->GetGroundSpeed();

	if (DeltaTime > 1e-6f)
	{
		AimBlend = FMath::FInterpTo(AimBlend, Pc->IsAiming() ? 1.f : 0.f, DeltaTime, 2.f / AshfallFpViewLocal::AimSeconds);

		const FVector2D Look(Ch->GetViewYaw(), Ch->GetViewPitch());
		if (!bLooked) { LastLook = Look; bLooked = true; }
		const FVector2D DeltaLook(FMath::FindDeltaAngleDegrees(LastLook.X, Look.X), Look.Y - LastLook.Y);
		LastLook = Look;
		FVector2D SwayTarget = FVector2D::ZeroVector;
		if (!bReduced)
		{
			SwayTarget = (-DeltaLook * 0.08f).GetClampedToMaxSize(1.f) * (1.f - AimBlend * 0.7f);
		}
		SwayValue = FMath::Lerp(SwayValue, SwayTarget, 1.f - FMath::Exp(-AshfallFpViewLocal::SwaySmoothing * DeltaTime));

		float LateralSpeed = 0.f;
		const FVector PosUe = Ch->GetActorLocation();
		if (bHaveLastPos)
		{
			const FVector CamRight = Ch->GetFollowCamera() ? Ch->GetFollowCamera()->GetRightVector() : Ch->GetActorRightVector();
			LateralSpeed = float(FVector::DotProduct((PosUe - LastPosUnreal) / DeltaTime, CamRight) / 100.0);
		}
		LastPosUnreal = PosUe;
		bHaveLastPos = true;

		const float RunSpeedM = FMath::Max(1.f, Ch->RunSpeed / 100.f);
		const float TargetRoll = FAshfallViewModelMotion::StrafeRoll(LateralSpeed, RunSpeedM, AshfallFpViewLocal::StrafeRollDegrees, AimBlend, bReduced);
		StrafeRoll = FMath::Lerp(StrafeRoll, TargetRoll, 1.f - FMath::Exp(-10.f * DeltaTime));

		BobPhase += DeltaTime * FMath::Lerp(0.f, 9.f, FMath::Clamp(CurSpeed / 4.f, 0.f, 1.f));
		DodgeBlend = FMath::FInterpConstantTo(DodgeBlend, Pc->IsDodging() ? 1.f : 0.f, DeltaTime, 1.f / 0.09f);
		ShoveImpulse = FMath::FInterpConstantTo(ShoveImpulse, 0.f, DeltaTime, 1.f / 0.22f);
		EmpImpulse = FMath::FInterpConstantTo(EmpImpulse, 0.f, DeltaTime, 1.f / 0.28f);
		OverchargeSurge = FMath::FInterpConstantTo(OverchargeSurge, 0.f, DeltaTime, 1.f / 0.24f);
	}

	const float Bob = bReduced ? 0.f : AshfallFpViewLocal::BobAmount * FMath::Clamp(CurSpeed / 3.f, 0.f, 1.f) * (1.f - AimBlend * 0.75f);
	const FVector BobOffset(FMath::Cos(BobPhase) * Bob, FMath::Abs(FMath::Sin(BobPhase)) * -Bob, 0.f);

	FVector VerbOffset = FVector::ZeroVector;
	FVector VerbEuler = FVector::ZeroVector;
	FAshfallViewModelMotion::VerbPose(DodgeBlend, ShoveImpulse, EmpImpulse, OverchargeSurge, Pc->IsOvercharged(),
		TimeNow, AimBlend, bReduced, VerbOffset, VerbEuler);

	const float ReturnSec = 0.13f * FMath::Max(0.25f, ShotRecover / FAshfallWeaponHandlingRules::DefaultRecoverySeconds);
	RecoilValue = FMath::FInterpConstantTo(RecoilValue, 0.f, DeltaTime, 1.f / ReturnSec);
	float RecoilEase = RecoilValue * RecoilValue * (3.f - 2.f * RecoilValue);
	const float SinceShot = TimeNow - LastShotTime;
	if (RecoilValue <= 0.f && ShotOvershoot > 0.f && SinceShot < ReturnSec * 1.8f)
	{
		RecoilEase = -ShotOvershoot * FMath::Sin(PI * FMath::Clamp((SinceShot - ReturnSec) / (ReturnSec * 0.8f), 0.f, 1.f));
	}

	const FVector2D HoldSway = FAshfallWeaponFeel::Sway(TimeNow,
		WStats.Sway * (bReduced ? AshfallFpViewLocal::ReducedSwayShare : 1.f) * FMath::Lerp(1.f, AshfallFpViewLocal::AimSwayShare, AimBlend));

	const FVector& HipOff = bShowingRifle ? AshfallFpViewLocal::RifleHipOffset : AshfallFpViewLocal::PistolHipOffset;
	const FVector& AimOff = bShowingRifle ? AshfallFpViewLocal::RifleAimOffset : AshfallFpViewLocal::PistolAimOffset;

	FVector OffsetU = FMath::Lerp(HipOff, AimOff, AimBlend) + BobOffset + VerbOffset
		+ FVector(SwayValue.X * AshfallFpViewLocal::SwayAmount, SwayValue.Y * AshfallFpViewLocal::SwayAmount, -AshfallFpViewLocal::RecoilBack * RecoilEase);

	const float RecoilScale = FMath::Clamp(WStats.Recoil > 0.f ? WStats.Recoil / 38.f : 1.f, 0.4f, 1.8f);
	FVector EulerU = FMath::Lerp(AshfallFpViewLocal::HipEuler, AshfallFpViewLocal::AimEuler, AimBlend) + VerbEuler
		+ FVector(
			-AshfallFpViewLocal::RecoilPitch * RecoilScale * RecoilEase + SwayValue.Y * AshfallFpViewLocal::SwayRotation - HoldSway.Y,
			SwayValue.X * AshfallFpViewLocal::SwayRotation + HoldSway.X + ShotSide * AshfallFpViewLocal::SideKickYaw * FMath::Max(0.f, RecoilEase),
			SwayValue.X * AshfallFpViewLocal::SwayRotation * 0.5f + StrafeRoll);

	const float DrawEase = DrawBlend * DrawBlend * (3.f - 2.f * DrawBlend);
	OffsetU = FMath::Lerp(AshfallFpViewLocal::HolsterOffset, OffsetU, DrawEase);
	EulerU = FMath::Lerp(AshfallFpViewLocal::HolsterEuler, EulerU, DrawEase);

	FpRig->SetRelativeTransform(CameraRelativeTransform(OffsetU, EulerU, AshfallFpViewLocal::FpScale));

	if (PistolHolder && PistolHolder->IsVisible() != !bShowingRifle) PistolHolder->SetVisibility(!bShowingRifle, true);
	if (RifleHolder && RifleHolder->IsVisible() != bShowingRifle) RifleHolder->SetVisibility(bShowingRifle, true);
}
