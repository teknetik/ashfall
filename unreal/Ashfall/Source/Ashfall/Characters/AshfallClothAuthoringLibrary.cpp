#include "Characters/AshfallClothAuthoringLibrary.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

#if WITH_EDITOR
#include "ChaosCloth/ChaosClothConfig.h"
#include "ClothLODData.h"
#include "ClothPhysicalMeshData.h"
#include "ClothingAsset.h"
#include "ClothingAssetFactory.h"
#include "Engine/SkeletalMesh.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/SkeletalBodySetup.h"
#include "PointWeightMap.h"
#include "ReferenceSkeleton.h"
#include "Rendering/SkeletalMeshLODModel.h"
#include "Rendering/SkeletalMeshModel.h"
#include "SkeletalMeshClothingSystemUtilities.h"
#endif

namespace AshfallClothAuthoringInternal
{
	static FString SerializeResultJson(
		bool bOk,
		const TArray<TSharedPtr<FJsonValue>>& SectionsBound,
		const TArray<TSharedPtr<FJsonValue>>& SkippedSections,
		int32 PhysicsCapsules,
		const FString& ErrorMessage)
	{
		TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
		Root->SetBoolField(TEXT("ok"), bOk);
		Root->SetArrayField(TEXT("sectionsBound"), SectionsBound);
		Root->SetArrayField(TEXT("skippedSections"), SkippedSections);
		Root->SetNumberField(TEXT("physicsCapsules"), PhysicsCapsules);
		Root->SetStringField(TEXT("error"), ErrorMessage);

		FString OutJson;
		const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&OutJson);
		FJsonSerializer::Serialize(Root, Writer);
		return OutJson;
	}

