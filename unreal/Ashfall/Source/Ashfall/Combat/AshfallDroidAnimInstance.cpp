#include "Combat/AshfallDroidAnimInstance.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"
#include "BonePose.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallDroidAnimInstance)

FAnimInstanceProxy* UAshfallDroidAnimInstance::CreateAnimInstanceProxy()
{
	return new FAshfallDroidAnimProxy(this);
}

void UAshfallDroidAnimInstance::Play(UAnimSequence* Sequence, float Rate, bool bLoop, bool bRestart, float BlendSeconds)
{
	if (!Sequence) return;
	Blend = FMath::Max(0.f, BlendSeconds);
	if (Layers.Num() > 0 && Layers.Last().Sequence == Sequence && !bRestart)
	{
		FAshfallDroidLayer& Top = Layers.Last();
		Top.Rate = Rate;
		Top.bLoop = bLoop;
		Top.Target = 1.f;
		return;
	}
	for (FAshfallDroidLayer& L : Layers) L.Target = 0.f;
	FAshfallDroidLayer& L = Layers.AddDefaulted_GetRef();
	L.Sequence = Sequence;
	L.Rate = Rate;
	L.bLoop = bLoop;
	L.Target = 1.f;
	L.Weight = (Layers.Num() == 1 || Blend <= 0.f) ? 1.f : 0.f;
	if (Layers.Num() > 4) Layers.RemoveAt(0, Layers.Num() - 4);
}

void UAshfallDroidAnimInstance::SetRate(float Rate)
{
	if (Layers.Num() > 0) Layers.Last().Rate = Rate;
}

void UAshfallDroidAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	const float Dt = bAdvance ? FMath::Max(0.f, DeltaSeconds) : 0.f;
	const float Step = Blend > 0.f ? Dt / Blend : 1.f;
	for (FAshfallDroidLayer& L : Layers)
	{
		if (!L.Sequence) continue;
		const float Length = FMath::Max(.001f, L.Sequence->GetPlayLength());
		L.Time += Dt * L.Rate;
		L.Time = L.bLoop ? FMath::Fmod(FMath::Fmod(L.Time, Length) + Length, Length) : FMath::Clamp(L.Time, 0.f, Length);
		L.Weight = L.Target > L.Weight ? FMath::Min(L.Target, L.Weight + Step) : FMath::Max(L.Target, L.Weight - Step);
	}
	Layers.RemoveAll([](const FAshfallDroidLayer& L) { return L.Target <= 0.f && L.Weight <= .001f; });
	FAshfallDroidAnimProxy& Proxy = GetProxyOnGameThread<FAshfallDroidAnimProxy>();
	Proxy.Layers = Layers;
	Proxy.Spins = Spins;
}

bool FAshfallDroidAnimProxy::Evaluate(FPoseContext& Output)
{
	float Acc = 0.f;
	for (const FAshfallDroidLayer& L : Layers)
	{
		if (!L.Sequence || L.Weight <= .001f) continue;
		const FAnimExtractContext Extract(double(L.Time), false, FDeltaTimeRecord(), L.bLoop);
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
	if (Acc <= 0.f) Output.ResetToRefPose();
	else Output.Pose.NormalizeRotations();

	if (Spins.Num() == 0) return true;
	const FBoneContainer& Required = GetRequiredBones();
	const FReferenceSkeleton& Ref = Required.GetReferenceSkeleton();
	for (const FAshfallDroidBoneSpin& S : Spins)
	{
		const int32 MeshIndex = Ref.FindBoneIndex(S.Bone);
		if (MeshIndex == INDEX_NONE) continue;
		const FCompactPoseBoneIndex C = Required.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIndex));
		if (!C.IsValid()) continue;
		FTransform& Local = Output.Pose[C];
		Local.SetRotation(Local.GetRotation() * FQuat(S.Axis.GetSafeNormal(), FMath::DegreesToRadians(S.Degrees)));
	}
	return true;
}
