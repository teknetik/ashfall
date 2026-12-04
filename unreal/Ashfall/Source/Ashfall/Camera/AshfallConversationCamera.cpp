#include "Camera/AshfallConversationCamera.h"

#include "Camera/CameraTypes.h"
#include "Core/AshfallUnitySpace.h"
#include "Engine/World.h"
#include "Game/AshfallNpc.h"
#include "Game/AshfallSessionSubsystem.h"
#include "GameFramework/Pawn.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallConversationCamera)

// ---- framing (Unity ConversationFraming) ------------------------------------------------------------------------------

namespace
{
	FVector FlatU(FVector V, const FVector& Fallback) { V.Y = 0; return V.SizeSquared() > 1e-8 ? V.GetUnsafeNormal() : Fallback; }
	const FVector UUp(0, 1, 0);
	const FVector UForward(0, 0, 1);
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
}

FQuat FAshfallConversationFraming::UnityEuler(float X, float Y)
{
	return FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(Y)) * FQuat(FVector(1, 0, 0), FMath::DegreesToRadians(X));
}

float FAshfallConversationFraming::ChooseSide(const FVector& PlayerHead, const FVector& NpcHead, const FVector& CurrentCamera)
{
	const FVector D = FlatU(NpcHead - PlayerHead, UForward);
	const FVector Right = FVector::CrossProduct(UUp, D);   // Unity Vector3.Cross is the same formula
	return FVector::DotProduct(CurrentCamera - PlayerHead, Right) >= 0.0 ? 1.f : -1.f;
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

// ---- component -------------------------------------------------------------------------------------------------------

UAshfallConversationCamera::UAshfallConversationCamera()
{
	PrimaryComponentTick.bCanEverTick = false;
}

FVector UAshfallConversationCamera::HeadPosition() const
{
	if (const AAshfallPerson* Person = Cast<AAshfallPerson>(Subject.Get())) { return FAshfallUnitySpace::PositionToUnity(Person->GetHeadLocation()); }
	if (const AActor* A = Subject.Get()) { return FAshfallUnitySpace::PositionToUnity(A->GetActorLocation()) + UUp * NpcHeadFallback; }
	return SmoothedHead;
}

FVector UAshfallConversationCamera::Sweep(const FVector& Pivot, const FVector& Desired, float& OutDistance) const
{
	const FVector Offset = Desired - Pivot; const float Length = float(Offset.Size());
	float Hit = -1.f;
	if (Length > 1e-4f && GetWorld())
	{
		const FVector From = FAshfallUnitySpace::PositionToUnreal(Pivot), To = FAshfallUnitySpace::PositionToUnreal(Desired);
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallConversationSweep), false, GetOwner());
		if (AActor* S = Subject.Get()) { Params.AddIgnoredActor(S); }
		FCollisionResponseParams Responses;
		Responses.CollisionResponse.SetAllChannels(ECR_Overlap);
		TArray<FHitResult> Hits;
		GetWorld()->SweepMultiByChannel(Hits, From, To, FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(SweepRadius * 100.f), Params, Responses);
		for (const FHitResult& H : Hits)
		{
			if (!H.bStartPenetrating && !Cast<AAshfallPerson>(H.GetActor())) { Hit = float(H.Distance) / 100.f; break; }
		}
	}
	return FAshfallConversationFraming::PullIn(Pivot, Desired, Hit, WallMargin, OutDistance);
}

void UAshfallConversationCamera::Begin(AActor* Npc, const FVector& PlayerFeet, const FVector& CameraPosition, bool bFirstPersonView)
{
	Subject = Npc; HeadVelocity = FVector::ZeroVector;
	SmoothedHead = HeadPosition();
	bFirstPerson = bFirstPersonView;
	const FVector Pivot = PlayerFeet + UUp * PlayerHeadHeight;
	Side = FAshfallConversationFraming::ChooseSide(Pivot, SmoothedHead, CameraPosition);
	if (!bFirstPerson)
	{
		auto Clearance = [&](float S)
		{
			const FAshfallConversationFraming::FPose Pose = FAshfallConversationFraming::Solve(Pivot, SmoothedHead, S, Shot, Aspect);
			const float Full = float(FVector::Dist(Pivot, Pose.Position)); float Clear = 0.f;
			Sweep(Pivot, Pose.Position, Clear);
			return Full > 1e-4f ? Clear / Full : 1.f;
		};
		const float Near = Clearance(Side), Far = Clearance(-Side);
		if (Near < .7f && Far > Near + .1f) { Side = -Side; }
	}
}

void UAshfallConversationCamera::Suspend()
{
	Weight = 0.f; Subject = nullptr; bEyeFallback = false; TalkYaw.Reset();
}

