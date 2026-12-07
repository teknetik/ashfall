#include "Npc/AshfallPeopleAnimInstance.h"
#include "Vehicles/AshfallCargoApproach.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"
#include "BonePose.h"
#include "Components/SkeletalMeshComponent.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallPeopleAnimInstance)

// ---- game thread --------------------------------------------------------------------------------------------------

FAnimInstanceProxy* UAshfallPeopleAnimInstance::CreateAnimInstanceProxy()
{
	return new FAshfallPeopleAnimProxy(this);
}

void UAshfallPeopleAnimInstance::SetClips(UAnimSequence* Idle, UAnimSequence* Walk, UAnimSequence* Run, UAnimSequence* Talk)
{
	IdleClip = Idle; WalkClip = Walk; RunClip = Run; TalkClip = Talk;
	Layers.Reset();
	bStarted = false;
	bPreviousGait = false;
	LastUpdateWorldTime = -1.f;
	bWasRenderedLastUpdate = false;
	Current = EAshfallMotionClip::Idle;
}

void UAshfallPeopleAnimInstance::SetMotion(float InSpeed, bool bInRunning, bool bInTalking, float InTravelledMetres)
{
	Speed = InSpeed; bRunning = bInRunning; bTalking = bInTalking; TravelledMetres = InTravelledMetres;
}

UAnimSequence* UAshfallPeopleAnimInstance::SequenceFor(EAshfallMotionClip Clip) const
{
	switch (Clip)
	{
	case EAshfallMotionClip::Talk: return TalkClip ? TalkClip.Get() : IdleClip.Get();
	case EAshfallMotionClip::Run: return RunClip ? RunClip.Get() : (WalkClip ? WalkClip.Get() : IdleClip.Get());
	case EAshfallMotionClip::Walk: return WalkClip ? WalkClip.Get() : IdleClip.Get();
	default: return IdleClip.Get();
	}
}

void UAshfallPeopleAnimInstance::Play(EAshfallMotionClip Clip, float Rate, bool bGait)
{
	UAnimSequence* Seq = SequenceFor(Clip);
	if (!Seq) { return; }
	FAshfallClipLayer* Active = Layers.FindByPredicate([](const FAshfallClipLayer& L) { return L.Target > 0.f; });
	if (Active && Active->Sequence == Seq)
	{
		Active->Rate = Rate;
		Active->Clip = Clip;
		Current = Clip;
		bPreviousGait = bGait;
		return;
	}
	// Walk/run use the same footfall phase, so changing speed does not swap the support foot (Unity PlayLegacy).
	float Phase = 0.f;
	if (bGait && bPreviousGait && Active && Active->Sequence)
	{
		const float Len = FMath::Max(.001f, Active->Sequence->GetPlayLength());
		Phase = FMath::Frac(Active->Time / Len);
	}
	for (FAshfallClipLayer& L : Layers) { L.Target = 0.f; }
	FAshfallClipLayer* Layer = Layers.FindByPredicate([Seq](const FAshfallClipLayer& L) { return L.Sequence == Seq; });
	if (!Layer)
	{
		if (Layers.Num() >= 4)
		{
			int32 Lowest = 0;
			for (int32 I = 1; I < Layers.Num(); ++I) { if (Layers[I].Weight < Layers[Lowest].Weight) { Lowest = I; } }
			Layers.RemoveAt(Lowest);
		}
		Layer = &Layers.AddDefaulted_GetRef();
		Layer->Sequence = Seq;
		Layer->Weight = Layers.Num() == 1 ? 1.f : 0.f;
	}
	Layer->Target = 1.f;
	Layer->Rate = Rate;
	Layer->Clip = Clip;
	Layer->Time = Phase * Seq->GetPlayLength();
	Current = Clip;
	bPreviousGait = bGait;
}

