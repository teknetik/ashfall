// Droid animation without an anim graph: Unity Animation.CrossFade(clip, 0.12) between any of the droid's clips
// (idle, walk, run, attack, hit, death, aim, strafe), looping or held at the end (ClampForever), with a per-clip rate.
// Rigid droids (lancer, scrap drone, post sentinel) carry rotors and the wheel as bones: extra local spins are applied
// after the clip. Kept apart from the people animation instance (Npc/), which it does not touch.
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "AshfallDroidAnimInstance.generated.h"

class UAnimSequence;

struct FAshfallDroidLayer
{
	UAnimSequence* Sequence = nullptr;
	float Time = 0.f;
	float Weight = 0.f;
	float Target = 0.f;
	float Rate = 1.f;
	bool bLoop = true;
};

/** A bone spun about one of its local axes after the clip (degrees). */
struct FAshfallDroidBoneSpin
{
	FName Bone;
	FVector Axis = FVector::UpVector;
	float Degrees = 0.f;
};

USTRUCT()
struct ASHFALL_API FAshfallDroidAnimProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FAshfallDroidAnimProxy() = default;
	explicit FAshfallDroidAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual bool Evaluate(FPoseContext& Output) override;

	TArray<FAshfallDroidLayer, TInlineAllocator<4>> Layers;
	TArray<FAshfallDroidBoneSpin, TInlineAllocator<6>> Spins;
};

UCLASS(Transient, NotBlueprintable)
class ASHFALL_API UAshfallDroidAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** Unity FeralDroid.Play: (re)starts Sequence with a crossfade unless it is already playing; bRestart replays it from 0. */
	void Play(UAnimSequence* Sequence, float Rate, bool bLoop, bool bRestart = false, float BlendSeconds = .12f);
	/** Changes the rate of the current clip without restarting it. */
	void SetRate(float Rate);
	UAnimSequence* Current() const { return Layers.Num() > 0 ? Layers.Last().Sequence : nullptr; }
	float CurrentTime() const { return Layers.Num() > 0 ? Layers.Last().Time : 0.f; }
	/** Extra bone spins (rotors, wheel); replaced every frame by the owner. */
	TArray<FAshfallDroidBoneSpin, TInlineAllocator<6>> Spins;
	/** False while far idle: the pose is held (Unity culls the Animation off-screen). */
	bool bAdvance = true;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

private:
	TArray<FAshfallDroidLayer, TInlineAllocator<4>> Layers;
	float Blend = .12f;
};
