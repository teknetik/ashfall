// Unit tests for Chaos burn-zone collapse debris math/safety and UAshfallPhysicalHitComponent hit-reaction math/no-ops.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Combat/AshfallChaosCollapseHelper.h"
#include "Combat/AshfallPhysicalHitComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "UObject/Package.h"

#define ASHFALL_CHAOS_TEST(Class, Path) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(Class, Path, AshfallTests::Flags) \
	bool Class::RunTest(const FString& Parameters)

ASHFALL_CHAOS_TEST(FAshfallChaosTest_DebrisChunkMath, "Ashfall.Chaos.DebrisChunkTransformsAndVelocities")
{
	const FTransform Origin(FRotator(0.f, 30.f, 0.f), FVector(1200.f, -450.f, 320.f), FVector::OneVector);
	const FVector HalfExtents(180.f, 110.f, 24.f);

	// Count clamping [8, 12]
	TestEqual(TEXT("min count clamped to 8"), FAshfallChaosCollapseHelper::ComputeDebrisChunkTransforms(Origin, HalfExtents, false, 7, 2).Num(), 8);
	TestEqual(TEXT("max count clamped to 12"), FAshfallChaosCollapseHelper::ComputeDebrisChunkTransforms(Origin, HalfExtents, false, 7, 99).Num(), 12);

	const TArray<FAshfallDebrisChunkSpec> SpanA = FAshfallChaosCollapseHelper::ComputeDebrisChunkTransforms(Origin, HalfExtents, false, 42, 10);
	const TArray<FAshfallDebrisChunkSpec> SpanB = FAshfallChaosCollapseHelper::ComputeDebrisChunkTransforms(Origin, HalfExtents, false, 42, 10);
	TestEqual(TEXT("default span chunk count"), SpanA.Num(), 10);
	for (int32 I = 0; I < SpanA.Num(); ++I)
	{
		TestTrue(TEXT("deterministic location"), SpanA[I].WorldTransform.GetLocation().Equals(SpanB[I].WorldTransform.GetLocation(), 1e-3));
		TestTrue(TEXT("span pops upward initially"), SpanA[I].LinearVelocity.Z > 0.f);
		TestTrue(TEXT("non-zero angular tumble"), SpanA[I].AngularVelocityDeg.SizeSquared() > 100.f);
		TestFalse(TEXT("no NaN velocity"), SpanA[I].LinearVelocity.ContainsNaN());

		const FVector DeltaXY(
			SpanA[I].WorldTransform.GetLocation().X - Origin.GetLocation().X,
			SpanA[I].WorldTransform.GetLocation().Y - Origin.GetLocation().Y,
			0.0);
		const FVector VelXY(SpanA[I].LinearVelocity.X, SpanA[I].LinearVelocity.Y, 0.0);
		TestTrue(TEXT("radial XY velocity points outward"), FVector::DotProduct(DeltaXY, VelXY) >= -1e-2);
	}

	const TArray<FAshfallDebrisChunkSpec> Overhead = FAshfallChaosCollapseHelper::ComputeDebrisChunkTransforms(Origin, FVector::ZeroVector, true, 99, 9);
	TestEqual(TEXT("overhead chunk count"), Overhead.Num(), 9);
	for (const FAshfallDebrisChunkSpec& Spec : Overhead)
	{
		TestTrue(TEXT("overhead debris drops downward"), Spec.LinearVelocity.Z < 0.f);
		TestFalse(TEXT("zero-extent safe location"), Spec.WorldTransform.GetLocation().ContainsNaN());
		TestTrue(TEXT("positive scale"), Spec.WorldTransform.GetScale3D().GetMin() > 0.05);
	}
	return true;
}

ASHFALL_CHAOS_TEST(FAshfallChaosTest_SoftPathsAndNullWorld, "Ashfall.Chaos.OptionalGeometryCollectionAndNullWorldSafety")
{
	TestEqual(
		TEXT("span soft path"),
		FAshfallChaosCollapseHelper::GetGeometryCollectionSoftPath(false).ToString(),
		FString(TEXT("/Game/Ashfall/Combat/Chaos/GC_BurnSpan.GC_BurnSpan")));
	TestEqual(
		TEXT("overhead soft path"),
		FAshfallChaosCollapseHelper::GetGeometryCollectionSoftPath(true).ToString(),
		FString(TEXT("/Game/Ashfall/Combat/Chaos/GC_BurnOverhead.GC_BurnOverhead")));

	TestEqual(TEXT("cleanup min clamp"), FAshfallChaosCollapseHelper::ClampCleanupSeconds(2.f), 10.f, 1e-4f);
	TestEqual(TEXT("cleanup max clamp"), FAshfallChaosCollapseHelper::ClampCleanupSeconds(30.f), 12.f, 1e-4f);
	TestEqual(TEXT("cleanup valid kept"), FAshfallChaosCollapseHelper::ClampCleanupSeconds(11.25f), 11.25f, 1e-4f);

	AActor* NullWorldResult = FAshfallChaosCollapseHelper::SpawnCollapseDebris(nullptr, FTransform::Identity, FVector(120.f, 120.f, 20.f), false);
	TestNull(TEXT("null world safely returns nullptr"), NullWorldResult);
	return true;
}