void UAshfallPeopleAnimInstance::StepAnimation(float DeltaSeconds, float WorldTimeSeconds, bool bRendered)
{
	const float Dt = FMath::Max(0.f, DeltaSeconds);
	// Unity ActorAnimation.SetMotion
	const bool bMoving = Speed > .05f;
	const EAshfallMotionClip Want = bTalking ? EAshfallMotionClip::Talk : bMoving ? (bRunning ? EAshfallMotionClip::Run : EAshfallMotionClip::Walk) : EAshfallMotionClip::Idle;
	const float Stride = FMath::Max(.01f, bRunning ? RunStrideSpeed : WalkStrideSpeed);
	const float Rate = bTalking || !bMoving ? IdleRate : Speed / Stride;

	const float Gap = (LastUpdateWorldTime >= 0.f && WorldTimeSeconds >= 0.f) ? (WorldTimeSeconds - LastUpdateWorldTime) : 0.f;
	const bool bTickGap = Gap > FMath::Max(Dt * 2.f, .08f);
	const bool bJustEnteredView = bStarted && !bWasRenderedLastUpdate && bRendered;
	const bool bResumedOffscreen = bStarted && (bTickGap || bJustEnteredView);

	auto SnapTo = [&](EAshfallMotionClip Clip, float ClipRate, float Phase)
	{
		UAnimSequence* Seq = SequenceFor(Clip);
		if (!Seq) { return; }
		Layers.Reset();
		FAshfallClipLayer& L = Layers.AddDefaulted_GetRef();
		L.Sequence = Seq; L.Weight = 1.f; L.Target = 1.f; L.Rate = ClipRate; L.Clip = Clip;
		L.Time = FMath::Frac(Phase) * Seq->GetPlayLength();
		Current = Clip;
		bPreviousGait = !bTalking && bMoving;
	};

	if (!bStarted && IdleClip)
	{
		bStarted = true;
		if (bMoving && !bTalking)
		{
			const float Phase = TravelledMetres >= 0.f ? FMath::Frac(TravelledMetres / Stride) : 0.f;
			SnapTo(Want, Rate, Phase);
		}
		else
		{
			SnapTo(bTalking ? EAshfallMotionClip::Talk : EAshfallMotionClip::Idle, IdleRate, IdlePhase);
		}
	}
	else if (bStarted && bResumedOffscreen)
	{
		// Mesh resumed ticking after OnlyTickPoseWhenRendered paused it offscreen: snap immediately to active gait
		// and pre-advance phase from Travelled / Stride so we never glide in idle during the 0.15 s blend window.
		if (bMoving && !bTalking)
		{
			float Phase = 0.f;
			if (TravelledMetres >= 0.f)
			{
				Phase = FMath::Frac(TravelledMetres / Stride);
			}
			else if (UAnimSequence* Seq = SequenceFor(Want))
			{
				const float Len = FMath::Max(.001f, Seq->GetPlayLength());
				const FAshfallClipLayer* Existing = Layers.FindByPredicate([Want](const FAshfallClipLayer& L) { return L.Clip == Want; });
				Phase = FMath::Frac(((Existing ? Existing->Time : 0.f) + Rate * FMath::Max(0.f, Gap)) / Len);
			}
			SnapTo(Want, Rate, Phase);
		}
		else if (Want != Current)
		{
			SnapTo(Want, Rate, Want == EAshfallMotionClip::Idle ? IdlePhase : 0.f);
		}
	}
	else if (bStarted)
	{
		Play(Want, Rate, !bTalking && bMoving);
	}

	const float Fade = BlendSeconds > 1e-3f ? Dt / BlendSeconds : 1.f;
	for (int32 I = Layers.Num() - 1; I >= 0; --I)
	{
		FAshfallClipLayer& L = Layers[I];
		L.Weight = L.Target > L.Weight ? FMath::Min(L.Target, L.Weight + Fade) : FMath::Max(L.Target, L.Weight - Fade);
		if (L.Sequence)
		{
			const float Len = FMath::Max(.001f, L.Sequence->GetPlayLength());
			L.Time = FMath::Fmod(L.Time + L.Rate * Dt, Len);
			if (L.Time < 0.f) { L.Time += Len; }
		}
		if (L.Weight <= 0.f && L.Target <= 0.f) { Layers.RemoveAt(I); }
	}

	// Arm profile for the playing clip (Unity ArmPoseCorrector.ProfileFor), eased over its blend time.
	uint8 State = 0;
	UAnimSequence* Seq = SequenceFor(Current);
	if (Current == EAshfallMotionClip::Talk && TalkClip && Seq == TalkClip) { State = 3; }
	else if (Current == EAshfallMotionClip::Run && RunClip && Seq == RunClip && RunClip != WalkClip) { State = 2; }
	else if ((Current == EAshfallMotionClip::Walk || Current == EAshfallMotionClip::Run) && WalkClip && Seq == WalkClip && WalkClip != IdleClip) { State = 1; }
	const FAshfallArmPoseProfile& Wanted = Arms.ForState(State);
	if (!bProfileStarted || bResumedOffscreen) { CurrentProfile = Wanted; bProfileStarted = true; }
	else
	{
		const float K = 1.f - FMath::Exp(-Dt * 3.f / FMath::Max(.01f, Arms.BlendSeconds));
		FAshfallArmPoseProfile::Lerp(CurrentProfile, Wanted, K, CurrentProfile);
	}

	LastUpdateWorldTime = WorldTimeSeconds;
	bWasRenderedLastUpdate = bRendered;
}

void UAshfallPeopleAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	const UWorld* World = GetWorld();
	const float WorldTime = World ? float(World->GetTimeSeconds()) : -1.f;
	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	const bool bRendered = Mesh ? Mesh->WasRecentlyRendered(.2f) : true;
	StepAnimation(DeltaSeconds, WorldTime, bRendered);

	FAshfallPeopleAnimProxy& Proxy = GetProxyOnGameThread<FAshfallPeopleAnimProxy>();
	Proxy.Layers = Layers;
	Proxy.ArmProfile = CurrentProfile;
	Proxy.bArms = Arms.bEnabled && bArmsActive && Arms.Weight > 0.f;
	Proxy.ArmWeight = Arms.Weight;
	Proxy.bFingers = Arms.bFingers;
	Proxy.Gaze = Gaze;
	Proxy.Body = BodyOverride;
	if (Mesh)
	{
		Proxy.MeshScale = float(Mesh->GetComponentScale().X);
	}
}

FString UAshfallPeopleAnimInstance::GetCurrentClipName() const
{
	const UAnimSequence* Seq = SequenceFor(Current);
	return Seq ? Seq->GetName() : FString();
}

float UAshfallPeopleAnimInstance::GetCurrentRate() const
{
	const FAshfallClipLayer* Active = Layers.FindByPredicate([](const FAshfallClipLayer& L) { return L.Target > 0.f; });
	return Active ? Active->Rate : 0.f;
}

float UAshfallPeopleAnimInstance::GetCurrentTime() const
{
	const FAshfallClipLayer* Active = Layers.FindByPredicate([](const FAshfallClipLayer& L) { return L.Target > 0.f; });
	return Active ? Active->Time : 0.f;
}

float UAshfallPeopleAnimInstance::GetHandError(int32 Side) const
{
	return Side == 0 || Side == 1 ? GetProxyOnGameThread<FAshfallPeopleAnimProxy>().HandError[Side] : -1.f;
}

int32 UAshfallPeopleAnimInstance::GetHandSample() const
{
	return GetProxyOnGameThread<FAshfallPeopleAnimProxy>().HandSample;
}

bool UAshfallPeopleAnimInstance::IsRigBound() const
{
	return GetProxyOnGameThread<FAshfallPeopleAnimProxy>().bRigBound;
}

// ---- worker thread ------------------------------------------------------------------------------------------------

void FAshfallPeopleAnimProxy::EnsureRig()
{
	const FBoneContainer& Required = GetRequiredBones();
	const FReferenceSkeleton& Ref = Required.GetReferenceSkeleton();
	if (BoundSkeleton == &Ref && BoundBoneCount == Ref.GetNum()) { return; }
	BoundSkeleton = &Ref;
	BoundBoneCount = Ref.GetNum();
	bRigBound = Rig.Bind(Ref, ComponentForward, ComponentUp, ComponentRight);
	RigBones = Ref.GetNum();
}

