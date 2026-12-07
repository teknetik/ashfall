#include "Camera/AshfallConversationCamera.h"

#include "Camera/CameraTypes.h"
#include "CineCameraComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Engine/World.h"
#include "Game/AshfallNpc.h"
#include "Game/AshfallSessionSubsystem.h"
#include "GameFramework/Pawn.h"
#include "UI/AshfallSettings.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallConversationCamera)

// ---- framing (Unity ConversationFraming) ------------------------------------------------------------------------------

namespace
{
	FVector FlatU(FVector V, const FVector& Fallback) { V.Y = 0; return V.SizeSquared() > 1e-8 ? V.GetUnsafeNormal() : Fallback; }
	FVector FlatUe(FVector V, const FVector& Fallback) { V.Z = 0.0; return V.SizeSquared() > 1e-4 ? V.GetUnsafeNormal() : Fallback; }
	const FVector UUp(0, 1, 0);
	const FVector UForward(0, 0, 1);
	const FVector UeForwardFallback(0, 1, 0);
	float SmoothDamp1(float Current, float Target, float& Velocity, float SmoothTime, float Dt)
	{
		if (Dt <= 0.f) { return Current; }
		SmoothTime = FMath::Max(.0001f, SmoothTime);
		const float Omega = 2.f / SmoothTime, X = Omega * Dt;
		const float Exp = 1.f / (1.f + X + .48f * X * X + .235f * X * X * X);
		const float Change = Current - Target;
		const float Temp = (Velocity + Omega * Change) * Dt;
		Velocity = (Velocity - Omega * Temp) * Exp;
		float Out = Target + (Change + Temp) * Exp;
		if ((Target - Current > 0.f) == (Out > Target)) { Out = Target; Velocity = (Out - Target) / Dt; }
		return Out;
	}

	float ChooseSideUnreal(const FVector& PlayerHeadCm, const FVector& NpcHeadCm, const FVector& CurrentCameraCm)
	{
		const FVector D = FlatUe(NpcHeadCm - PlayerHeadCm, UeForwardFallback);
		const FVector Right = FVector::CrossProduct(FVector::UpVector, D);
		return FVector::DotProduct(CurrentCameraCm - PlayerHeadCm, Right) >= 0.0 ? 1.f : -1.f;
	}

	FQuat AimUnreal(const FVector& FromCm, const FVector& TargetCm, const FVector2D& Viewport, float VerticalFov, float Aspect)
	{
		FVector W = TargetCm - FromCm;
		if (W.SizeSquared() < 1e-4) { return FQuat::Identity; }
		W.Normalize();
		const float Tv = FMath::Tan(FMath::DegreesToRadians(FMath::Clamp(VerticalFov, 1.f, 179.f) * .5f));
		const float Th = Tv * FMath::Max(.01f, Aspect);
		const FVector T = FVector(1.0, (Viewport.X * 2.0 - 1.0) * Th, (Viewport.Y * 2.0 - 1.0) * Tv).GetSafeNormal();
		const float R = FMath::Sqrt(float(T.Z * T.Z + T.X * T.X));
		const float Phi = FMath::Atan2(float(T.X), float(T.Z));
		const float X = FMath::Acos(FMath::Clamp(float(W.Z) / FMath::Max(1e-6f, R), -1.f, 1.f)) - Phi;
		const float Vz = float(T.Z) * FMath::Sin(X) + float(T.X) * FMath::Cos(X);
		const float YawDeg = FMath::RadiansToDegrees(FMath::Atan2(float(W.Y), float(W.X)) - FMath::Atan2(float(T.Y), Vz));
		return FRotator(-FMath::RadiansToDegrees(X), YawDeg, 0.0).Quaternion();
	}
}