#if WITH_EDITOR
	enum class EGarmentSectionKind : uint8
	{
		Skip,
		Jacket,
		Pants,
		LabCoat,
		Scarf
	};

	struct FBoneRefs
	{
		TMap<FName, FVector> Positions;
		FBox Bounds = FBox(ForceInit);
		float ZPelvis = 92.0f;
		float ZSpine02 = 112.0f;
		float ZSpine03 = 122.0f;
		float ZSpine04 = 132.0f;
		float ZClav = 144.0f;
		float ZCalf = 46.0f;
	};

	static EGarmentSectionKind ClassifySection(const FString& SlotName, const FString& RequestedProfile)
	{
		const FString Lower = SlotName.ToLower();
		if (Lower.Contains(TEXT("boot"))
			|| Lower.Contains(TEXT("shoe"))
			|| Lower.Contains(TEXT("backpack"))
			|| Lower.Contains(TEXT("sole"))
			|| Lower.Contains(TEXT("lace")))
		{
			return EGarmentSectionKind::Skip;
		}
		if (RequestedProfile.Equals(TEXT("labcoat"), ESearchCase::IgnoreCase)
			|| Lower.Contains(TEXT("lab"))
			|| Lower.Contains(TEXT("base1"))
			|| Lower.Contains(TEXT("coat")))
		{
			return EGarmentSectionKind::LabCoat;
		}
		if (RequestedProfile.Equals(TEXT("scarf"), ESearchCase::IgnoreCase)
			|| Lower.Contains(TEXT("scarf")))
		{
			return EGarmentSectionKind::Scarf;
		}
		if (Lower.Contains(TEXT("pant")) || Lower.Contains(TEXT("trouser")))
		{
			return EGarmentSectionKind::Pants;
		}
		return EGarmentSectionKind::Jacket;
	}

	static FString KindToString(EGarmentSectionKind Kind)
	{
		switch (Kind)
		{
		case EGarmentSectionKind::Jacket: return TEXT("jacket");
		case EGarmentSectionKind::Pants: return TEXT("pants");
		case EGarmentSectionKind::LabCoat: return TEXT("labcoat");
		case EGarmentSectionKind::Scarf: return TEXT("scarf");
		default: return TEXT("skip");
		}
	}

	static float SmoothStep(float Edge0, float Edge1, float X)
	{
		if (FMath::IsNearlyEqual(Edge0, Edge1))
		{
			return X >= Edge1 ? 1.0f : 0.0f;
		}
		const float T = FMath::Clamp((X - Edge0) / (Edge1 - Edge0), 0.0f, 1.0f);
		return T * T * (3.0f - 2.0f * T);
	}

	static float DistPointToSegment(const FVector& P, const FVector& A, const FVector& B)
	{
		const FVector AB = B - A;
		const float LenSq = AB.SizeSquared();
		if (LenSq <= KINDA_SMALL_NUMBER)
		{
			return FVector::Dist(P, A);
		}
		const float T = FMath::Clamp(FVector::DotProduct(P - A, AB) / LenSq, 0.0f, 1.0f);
		return FVector::Dist(P, A + T * AB);
	}

	static FBoneRefs ExtractBoneRefs(const USkeletalMesh* Mesh)
	{
		FBoneRefs Refs;
		Refs.Bounds = Mesh->GetImportedBounds().GetBox();

		const FReferenceSkeleton& RefSkel = Mesh->GetRefSkeleton();
		const int32 NumBones = RefSkel.GetNum();
		const TArray<FTransform>& LocalPose = RefSkel.GetRefBonePose();
		TArray<FTransform> CompSpace;
		CompSpace.SetNum(NumBones);

		for (int32 i = 0; i < NumBones; ++i)
		{
			const int32 ParentIdx = RefSkel.GetParentIndex(i);
			CompSpace[i] = (ParentIdx >= 0 && ParentIdx < i) ? (LocalPose[i] * CompSpace[ParentIdx]) : LocalPose[i];
			Refs.Positions.Add(RefSkel.GetBoneName(i), CompSpace[i].GetLocation());
		}

		const float MinZ = Refs.Bounds.Min.Z;
		const float Height = FMath::Max(Refs.Bounds.GetSize().Z, 120.0f);
		auto ResolveZ = [&](const FName& BoneName, float FallbackFrac) -> float
		{
			if (const FVector* Pos = Refs.Positions.Find(BoneName))
			{
				return static_cast<float>(Pos->Z);
			}
			return MinZ + Height * FallbackFrac;
		};

		Refs.ZPelvis = ResolveZ(TEXT("pelvis"), 0.52f);
		Refs.ZSpine02 = ResolveZ(TEXT("spine_02"), 0.64f);
		Refs.ZSpine03 = ResolveZ(TEXT("spine_03"), 0.70f);
		Refs.ZSpine04 = ResolveZ(TEXT("spine_04"), 0.76f);
		Refs.ZCalf = ResolveZ(TEXT("calf_l"), 0.26f);

		if (const FVector* ClavL = Refs.Positions.Find(TEXT("clavicle_l")))
		{
			Refs.ZClav = static_cast<float>(ClavL->Z);
		}
		else if (const FVector* ClavR = Refs.Positions.Find(TEXT("clavicle_r")))
		{
			Refs.ZClav = static_cast<float>(ClavR->Z);
		}
		else
		{
			Refs.ZClav = ResolveZ(TEXT("neck_01"), 0.83f);
		}
		return Refs;
	}

	static FString ResolveSectionSlotName(const USkeletalMesh* Mesh, int32 MaterialIndex)
	{
		const TArray<FSkeletalMaterial>& Mats = Mesh->GetMaterials();
		if (Mats.IsValidIndex(MaterialIndex))
		{
			return Mats[MaterialIndex].MaterialSlotName.ToString();
		}
		return FString::Printf(TEXT("Section_%d"), MaterialIndex);
	}

	static int32 CountPhysicsCapsules(const UPhysicsAsset* PhysicsAsset)
	{
		if (!PhysicsAsset)
		{
			return 0;
		}
		int32 Count = 0;
		for (const TObjectPtr<USkeletalBodySetup>& BodySetup : PhysicsAsset->SkeletalBodySetups)
		{
			if (BodySetup)
			{
				Count += BodySetup->AggGeom.SphylElems.Num() + BodySetup->AggGeom.SphereElems.Num();
			}
		}
		return Count;
	}

	static int32 FindMatchingSectionOnLod(const FSkeletalMeshLODModel& LodModel, uint16 MaterialIndex)
	{
		for (int32 SecIdx = 0; SecIdx < LodModel.Sections.Num(); ++SecIdx)
		{
			if (LodModel.Sections[SecIdx].MaterialIndex == MaterialIndex)
			{
				return SecIdx;
			}
		}
		return INDEX_NONE;
	}

	static int32 SelectSimSourceLod(const FSkeletalMeshModel* Model, uint16 MaterialIndex, int32 MaxSimVerts, int32& OutSectionIdx)
	{
		const int32 MaxCandidateLod = FMath::Min(2, Model->LODModels.Num() - 1);
		int32 FallbackLod = 0;
		int32 FallbackSec = FindMatchingSectionOnLod(Model->LODModels[0], MaterialIndex);
		int32 FallbackVerts = (FallbackSec != INDEX_NONE) ? Model->LODModels[0].Sections[FallbackSec].SoftVertices.Num() : MAX_int32;

		for (int32 LodIdx = 0; LodIdx <= MaxCandidateLod; ++LodIdx)
		{
			const int32 SecIdx = FindMatchingSectionOnLod(Model->LODModels[LodIdx], MaterialIndex);
			if (SecIdx == INDEX_NONE)
			{
				continue;
			}
			const int32 Verts = Model->LODModels[LodIdx].Sections[SecIdx].SoftVertices.Num();
			if (Verts > 0 && Verts <= MaxSimVerts)
			{
				OutSectionIdx = SecIdx;
				return LodIdx;
			}
			if (Verts > 0 && Verts < FallbackVerts)
			{
				FallbackVerts = Verts;
				FallbackLod = LodIdx;
				FallbackSec = SecIdx;
			}
		}

		OutSectionIdx = FallbackSec;
		return FallbackLod;
	}

	static void PaintSectionWeightMaps(
		UClothingAssetCommon* ClothAsset,
		EGarmentSectionKind Kind,
		const FBoneRefs& Refs,
		int32& OutDynamicVerts,
		int32& OutPinnedVerts)
	{
		OutDynamicVerts = 0;
		OutPinnedVerts = 0;
		if (!ClothAsset || ClothAsset->LodData.Num() == 0)
		{
			return;
		}

		FClothLODDataCommon& ClothLod = ClothAsset->LodData[0];
		const FClothPhysicalMeshData& PhysMesh = ClothLod.PhysicalMeshData;
		const int32 NumVerts = PhysMesh.Vertices.Num();

		FPointWeightMap MaxDistMap(NumVerts, 0.0f);
		MaxDistMap.Name = TEXT("MaxDistance");
		MaxDistMap.CurrentTarget = static_cast<uint8>(EWeightMapTargetCommon::MaxDistance);
		MaxDistMap.bEnabled = true;

		FPointWeightMap BackstopDistMap(NumVerts, 0.0f);
		BackstopDistMap.Name = TEXT("BackstopDistance");
		BackstopDistMap.CurrentTarget = static_cast<uint8>(EWeightMapTargetCommon::BackstopDistance);
		BackstopDistMap.bEnabled = true;

		FPointWeightMap BackstopRadMap(NumVerts, 0.0f);
		BackstopRadMap.Name = TEXT("BackstopRadius");
		BackstopRadMap.CurrentTarget = static_cast<uint8>(EWeightMapTargetCommon::BackstopRadius);
		BackstopRadMap.bEnabled = true;

		FPointWeightMap AnimDriveMap(NumVerts, 0.35f);
		AnimDriveMap.Name = TEXT("AnimDriveStiffness");
		AnimDriveMap.CurrentTarget = static_cast<uint8>(EWeightMapTargetCommon::AnimDriveStiffness);
		AnimDriveMap.bEnabled = true;

		const FVector* HandLPos = Refs.Positions.Find(TEXT("hand_l"));
		const FVector* HandRPos = Refs.Positions.Find(TEXT("hand_r"));
		const FVector* FootLPos = Refs.Positions.Find(TEXT("foot_l"));
		const FVector* FootRPos = Refs.Positions.Find(TEXT("foot_r"));
		const FVector* UpperArmL = Refs.Positions.Find(TEXT("upperarm_l"));
		const FVector* LowerArmL = Refs.Positions.Find(TEXT("lowerarm_l"));
		const FVector* UpperArmR = Refs.Positions.Find(TEXT("upperarm_r"));
		const FVector* LowerArmR = Refs.Positions.Find(TEXT("lowerarm_r"));

		float ScarfMinZ = 0.0f;
		float ScarfMaxZ = 0.0f;
		if (Kind == EGarmentSectionKind::Scarf && NumVerts > 0)
		{
			ScarfMinZ = static_cast<float>(PhysMesh.Vertices[0].Z);
			ScarfMaxZ = ScarfMinZ;
			for (int32 i = 1; i < NumVerts; ++i)
			{
				const float Z = static_cast<float>(PhysMesh.Vertices[i].Z);
				ScarfMinZ = FMath::Min(ScarfMinZ, Z);
				ScarfMaxZ = FMath::Max(ScarfMaxZ, Z);
			}
		}
		const float ScarfPinZ = FMath::Lerp(ScarfMinZ, ScarfMaxZ, 0.65f);

		for (int32 i = 0; i < NumVerts; ++i)
		{
			const FVector V(PhysMesh.Vertices[i]);

			float ArmWeight = 0.0f;
			float HandWeight = 0.0f;
			float TorsoWeight = 0.0f;
			float LegWeight = 0.0f;

			if (PhysMesh.BoneData.IsValidIndex(i))
			{
				const FClothVertBoneData& BD = PhysMesh.BoneData[i];
				for (int32 Inf = 0; Inf < static_cast<int32>(FClothVertBoneData::MaxTotalInfluences); ++Inf)
				{
					const uint16 UsedIdx = BD.BoneIndices[Inf];
					const float W = BD.BoneWeights[Inf];
					if (W <= 0.0f || !ClothAsset->UsedBoneNames.IsValidIndex(UsedIdx))
					{
						continue;
					}
					const FString BoneLower = ClothAsset->UsedBoneNames[UsedIdx].ToString().ToLower();
					if (BoneLower.Contains(TEXT("hand"))
						|| BoneLower.Contains(TEXT("wrist"))
						|| BoneLower.Contains(TEXT("thumb"))
						|| BoneLower.Contains(TEXT("index"))
						|| BoneLower.Contains(TEXT("middle"))
						|| BoneLower.Contains(TEXT("ring"))
						|| BoneLower.Contains(TEXT("pinky"))
						|| BoneLower.Contains(TEXT("metacarpal")))
					{
						HandWeight += W;
					}
					else if (BoneLower.Contains(TEXT("upperarm")) || BoneLower.Contains(TEXT("lowerarm")))
					{
						ArmWeight += W;
					}
					else if (BoneLower.Contains(TEXT("thigh")) || BoneLower.Contains(TEXT("calf")))
					{
						LegWeight += W;
					}
					else if (BoneLower.Contains(TEXT("spine")) || BoneLower.Contains(TEXT("pelvis")) || BoneLower.Contains(TEXT("clavicle")))
					{
						TorsoWeight += W;
					}
				}
			}

			const bool bNearHand = (HandLPos && FVector::Dist(V, *HandLPos) < 14.0f)
				|| (HandRPos && FVector::Dist(V, *HandRPos) < 14.0f);
			const bool bNearFoot = (FootLPos && FVector::Dist(V, *FootLPos) < 14.0f)
				|| (FootRPos && FVector::Dist(V, *FootRPos) < 14.0f);

			float MaxDist = 0.0f;
			float BackstopDist = 0.0f;
			float BackstopRad = 0.0f;
			float AnimDrive = 0.35f;

			if (Kind == EGarmentSectionKind::Jacket)
			{
				const bool bSleeve = ArmWeight > 0.45f;
				if (V.Z >= Refs.ZSpine03 || HandWeight > 0.25f || bNearHand)
				{
					MaxDist = 0.0f;
				}
				else if (bSleeve)
				{
					float ArmAxisZ = static_cast<float>(V.Z);
					float ArmDist = 100.0f;
					if (V.Y >= 0.0f && UpperArmR && LowerArmR)
					{
						ArmDist = DistPointToSegment(V, *UpperArmR, *LowerArmR);
						ArmAxisZ = static_cast<float>(0.5 * (UpperArmR->Z + LowerArmR->Z));
					}
					else if (UpperArmL && LowerArmL)
					{
						ArmDist = DistPointToSegment(V, *UpperArmL, *LowerArmL);
						ArmAxisZ = static_cast<float>(0.5 * (UpperArmL->Z + LowerArmL->Z));
					}
					else if (UpperArmR && LowerArmR)
					{
						ArmDist = DistPointToSegment(V, *UpperArmR, *LowerArmR);
						ArmAxisZ = static_cast<float>(0.5 * (UpperArmR->Z + LowerArmR->Z));
					}
					const float SleeveSlack = SmoothStep(5.0f, 14.0f, ArmDist);
					const float UnderBias = (V.Z < ArmAxisZ) ? 1.0f : 0.45f;
					MaxDist = 3.0f * SleeveSlack * UnderBias;
					BackstopDist = 0.5f;
					BackstopRad = 3.0f;
					AnimDrive = 0.32f;
				}
				else if (V.Z >= Refs.ZPelvis)
				{
					const float T = SmoothStep(Refs.ZSpine03, Refs.ZPelvis, static_cast<float>(V.Z));
					const float ChestScale = (FMath::Abs(V.Y) < 9.0f && V.Z > Refs.ZSpine02) ? 0.55f : 1.0f;
					MaxDist = 3.5f * T * ChestScale;
					BackstopDist = 0.5f;
					BackstopRad = 3.0f;
					AnimDrive = FMath::Lerp(0.35f, 0.22f, T);
				}
				else
				{
					const float T = SmoothStep(Refs.ZPelvis, Refs.ZPelvis - 22.0f, static_cast<float>(V.Z));
					MaxDist = FMath::Lerp(3.5f, 12.0f, T);
					BackstopDist = 0.5f;
					BackstopRad = 3.0f;
					AnimDrive = FMath::Lerp(0.22f, 0.10f, T);
				}
			}
			else if (Kind == EGarmentSectionKind::LabCoat)
			{
				const bool bSleeve = ArmWeight > 0.45f;
				if (V.Z >= Refs.ZSpine04 || HandWeight > 0.25f || bNearHand)
				{
					MaxDist = 0.0f;
				}
				else if (bSleeve)
				{
					const float UnderBias = (V.Z < Refs.ZSpine03) ? 1.0f : 0.55f;
					MaxDist = 3.5f * UnderBias;
					BackstopDist = 0.5f;
					BackstopRad = 4.0f;
					AnimDrive = 0.25f;
				}
				else if (V.Z >= Refs.ZPelvis)
				{
					const float T = SmoothStep(Refs.ZSpine04, Refs.ZPelvis, static_cast<float>(V.Z));
					MaxDist = 5.5f * T;
					BackstopDist = 0.5f;
					BackstopRad = 4.0f;
					AnimDrive = FMath::Lerp(0.25f, 0.14f, T);
				}
				else
				{
					const float T = SmoothStep(Refs.ZPelvis, Refs.ZCalf, static_cast<float>(V.Z));
					MaxDist = FMath::Lerp(5.5f, 22.0f, T);
					BackstopDist = 0.5f;
					BackstopRad = 4.0f;
					AnimDrive = FMath::Lerp(0.14f, 0.05f, T);
				}
			}
			else if (Kind == EGarmentSectionKind::Pants)
			{
				if (V.Z >= Refs.ZPelvis - 9.0f || V.Z <= Refs.ZCalf - 10.0f || bNearFoot)
				{
					MaxDist = 0.0f;
				}
				else
				{
					const float TopZ = Refs.ZPelvis - 9.0f;
					const float BotZ = Refs.ZCalf - 10.0f;
					const float NormZ = FMath::Clamp((static_cast<float>(V.Z) - BotZ) / FMath::Max(TopZ - BotZ, 1.0f), 0.0f, 1.0f);
					const float Bell = FMath::Sin(NormZ * PI);
					const float InnerCrotchDamp = FMath::Clamp(static_cast<float>(FMath::Abs(V.Y) / 7.5f), 0.2f, 1.0f);
					MaxDist = 3.0f * Bell * InnerCrotchDamp;
					BackstopDist = 0.3f;
					BackstopRad = 2.5f;
					AnimDrive = 0.35f;
				}
			}
			else if (Kind == EGarmentSectionKind::Scarf)
			{
				if (V.Z >= ScarfPinZ)
				{
					MaxDist = 0.0f;
				}
				else
				{
					const float T = SmoothStep(ScarfPinZ, ScarfMinZ, static_cast<float>(V.Z));
					MaxDist = 10.0f * T;
					BackstopDist = 0.4f;
					BackstopRad = 2.5f;
					AnimDrive = 0.08f;
				}
			}

			MaxDistMap.Values[i] = MaxDist;
			if (MaxDist > 0.01f)
			{
				BackstopDistMap.Values[i] = BackstopDist;
				BackstopRadMap.Values[i] = BackstopRad;
				AnimDriveMap.Values[i] = AnimDrive;
				++OutDynamicVerts;
			}
			else
			{
				BackstopDistMap.Values[i] = 0.0f;
				BackstopRadMap.Values[i] = 0.0f;
				AnimDriveMap.Values[i] = 1.0f;
				++OutPinnedVerts;
			}
		}

		ClothLod.PointWeightMaps.Reset();
		ClothLod.PointWeightMaps.Add(MoveTemp(MaxDistMap));
		ClothLod.PointWeightMaps.Add(MoveTemp(BackstopDistMap));
		ClothLod.PointWeightMaps.Add(MoveTemp(BackstopRadMap));
		ClothLod.PointWeightMaps.Add(MoveTemp(AnimDriveMap));
	}

	static void ConfigureChaosClothConfigs(UClothingAssetCommon* ClothAsset, EGarmentSectionKind Kind)
	{
		if (!ClothAsset)
		{
			return;
		}
		if (UChaosClothConfig* Config = ClothAsset->GetClothConfig<UChaosClothConfig>())
		{
			const bool bHeavyGarment = (Kind == EGarmentSectionKind::Jacket || Kind == EGarmentSectionKind::Pants);
			Config->MassMode = EClothMassMode::Density;
			Config->Density = bHeavyGarment ? 0.42f : (Kind == EGarmentSectionKind::LabCoat ? 0.25f : 0.22f);
			Config->EdgeStiffnessWeighted = { 0.95f, 1.0f };
			Config->BendingStiffnessWeighted = bHeavyGarment ? FChaosClothWeightedValue{ 0.55f, 0.75f } : FChaosClothWeightedValue{ 0.35f, 0.55f };
			Config->bUseBendingElements = true;
			Config->BucklingRatio = 0.25f;
			Config->BucklingStiffnessWeighted = { 0.25f, 0.35f };
			Config->AreaStiffnessWeighted = { 0.85f, 0.95f };
			Config->TetherStiffness = { 0.9f, 1.0f };
			Config->TetherScale = { 1.0f, 1.02f };
			Config->bUseGeodesicDistance = true;
			Config->CollisionThickness = 1.2f;
			Config->FrictionCoefficient = 0.55f;
			Config->bUseLegacyBackstop = false;
			Config->bUseSelfCollisions = false;
			Config->DampingCoefficient = 0.04f;
			Config->LocalDampingCoefficient = 0.15f;
			Config->Drag = { 0.06f, 0.12f };
			Config->Lift = { 0.04f, 0.08f };
			Config->GravityScale = 1.0f;
			Config->AnimDriveStiffness = { 0.0f, 1.0f };
			Config->AnimDriveDamping = { 0.25f, 0.25f };
			Config->LinearVelocityScale = FVector(0.55);
			Config->AngularVelocityScale = 0.55f;
			Config->bEnableLinearVelocityClamping = true;
			Config->MaxLinearVelocity = FVector3f(600.0f, 600.0f, 600.0f);
		}
		if (UChaosClothSharedSimConfig* Shared = ClothAsset->GetClothConfig<UChaosClothSharedSimConfig>())
		{
			Shared->IterationCount = 2;
			Shared->MaxIterationCount = 4;
			Shared->SubdivisionCount = 2;
			Shared->bUseLocalSpaceSimulation = true;
		}
	}