bool FAshfallPeopleAnimProxy::Evaluate(FPoseContext& Output)
{
	float Total = 0.f;
	for (const FAshfallClipLayer& L : Layers) { if (L.Sequence && L.Weight > .001f) { Total += L.Weight; } }
	if (Total <= 0.f)
	{
		Output.ResetToRefPose();
		return true;
	}
	float Acc = 0.f;
	for (const FAshfallClipLayer& L : Layers)
	{
		if (!L.Sequence || L.Weight <= .001f) { continue; }
		const FAnimExtractContext Extract(double(L.Time), false, FDeltaTimeRecord(), true);
		if (Acc <= 0.f)
		{
			FAnimationPoseData Data(Output);
			L.Sequence->GetAnimationPose(Data, Extract);
			Acc = L.Weight;
			continue;
		}
		FPoseContext Sample(Output);
		FAnimationPoseData SampleData(Sample);
		L.Sequence->GetAnimationPose(SampleData, Extract);
		FAnimationPoseData OutData(Output);
		FAnimationRuntime::BlendTwoPosesTogetherInPlace(OutData, SampleData, Acc / (Acc + L.Weight));
		Acc += L.Weight;
	}
	// Vehicles hook: the full-body cargo/driving clip over the locomotion.
	if (Body.Clip && Body.Weight > .001f)
	{
		const FAnimExtractContext Extract(double(Body.Time), false, FDeltaTimeRecord(), false);
		FPoseContext Sample(Output);
		FAnimationPoseData SampleData(Sample);
		Body.Clip->GetAnimationPose(SampleData, Extract);
		FAnimationPoseData OutData(Output);
		FAnimationRuntime::BlendTwoPosesTogetherInPlace(OutData, SampleData, 1.f - FMath::Clamp(Body.Weight, 0.f, 1.f));
	}
	Output.Pose.NormalizeRotations();

	EnsureRig();
	const bool bLook = Gaze.Weight > .001f;
	const bool bHands = Body.HandWeight > .001f;
	if (!bArms && !bLook && !bHands) { return true; }
	const FBoneContainer& Required = GetRequiredBones();
	auto Compact = [&Required](int32 MeshIndex) -> int32
	{
		if (MeshIndex == INDEX_NONE) { return INDEX_NONE; }
		return Required.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIndex)).GetInt();
	};
	FCSPose<FCompactPose> CSPose;
	CSPose.InitPose(Output.Pose);
	auto ParentCS = [&](int32 C) -> FTransform
	{
		const FCompactPoseBoneIndex P = Required.GetParentBoneIndex(FCompactPoseBoneIndex(C));
		return P.IsValid() ? CSPose.GetComponentSpaceTransform(P) : FTransform::Identity;
	};
	// Adds compact bone C to the chain, hanging it from an existing entry when its parent is one.
	auto AddBone = [&](FAshfallBoneChain& Chain, int32 C) -> int32
	{
		if (C == INDEX_NONE) { return INDEX_NONE; }
		const FCompactPoseBoneIndex P = Required.GetParentBoneIndex(FCompactPoseBoneIndex(C));
		int32 ParentEntry = INDEX_NONE;
		for (int32 I = 0; I < Chain.Num(); ++I) { if (Chain.PoseIndexOf(I) == P.GetInt()) { ParentEntry = I; } }
		return Chain.Add(C, ParentEntry, Output.Pose[FCompactPoseBoneIndex(C)], ParentEntry == INDEX_NONE ? ParentCS(C) : FTransform::Identity);
	};
	auto WriteBack = [&Output](const FAshfallBoneChain& Chain)
	{
		for (int32 I = 0; I < Chain.Num(); ++I) { Output.Pose[FCompactPoseBoneIndex(Chain.PoseIndexOf(I))] = Chain.LocalOf(I); }
	};

	const FAshfallArmRig::FBones& B = Rig.GetBones();
	if (bArms && Rig.IsBound())
	{
		const int32 ChestC = Compact(B.Chest);
		if (ChestC != INDEX_NONE)
		{
			const FTransform ChestCS = CSPose.GetComponentSpaceTransform(FCompactPoseBoneIndex(ChestC));
			for (int32 S = 0; S < 2; ++S)
			{
				const int32 Upper = Compact(B.Arm[S]), Fore = Compact(B.ForeArm[S]), Hand = Compact(B.Hand[S]);
				if (Upper == INDEX_NONE || Fore == INDEX_NONE || Hand == INDEX_NONE) { continue; }
				FAshfallBoneChain Chain;
				const int32 ClavE = AddBone(Chain, Compact(B.Shoulder[S]));
				const int32 UpperE = AddBone(Chain, Upper);
				const int32 ForeE = AddBone(Chain, Fore);
				const int32 HandE = AddBone(Chain, Hand);
				int32 FingerE[15];
				bool bFingerChain = bFingers && B.bFingers[S];
				for (int32 I = 0; I < 15; ++I)
				{
					FingerE[I] = bFingerChain ? AddBone(Chain, Compact(B.Fingers[S][I])) : INDEX_NONE;
					bFingerChain &= !bFingers || FingerE[I] != INDEX_NONE;
				}
				Rig.ApplyArm(Chain, ClavE, UpperE, ForeE, HandE, FingerE, S, ChestCS, ArmProfile, ArmWeight, MeshScale);
				if (bFingerChain) { Rig.ApplyFingers(Chain, HandE, FingerE, S, ArmProfile, ArmWeight); }
				WriteBack(Chain);
			}
		}
	}
	// Vehicles hook: two-hand reach after the clip and the arm correction (Unity CargoCarryPose / YardMuleDriverPose).
	if (bHands && Rig.IsBound())
	{
		for (int32 S = 0; S < 2; ++S)
		{
			const int32 Upper = Compact(B.Arm[S]), Fore = Compact(B.ForeArm[S]), Hand = Compact(B.Hand[S]);
			if (Upper == INDEX_NONE || Fore == INDEX_NONE || Hand == INDEX_NONE) { HandError[S] = -1.f; continue; }
			FCSPose<FCompactPose> Pose;
			Pose.InitPose(Output.Pose);
			const FCompactPoseBoneIndex UI(Upper), FI(Fore), HI(Hand);
			const FTransform UpperParent = ParentCS(Upper);
			const FTransform UpperCS = Pose.GetComponentSpaceTransform(UI), ForeCS = Pose.GetComponentSpaceTransform(FI), HandCS = Pose.GetComponentSpaceTransform(HI);
			const FVector A = UpperCS.GetLocation();
			FVector Bp = ForeCS.GetLocation(), Cp = HandCS.GetLocation();
			const FVector B0 = Bp;
			AshfallTwoBone::Solve(A, Bp, Cp, Body.HandCS[S], Body.PoleCS[S], Body.HandWeight);
			FTransform NewUpper = UpperCS;
			NewUpper.SetRotation(FQuat::FindBetweenVectors(B0 - A, Bp - A) * UpperCS.GetRotation());
			Output.Pose[UI].SetRotation(NewUpper.GetRelativeTransform(UpperParent).GetRotation());
			FTransform NewFore = Output.Pose[FI] * NewUpper;
			const FVector HandNow = (Output.Pose[HI] * NewFore).GetLocation();
			NewFore.SetRotation(FQuat::FindBetweenVectors(HandNow - NewFore.GetLocation(), Cp - NewFore.GetLocation()) * NewFore.GetRotation());
			Output.Pose[FI].SetRotation(NewFore.GetRelativeTransform(NewUpper).GetRotation());
			HandError[S] = float(FVector::Distance((Output.Pose[HI] * NewFore).GetLocation(), Body.HandCS[S]));
		}
		++HandSample;
	}
	if (bLook && Rig.HasHead())
	{
		const int32 HeadC = Compact(B.Head);
		if (HeadC != INDEX_NONE)
		{
			// Arms may have changed the pose; the head chain's parent (the neck's parent) is not an arm bone.
			FCSPose<FCompactPose> HeadPose;
			HeadPose.InitPose(Output.Pose);
			FAshfallBoneChain Chain;
			const int32 NeckC = Compact(B.Neck);
			auto AddHead = [&](int32 C) -> int32
			{
				if (C == INDEX_NONE) { return INDEX_NONE; }
				const FCompactPoseBoneIndex P = Required.GetParentBoneIndex(FCompactPoseBoneIndex(C));
				int32 ParentEntry = INDEX_NONE;
				for (int32 I = 0; I < Chain.Num(); ++I) { if (Chain.PoseIndexOf(I) == P.GetInt()) { ParentEntry = I; } }
				return Chain.Add(C, ParentEntry, Output.Pose[FCompactPoseBoneIndex(C)],
					ParentEntry == INDEX_NONE && P.IsValid() ? HeadPose.GetComponentSpaceTransform(P) : FTransform::Identity);
			};
			const int32 NeckE = AddHead(NeckC);
			const int32 HeadE = AddHead(HeadC);
			const float Y = FMath::DegreesToRadians(Gaze.Yaw), P = FMath::DegreesToRadians(Gaze.Pitch);
			const FVector Face = (ComponentForward * (FMath::Cos(P) * FMath::Cos(Y)) + ComponentRight * (FMath::Cos(P) * FMath::Sin(Y)) + ComponentUp * FMath::Sin(P)).GetSafeNormal();
			const FVector Up = (ComponentUp - FVector::DotProduct(ComponentUp, Face) * Face).GetSafeNormal();
			Rig.AimHead(Chain, NeckE, HeadE, Face, Up, Gaze.Weight, Gaze.NeckShare);
			WriteBack(Chain);
		}
	}
	return true;
}