FAshfallConversationFraming::FPose FAshfallConversationFraming::SolveUnreal(const FVector& PlayerHeadCm, const FVector& NpcHeadCm, float Side, const FShot& Shot, float Aspect)
{
	FVector FlatV = NpcHeadCm - PlayerHeadCm;
	FlatV.Z = 0.0;
	const float DepthCm = FMath::Max(float(FlatV.Size()), Shot.MinDepth * 100.f);
	const FVector D = FlatUe(FlatV, UeForwardFallback);
	const FVector Right = FVector::CrossProduct(FVector::UpVector, D);
	Side = Side < 0.f ? -1.f : 1.f;
	const float Th = FMath::Tan(FMath::DegreesToRadians(FMath::Clamp(Shot.FieldOfView, 1.f, 179.f) * .5f)) * FMath::Max(.01f, Aspect);
	const float ShoulderCm = ShoulderOffset(
		Shot.Back * 100.f, DepthCm, Shot.NpcViewport.X * 2 - 1, Shot.PlayerViewportX * 2 - 1, Th, Shot.MaxShoulder * 100.f);
	FPose Pose;
	Pose.Position = PlayerHeadCm + FVector::UpVector * (Shot.Height * 100.f) - D * (Shot.Back * 100.f) + Right * (Side * ShoulderCm);
	const FVector2D Viewport(Side > 0 ? Shot.NpcViewport.X : 1 - Shot.NpcViewport.X, Shot.NpcViewport.Y);
	Pose.Rotation = AimUnreal(Pose.Position, NpcHeadCm, Viewport, Shot.FieldOfView, Aspect);
	Pose.Shoulder = ShoulderCm;
	return Pose;
}

FQuat FAshfallConversationFraming::UnityEuler(float X, float Y)
{
	return FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(Y)) * FQuat(FVector(1, 0, 0), FMath::DegreesToRadians(X));
}

float FAshfallConversationFraming::Separation(float S, float Back, float Depth) { return FMath::Atan(S / Back) - FMath::Atan(S / (Back + Depth)); }

float FAshfallConversationFraming::ShoulderOffset(float Back, float Depth, float NpcNdcX, float PlayerNdcX, float TanH, float MaxShoulder)
{
	Back = FMath::Max(.05f, Back); Depth = FMath::Max(.05f, Depth);
	const float Want = FMath::Atan(NpcNdcX * TanH) - FMath::Atan(PlayerNdcX * TanH);
	if (Want <= 0.f) { return 0.f; }
	float Hi = FMath::Min(FMath::Max(0.f, MaxShoulder), FMath::Sqrt(Back * (Back + Depth)));
	if (Separation(Hi, Back, Depth) <= Want) { return Hi; }
	float Lo = 0.f;
	for (int32 I = 0; I < 40; ++I)
	{
		const float Mid = (Lo + Hi) * .5f;
		if (Separation(Mid, Back, Depth) < Want) { Lo = Mid; } else { Hi = Mid; }
	}
	return (Lo + Hi) * .5f;
}

FQuat FAshfallConversationFraming::Aim(const FVector& From, const FVector& Target, const FVector2D& Viewport, float VerticalFov, float Aspect)
{
	FVector W = Target - From;
	if (W.SizeSquared() < 1e-8) { return FQuat::Identity; }
	W.Normalize();
	const float Tv = FMath::Tan(FMath::DegreesToRadians(FMath::Clamp(VerticalFov, 1.f, 179.f) * .5f)), Th = Tv * FMath::Max(.01f, Aspect);
	const FVector T = FVector((Viewport.X * 2 - 1) * Th, (Viewport.Y * 2 - 1) * Tv, 1).GetSafeNormal();
	const float R = FMath::Sqrt(float(T.Y * T.Y + T.Z * T.Z)), Phi = FMath::Atan2(float(T.Z), float(T.Y));
	const float X = FMath::Acos(FMath::Clamp(float(W.Y) / FMath::Max(1e-6f, R), -1.f, 1.f)) - Phi;
	const float Vz = float(T.Y) * FMath::Sin(X) + float(T.Z) * FMath::Cos(X);
	const float Y = FMath::Atan2(float(W.X), float(W.Z)) - FMath::Atan2(float(T.X), Vz);
	return UnityEuler(FMath::RadiansToDegrees(X), FMath::RadiansToDegrees(Y));
}