ASHFALL_CHAOS_TEST(FAshfallChaosTest_PhysicalHitMath, "Ashfall.Chaos.PhysicalHitImpulseAndBlendMath")
{
	TestFalse(TEXT("zero direction invalid"), UAshfallPhysicalHitComponent::ComputeClampedHitImpulse(FVector::ZeroVector, 500.f).bValid);
	TestFalse(TEXT("zero strength invalid"), UAshfallPhysicalHitComponent::ComputeClampedHitImpulse(FVector::ForwardVector, 0.f).bValid);
	TestFalse(TEXT("negative strength invalid"), UAshfallPhysicalHitComponent::ComputeClampedHitImpulse(FVector::ForwardVector, -100.f).bValid);
	TestFalse(TEXT("NaN strength invalid"), UAshfallPhysicalHitComponent::ComputeClampedHitImpulse(FVector::ForwardVector, NAN).bValid);

	const FAshfallHitImpulseResult Mid = UAshfallPhysicalHitComponent::ComputeClampedHitImpulse(FVector(3.f, 4.f, 0.f), 600.f, 1600.f);
	TestTrue(TEXT("mid impulse valid"), Mid.bValid);
	TestEqual(TEXT("mid clamped strength"), Mid.ClampedStrength, 600.f, 1e-3f);
	TestTrue(TEXT("mid impulse normalized direction"), Mid.Impulse.Equals(FVector(360.f, 480.f, 0.f), 1e-2));
	TestTrue(TEXT("mid blend weight bounded"), Mid.BlendWeight >= 0.2f && Mid.BlendWeight <= 1.f);

	const FAshfallHitImpulseResult High = UAshfallPhysicalHitComponent::ComputeClampedHitImpulse(FVector(0.f, 0.f, 2.f), 99999.f, 1600.f);
	TestTrue(TEXT("high impulse valid"), High.bValid);
	TestEqual(TEXT("high impulse clamped to max"), High.ClampedStrength, 1600.f, 1e-3f);
	TestTrue(TEXT("high impulse direction"), High.Impulse.Equals(FVector(0.f, 0.f, 1600.f), 1e-2));
	TestEqual(TEXT("high blend weight capped at 1"), High.BlendWeight, 1.f, 1e-4f);

	const float W0 = UAshfallPhysicalHitComponent::ComputeBlendWeight(0.f, 0.45f, 0.8f);
	const float W1 = UAshfallPhysicalHitComponent::ComputeBlendWeight(0.15f, 0.45f, 0.8f);
	const float W2 = UAshfallPhysicalHitComponent::ComputeBlendWeight(0.30f, 0.45f, 0.8f);
	const float WEnd = UAshfallPhysicalHitComponent::ComputeBlendWeight(0.45f, 0.45f, 0.8f);
	TestEqual(TEXT("blend starts at peak"), W0, 0.8f, 1e-4f);
	TestTrue(TEXT("blend decays monotonically"), W0 > W1 && W1 > W2 && W2 > WEnd);
	TestEqual(TEXT("blend hits zero at end"), WEnd, 0.f, 1e-4f);
	TestEqual(TEXT("zero duration returns 0"), UAshfallPhysicalHitComponent::ComputeBlendWeight(0.f, 0.f, 1.f), 0.f, 1e-4f);
	return true;
}

ASHFALL_CHAOS_TEST(FAshfallChaosTest_PhysicalHitSafeNoOps, "Ashfall.Chaos.PhysicalHitSafeNoOps")
{
	UAshfallPhysicalHitComponent* Comp = NewObject<UAshfallPhysicalHitComponent>(GetTransientPackage());
	TestNotNull(TEXT("component constructed"), Comp);
	if (!Comp) return false;

	TestFalse(TEXT("null mesh no-op"), Comp->TriggerHitImpulse(nullptr, FVector::ForwardVector, 500.f));
	TestFalse(TEXT("not active after null mesh"), Comp->IsHitReactionActive());

	USkeletalMeshComponent* BareMesh = NewObject<USkeletalMeshComponent>(GetTransientPackage());
	TestTrue(TEXT("bare mesh resolves NAME_None"), UAshfallPhysicalHitComponent::ResolveHitBoneName(BareMesh).IsNone());
	TestFalse(TEXT("bare mesh without physics asset/world no-op"), Comp->TriggerHitImpulse(BareMesh, FVector::ForwardVector, 500.f));
	TestFalse(TEXT("not active after bare mesh"), Comp->IsHitReactionActive());
	TestEqual(TEXT("blend weight remains 0"), Comp->GetCurrentBlendWeight(), 0.f, 1e-4f);

	Comp->ResetHitReaction();
	TestFalse(TEXT("reset safe on inactive component"), Comp->IsHitReactionActive());
	return true;
}

#endif