FAshfallConversationFraming::FPose UAshfallConversationCamera::ShoulderPose(const FVector& Pivot, const FVector& NpcHead, bool& bOutFallback)
{
	FAshfallConversationFraming::FPose Pose = FAshfallConversationFraming::Solve(Pivot, NpcHead, Side, Shot, Aspect);
	const float Full = float(FVector::Dist(Pivot, Pose.Position));
	float Clear = 0.f;
	Pose.Position = Sweep(Pivot, Pose.Position, Clear);
	ShotFraction = Full > 1e-4f ? Clear / Full : 1.f;
	bOutFallback = FAshfallConversationFraming::TooTight(Clear, Full, MinClearance, MinShotFraction) || FAshfallConversationFraming::TooClose(Pivot, NpcHead, MinSeparation)
		|| FVector::Dist(Pose.Position, NpcHead) < NpcClearance;
	if (!bOutFallback)
	{
		Pose.Rotation = FAshfallConversationFraming::Aim(Pose.Position, NpcHead, FVector2D(Side > 0 ? Shot.NpcViewport.X : 1 - Shot.NpcViewport.X, Shot.NpcViewport.Y), Shot.FieldOfView, Aspect);
		return Pose;
	}
	// Too tight for a shoulder shot: the player's eye line, NPC centred, stepped back to EyeLineDistance from the NPC.
	FVector Eye = Pivot + UUp * .07f;
	FVector Away = Eye - NpcHead; Away.Y = 0;
	const float Gap = float(Away.Size());
	if (Gap < EyeLineDistance && Gap > 1e-3f) { float Unused; Eye = Sweep(Pivot, Eye + Away / Gap * (EyeLineDistance - Gap), Unused); }
	FAshfallConversationFraming::FPose Out;
	Out.Position = Eye;
	Out.Rotation = FAshfallConversationFraming::Aim(Eye, NpcHead, FVector2D(.5f, .55f), Shot.FieldOfView, Aspect);
	return Out;
}

float UAshfallConversationCamera::Compose(float Dt, const FVector& PlayerFeetUnreal, bool bFirstPersonView, FMinimalViewInfo& View)
{
	const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	AActor* Npc = Session ? Cast<AActor>(Session->GetActiveNpc()) : nullptr;
	const bool bWanted = bFramingEnabled && Npc && Session && (Session->GetModal() == EAshfallModal::Dialogue || Session->GetModal() == EAshfallModal::Shop);
	Aspect = View.AspectRatio > .1f ? View.AspectRatio : 16.f / 9.f;
	const FVector PlayerFeet = FAshfallUnitySpace::PositionToUnity(PlayerFeetUnreal);
	const FVector CameraPos = FAshfallUnitySpace::PositionToUnity(View.Location);
	if (bWanted && Subject.Get() != Npc) { Begin(Npc, PlayerFeet, CameraPos, bFirstPersonView); }
	// The colonist turns to face the NPC while framing (Unity PlayerMotor.TalkYaw), so the shot shows the back of the head.
	TalkYaw.Reset();
	if (bWanted && Subject.IsValid() && !bFirstPerson)
	{
		const FVector To = Subject->GetActorLocation() - PlayerFeetUnreal;
		if (To.SizeSquared2D() > 25.0) { TalkYaw = float(To.Rotation().Yaw); }
	}
	Weight = FAshfallConversationFraming::StepWeight(Weight, bWanted, Dt, BlendSeconds, false);
	if (Weight <= 0.f || !Subject.IsValid()) { Suspend(); return 0.f; }
	const FVector HeadNow = HeadPosition();
	if (HeadSmoothing <= 0.f) { SmoothedHead = HeadNow; }
	else
	{
		float Vy = float(HeadVelocity.Y), Vz = float(HeadVelocity.Z), Vx = float(HeadVelocity.X);
		SmoothedHead.X = SmoothDamp1(float(SmoothedHead.X), float(HeadNow.X), Vx, HeadSmoothing, Dt);
		SmoothedHead.Y = SmoothDamp1(float(SmoothedHead.Y), float(HeadNow.Y), Vy, HeadSmoothing, Dt);
		SmoothedHead.Z = SmoothDamp1(float(SmoothedHead.Z), float(HeadNow.Z), Vz, HeadSmoothing, Dt);
		HeadVelocity = FVector(Vx, Vy, Vz);
	}
	const float E = FAshfallConversationFraming::Ease(Weight);
	FVector Position = CameraPos;
	if (!bFirstPerson)
	{
		const FVector Pivot = PlayerFeet + UUp * PlayerHeadHeight;
		const FAshfallConversationFraming::FPose ShotPose = ShoulderPose(Pivot, SmoothedHead, bEyeFallback);
		const FVector Blended = FMath::Lerp(CameraPos, ShotPose.Position, E);
		float Unused;
		Position = Sweep(Pivot, Blended, Unused);
		const FQuat GameRot = FAshfallUnitySpace::FacingRotationToUnity(View.Rotation.Quaternion());
		const FQuat Rot = FQuat::Slerp(GameRot, ShotPose.Rotation, E);
		View.Location = FAshfallUnitySpace::PositionToUnreal(Position);
		View.Rotation = FAshfallUnitySpace::FacingRotationToUnreal(Rot).Rotator();
		View.Rotation.Roll = 0.0;
		const float GameVertical = FAshfallUnitySpace::HorizontalToVerticalFov(View.FOV, Aspect);
		View.FOV = FAshfallUnitySpace::VerticalToHorizontalFov(FMath::Lerp(GameVertical, Shot.FieldOfView, E), Aspect);
	}
	FocusDistance = float(FVector::Dist(Position, SmoothedHead));
	if (bDepthOfField)
	{
		// Blend through the aperture (f/32 is nearly sharp) with the focus already on the NPC.
		View.PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true;
		View.PostProcessSettings.DepthOfFieldFocalDistance = FocusDistance * 100.f;
		View.PostProcessSettings.bOverride_DepthOfFieldFstop = true;
		View.PostProcessSettings.DepthOfFieldFstop = FMath::Lerp(32.f, Aperture, E);
		View.PostProcessBlendWeight = 1.f;
	}
	return E;
}