FAshfallConversationFraming::FPose FAshfallConversationFraming::Solve(const FVector& PlayerHead, const FVector& NpcHead, float Side, const FShot& Shot, float Aspect)
{
	FVector FlatV = NpcHead - PlayerHead; FlatV.Y = 0;
	const float Depth = FMath::Max(float(FlatV.Size()), Shot.MinDepth);
	const FVector D = FlatU(FlatV, UForward);
	const FVector Right = FVector::CrossProduct(UUp, D);
	Side = Side < 0.f ? -1.f : 1.f;
	const float Th = FMath::Tan(FMath::DegreesToRadians(FMath::Clamp(Shot.FieldOfView, 1.f, 179.f) * .5f)) * FMath::Max(.01f, Aspect);
	const float Shoulder = ShoulderOffset(Shot.Back, Depth, Shot.NpcViewport.X * 2 - 1, Shot.PlayerViewportX * 2 - 1, Th, Shot.MaxShoulder);
	FPose Pose;
	Pose.Position = PlayerHead + UUp * Shot.Height - D * Shot.Back + Right * (Side * Shoulder);
	const FVector2D Viewport(Side > 0 ? Shot.NpcViewport.X : 1 - Shot.NpcViewport.X, Shot.NpcViewport.Y);
	Pose.Rotation = Aim(Pose.Position, NpcHead, Viewport, Shot.FieldOfView, Aspect);
	Pose.Shoulder = Shoulder;
	return Pose;
}

bool FAshfallConversationFraming::TooClose(const FVector& PlayerHead, const FVector& NpcHead, float MinSeparation)
{
	const double Dx = NpcHead.X - PlayerHead.X, Dz = NpcHead.Z - PlayerHead.Z;
	return Dx * Dx + Dz * Dz < MinSeparation * MinSeparation;
}

bool FAshfallConversationFraming::TooTight(float Clear, float Full, float MinClearance, float MinFraction)
{
	return Clear < MinClearance || (Full > 1e-4f && Clear < Full * MinFraction);
}

FVector FAshfallConversationFraming::PullIn(const FVector& Pivot, const FVector& Desired, float HitDistance, float Margin, float& OutDistance)
{
	const FVector Offset = Desired - Pivot; const float Length = float(Offset.Size());
	if (Length < 1e-5f) { OutDistance = 0.f; return Pivot; }
	OutDistance = HitDistance < 0.f ? Length : FMath::Clamp(HitDistance - FMath::Max(0.f, Margin), 0.f, Length);
	return Pivot + Offset * (OutDistance / Length);
}

float FAshfallConversationFraming::StepWeight(float Weight, bool bOn, float DeltaTime, float Seconds, bool bCut)
{
	if (bCut) { return bOn ? 1.f : 0.f; }
	return FMath::FInterpConstantTo(Weight, bOn ? 1.f : 0.f, FMath::Max(0.f, DeltaTime), 1.f / FMath::Max(.01f, Seconds));
}

float FAshfallConversationFraming::Ease(float W) { W = FMath::Clamp(W, 0.f, 1.f); return W * W * (3 - 2 * W); }

float FAshfallConversationFraming::FocalLengthFromVerticalFovMm(float VerticalFovDeg, float SensorHeightMm)
{
	const float ClampedFov = FMath::Clamp(VerticalFovDeg, 5.f, 170.f);
	const float TanHalfV = FMath::Tan(FMath::DegreesToRadians(ClampedFov * 0.5f));
	return FMath::Max(1.f, SensorHeightMm) / (2.f * FMath::Max(1e-4f, TanHalfV));
}

// ---- component -------------------------------------------------------------------------------------------------------

UAshfallConversationCamera::UAshfallConversationCamera()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UAshfallConversationCamera::SetCineCamera(UCineCameraComponent* InCineCamera)
{
	CineCamera = InCineCamera;
	if (UCineCameraComponent* Cine = CineCamera.Get())
	{
		Cine->Filmback.SensorWidth = SensorWidthMm;
		Cine->Filmback.SensorHeight = SensorHeightMm;
		Cine->LensSettings.MinFocalLength = 18.f;
		Cine->LensSettings.MaxFocalLength = 135.f;
		Cine->LensSettings.MinFStop = 1.4f;
		Cine->LensSettings.MaxFStop = 22.f;
		Cine->LensSettings.DiaphragmBladeCount = DiaphragmBladeCount;
		Cine->FocusSettings.FocusMethod = ECameraFocusMethod::Manual;
		Cine->SetActive(false);
	}
}

FVector UAshfallConversationCamera::HeadPosition() const
{
	if (const AAshfallPerson* Person = Cast<AAshfallPerson>(Subject.Get())) { return Person->GetHeadLocation(); }
	if (const AActor* A = Subject.Get()) { return A->GetActorLocation() + FVector(0.0, 0.0, NpcHeadFallback * 100.f); }
	return FAshfallUnitySpace::PositionToUnreal(SmoothedHead);
}