#endif
}

FString UAshfallClothAuthoringLibrary::BuildChaosClothForOutfit(
	USkeletalMesh* SkeletalMesh,
	UPhysicsAsset* PhysicsAsset,
	const FString& GarmentProfile,
	int32 MaxSimVerts)
{
	TArray<TSharedPtr<FJsonValue>> SectionsBoundJson;
	TArray<TSharedPtr<FJsonValue>> SkippedSectionsJson;

#if !WITH_EDITOR
	return AshfallClothAuthoringInternal::SerializeResultJson(false, SectionsBoundJson, SkippedSectionsJson, 0, TEXT("BuildChaosClothForOutfit requires an editor build."));
#else
	if (!SkeletalMesh)
	{
		return AshfallClothAuthoringInternal::SerializeResultJson(false, SectionsBoundJson, SkippedSectionsJson, 0, TEXT("SkeletalMesh is null."));
	}

	FSkeletalMeshModel* Model = SkeletalMesh->GetImportedModel();
	if (!Model || Model->LODModels.Num() == 0)
	{
		return AshfallClothAuthoringInternal::SerializeResultJson(false, SectionsBoundJson, SkippedSectionsJson, 0, TEXT("SkeletalMesh has no imported LOD models."));
	}

	// Idempotent cleanup of any prior clothing assets bound to this SkeletalMesh.
	for (int32 LodIdx = 0; LodIdx < Model->LODModels.Num(); ++LodIdx)
	{
		const int32 NumSec = Model->LODModels[LodIdx].Sections.Num();
		for (int32 SecIdx = 0; SecIdx < NumSec; ++SecIdx)
		{
			if (SkeletalMesh->GetSectionClothingAsset(LodIdx, SecIdx))
			{
				SkeletalMesh->RemoveClothingAsset(LodIdx, SecIdx);
			}
		}
	}
	SkeletalMesh->SetMeshClothingAssets(TArray<UClothingAssetBase*>());

	if (PhysicsAsset)
	{
		SkeletalMesh->SetPhysicsAsset(PhysicsAsset);
	}

	const int32 PhysicsCapsules = AshfallClothAuthoringInternal::CountPhysicsCapsules(SkeletalMesh->GetPhysicsAsset());
	const AshfallClothAuthoringInternal::FBoneRefs Refs = AshfallClothAuthoringInternal::ExtractBoneRefs(SkeletalMesh);
	const int32 ClampedMaxVerts = FMath::Max(MaxSimVerts, 200);

	UClothingAssetFactory* Factory = NewObject<UClothingAssetFactory>(GetTransientPackage());
	if (!Factory)
	{
		return AshfallClothAuthoringInternal::SerializeResultJson(false, SectionsBoundJson, SkippedSectionsJson, PhysicsCapsules, TEXT("Failed to allocate UClothingAssetFactory."));
	}

	// Snapshot LOD 0 section metadata before creating/binding assets so indices stay aligned.
	struct FLod0SectionSpec
	{
		int32 SectionIdx = 0;
		uint16 MaterialIndex = 0;
		FString SlotName;
		AshfallClothAuthoringInternal::EGarmentSectionKind Kind = AshfallClothAuthoringInternal::EGarmentSectionKind::Skip;
	};
	TArray<FLod0SectionSpec> Specs;
	const FSkeletalMeshLODModel& Lod0 = Model->LODModels[0];
	for (int32 SecIdx = 0; SecIdx < Lod0.Sections.Num(); ++SecIdx)
	{
		const FSkelMeshSection& Sec = Lod0.Sections[SecIdx];
		if (Sec.bDisabled || Sec.NumTriangles == 0)
		{
			continue;
		}
		const FString SlotName = AshfallClothAuthoringInternal::ResolveSectionSlotName(SkeletalMesh, Sec.MaterialIndex);
		const AshfallClothAuthoringInternal::EGarmentSectionKind Kind = AshfallClothAuthoringInternal::ClassifySection(SlotName, GarmentProfile);
		if (Kind == AshfallClothAuthoringInternal::EGarmentSectionKind::Skip)
		{
			SkippedSectionsJson.Add(MakeShared<FJsonValueString>(SlotName));
			continue;
		}
		Specs.Add({ SecIdx, Sec.MaterialIndex, SlotName, Kind });
	}

	if (Specs.Num() == 0)
	{
		return AshfallClothAuthoringInternal::SerializeResultJson(false, SectionsBoundJson, SkippedSectionsJson, PhysicsCapsules, TEXT("No eligible garment sections found on LOD 0."));
	}

	for (const FLod0SectionSpec& Spec : Specs)
	{
		int32 SimSourceSec = INDEX_NONE;
		const int32 SimSourceLod = AshfallClothAuthoringInternal::SelectSimSourceLod(Model, Spec.MaterialIndex, ClampedMaxVerts, SimSourceSec);
		if (SimSourceSec == INDEX_NONE)
		{
			SkippedSectionsJson.Add(MakeShared<FJsonValueString>(Spec.SlotName));
			continue;
		}

		FSkeletalMeshClothBuildParams Params;
		Params.LodIndex = SimSourceLod;
		Params.SourceSection = SimSourceSec;
		Params.bRemoveFromMesh = false;
		Params.AssetName = FString::Printf(TEXT("Cloth_%s_Sec%d"), *SkeletalMesh->GetName(), Spec.SectionIdx);
		Params.PhysicsAsset = PhysicsAsset ? PhysicsAsset : SkeletalMesh->GetPhysicsAsset();

		UClothingAssetCommon* ClothAsset = Cast<UClothingAssetCommon>(Factory->CreateFromSkeletalMesh(SkeletalMesh, Params));
		if (!ClothAsset || ClothAsset->LodData.Num() == 0)
		{
			return AshfallClothAuthoringInternal::SerializeResultJson(
				false,
				SectionsBoundJson,
				SkippedSectionsJson,
				PhysicsCapsules,
				FString::Printf(TEXT("CreateFromSkeletalMesh failed for section %s (LOD %d sec %d)."), *Spec.SlotName, SimSourceLod, SimSourceSec));
		}

		SkeletalMesh->AddClothingAsset(ClothAsset);
		ClothAsset->PostUpdateAllAssets();

		int32 DynamicVerts = 0;
		int32 PinnedVerts = 0;
		AshfallClothAuthoringInternal::PaintSectionWeightMaps(ClothAsset, Spec.Kind, Refs, DynamicVerts, PinnedVerts);
		AshfallClothAuthoringInternal::ConfigureChaosClothConfigs(ClothAsset, Spec.Kind);

		TArray<TSharedPtr<FJsonValue>> LodsBoundJson;
		FString BindErr;
		if (!FSkeletalMeshClothingSystemUtilities::AssignClothingToSection(SkeletalMesh, ClothAsset, 0, Spec.SectionIdx, 0, &BindErr))
		{
			return AshfallClothAuthoringInternal::SerializeResultJson(
				false,
				SectionsBoundJson,
				SkippedSectionsJson,
				PhysicsCapsules,
				FString::Printf(TEXT("AssignClothingToSection LOD 0 failed for %s: %s"), *Spec.SlotName, *BindErr));
		}
		LodsBoundJson.Add(MakeShared<FJsonValueNumber>(0));

		if (Model->LODModels.Num() > 1)
		{
			const int32 Lod1Sec = AshfallClothAuthoringInternal::FindMatchingSectionOnLod(Model->LODModels[1], Spec.MaterialIndex);
			if (Lod1Sec != INDEX_NONE)
			{
				FString Lod1Err;
				if (FSkeletalMeshClothingSystemUtilities::AssignClothingToSection(SkeletalMesh, ClothAsset, 1, Lod1Sec, 0, &Lod1Err))
				{
					LodsBoundJson.Add(MakeShared<FJsonValueNumber>(1));
				}
			}
		}

		ClothAsset->ApplyParameterMasks(true, true);
		ClothAsset->InvalidateFlaggedCachedData(EClothingCachedDataFlagsCommon::All);

		TSharedRef<FJsonObject> SecObj = MakeShared<FJsonObject>();
		SecObj->SetStringField(TEXT("slot"), Spec.SlotName);
		SecObj->SetStringField(TEXT("profile"), AshfallClothAuthoringInternal::KindToString(Spec.Kind));
		SecObj->SetNumberField(TEXT("simLod"), SimSourceLod);
		SecObj->SetNumberField(TEXT("simVerts"), ClothAsset->LodData[0].PhysicalMeshData.Vertices.Num());
		SecObj->SetNumberField(TEXT("dynamicVerts"), DynamicVerts);
		SecObj->SetNumberField(TEXT("pinnedVerts"), PinnedVerts);
		SecObj->SetArrayField(TEXT("lodsBound"), LodsBoundJson);
		SectionsBoundJson.Add(MakeShared<FJsonValueObject>(SecObj));
	}

	SkeletalMesh->MarkPackageDirty();
	return AshfallClothAuthoringInternal::SerializeResultJson(true, SectionsBoundJson, SkippedSectionsJson, PhysicsCapsules, FString());
#endif
}