FVector UAshfallConversationCamera::Sweep(const FVector& PivotCm, const FVector& DesiredCm, float& OutDistanceCm) const
{
	const FVector Offset = DesiredCm - PivotCm; const float LengthCm = float(Offset.Size());
	float HitCm = -1.f;
	if (LengthCm > 1e-2f && GetWorld())
	{
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallConversationSweep), false, GetOwner());
		if (AActor* S = Subject.Get()) { Params.AddIgnoredActor(S); }
		FCollisionResponseParams Responses;
		Responses.CollisionResponse.SetAllChannels(ECR_Overlap);
		TArray<FHitResult> Hits;
		GetWorld()->SweepMultiByChannel(Hits, PivotCm, DesiredCm, FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(SweepRadius * 100.f), Params, Responses);
		for (const FHitResult& H : Hits)
		{
			if (!H.bStartPenetrating && !Cast<AAshfallPerson>(H.GetActor())) { HitCm = float(H.Distance); break; }
		}
	}
	return FAshfallConversationFraming::PullIn(PivotCm, DesiredCm, HitCm, WallMargin * 100.f, OutDistanceCm);
}

void UAshfallConversationCamera::Begin(AActor* Npc, const FVector& PlayerFeetCm, const FVector& CameraPositionCm, bool bFirstPersonView)
{
	Subject = Npc; HeadVelocity = FVector::ZeroVector;
	const FVector HeadUnreal = HeadPosition();
	SmoothedHead = FAshfallUnitySpace::PositionToUnity(HeadUnreal);
	SmoothedFocusDistance = float(FVector::Dist(CameraPositionCm, HeadUnreal)) / 100.f;
	FocusVelocity = 0.f;
	bFirstPerson = bFirstPersonView;
	const FVector PivotCm = PlayerFeetCm + FVector(0.0, 0.0, PlayerHeadHeight * 100.f);
	Side = ChooseSideUnreal(PivotCm, HeadUnreal, CameraPositionCm);
	if (!bFirstPerson)
	{
		auto Clearance = [&](float S)
		{
			const FAshfallConversationFraming::FPose Pose = FAshfallConversationFraming::SolveUnreal(PivotCm, HeadUnreal, S, Shot, Aspect);
			const float FullCm = float(FVector::Dist(PivotCm, Pose.Position)); float ClearCm = 0.f;
			Sweep(PivotCm, Pose.Position, ClearCm);
			return FullCm > 1e-2f ? ClearCm / FullCm : 1.f;
		};
		const float Near = Clearance(Side), Far = Clearance(-Side);
		if (Near < .7f && Far > Near + .1f) { Side = -Side; }
	}
}

void UAshfallConversationCamera::Suspend()
{
	Weight = 0.f; Subject = nullptr; bEyeFallback = false; TalkYaw.Reset();
	FocusVelocity = 0.f;
	CurrentAperture = 22.f;
}

void UAshfallConversationCamera::ResetFraming()
{
	Suspend();
}

FAshfallConversationFraming::FPose UAshfallConversationCamera::ShoulderPose(const FVector& PivotCm, const FVector& NpcHeadCm, bool& bOutFallback)
{
	FAshfallConversationFraming::FPose Pose = FAshfallConversationFraming::SolveUnreal(PivotCm, NpcHeadCm, Side, Shot, Aspect);
	const float FullCm = float(FVector::Dist(PivotCm, Pose.Position));
	float ClearCm = 0.f;
	Pose.Position = Sweep(PivotCm, Pose.Position, ClearCm);
	ShotFraction = FullCm > 1e-2f ? ClearCm / FullCm : 1.f;
	bOutFallback = FAshfallConversationFraming::TooTight(ClearCm, FullCm, MinClearance * 100.f, MinShotFraction)
		|| FVector::DistSquared2D(PivotCm, NpcHeadCm) < FMath::Square(MinSeparation * 100.f)
		|| FVector::Dist(Pose.Position, NpcHeadCm) < NpcClearance * 100.f;
	if (!bOutFallback)
	{
		Pose.Rotation = AimUnreal(Pose.Position, NpcHeadCm, FVector2D(Side > 0 ? Shot.NpcViewport.X : 1 - Shot.NpcViewport.X, Shot.NpcViewport.Y), Shot.FieldOfView, Aspect);
		return Pose;
	}
	// Too tight for a shoulder shot: the player's eye line, NPC centred, stepped back to EyeLineDistance from the NPC.
	FVector Eye = PivotCm + FVector(0.0, 0.0, 7.0);
	FVector Away = Eye - NpcHeadCm; Away.Z = 0.0;
	const float GapCm = float(Away.Size());
	const float EyeDistCm = EyeLineDistance * 100.f;
	if (GapCm < EyeDistCm && GapCm > .1f) { float Unused; Eye = Sweep(PivotCm, Eye + Away / GapCm * (EyeDistCm - GapCm), Unused); }
	FAshfallConversationFraming::FPose Out;
	Out.Position = Eye;
	Out.Rotation = AimUnreal(Eye, NpcHeadCm, FVector2D(.5f, .55f), Shot.FieldOfView, Aspect);
	return Out;
}

float UAshfallConversationCamera::Compose(float Dt, const FVector& PlayerFeetUnreal, bool bFirstPersonView, FMinimalViewInfo& View)
{
	const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	AActor* Npc = Session ? Cast<AActor>(Session->GetActiveNpc()) : nullptr;
	const bool bWanted = bFramingEnabled && Npc && Session && (Session->GetModal() == EAshfallModal::Dialogue || Session->GetModal() == EAshfallModal::Shop);
	if (!bWanted && Weight <= 0.f)
	{
		if (Subject.IsValid() || TalkYaw.IsSet()) { Suspend(); }
		return 0.f;
	}
	Aspect = View.AspectRatio > .1f ? View.AspectRatio : 16.f / 9.f;
	if (bWanted && Subject.Get() != Npc) { Begin(Npc, PlayerFeetUnreal, View.Location, bFirstPersonView); }
	// The colonist turns to face the NPC while framing (Unity PlayerMotor.TalkYaw), so the shot shows the back of the head.
	TalkYaw.Reset();
	if (bWanted && Subject.IsValid() && !bFirstPerson)
	{
		const FVector To = Subject->GetActorLocation() - PlayerFeetUnreal;
		if (To.SizeSquared2D() > 25.0) { TalkYaw = float(To.Rotation().Yaw); }
	}
	Weight = FAshfallConversationFraming::StepWeight(Weight, bWanted, Dt, BlendSeconds, FAshfallSettings::Get().bReducedMotion);
	if (Weight <= 0.f || !Subject.IsValid()) { Suspend(); return 0.f; }
	const FVector HeadNowUnreal = HeadPosition();
	FVector SmoothedHeadUnreal = HeadNowUnreal;
	if (HeadSmoothing <= 0.f)
	{
		SmoothedHead = FAshfallUnitySpace::PositionToUnity(HeadNowUnreal);
	}
	else
	{
		const FVector HeadNow = FAshfallUnitySpace::PositionToUnity(HeadNowUnreal);
		float Vy = float(HeadVelocity.Y), Vz = float(HeadVelocity.Z), Vx = float(HeadVelocity.X);
		SmoothedHead.X = SmoothDamp1(float(SmoothedHead.X), float(HeadNow.X), Vx, HeadSmoothing, Dt);
		SmoothedHead.Y = SmoothDamp1(float(SmoothedHead.Y), float(HeadNow.Y), Vy, HeadSmoothing, Dt);
		SmoothedHead.Z = SmoothDamp1(float(SmoothedHead.Z), float(HeadNow.Z), Vz, HeadSmoothing, Dt);
		HeadVelocity = FVector(Vx, Vy, Vz);
		SmoothedHeadUnreal = FAshfallUnitySpace::PositionToUnreal(SmoothedHead);
	}
	const float E = FAshfallConversationFraming::Ease(Weight);
	FVector PositionCm = View.Location;
	float CurrentVerticalFov = 0.f;
	if (!bFirstPerson)
	{
		const FVector PivotCm = PlayerFeetUnreal + FVector(0.0, 0.0, PlayerHeadHeight * 100.f);
		const FAshfallConversationFraming::FPose ShotPose = ShoulderPose(PivotCm, SmoothedHeadUnreal, bEyeFallback);
		const FVector BlendedCm = FMath::Lerp(View.Location, ShotPose.Position, E);
		float Unused;
		PositionCm = Sweep(PivotCm, BlendedCm, Unused);
		const FQuat Rot = FQuat::Slerp(View.Rotation.Quaternion(), ShotPose.Rotation, E);
		View.Location = PositionCm;
		View.Rotation = Rot.Rotator();
		View.Rotation.Roll = 0.0;
		const float GameVertical = FAshfallUnitySpace::HorizontalToVerticalFov(View.FOV, Aspect);
		CurrentVerticalFov = FMath::Lerp(GameVertical, Shot.FieldOfView, E);
		View.FOV = FAshfallUnitySpace::VerticalToHorizontalFov(CurrentVerticalFov, Aspect);
	}
	else
	{
		CurrentVerticalFov = FAshfallUnitySpace::HorizontalToVerticalFov(View.FOV, Aspect);
	}
	FocusDistance = float(FVector::Dist(PositionCm, SmoothedHeadUnreal)) / 100.f;
	if (SmoothedFocusDistance <= 0.01f || FocusTrackingSmoothTime <= 0.f)
	{
		SmoothedFocusDistance = FocusDistance;
	}
	else
	{
		SmoothedFocusDistance = SmoothDamp1(SmoothedFocusDistance, FocusDistance, FocusVelocity, FocusTrackingSmoothTime, Dt);
	}

	CurrentFocalLengthMm = FAshfallConversationFraming::FocalLengthFromVerticalFovMm(CurrentVerticalFov, SensorHeightMm);
	CurrentAperture = FMath::Lerp(22.f, Aperture, E);

	if (bDepthOfField)
	{
		if (bUseCineOptics)
		{
			if (UCineCameraComponent* Cine = CineCamera.Get())
			{
				Cine->Filmback.SensorWidth = SensorWidthMm;
				Cine->Filmback.SensorHeight = SensorHeightMm;
				Cine->LensSettings.DiaphragmBladeCount = DiaphragmBladeCount;
				Cine->FocusSettings.FocusMethod = ECameraFocusMethod::Manual;
				Cine->FocusSettings.ManualFocusDistance = SmoothedFocusDistance * 100.f;
				Cine->SetCurrentFocalLength(CurrentFocalLengthMm);
				Cine->SetCurrentAperture(CurrentAperture);
				Cine->SetWorldLocationAndRotation(View.Location, View.Rotation);

				FMinimalViewInfo CineView;
				Cine->GetCameraView(Dt, CineView);
				View.PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true;
				View.PostProcessSettings.DepthOfFieldFocalDistance = CineView.PostProcessSettings.DepthOfFieldFocalDistance;
				View.PostProcessSettings.bOverride_DepthOfFieldFstop = true;
				View.PostProcessSettings.DepthOfFieldFstop = CineView.PostProcessSettings.DepthOfFieldFstop;
				View.PostProcessSettings.bOverride_DepthOfFieldSensorWidth = true;
				View.PostProcessSettings.DepthOfFieldSensorWidth = CineView.PostProcessSettings.DepthOfFieldSensorWidth;
				View.PostProcessSettings.bOverride_DepthOfFieldBladeCount = true;
				View.PostProcessSettings.DepthOfFieldBladeCount = DiaphragmBladeCount;
				View.PostProcessSettings.bOverride_VignetteIntensity = true;
				View.PostProcessSettings.VignetteIntensity = 0.25f + 0.16f * E;
				View.PostProcessBlendWeight = FMath::Max(View.PostProcessBlendWeight, E);
				return E;
			}
		}

		// Fallback when no UCineCameraComponent is attached (e.g., standalone unit tests).
		View.PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true;
		View.PostProcessSettings.DepthOfFieldFocalDistance = SmoothedFocusDistance * 100.f;
		View.PostProcessSettings.bOverride_DepthOfFieldFstop = true;
		View.PostProcessSettings.DepthOfFieldFstop = CurrentAperture;
		View.PostProcessSettings.bOverride_DepthOfFieldSensorWidth = true;
		View.PostProcessSettings.DepthOfFieldSensorWidth = SensorWidthMm;
		View.PostProcessSettings.bOverride_DepthOfFieldBladeCount = true;
		View.PostProcessSettings.DepthOfFieldBladeCount = DiaphragmBladeCount;
		View.PostProcessBlendWeight = FMath::Max(View.PostProcessBlendWeight, E);
	}
	return E;
}
