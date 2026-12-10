#include "Characters/AshfallWardrobeComponent.h"

#include "Ashfall.h"
#include "Animation/Skeleton.h"
#include "Characters/AshfallMetaHumanFaceAnimInstance.h"
#include "Characters/AshfallWardrobeData.h"
#include "Components/MeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Game/AshfallCharacterModel.h"
#include "GameFramework/Character.h"
#include "GroomAsset.h"
#include "GroomBindingAsset.h"
#include "GroomComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SkeletalMergingLibrary.h"

namespace AshfallWardrobeInternal
{
	static constexpr EAshfallBodyMaskZone AllZones[] = {
		EAshfallBodyMaskZone::Head,
		EAshfallBodyMaskZone::Torso,
		EAshfallBodyMaskZone::UpperArms,
		EAshfallBodyMaskZone::Forearms,
		EAshfallBodyMaskZone::Hands,
		EAshfallBodyMaskZone::Pelvis,
		EAshfallBodyMaskZone::Legs,
		EAshfallBodyMaskZone::Feet
	};

	static bool ShouldHideBodySlot(FName SlotName, int32 BodyMask)
	{
		if (SlotName == TEXT("MAT_Body_Head")
			|| SlotName == TEXT("MAT_Body_Eyes")
			|| SlotName == TEXT("MAT_Body_Eyebrows")
			|| SlotName == TEXT("MAT_Body_Eyelashes")
			|| SlotName == TEXT("MAT_Body_Teeth"))
		{
			return FAshfallWardrobeMaskHelper::IsZoneMasked(BodyMask, EAshfallBodyMaskZone::Head);
		}
		if (SlotName == TEXT("MAT_Body_Torso"))
		{
			return FAshfallWardrobeMaskHelper::IsZoneMasked(BodyMask, EAshfallBodyMaskZone::Torso);
		}
		if (SlotName == TEXT("MAT_Body_Arms"))
		{
			return FAshfallWardrobeMaskHelper::IsZoneMasked(BodyMask, EAshfallBodyMaskZone::UpperArms)
				&& FAshfallWardrobeMaskHelper::IsZoneMasked(BodyMask, EAshfallBodyMaskZone::Forearms);
		}
		if (SlotName == TEXT("MAT_Body_Hands"))
		{
			return FAshfallWardrobeMaskHelper::IsZoneMasked(BodyMask, EAshfallBodyMaskZone::Hands);
		}
		if (SlotName == TEXT("MAT_Body_Legs"))
		{
			return FAshfallWardrobeMaskHelper::IsZoneMasked(BodyMask, EAshfallBodyMaskZone::Legs);
		}
		if (SlotName == TEXT("MAT_Body_Feet"))
		{
			return FAshfallWardrobeMaskHelper::IsZoneMasked(BodyMask, EAshfallBodyMaskZone::Feet);
		}
		return false;
	}

	static bool StylesEqual(const FAshfallGarmentStyleOverride& A, const FAshfallGarmentStyleOverride& B)
	{
		return A.bOverridePrimaryTint == B.bOverridePrimaryTint
			&& A.bOverrideSecondaryTint == B.bOverrideSecondaryTint
			&& (!A.bOverridePrimaryTint || A.PrimaryTint.Equals(B.PrimaryTint, 1e-3f))
			&& (!A.bOverrideSecondaryTint || A.SecondaryTint.Equals(B.SecondaryTint, 1e-3f))
			&& FMath::IsNearlyEqual(A.WearAmount, B.WearAmount, 1e-3f)
			&& FMath::IsNearlyEqual(A.DustAmount, B.DustAmount, 1e-3f)
			&& FMath::IsNearlyEqual(A.RoughnessBias, B.RoughnessBias, 1e-3f);
	}

	static bool TryParseColorValue(const TSharedPtr<FJsonValue>& Value, FLinearColor& OutColor)
	{
		if (!Value.IsValid())
		{
			return false;
		}
		if (Value->Type == EJson::Array)
		{
			const TArray<TSharedPtr<FJsonValue>>& Arr = Value->AsArray();
			if (Arr.Num() >= 3)
			{
				const float R = static_cast<float>(Arr[0]->AsNumber());
				const float G = static_cast<float>(Arr[1]->AsNumber());
				const float B = static_cast<float>(Arr[2]->AsNumber());
				const float A = Arr.Num() >= 4 ? static_cast<float>(Arr[3]->AsNumber()) : 1.0f;
				OutColor = FLinearColor(R, G, B, A);
				return true;
			}
		}
		else if (Value->Type == EJson::Object)
		{
			const TSharedPtr<FJsonObject> Obj = Value->AsObject();
			double R = 1.0, G = 1.0, B = 1.0, A = 1.0;
			if (Obj.IsValid() && Obj->TryGetNumberField(TEXT("r"), R) && Obj->TryGetNumberField(TEXT("g"), G) && Obj->TryGetNumberField(TEXT("b"), B))
			{
				Obj->TryGetNumberField(TEXT("a"), A);
				OutColor = FLinearColor(static_cast<float>(R), static_cast<float>(G), static_cast<float>(B), static_cast<float>(A));
				return true;
			}
		}
		else if (Value->Type == EJson::String)
		{
			const FString Hex = Value->AsString();
			if (!Hex.IsEmpty())
			{
				OutColor = FLinearColor(FColor::FromHex(Hex));
				return true;
			}
		}
		return false;
	}

	static bool TryParseStyleObject(const FJsonObject& StyleObj, FAshfallGarmentStyleOverride& OutStyle)
	{
		bool bAny = false;
		if (const TSharedPtr<FJsonValue> PrimaryVal = StyleObj.TryGetField(TEXT("primaryTint")))
		{
			if (TryParseColorValue(PrimaryVal, OutStyle.PrimaryTint))
			{
				OutStyle.bOverridePrimaryTint = true;
				bAny = true;
			}
		}
		if (const TSharedPtr<FJsonValue> SecondaryVal = StyleObj.TryGetField(TEXT("secondaryTint")))
		{
			if (TryParseColorValue(SecondaryVal, OutStyle.SecondaryTint))
			{
				OutStyle.bOverrideSecondaryTint = true;
				bAny = true;
			}
		}
		double Num = 0.0;
		if (StyleObj.TryGetNumberField(TEXT("wearAmount"), Num) || StyleObj.TryGetNumberField(TEXT("wear"), Num))
		{
			OutStyle.WearAmount = FMath::Clamp(static_cast<float>(Num), 0.0f, 1.0f);
			bAny = true;
		}
		if (StyleObj.TryGetNumberField(TEXT("dustAmount"), Num) || StyleObj.TryGetNumberField(TEXT("dust"), Num))
		{
			OutStyle.DustAmount = FMath::Clamp(static_cast<float>(Num), 0.0f, 1.0f);
			bAny = true;
		}
		if (StyleObj.TryGetNumberField(TEXT("roughnessBias"), Num))
		{
			OutStyle.RoughnessBias = FMath::Clamp(static_cast<float>(Num), -0.5f, 0.5f);
			bAny = true;
		}
		return bAny;
	}

	template <typename T>
	static T* LoadAssetFromNormalizedPath(const FString& RawPath, bool bLoadSync)
	{
		const FString ObjPath = FAshfallWardrobeMaskHelper::NormalizeAssetPath(RawPath, false);
		if (ObjPath.IsEmpty())
		{
			return nullptr;
		}
		if (!bLoadSync)
		{
			return FindObject<T>(nullptr, *ObjPath);
		}
		FString PkgPath;
		if (ObjPath.Split(TEXT("."), &PkgPath, nullptr) && PkgPath.StartsWith(TEXT("/Game/")) && !FPackageName::DoesPackageExist(PkgPath))
		{
			return FindObject<T>(nullptr, *ObjPath);
		}
		return LoadObject<T>(nullptr, *ObjPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
	}

	static void RefreshLeaderRequiredBones(USkeletalMeshComponent* Leader)
	{
		if (Leader && Leader->GetSkeletalMeshAsset())
		{
			Leader->RecalcRequiredBones(FMath::Max(0, Leader->GetPredictedLODLevel()));
		}
	}

	static bool IsMetaHumanSkeletalMesh(const USkeletalMesh* MeshAsset)
	{
		return MeshAsset && MeshAsset->GetSkeleton()
			&& MeshAsset->GetSkeleton()->GetName().Contains(TEXT("metahuman_base_skel"));
	}

	static void SetLeaderMeshAssetClean(USkeletalMeshComponent* Leader, USkeletalMesh* NewMesh)
	{
		if (!Leader)
		{
			return;
		}
		if (Leader->GetSkeletalMeshAsset() != NewMesh)
		{
			Leader->EmptyOverrideMaterials();
			Leader->SetSkeletalMeshAsset(NewMesh);
		}
	}
}

void UAshfallWardrobeFollowerMeshComponent::GetAdditionalRequiredBonesForLeader(int32 LeaderLODIndex, TArray<FBoneIndexType>& InOutRequiredBones) const
{
	const FSkeletalMeshRenderData* SkeletalMeshRenderData = GetSkeletalMeshRenderData();
	if (!SkeletalMeshRenderData || SkeletalMeshRenderData->LODRenderData.Num() == 0)
	{
		return;
	}

	const int32 MinLODIndex = ComputeMinLOD();
	const int32 MaxLODIndex = FMath::Max(GetNumLODs() - 1, MinLODIndex);
	const int32 LODIndex = FMath::Clamp(LeaderLODIndex, MinLODIndex, MaxLODIndex);
	if (!SkeletalMeshRenderData->LODRenderData.IsValidIndex(LODIndex))
	{
		return;
	}

	const TArray<int32>& BoneMap = GetLeaderBoneMap();
	const TArray<FBoneIndexType>& FollowerReq = SkeletalMeshRenderData->LODRenderData[LODIndex].RequiredBones;
	TArray<FBoneIndexType> FollowerLeaderBones;
	FollowerLeaderBones.Reserve(FollowerReq.Num());
	for (const FBoneIndexType RequiredBone : FollowerReq)
	{
		if (BoneMap.IsValidIndex(RequiredBone))
		{
			const int32 LeaderBone = BoneMap[RequiredBone];
			if (LeaderBone != INDEX_NONE)
			{
				FollowerLeaderBones.Add(static_cast<FBoneIndexType>(LeaderBone));
			}
		}
	}

	if (FollowerLeaderBones.Num() > 0)
	{
		FollowerLeaderBones.Sort();
		int32 WriteIdx = 1;
		for (int32 ReadIdx = 1; ReadIdx < FollowerLeaderBones.Num(); ++ReadIdx)
		{
			if (FollowerLeaderBones[ReadIdx] != FollowerLeaderBones[WriteIdx - 1])
			{
				FollowerLeaderBones[WriteIdx++] = FollowerLeaderBones[ReadIdx];
			}
		}
		FollowerLeaderBones.SetNum(WriteIdx, EAllowShrinking::No);
		MergeInBoneIndexArrays(InOutRequiredBones, FollowerLeaderBones);
	}
}

UAshfallWardrobeComponent::UAshfallWardrobeComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UAshfallWardrobeComponent::BeginPlay()
{
	Super::BeginPlay();

	if (!DefaultOutfitPreset.IsNull() && EquippedItems.Num() == 0)
	{
		if (UAshfallOutfitPresetData* Preset = DefaultOutfitPreset.LoadSynchronous())
		{
			ApplyOutfitPreset(Preset, true);
		}
	}
}

USkeletalMeshComponent* UAshfallWardrobeComponent::ResolveLeaderMesh() const
{
	if (LeaderMeshOverride)
	{
		return LeaderMeshOverride.Get();
	}

	if (const AActor* Owner = GetOwner())
	{
		if (const ACharacter* CharacterOwner = Cast<ACharacter>(Owner))
		{
			if (USkeletalMeshComponent* CharMesh = CharacterOwner->GetMesh())
			{
				return CharMesh;
			}
		}
		return Owner->FindComponentByClass<USkeletalMeshComponent>();
	}

	return nullptr;
}

void UAshfallWardrobeComponent::SetLeaderMesh(USkeletalMeshComponent* InLeaderMesh)
{
	LeaderMeshOverride = InLeaderMesh;
	USkeletalMeshComponent* Leader = ResolveLeaderMesh();

	for (const TPair<EAshfallClothingSlot, TObjectPtr<USkeletalMeshComponent>>& Pair : SlotComponents)
	{
		if (USkeletalMeshComponent* Comp = Pair.Value.Get())
		{
			if (Leader)
			{
				if (Comp->GetAttachParent() != Leader)
				{
					Comp->AttachToComponent(Leader, FAttachmentTransformRules::SnapToTargetIncludingScale);
				}
				Comp->SetLeaderPoseComponent(Leader, true);
			}
			else
			{
				Comp->SetLeaderPoseComponent(nullptr);
			}
		}
	}

	if (USkeletalMeshComponent* MergedComp = MergedSlotComponent.Get())
	{
		if (Leader)
		{
			if (MergedComp->GetAttachParent() != Leader)
			{
				MergedComp->AttachToComponent(Leader, FAttachmentTransformRules::SnapToTargetIncludingScale);
			}
			MergedComp->SetLeaderPoseComponent(Leader, true);
		}
		else
		{
			MergedComp->SetLeaderPoseComponent(nullptr);
		}
	}

	if (USkeletalMeshComponent* FaceComp = FaceMeshComponent.Get())
	{
		if (Leader)
		{
			if (FaceComp->GetAttachParent() != Leader)
			{
				FaceComp->AttachToComponent(Leader, FAttachmentTransformRules::SnapToTargetIncludingScale);
			}
			FaceComp->AddTickPrerequisiteComponent(Leader);
		}
	}

	USceneComponent* GroomParent = FaceMeshComponent.Get() ? static_cast<USceneComponent*>(FaceMeshComponent.Get()) : static_cast<USceneComponent*>(Leader);
	for (const TObjectPtr<UGroomComponent>& GroomPtr : GroomComponents)
	{
		if (UGroomComponent* GroomComp = GroomPtr.Get())
		{
			if (GroomParent)
			{
				if (GroomComp->GetAttachParent() != GroomParent)
				{
					GroomComp->AttachToComponent(GroomParent, FAttachmentTransformRules::SnapToTargetIncludingScale);
				}
				GroomComp->AddTickPrerequisiteComponent(GroomParent);
			}
			GroomComp->SimulationSettings.bOverrideSettings = true;
			GroomComp->SetEnableSimulation(false);
		}
	}

	for (const TObjectPtr<USkeletalMeshComponent>& OutfitPtr : OutfitMeshComponents)
	{
		if (USkeletalMeshComponent* OutfitComp = OutfitPtr.Get())
		{
			if (Leader)
			{
				if (OutfitComp->GetAttachParent() != Leader)
				{
					OutfitComp->AttachToComponent(Leader, FAttachmentTransformRules::SnapToTargetIncludingScale);
				}
				OutfitComp->SetLeaderPoseComponent(Leader, true);
				if (OutfitComp->GetAllowClothActors())
				{
					OutfitComp->AddTickPrerequisiteComponent(Leader);
					OutfitComp->ForceClothNextUpdateTeleportAndReset();
				}
			}
			else
			{
				OutfitComp->SetLeaderPoseComponent(nullptr);
			}
		}
	}

	AshfallWardrobeInternal::RefreshLeaderRequiredBones(Leader);
	RefreshBodyMask();
}

bool UAshfallWardrobeComponent::ApplyOutfitPreset(const UAshfallOutfitPresetData* Preset, bool bLoadSync)
{
	if (!Preset)
	{
		return false;
	}

	const bool bPrevSuppress = bSuppressAutoMerge;
	bSuppressAutoMerge = true;

	ClearAllSlots();

	if (USkeletalMeshComponent* Leader = ResolveLeaderMesh())
	{
		if (!Preset->BaseBodyMesh.IsNull())
		{
			USkeletalMesh* BaseMesh = bLoadSync ? Preset->BaseBodyMesh.LoadSynchronous() : Preset->BaseBodyMesh.Get();
			if (BaseMesh)
			{
				AshfallWardrobeInternal::SetLeaderMeshAssetClean(Leader, BaseMesh);
			}
		}

		if (!Preset->SkinMaterialOverride.IsNull())
		{
			if (UMaterialInterface* SkinMat = bLoadSync ? Preset->SkinMaterialOverride.LoadSynchronous() : Preset->SkinMaterialOverride.Get())
			{
				ApplySkinMaterialToLeader(Leader, SkinMat);
			}
		}

		ActiveSkinTint = Preset->SkinTint;
		ApplySkinTintToLeader(Leader, ActiveSkinTint);

		for (const FAshfallBodyMorphEntry& Morph : Preset->BodyMorphs)
		{
			ApplyBodyMorphToLeader(Leader, Morph.MorphTargetName, Morph.Weight);
		}
	}
	else
	{
		ActiveSkinTint = Preset->SkinTint;
		for (const FAshfallBodyMorphEntry& Morph : Preset->BodyMorphs)
		{
			if (!Morph.MorphTargetName.IsNone())
			{
				ActiveBodyMorphs.Add(Morph.MorphTargetName, Morph.Weight);
			}
		}
	}

	for (const TPair<EAshfallClothingSlot, TSoftObjectPtr<UAshfallClothingItemData>>& Entry : Preset->Slots)
	{
		if (Entry.Value.IsNull())
		{
			continue;
		}
		UAshfallClothingItemData* Item = bLoadSync ? Entry.Value.LoadSynchronous() : Entry.Value.Get();
		if (Item)
		{
			const FAshfallGarmentStyleOverride* StyleOverride = Preset->SlotStyleOverrides.Find(Entry.Key);
			EquipItem(Item, StyleOverride, bLoadSync);
			PresetBaselineItems.Add(Item->Slot, Item);
			if (const FAshfallGarmentStyleOverride* Resolved = ResolvedStyles.Find(Item->Slot))
			{
				PresetBaselineStyles.Add(Item->Slot, *Resolved);
			}
		}
	}

	ActivePresetId = Preset->PresetId.IsNone() ? Preset->GetFName() : Preset->PresetId;
	RefreshBodyMask();

	bSuppressAutoMerge = bPrevSuppress;
	if (bMergeSlotsOnApply && !bSuppressAutoMerge)
	{
		TryMergeEquippedMeshes();
	}

	OnWardrobeChanged.Broadcast();
	return true;
}

bool UAshfallWardrobeComponent::ApplyModularConfigEntry(const FJsonObject& Entry, bool bLoadSync)
{
	bool bAppliedAnything = false;
	bool bWantMerge = bMergeSlotsOnApply;
	Entry.TryGetBoolField(TEXT("mergeSlots"), bWantMerge);

	const bool bPrevSuppress = bSuppressAutoMerge;
	bSuppressAutoMerge = true;

	bool bLoadedPreset = false;
	FString PresetPath;
	if (Entry.TryGetStringField(TEXT("preset"), PresetPath) && !PresetPath.IsEmpty())
	{
		if (UAshfallOutfitPresetData* Preset = AshfallWardrobeInternal::LoadAssetFromNormalizedPath<UAshfallOutfitPresetData>(PresetPath, bLoadSync))
		{
			bLoadedPreset = ApplyOutfitPreset(Preset, bLoadSync);
			bAppliedAnything |= bLoadedPreset;
		}
		else
		{
			ClearAllSlots();
			FString Leaf = PresetPath;
			int32 SlashIdx = INDEX_NONE;
			if (Leaf.FindLastChar(TEXT('/'), SlashIdx))
			{
				Leaf = Leaf.Mid(SlashIdx + 1);
			}
			int32 DotIdx = INDEX_NONE;
			if (Leaf.FindChar(TEXT('.'), DotIdx))
			{
				Leaf = Leaf.Left(DotIdx);
			}
			if (!Leaf.IsEmpty())
			{
				ActivePresetId = FName(*Leaf);
				bAppliedAnything = true;
			}
		}
	}
	else
	{
		ClearAllSlots();
	}

	USkeletalMeshComponent* Leader = ResolveLeaderMesh();

	FString BodyMeshPath;
	if (Entry.TryGetStringField(TEXT("baseBodyMesh"), BodyMeshPath) && !BodyMeshPath.IsEmpty())
	{
		if (USkeletalMesh* BodyMesh = AshfallWardrobeInternal::LoadAssetFromNormalizedPath<USkeletalMesh>(BodyMeshPath, bLoadSync))
		{
			if (Leader)
			{
				AshfallWardrobeInternal::SetLeaderMeshAssetClean(Leader, BodyMesh);
				if (AshfallWardrobeInternal::IsMetaHumanSkeletalMesh(BodyMesh))
				{
					Leader->SetDisablePostProcessBlueprint(true);
				}
				bAppliedAnything = true;
			}
		}
	}
	else if (Leader && !Leader->GetSkeletalMeshAsset())
	{
		FString ArchetypeStr;
		EAshfallBodyArchetype Archetype = EAshfallBodyArchetype::AdultMale;
		if (Entry.TryGetStringField(TEXT("archetype"), ArchetypeStr)
			&& FAshfallWardrobeMaskHelper::TryParseArchetype(ArchetypeStr, Archetype))
		{
			if (USkeletalMesh* BodyMesh = AshfallWardrobeInternal::LoadAssetFromNormalizedPath<USkeletalMesh>(
				FAshfallWardrobeMaskHelper::GetDefaultBodyMeshPath(Archetype), bLoadSync))
			{
				AshfallWardrobeInternal::SetLeaderMeshAssetClean(Leader, BodyMesh);
				bAppliedAnything = true;
			}
		}
	}

	FString SkinMatPath;
	if (Entry.TryGetStringField(TEXT("skinMaterial"), SkinMatPath) && !SkinMatPath.IsEmpty())
	{
		if (UMaterialInterface* SkinMat = AshfallWardrobeInternal::LoadAssetFromNormalizedPath<UMaterialInterface>(SkinMatPath, bLoadSync))
		{
			if (Leader)
			{
				ApplySkinMaterialToLeader(Leader, SkinMat);
				bAppliedAnything = true;
			}
		}
	}

	if (const TSharedPtr<FJsonValue> SkinTintVal = Entry.TryGetField(TEXT("skinTint")))
	{
		FLinearColor ParsedTint = FLinearColor::White;
		if (AshfallWardrobeInternal::TryParseColorValue(SkinTintVal, ParsedTint))
		{
			ActiveSkinTint = ParsedTint;
			if (Leader)
			{
				ApplySkinTintToLeader(Leader, ActiveSkinTint);
			}
			bAppliedAnything = true;
		}
	}

	// Accept both "morphs" and "bodyMorphs" (object map or array of {name, weight}).
	const TSharedPtr<FJsonObject>* MorphsObj = nullptr;
	if (Entry.TryGetObjectField(TEXT("morphs"), MorphsObj) || Entry.TryGetObjectField(TEXT("bodyMorphs"), MorphsObj))
	{
		for (const auto& Pair : (*MorphsObj)->Values)
		{
			if (Pair.Value.IsValid() && Pair.Value->Type == EJson::Number)
			{
				const FString KeyStr(Pair.Key);
				ApplyBodyMorphToLeader(Leader, FName(*KeyStr), static_cast<float>(Pair.Value->AsNumber()));
				bAppliedAnything = true;
			}
		}
	}
	else
	{
		const TArray<TSharedPtr<FJsonValue>>* MorphsArr = nullptr;
		if (Entry.TryGetArrayField(TEXT("morphs"), MorphsArr) || Entry.TryGetArrayField(TEXT("bodyMorphs"), MorphsArr))
		{
			for (const TSharedPtr<FJsonValue>& Val : *MorphsArr)
			{
				const TSharedPtr<FJsonObject> Obj = Val.IsValid() ? Val->AsObject() : nullptr;
				FString MorphName;
				double Weight = 0.0;
				if (Obj.IsValid() && Obj->TryGetStringField(TEXT("name"), MorphName) && Obj->TryGetNumberField(TEXT("weight"), Weight))
				{
					ApplyBodyMorphToLeader(Leader, FName(*MorphName), static_cast<float>(Weight));
					bAppliedAnything = true;
				}
			}
		}
	}

	// Parse slotStyles first so newly equipped slotItems get their override immediately.
	TMap<EAshfallClothingSlot, FAshfallGarmentStyleOverride> ParsedSlotStyles;
	const TSharedPtr<FJsonObject>* SlotStylesObj = nullptr;
	if (Entry.TryGetObjectField(TEXT("slotStyles"), SlotStylesObj))
	{
		for (const auto& Pair : (*SlotStylesObj)->Values)
		{
			const FString KeyStr(Pair.Key);
			EAshfallClothingSlot Slot = EAshfallClothingSlot::TorsoOuter;
			const TSharedPtr<FJsonObject> StyleJson = Pair.Value.IsValid() ? Pair.Value->AsObject() : nullptr;
			if (StyleJson.IsValid() && FAshfallWardrobeMaskHelper::TryParseSlotName(KeyStr, Slot))
			{
				FAshfallGarmentStyleOverride ParsedStyle;
				if (AshfallWardrobeInternal::TryParseStyleObject(*StyleJson, ParsedStyle))
				{
					ParsedSlotStyles.Add(Slot, ParsedStyle);
					bAppliedAnything = true;
				}
			}
		}
	}

	// Accept both "slotItems" and "slots".
	const TSharedPtr<FJsonObject>* SlotsObj = nullptr;
	if (Entry.TryGetObjectField(TEXT("slotItems"), SlotsObj) || Entry.TryGetObjectField(TEXT("slots"), SlotsObj))
	{
		for (const auto& Pair : (*SlotsObj)->Values)
		{
			const FString KeyStr(Pair.Key);
			EAshfallClothingSlot Slot = EAshfallClothingSlot::TorsoOuter;
			if (!FAshfallWardrobeMaskHelper::TryParseSlotName(KeyStr, Slot))
			{
				continue;
			}
			if (!Pair.Value.IsValid() || Pair.Value->Type == EJson::Null)
			{
				UnequipSlot(Slot);
				PresetBaselineItems.Remove(Slot);
				PresetBaselineStyles.Remove(Slot);
				bAppliedAnything = true;
				continue;
			}
			const FString ItemPath = Pair.Value->AsString();
			if (ItemPath.IsEmpty())
			{
				UnequipSlot(Slot);
				PresetBaselineItems.Remove(Slot);
				PresetBaselineStyles.Remove(Slot);
				bAppliedAnything = true;
				continue;
			}
			if (UAshfallClothingItemData* Item = AshfallWardrobeInternal::LoadAssetFromNormalizedPath<UAshfallClothingItemData>(ItemPath, bLoadSync))
			{
				const FAshfallGarmentStyleOverride* StylePtr = ParsedSlotStyles.Find(Slot);
				EquipItem(Item, StylePtr, bLoadSync);
				PresetBaselineItems.Add(Item->Slot, Item);
				if (const FAshfallGarmentStyleOverride* Resolved = ResolvedStyles.Find(Item->Slot))
				{
					PresetBaselineStyles.Add(Item->Slot, *Resolved);
				}
				bAppliedAnything = true;
			}
		}
	}

	// Apply slotStyles onto already-equipped slots (from preset) and record parsed styles for queryability.
	for (const TPair<EAshfallClothingSlot, FAshfallGarmentStyleOverride>& StylePair : ParsedSlotStyles)
	{
		const EAshfallClothingSlot Slot = StylePair.Key;
		const FAshfallGarmentStyleOverride& Override = StylePair.Value;
		if (const TObjectPtr<const UAshfallClothingItemData>* EquippedPtr = EquippedItems.Find(Slot))
		{
			const FAshfallGarmentStyleOverride BaseStyle = EquippedPtr->Get() ? EquippedPtr->Get()->DefaultStyle : FAshfallGarmentStyleOverride();
			const FAshfallGarmentStyleOverride Resolved = FAshfallGarmentStyleOverride::Resolve(BaseStyle, Override);
			ResolvedStyles.Add(Slot, Resolved);
			PresetBaselineStyles.Add(Slot, Resolved);
			if (USkeletalMeshComponent* Comp = GetSlotComponent(Slot))
			{
				ApplyStyleToComponent(Comp, Resolved);
			}
		}
		else
		{
			ResolvedStyles.Add(Slot, Override);
		}
	}

	// Optional MetaHuman face mesh (driven from attached parent BodyMesh via CopyPoseFromMesh).
	FString FaceMeshPath;
	if (Entry.TryGetStringField(TEXT("faceMesh"), FaceMeshPath) && !FaceMeshPath.IsEmpty())
	{
		USkeletalMesh* FaceMesh = AshfallWardrobeInternal::LoadAssetFromNormalizedPath<USkeletalMesh>(FaceMeshPath, bLoadSync);
		if (USkeletalMeshComponent* FaceComp = FindOrCreateFaceMeshComponent(Leader))
		{
			FaceComp->SetSkeletalMeshAsset(FaceMesh);
			FaceComp->SetDisablePostProcessBlueprint(true);
			FaceComp->SetAnimInstanceClass(UAshfallMetaHumanFaceAnimInstance::StaticClass());
			if (Leader)
			{
				Leader->SetDisablePostProcessBlueprint(true);
				if (FaceComp->GetAttachParent() != Leader)
				{
					FaceComp->AttachToComponent(Leader, FAttachmentTransformRules::SnapToTargetIncludingScale);
				}
				FaceComp->AddTickPrerequisiteComponent(Leader);
			}
			ApplyVisibilityToPrimitive(FaceComp, FaceMesh != nullptr);
			bAppliedAnything |= (FaceMesh != nullptr);
		}
	}

	// Optional MetaHuman groom cards (hair, beard, eyebrows, mustache).
	const TArray<TSharedPtr<FJsonValue>>* GroomsArr = nullptr;
	if (Entry.TryGetArrayField(TEXT("grooms"), GroomsArr))
	{
		ClearGroomComponents();
		AActor* Owner = GetOwner();
		USceneComponent* GroomParent = FaceMeshComponent.Get() ? static_cast<USceneComponent*>(FaceMeshComponent.Get()) : static_cast<USceneComponent*>(Leader);
		for (const TSharedPtr<FJsonValue>& Val : *GroomsArr)
		{
			const TSharedPtr<FJsonObject> GObj = Val.IsValid() ? Val->AsObject() : nullptr;
			if (!GObj.IsValid() || !Owner)
			{
				continue;
			}
			FString GroomPath;
			if (!GObj->TryGetStringField(TEXT("asset"), GroomPath) || GroomPath.IsEmpty())
			{
				continue;
			}
			UGroomAsset* GroomAsset = AshfallWardrobeInternal::LoadAssetFromNormalizedPath<UGroomAsset>(GroomPath, bLoadSync);
			if (!GroomAsset)
			{
				continue;
			}
			FString BindingPath;
			GObj->TryGetStringField(TEXT("binding"), BindingPath);
			UGroomBindingAsset* BindingAsset = BindingPath.IsEmpty()
				? nullptr
				: AshfallWardrobeInternal::LoadAssetFromNormalizedPath<UGroomBindingAsset>(BindingPath, bLoadSync);
			bool bUseCards = true;
			GObj->TryGetBoolField(TEXT("useCards"), bUseCards);

			int32 ForcedLod = -1;
			double ForcedLodNum = -1.0;
			if (GObj->TryGetNumberField(TEXT("forcedLod"), ForcedLodNum))
			{
				ForcedLod = FMath::RoundToInt(ForcedLodNum);
			}
			if (ForcedLod < 0 && bUseCards)
			{
				int32 MinCardsLod = INDEX_NONE;
				for (const FHairGroupsCardsSourceDescription& CardsDesc : GroomAsset->GetHairGroupsCards())
				{
					if (CardsDesc.LODIndex >= 0 && (MinCardsLod == INDEX_NONE || CardsDesc.LODIndex < MinCardsLod))
					{
						MinCardsLod = CardsDesc.LODIndex;
					}
				}
				if (MinCardsLod != INDEX_NONE)
				{
					ForcedLod = MinCardsLod;
				}
			}

			const FName GroomName = MakeUniqueObjectName(Owner, UGroomComponent::StaticClass(), TEXT("WardrobeGroom"));
			UGroomComponent* GroomComp = NewObject<UGroomComponent>(Owner, GroomName);
			if (!GroomComp)
			{
				continue;
			}
			GroomComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			GroomComp->SetGenerateOverlapEvents(false);
			if (GroomParent)
			{
				GroomComp->SetupAttachment(GroomParent);
			}
			else if (USceneComponent* Root = Owner->GetRootComponent())
			{
				GroomComp->SetupAttachment(Root);
			}
			if (Owner->GetWorld() && !GroomComp->IsRegistered())
			{
				GroomComp->RegisterComponent();
			}
			if (GroomParent)
			{
				GroomComp->AttachToComponent(GroomParent, FAttachmentTransformRules::SnapToTargetIncludingScale);
				GroomComp->AddTickPrerequisiteComponent(GroomParent);
			}
			GroomComp->SetGroomAsset(GroomAsset, BindingAsset, false);
			GroomComp->SetUseCards(bUseCards);
			GroomComp->SimulationSettings.bOverrideSettings = true;
			GroomComp->SetEnableSimulation(false);
			if (ForcedLod >= 0)
			{
				GroomComp->SetForcedLOD(ForcedLod);
			}

			const TSharedPtr<FJsonObject>* GroomMatsObj = nullptr;
			if (GObj->TryGetObjectField(TEXT("materials"), GroomMatsObj) && GroomMatsObj && (*GroomMatsObj).IsValid())
			{
				for (const auto& MatPair : (*GroomMatsObj)->Values)
				{
					if (!MatPair.Value.IsValid() || MatPair.Value->Type != EJson::String)
					{
						continue;
					}
					const FString MatPath = MatPair.Value->AsString();
					if (MatPath.IsEmpty())
					{
						continue;
					}
					if (UMaterialInterface* Mat = AshfallWardrobeInternal::LoadAssetFromNormalizedPath<UMaterialInterface>(MatPath, bLoadSync))
					{
						const int32 MatIdx = GroomComp->GetMaterialIndex(FName(*MatPair.Key));
						if (MatIdx != INDEX_NONE)
						{
							GroomComp->SetMaterial(MatIdx, Mat);
						}
					}
				}
			}

			ApplyVisibilityToPrimitive(GroomComp, true);
			GroomComponents.Add(GroomComp);
			bAppliedAnything = true;
		}
	}

	// Optional MetaHuman PolyWear outfit follower SkeletalMeshes (bound onto Leader via SetLeaderPoseComponent).
	bool bEntryChaosCloth = false;
	Entry.TryGetBoolField(TEXT("chaosCloth"), bEntryChaosCloth);
	bChaosClothEnabled = bEntryChaosCloth;

	double ClothMaxDistRaw = 1.0;
	Entry.TryGetNumberField(TEXT("clothMaxDistanceScale"), ClothMaxDistRaw);
	const float ClothMaxDistanceScale = FMath::Clamp(static_cast<float>(ClothMaxDistRaw), 0.0f, 2.0f);

	const TArray<TSharedPtr<FJsonValue>>* OutfitsArr = nullptr;
	if (Entry.TryGetArrayField(TEXT("outfitMeshes"), OutfitsArr))
	{
		ClearOutfitMeshComponents();
		AActor* Owner = GetOwner();
		for (const TSharedPtr<FJsonValue>& Val : *OutfitsArr)
		{
			if (!Val.IsValid() || !Owner)
			{
				continue;
			}
			FString MeshPath;
			bool bItemChaosCloth = bEntryChaosCloth;
			const TSharedPtr<FJsonObject> OutfitObj = (Val->Type == EJson::Object) ? Val->AsObject() : nullptr;
			if (OutfitObj.IsValid())
			{
				OutfitObj->TryGetStringField(TEXT("mesh"), MeshPath);
				OutfitObj->TryGetBoolField(TEXT("chaosCloth"), bItemChaosCloth);
			}
			else if (Val->Type == EJson::String)
			{
				MeshPath = Val->AsString();
			}
			if (MeshPath.IsEmpty())
			{
				continue;
			}
			bChaosClothEnabled |= bItemChaosCloth;

			USkeletalMesh* OutfitMesh = AshfallWardrobeInternal::LoadAssetFromNormalizedPath<USkeletalMesh>(MeshPath, bLoadSync);
			const FName CompName = MakeUniqueObjectName(Owner, UAshfallWardrobeFollowerMeshComponent::StaticClass(), TEXT("WardrobeOutfitMesh"));
			USkeletalMeshComponent* OutfitComp = NewObject<UAshfallWardrobeFollowerMeshComponent>(Owner, CompName);
			if (!OutfitComp)
			{
				continue;
			}
			OutfitComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			OutfitComp->SetGenerateOverlapEvents(false);
			OutfitComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
			OutfitComp->SetAllowClothActors(bItemChaosCloth);
			OutfitComp->bDisableClothSimulation = !bItemChaosCloth;
			if (Leader)
			{
				OutfitComp->SetupAttachment(Leader);
			}
			else if (USceneComponent* Root = Owner->GetRootComponent())
			{
				OutfitComp->SetupAttachment(Root);
			}
			if (Owner->GetWorld() && !OutfitComp->IsRegistered())
			{
				OutfitComp->RegisterComponent();
			}
			if (OutfitMesh)
			{
				OutfitComp->SetSkeletalMeshAsset(OutfitMesh);
			}
			if (Leader)
			{
				OutfitComp->AttachToComponent(Leader, FAttachmentTransformRules::SnapToTargetIncludingScale);
				OutfitComp->SetLeaderPoseComponent(Leader, true);
			}
			ConfigureOutfitClothSimulation(OutfitComp, Leader, bItemChaosCloth, ClothMaxDistanceScale);
			auto ApplyOutfitSlotJsonParams = [](USkeletalMeshComponent* Comp, int32 MatIdx, const TSharedPtr<FJsonObject>& ParamsObj)
			{
				if (!Comp || !ParamsObj.IsValid())
				{
					return;
				}
				UMaterialInterface* Mat = Comp->GetMaterial(MatIdx);
				UMaterialInstanceDynamic* Dyn = Cast<UMaterialInstanceDynamic>(Mat);
				if (!Dyn && Mat)
				{
					Dyn = Comp->CreateAndSetMaterialInstanceDynamic(MatIdx);
				}
				if (!Dyn)
				{
					return;
				}
				for (const auto& ParamPair : ParamsObj->Values)
				{
					if (!ParamPair.Value.IsValid())
					{
						continue;
					}
					if (ParamPair.Value->Type == EJson::Number)
					{
						Dyn->SetScalarParameterValue(FName(*ParamPair.Key), static_cast<float>(ParamPair.Value->AsNumber()));
					}
					else
					{
						FLinearColor Col;
						if (AshfallWardrobeInternal::TryParseColorValue(ParamPair.Value, Col))
						{
							Dyn->SetVectorParameterValue(FName(*ParamPair.Key), Col);
						}
					}
				}
			};
			const TSharedPtr<FJsonObject>* MatParamsObj = nullptr;
			if (OutfitObj.IsValid() && OutfitObj->TryGetObjectField(TEXT("materialParams"), MatParamsObj) && MatParamsObj && (*MatParamsObj).IsValid())
			{
				const int32 NumMats = OutfitComp->GetNumMaterials();
				for (int32 MatIdx = 0; MatIdx < NumMats; ++MatIdx)
				{
					ApplyOutfitSlotJsonParams(OutfitComp, MatIdx, *MatParamsObj);
				}
			}
			const TSharedPtr<FJsonObject>* SlotMatParamsObj = nullptr;
			if (OutfitObj.IsValid() && OutfitObj->TryGetObjectField(TEXT("materialSlotParams"), SlotMatParamsObj) && SlotMatParamsObj && (*SlotMatParamsObj).IsValid())
			{
				const TArray<FName> SlotNames = OutfitComp->GetMaterialSlotNames();
				const int32 NumMats = OutfitComp->GetNumMaterials();
				for (int32 MatIdx = 0; MatIdx < NumMats; ++MatIdx)
				{
					const FString SlotStr = SlotNames.IsValidIndex(MatIdx) ? SlotNames[MatIdx].ToString() : FString();
					if (SlotStr.IsEmpty())
					{
						continue;
					}
					for (const auto& SlotRule : (*SlotMatParamsObj)->Values)
					{
						if (SlotRule.Value.IsValid() && SlotRule.Value->Type == EJson::Object && SlotStr.Contains(SlotRule.Key, ESearchCase::IgnoreCase))
						{
							ApplyOutfitSlotJsonParams(OutfitComp, MatIdx, SlotRule.Value->AsObject());
						}
					}
				}
			}
			ApplyVisibilityToPrimitive(OutfitComp, OutfitMesh != nullptr);
			OutfitMeshComponents.Add(OutfitComp);
			bAppliedAnything |= (OutfitMesh != nullptr);
		}
		AshfallWardrobeInternal::RefreshLeaderRequiredBones(Leader);
	}

	// Optional equipment map on the entry itself (e.g. player.equipmentLinks / player.equipmentItemMap).
	const TSharedPtr<FJsonObject>* EquipMapObj = nullptr;
	if (Entry.TryGetObjectField(TEXT("equipmentItemMap"), EquipMapObj) || Entry.TryGetObjectField(TEXT("equipmentLinks"), EquipMapObj))
	{
		RegisterEquipmentMapFromJson(**EquipMapObj);
		bAppliedAnything = true;
	}

	FString ExplicitId;
	if (ActivePresetId.IsNone() && (Entry.TryGetStringField(TEXT("presetId"), ExplicitId) || Entry.TryGetStringField(TEXT("id"), ExplicitId)) && !ExplicitId.IsEmpty())
	{
		ActivePresetId = FName(*ExplicitId);
	}

	RefreshBodyMask();

	bMergeSlotsOnApply = bWantMerge;
	bSuppressAutoMerge = bPrevSuppress;
	if (bMergeSlotsOnApply && !bSuppressAutoMerge)
	{
		TryMergeEquippedMeshes();
	}
	else if (!bMergeSlotsOnApply && bUsingMergedMesh)
	{
		UnmergeToSlotComponents();
	}

	if (bAppliedAnything)
	{
		OnWardrobeChanged.Broadcast();
	}
	return bAppliedAnything;
}

bool UAshfallWardrobeComponent::ApplyModularConfigJsonString(const FString& JsonText, bool bLoadSync)
{
	TSharedPtr<FJsonObject> Parsed;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(JsonText), Parsed) || !Parsed.IsValid())
	{
		return false;
	}
	return ApplyModularConfigEntry(*Parsed, bLoadSync);
}

bool UAshfallWardrobeComponent::LoadModularOutfitsDocument(TSharedPtr<FJsonObject>& OutRoot, const FString& OptionalPath)
{
	const FString FilePath = OptionalPath.IsEmpty()
		? (FPaths::ProjectContentDir() / TEXT("Ashfall/Data/Json/People/modular_outfits.json"))
		: OptionalPath;
	FString JsonText;
	if (!FFileHelper::LoadFileToString(JsonText, *FilePath))
	{
		return false;
	}
	TSharedPtr<FJsonObject> Parsed;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(JsonText), Parsed) || !Parsed.IsValid())
	{
		UE_LOG(LogAshfall, Warning, TEXT("modular_outfits.json at %s failed to parse."), *FilePath);
		return false;
	}
	OutRoot = Parsed;
	return true;
}

bool UAshfallWardrobeComponent::EquipItem(const UAshfallClothingItemData* Item, const FAshfallGarmentStyleOverride* OptionalStyle, bool bLoadSync)
{
	if (!Item)
	{
		return false;
	}

	if (bUsingMergedMesh && !bSuppressAutoMerge)
	{
		UnmergeToSlotComponents();
	}

	USkeletalMeshComponent* Leader = ResolveLeaderMesh();
	const FAshfallGarmentStyleOverride ResolvedStyle = OptionalStyle
		? FAshfallGarmentStyleOverride::Resolve(Item->DefaultStyle, *OptionalStyle)
		: Item->DefaultStyle;

	auto ClearSkeletalSlot = [this, Item]()
	{
		if (TObjectPtr<USkeletalMeshComponent>* OldSk = SlotComponents.Find(Item->Slot))
		{
			if (USkeletalMeshComponent* Comp = OldSk->Get())
			{
				Comp->SetLeaderPoseComponent(nullptr);
				Comp->SetSkeletalMeshAsset(nullptr);
				ApplyVisibilityToSlotComponent(Comp, false);
			}
		}
	};
	auto ClearStaticSlot = [this, Item]()
	{
		if (TObjectPtr<UStaticMeshComponent>* OldSm = StaticSlotComponents.Find(Item->Slot))
		{
			if (UStaticMeshComponent* Comp = OldSm->Get())
			{
				Comp->SetStaticMesh(nullptr);
				ApplyVisibilityToPrimitive(Comp, false);
			}
		}
	};

	// Case A: Socket-mounted static mesh (e.g. canvas rucksack or FAB static pack).
	if (!Item->StaticMesh.IsNull())
	{
		UStaticMesh* LoadedStatic = bLoadSync ? Item->StaticMesh.LoadSynchronous() : Item->StaticMesh.Get();
		if (!LoadedStatic)
		{
			return false;
		}
		ClearSkeletalSlot();
		UStaticMeshComponent* StaticComp = FindOrCreateStaticSlotComponent(Item->Slot, Leader);
		if (!StaticComp)
		{
			return false;
		}
		StaticComp->SetStaticMesh(LoadedStatic);
		const FName SocketName = !Item->AttachSocketName.IsNone() ? Item->AttachSocketName : FName(TEXT("spine_03"));
		if (Leader)
		{
			StaticComp->AttachToComponent(Leader, FAttachmentTransformRules::SnapToTargetIncludingScale, SocketName);
		}
		StaticComp->SetRelativeTransform(Item->AttachRelativeTransform);
		if (!Item->MaterialOverride.IsNull())
		{
			if (UMaterialInterface* MatOverride = bLoadSync ? Item->MaterialOverride.LoadSynchronous() : Item->MaterialOverride.Get())
			{
				const int32 MatCount = StaticComp->GetNumMaterials();
				for (int32 Index = 0; Index < MatCount; ++Index)
				{
					StaticComp->SetMaterial(Index, MatOverride);
				}
			}
		}
		ApplyStyleToComponent(StaticComp, ResolvedStyle);
		ApplyVisibilityToPrimitive(StaticComp, true);

		EquippedItems.Add(Item->Slot, Item);
		ResolvedStyles.Add(Item->Slot, ResolvedStyle);
		RefreshBodyMask();
		if (!bSuppressAutoMerge)
		{
			OnWardrobeChanged.Broadcast();
		}
		return true;
	}

	USkeletalMesh* LoadedMesh = nullptr;
	if (!Item->Mesh.IsNull())
	{
		LoadedMesh = bLoadSync ? Item->Mesh.LoadSynchronous() : Item->Mesh.Get();
	}

	USkeleton* LeaderSkel = (Leader && Leader->GetSkeletalMeshAsset()) ? Leader->GetSkeletalMeshAsset()->GetSkeleton() : nullptr;
	USkeleton* ItemSkel = LoadedMesh ? LoadedMesh->GetSkeleton() : nullptr;
	const bool bBothMetaHuman = LeaderSkel && ItemSkel
		&& LeaderSkel->GetName().Contains(TEXT("metahuman_base_skel"))
		&& ItemSkel->GetName().Contains(TEXT("metahuman_base_skel"));
	const bool bSkeletonMismatch = LeaderSkel && ItemSkel && LeaderSkel != ItemSkel && !bBothMetaHuman;
	const bool bSocketAttach = bSkeletonMismatch && !Item->AttachSocketName.IsNone();
	if (bSkeletonMismatch && !bSocketAttach)
	{
		UE_LOG(LogAshfall, Verbose, TEXT("EquipItem skipped skeleton mismatch (%s vs %s) for item %s"),
			*GetNameSafe(LeaderSkel), *GetNameSafe(ItemSkel), *Item->GetName());
		return false;
	}

	ClearStaticSlot();

	USkeletalMeshComponent* SlotComp = FindOrCreateSlotComponent(Item->Slot, Leader);
	if (!SlotComp)
	{
		return false;
	}
	SlotComp->SetSkeletalMeshAsset(LoadedMesh);

	if (Leader)
	{
		if (bSocketAttach)
		{
			// Case B: Rigid socket attachment for cross-skeleton packs (e.g. SK_Cloth_WardCargoRig on MetaHuman spine_03).
			SlotComp->SetLeaderPoseComponent(nullptr);
			SlotComp->AttachToComponent(Leader, FAttachmentTransformRules::SnapToTargetIncludingScale, Item->AttachSocketName);
			SlotComp->SetRelativeTransform(Item->AttachRelativeTransform);
		}
		else
		{
			// Case C: Matching skeleton / normal LeaderPose attachment.
			if (SlotComp->GetAttachParent() != Leader || !SlotComp->GetAttachSocketName().IsNone())
			{
				SlotComp->AttachToComponent(Leader, FAttachmentTransformRules::SnapToTargetIncludingScale);
			}
			SlotComp->SetRelativeTransform(FTransform::Identity);
			SlotComp->SetLeaderPoseComponent(Leader, true);
			AshfallWardrobeInternal::RefreshLeaderRequiredBones(Leader);
		}
	}

	if (!Item->MaterialOverride.IsNull())
	{
		if (UMaterialInterface* MatOverride = bLoadSync ? Item->MaterialOverride.LoadSynchronous() : Item->MaterialOverride.Get())
		{
			const int32 MatCount = SlotComp->GetNumMaterials();
			for (int32 Index = 0; Index < MatCount; ++Index)
			{
				SlotComp->SetMaterial(Index, MatOverride);
			}
		}
	}

	ApplyStyleToComponent(SlotComp, ResolvedStyle);
	ApplyVisibilityToSlotComponent(SlotComp, true);

	EquippedItems.Add(Item->Slot, Item);
	ResolvedStyles.Add(Item->Slot, ResolvedStyle);

	RefreshBodyMask();
	if (bMergeSlotsOnApply && !bSuppressAutoMerge && !bSocketAttach)
	{
		TryMergeEquippedMeshes();
	}
	if (!bSuppressAutoMerge)
	{
		OnWardrobeChanged.Broadcast();
	}
	return true;
}

bool UAshfallWardrobeComponent::EquipItemBP(const UAshfallClothingItemData* Item, bool bLoadSync)
{
	return EquipItem(Item, nullptr, bLoadSync);
}

bool UAshfallWardrobeComponent::UnequipSlot(EAshfallClothingSlot Slot)
{
	const bool bHadItem = EquippedItems.Remove(Slot) > 0;
	ResolvedStyles.Remove(Slot);
	EquipmentControlledSlots.Remove(Slot);

	if (TObjectPtr<USkeletalMeshComponent>* CompPtr = SlotComponents.Find(Slot))
	{
		if (USkeletalMeshComponent* Comp = CompPtr->Get())
		{
			Comp->SetLeaderPoseComponent(nullptr);
			Comp->SetSkeletalMeshAsset(nullptr);
			ApplyVisibilityToSlotComponent(Comp, false);
		}
	}
	if (TObjectPtr<UStaticMeshComponent>* StaticPtr = StaticSlotComponents.Find(Slot))
	{
		if (UStaticMeshComponent* StaticComp = StaticPtr->Get())
		{
			StaticComp->SetStaticMesh(nullptr);
			ApplyVisibilityToPrimitive(StaticComp, false);
		}
	}

	if (bHadItem)
	{
		if (bUsingMergedMesh && !bSuppressAutoMerge)
		{
			UnmergeToSlotComponents();
			if (bMergeSlotsOnApply)
			{
				TryMergeEquippedMeshes();
			}
		}
		RefreshBodyMask();
		if (!bSuppressAutoMerge)
		{
			OnWardrobeChanged.Broadcast();
		}
	}
	return bHadItem;
}

void UAshfallWardrobeComponent::ClearAllSlots()
{
	const bool bHadAny = EquippedItems.Num() > 0 || !ActivePresetId.IsNone() || bUsingMergedMesh || IsMetaHuman();
	UnmergeToSlotComponents();
	ClearMetaHumanComponents();

	EquippedItems.Empty();
	PresetBaselineItems.Empty();
	PresetBaselineStyles.Empty();
	EquipmentControlledSlots.Empty();
	ResolvedStyles.Empty();
	ActiveBodyMorphs.Empty();
	ActivePresetId = NAME_None;
	bChaosClothEnabled = false;

	for (const TPair<EAshfallClothingSlot, TObjectPtr<USkeletalMeshComponent>>& Pair : SlotComponents)
	{
		if (USkeletalMeshComponent* Comp = Pair.Value.Get())
		{
			Comp->SetLeaderPoseComponent(nullptr);
			Comp->SetSkeletalMeshAsset(nullptr);
			ApplyVisibilityToSlotComponent(Comp, false);
		}
	}
	for (const TPair<EAshfallClothingSlot, TObjectPtr<UStaticMeshComponent>>& Pair : StaticSlotComponents)
	{
		if (UStaticMeshComponent* StaticComp = Pair.Value.Get())
		{
			StaticComp->SetStaticMesh(nullptr);
			ApplyVisibilityToPrimitive(StaticComp, false);
		}
	}

	RefreshBodyMask();
	if (bHadAny && !bSuppressAutoMerge)
	{
		OnWardrobeChanged.Broadcast();
	}
}

bool UAshfallWardrobeComponent::TryMergeEquippedMeshes()
{
	USkeletalMeshComponent* Leader = ResolveLeaderMesh();
	if (!Leader)
	{
		UnmergeToSlotComponents();
		return false;
	}

	USkeleton* LeaderSkel = Leader->GetSkeletalMeshAsset() ? Leader->GetSkeletalMeshAsset()->GetSkeleton() : nullptr;

	struct FMergeSourceEntry
	{
		EAshfallClothingSlot Slot;
		USkeletalMesh* Mesh = nullptr;
		TArray<UMaterialInterface*> SourceMaterials;
		FAshfallGarmentStyleOverride Style;
	};

	TArray<FMergeSourceEntry> Sources;
	USkeleton* CommonSkeleton = LeaderSkel;

	for (const TPair<EAshfallClothingSlot, TObjectPtr<const UAshfallClothingItemData>>& Pair : EquippedItems)
	{
		USkeletalMeshComponent* Comp = GetSlotComponent(Pair.Key);
		if (!Comp)
		{
			continue;
		}
		USkeletalMesh* SkelMesh = Comp->GetSkeletalMeshAsset();
		if (!SkelMesh || !SkelMesh->GetSkeleton() || SkelMesh->GetLODNum() <= 0 || !SkelMesh->GetResourceForRendering())
		{
			continue;
		}
		if (!CommonSkeleton)
		{
			CommonSkeleton = SkelMesh->GetSkeleton();
		}
		else if (SkelMesh->GetSkeleton() != CommonSkeleton)
		{
			// Incompatible skeletons -> safely fall back to per-slot SetLeaderPoseComponent.
			UnmergeToSlotComponents();
			return false;
		}

		FMergeSourceEntry Entry;
		Entry.Slot = Pair.Key;
		Entry.Mesh = SkelMesh;
		Entry.Style = GetResolvedStyle(Pair.Key);
		const TArray<FSkeletalMaterial>& MeshMats = SkelMesh->GetMaterials();
		for (int32 Idx = 0; Idx < MeshMats.Num(); ++Idx)
		{
			Entry.SourceMaterials.Add(MeshMats[Idx].MaterialInterface);
		}
		Sources.Add(MoveTemp(Entry));
	}

	if (Sources.Num() < 2 || !CommonSkeleton)
	{
		UnmergeToSlotComponents();
		return false;
	}

	// Ensure distinct style overrides won't collide on a deduplicated material slot inside FSkeletalMeshMerge.
	TMap<UMaterialInterface*, FAshfallGarmentStyleOverride> MaterialStyleMap;
	for (const FMergeSourceEntry& Src : Sources)
	{
		for (UMaterialInterface* Mat : Src.SourceMaterials)
		{
			if (!Mat)
			{
				continue;
			}
			if (const FAshfallGarmentStyleOverride* Existing = MaterialStyleMap.Find(Mat))
			{
				if (!AshfallWardrobeInternal::StylesEqual(*Existing, Src.Style))
				{
					UnmergeToSlotComponents();
					return false;
				}
			}
			else
			{
				MaterialStyleMap.Add(Mat, Src.Style);
			}
		}
	}

	FSkeletalMeshMergeParams MergeParams;
	MergeParams.Skeleton = CommonSkeleton;
	MergeParams.bSkeletonBefore = false;
	MergeParams.StripTopLODS = 0;
	MergeParams.bNeedsCpuAccess = false;
	for (const FMergeSourceEntry& Src : Sources)
	{
		MergeParams.MeshesToMerge.Add(Src.Mesh);
	}

	USkeletalMesh* Merged = USkeletalMergingLibrary::MergeMeshes(MergeParams);
	if (!Merged)
	{
		UnmergeToSlotComponents();
		return false;
	}

	USkeletalMeshComponent* MergedComp = FindOrCreateMergedComponent(Leader);
	if (!MergedComp)
	{
		UnmergeToSlotComponents();
		return false;
	}

	MergedGarmentMesh = Merged;
	bUsingMergedMesh = true;

	MergedComp->SetSkeletalMeshAsset(Merged);
	if (MergedComp->GetAttachParent() != Leader)
	{
		MergedComp->AttachToComponent(Leader, FAttachmentTransformRules::SnapToTargetIncludingScale);
	}
	MergedComp->SetLeaderPoseComponent(Leader, true);
	AshfallWardrobeInternal::RefreshLeaderRequiredBones(Leader);

	// Re-apply resolved garment styles per merged material slot.
	const TArray<FSkeletalMaterial>& MergedMats = Merged->GetMaterials();
	for (int32 MatIdx = 0; MatIdx < MergedMats.Num(); ++MatIdx)
	{
		if (UMaterialInterface* BaseMat = MergedMats[MatIdx].MaterialInterface)
		{
			if (const FAshfallGarmentStyleOverride* StylePtr = MaterialStyleMap.Find(BaseMat))
			{
				ApplyStyleToMaterialSlot(MergedComp, MatIdx, *StylePtr);
			}
		}
	}

	// Hide individual slot components that are now represented inside the merged mesh.
	for (const TPair<EAshfallClothingSlot, TObjectPtr<USkeletalMeshComponent>>& Pair : SlotComponents)
	{
		if (USkeletalMeshComponent* Comp = Pair.Value.Get())
		{
			const UAshfallClothingItemData* EqItem = EquippedItems.FindRef(Pair.Key);
			const bool bHasItem = EqItem != nullptr && EqItem->StaticMesh.IsNull();
			ApplyVisibilityToSlotComponent(Comp, bHasItem);
		}
	}
	for (const TPair<EAshfallClothingSlot, TObjectPtr<UStaticMeshComponent>>& Pair : StaticSlotComponents)
	{
		if (UStaticMeshComponent* StaticComp = Pair.Value.Get())
		{
			const UAshfallClothingItemData* EqItem = EquippedItems.FindRef(Pair.Key);
			const bool bHasItem = EqItem != nullptr && !EqItem->StaticMesh.IsNull();
			ApplyVisibilityToPrimitive(StaticComp, bHasItem);
		}
	}
	UpdateMergedVisibility();
	return true;
}

void UAshfallWardrobeComponent::UnmergeToSlotComponents()
{
	bUsingMergedMesh = false;
	MergedGarmentMesh = nullptr;

	if (USkeletalMeshComponent* MergedComp = MergedSlotComponent.Get())
	{
		MergedComp->SetLeaderPoseComponent(nullptr);
		MergedComp->SetSkeletalMeshAsset(nullptr);
		MergedComp->SetCastHiddenShadow(false);
		MergedComp->SetHiddenInGame(true);
		MergedComp->SetVisibility(false, false);
	}

	USkeletalMeshComponent* Leader = ResolveLeaderMesh();
	for (const TPair<EAshfallClothingSlot, TObjectPtr<USkeletalMeshComponent>>& Pair : SlotComponents)
	{
		if (USkeletalMeshComponent* Comp = Pair.Value.Get())
		{
			const bool bHasItem = EquippedItems.Contains(Pair.Key);
			if (bHasItem && Leader)
			{
				Comp->SetLeaderPoseComponent(Leader, true);
			}
			ApplyVisibilityToSlotComponent(Comp, bHasItem);
		}
	}
	AshfallWardrobeInternal::RefreshLeaderRequiredBones(Leader);
}

void UAshfallWardrobeComponent::RegisterEquipmentItemObject(const UAshfallClothingItemData* Item, FName ExplicitEquipmentId)
{
	if (!Item)
	{
		return;
	}
	const FName EquipId = !ExplicitEquipmentId.IsNone() ? ExplicitEquipmentId : Item->LinkedEquipmentId;
	if (!EquipId.IsNone())
	{
		EquipmentObjectRegistry.Add(EquipId, Item);
	}
}

void UAshfallWardrobeComponent::RegisterEquipmentMapFromJson(const FJsonObject& MapObject)
{
	for (const auto& Pair : MapObject.Values)
	{
		if (!Pair.Value.IsValid() || Pair.Value->Type != EJson::String)
		{
			continue;
		}
		const FString KeyStr(Pair.Key);
		const FString Normalized = FAshfallWardrobeMaskHelper::NormalizeAssetPath(Pair.Value->AsString(), false);
		if (!Normalized.IsEmpty())
		{
			EquipmentItemRegistry.Add(FName(*KeyStr), TSoftObjectPtr<UAshfallClothingItemData>(FSoftObjectPath(Normalized)));
		}
	}
}

const UAshfallClothingItemData* UAshfallWardrobeComponent::ResolveRegisteredEquipmentItem(FName EquipmentId, bool bLoadSync) const
{
	if (EquipmentId.IsNone())
	{
		return nullptr;
	}
	if (const TObjectPtr<const UAshfallClothingItemData>* ObjPtr = EquipmentObjectRegistry.Find(EquipmentId))
	{
		if (ObjPtr->Get())
		{
			return ObjPtr->Get();
		}
	}
	if (const TSoftObjectPtr<UAshfallClothingItemData>* SoftPtr = EquipmentItemRegistry.Find(EquipmentId))
	{
		if (!SoftPtr->IsNull())
		{
			return bLoadSync ? SoftPtr->LoadSynchronous() : SoftPtr->Get();
		}
	}
	return nullptr;
}

bool UAshfallWardrobeComponent::SyncFromCharacterModel(const FAshfallCharacterModel& Model, bool bLoadSync)
{
	TMap<EAshfallClothingSlot, const UAshfallClothingItemData*> DesiredBySlot;

	// Check every equipped item in FAshfallCharacterModel against registered equipment visuals.
	for (const TPair<FString, FName>& Pair : Model.EquippedItems())
	{
		if (Pair.Value.IsNone())
		{
			continue;
		}
		if (const UAshfallClothingItemData* LinkedItem = ResolveRegisteredEquipmentItem(Pair.Value, bLoadSync))
		{
			DesiredBySlot.Add(LinkedItem->Slot, LinkedItem);
		}
	}

	bool bChanged = false;
	const bool bPrevSuppress = bSuppressAutoMerge;
	bSuppressAutoMerge = true;

	// Equip/update slots driven by currently equipped FAshfallCharacterModel items.
	for (const TPair<EAshfallClothingSlot, const UAshfallClothingItemData*>& Pair : DesiredBySlot)
	{
		const EAshfallClothingSlot Slot = Pair.Key;
		const UAshfallClothingItemData* Wanted = Pair.Value;
		EquipmentControlledSlots.Add(Slot);
		if (GetEquippedItem(Slot) != Wanted)
		{
			EquipItem(Wanted, nullptr, bLoadSync);
			bChanged = true;
		}
	}

	// Restore baseline (or unequip) slots previously driven by equipment that is no longer equipped.
	TArray<EAshfallClothingSlot> SlotsToRevert;
	for (EAshfallClothingSlot Slot : EquipmentControlledSlots)
	{
		if (!DesiredBySlot.Contains(Slot))
		{
			SlotsToRevert.Add(Slot);
		}
	}
	// Also handle manually-equipped linked items (outside preset baseline) whose LinkedEquipmentId is not equipped.
	for (const TPair<EAshfallClothingSlot, TObjectPtr<const UAshfallClothingItemData>>& Pair : EquippedItems)
	{
		const UAshfallClothingItemData* Item = Pair.Value.Get();
		if (!Item || Item->LinkedEquipmentId.IsNone() || DesiredBySlot.Contains(Pair.Key))
		{
			continue;
		}
		const TObjectPtr<const UAshfallClothingItemData>* BaselinePtr = PresetBaselineItems.Find(Pair.Key);
		const bool bIsPresetBaseline = BaselinePtr && BaselinePtr->Get() == Item;
		if (!bIsPresetBaseline && !Model.IsEquipped(Item->LinkedEquipmentId))
		{
			SlotsToRevert.AddUnique(Pair.Key);
		}
	}

	for (EAshfallClothingSlot Slot : SlotsToRevert)
	{
		EquipmentControlledSlots.Remove(Slot);
		if (const TObjectPtr<const UAshfallClothingItemData>* BaselinePtr = PresetBaselineItems.Find(Slot))
		{
			if (const UAshfallClothingItemData* BaselineItem = BaselinePtr->Get())
			{
				const FAshfallGarmentStyleOverride* BaselineStyle = PresetBaselineStyles.Find(Slot);
				if (GetEquippedItem(Slot) != BaselineItem)
				{
					EquipItem(BaselineItem, BaselineStyle, bLoadSync);
					bChanged = true;
				}
				continue;
			}
		}
		if (UnequipSlot(Slot))
		{
			bChanged = true;
		}
	}

	bSuppressAutoMerge = bPrevSuppress;
	if (bChanged)
	{
		if (bMergeSlotsOnApply && !bSuppressAutoMerge)
		{
			TryMergeEquippedMeshes();
		}
		OnWardrobeChanged.Broadcast();
	}
	return bChanged;
}

void UAshfallWardrobeComponent::SetBodyHidden(bool bHidden, bool bCastHiddenShadow)
{
	bBodyHidden = bHidden;
	bBodyCastHiddenShadow = bCastHiddenShadow;

	for (const TPair<EAshfallClothingSlot, TObjectPtr<USkeletalMeshComponent>>& Pair : SlotComponents)
	{
		if (USkeletalMeshComponent* Comp = Pair.Value.Get())
		{
			const UAshfallClothingItemData* EqItem = EquippedItems.FindRef(Pair.Key);
			const bool bHasItem = EqItem != nullptr && EqItem->StaticMesh.IsNull();
			ApplyVisibilityToSlotComponent(Comp, bHasItem);
		}
	}
	for (const TPair<EAshfallClothingSlot, TObjectPtr<UStaticMeshComponent>>& Pair : StaticSlotComponents)
	{
		if (UStaticMeshComponent* StaticComp = Pair.Value.Get())
		{
			const UAshfallClothingItemData* EqItem = EquippedItems.FindRef(Pair.Key);
			const bool bHasItem = EqItem != nullptr && !EqItem->StaticMesh.IsNull();
			ApplyVisibilityToPrimitive(StaticComp, bHasItem);
		}
	}

	UpdateMergedVisibility();

	if (USkeletalMeshComponent* FaceComp = FaceMeshComponent.Get())
	{
		ApplyVisibilityToPrimitive(FaceComp, FaceComp->GetSkeletalMeshAsset() != nullptr);
	}
	for (const TObjectPtr<UGroomComponent>& GroomPtr : GroomComponents)
	{
		if (UGroomComponent* GroomComp = GroomPtr.Get())
		{
			ApplyVisibilityToPrimitive(GroomComp, true);
		}
	}
	for (const TObjectPtr<USkeletalMeshComponent>& OutfitPtr : OutfitMeshComponents)
	{
		if (USkeletalMeshComponent* OutfitComp = OutfitPtr.Get())
		{
			ApplyVisibilityToPrimitive(OutfitComp, OutfitComp->GetSkeletalMeshAsset() != nullptr);
			if (OutfitComp->GetAllowClothActors())
			{
				if (bHidden)
				{
					OutfitComp->SuspendClothingSimulation();
				}
				else
				{
					OutfitComp->ResumeClothingSimulation();
					OutfitComp->ForceClothNextUpdateTeleportAndReset();
				}
			}
		}
	}
}

void UAshfallWardrobeComponent::RefreshBodyMask()
{
	int32 CombinedMask = 0;
	for (const TPair<EAshfallClothingSlot, TObjectPtr<const UAshfallClothingItemData>>& Pair : EquippedItems)
	{
		if (const UAshfallClothingItemData* Item = Pair.Value.Get())
		{
			CombinedMask |= Item->BodyMaskBits;
		}
	}
	ActiveBodyMask = CombinedMask;

	USkeletalMeshComponent* Leader = ResolveLeaderMesh();
	if (!Leader)
	{
		return;
	}

	const USkeletalMesh* SkelMesh = Leader->GetSkeletalMeshAsset();
	if (!SkelMesh || AshfallWardrobeInternal::IsMetaHumanSkeletalMesh(SkelMesh))
	{
		return;
	}

	const TArray<FName> SlotNames = Leader->GetMaterialSlotNames();
	const int32 MatCount = Leader->GetNumMaterials();
	for (int32 Index = 0; Index < MatCount; ++Index)
	{
		const FName SlotName = SlotNames.IsValidIndex(Index) ? SlotNames[Index] : NAME_None;
		if (!FAshfallWardrobeMaskHelper::IsSkinMaterialSlot(SlotName))
		{
			continue;
		}
		if (UMaterialInterface* Mat = Leader->GetMaterial(Index))
		{
			UMaterialInstanceDynamic* Dyn = Cast<UMaterialInstanceDynamic>(Mat);
			if (!Dyn && ActiveBodyMask != 0)
			{
				Dyn = Leader->CreateAndSetMaterialInstanceDynamic(Index);
			}
			if (Dyn)
			{
				for (const EAshfallBodyMaskZone Zone : AshfallWardrobeInternal::AllZones)
				{
					const FName ParamName = FAshfallWardrobeMaskHelper::GetMaterialParamName(Zone);
					const float Value = FAshfallWardrobeMaskHelper::IsZoneMasked(ActiveBodyMask, Zone) ? 1.0f : 0.0f;
					Dyn->SetScalarParameterValue(ParamName, Value);
				}
				Dyn->SetScalarParameterValue(TEXT("BodyMaskBits"), static_cast<float>(ActiveBodyMask));
			}
		}
	}

	const int32 NumLODs = SkelMesh->GetLODNum();
	if (NumLODs > 0)
	{
		for (int32 MaterialIdx = 0; MaterialIdx < SlotNames.Num(); ++MaterialIdx)
		{
			const bool bShow = !AshfallWardrobeInternal::ShouldHideBodySlot(SlotNames[MaterialIdx], ActiveBodyMask);
			for (int32 LODIdx = 0; LODIdx < NumLODs; ++LODIdx)
			{
				Leader->ShowMaterialSection(MaterialIdx, INDEX_NONE, bShow, LODIdx);
			}
		}
	}
}

const UAshfallClothingItemData* UAshfallWardrobeComponent::GetEquippedItem(EAshfallClothingSlot Slot) const
{
	if (const TObjectPtr<const UAshfallClothingItemData>* Found = EquippedItems.Find(Slot))
	{
		return Found->Get();
	}
	return nullptr;
}

USkeletalMeshComponent* UAshfallWardrobeComponent::GetSlotComponent(EAshfallClothingSlot Slot) const
{
	if (const TObjectPtr<USkeletalMeshComponent>* Found = SlotComponents.Find(Slot))
	{
		return Found->Get();
	}
	return nullptr;
}

FAshfallGarmentStyleOverride UAshfallWardrobeComponent::GetResolvedStyle(EAshfallClothingSlot Slot) const
{
	if (const FAshfallGarmentStyleOverride* Found = ResolvedStyles.Find(Slot))
	{
		return *Found;
	}
	return FAshfallGarmentStyleOverride();
}

bool UAshfallWardrobeComponent::HasBodyMorph(FName MorphName, float& OutWeight) const
{
	if (const float* Found = ActiveBodyMorphs.Find(MorphName))
	{
		OutWeight = *Found;
		return true;
	}
	return false;
}

USkeletalMeshComponent* UAshfallWardrobeComponent::FindOrCreateSlotComponent(EAshfallClothingSlot Slot, USkeletalMeshComponent* LeaderMesh)
{
	if (TObjectPtr<USkeletalMeshComponent>* Existing = SlotComponents.Find(Slot))
	{
		if (USkeletalMeshComponent* Comp = Existing->Get())
		{
			return Comp;
		}
	}

	AActor* Owner = GetOwner();
	if (!Owner)
	{
		return nullptr;
	}

	const FName CompName = MakeUniqueObjectName(
		Owner,
		UAshfallWardrobeFollowerMeshComponent::StaticClass(),
		FAshfallWardrobeMaskHelper::GetSlotComponentName(Slot));

	USkeletalMeshComponent* Comp = NewObject<UAshfallWardrobeFollowerMeshComponent>(Owner, CompName);
	if (!Comp)
	{
		return nullptr;
	}

	Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Comp->SetGenerateOverlapEvents(false);
	Comp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;

	if (LeaderMesh)
	{
		Comp->SetupAttachment(LeaderMesh);
	}
	else if (USceneComponent* Root = Owner->GetRootComponent())
	{
		Comp->SetupAttachment(Root);
	}

	if (Owner->GetWorld() && !Comp->IsRegistered())
	{
		Comp->RegisterComponent();
	}

	SlotComponents.Add(Slot, Comp);
	return Comp;
}

UStaticMeshComponent* UAshfallWardrobeComponent::FindOrCreateStaticSlotComponent(EAshfallClothingSlot Slot, USkeletalMeshComponent* LeaderMesh)
{
	if (TObjectPtr<UStaticMeshComponent>* Existing = StaticSlotComponents.Find(Slot))
	{
		if (UStaticMeshComponent* Comp = Existing->Get())
		{
			return Comp;
		}
	}

	AActor* Owner = GetOwner();
	if (!Owner)
	{
		return nullptr;
	}

	const FName CompName = MakeUniqueObjectName(
		Owner,
		UStaticMeshComponent::StaticClass(),
		FName(*(FAshfallWardrobeMaskHelper::GetSlotComponentName(Slot).ToString() + TEXT("_Static"))));

	UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(Owner, CompName);
	if (!Comp)
	{
		return nullptr;
	}

	Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Comp->SetGenerateOverlapEvents(false);

	if (LeaderMesh)
	{
		Comp->SetupAttachment(LeaderMesh);
	}
	else if (USceneComponent* Root = Owner->GetRootComponent())
	{
		Comp->SetupAttachment(Root);
	}

	if (Owner->GetWorld() && !Comp->IsRegistered())
	{
		Comp->RegisterComponent();
	}

	StaticSlotComponents.Add(Slot, Comp);
	return Comp;
}

USkeletalMeshComponent* UAshfallWardrobeComponent::FindOrCreateMergedComponent(USkeletalMeshComponent* LeaderMesh)
{
	if (MergedSlotComponent.Get())
	{
		return MergedSlotComponent.Get();
	}

	AActor* Owner = GetOwner();
	if (!Owner)
	{
		return nullptr;
	}

	const FName CompName = MakeUniqueObjectName(
		Owner,
		UAshfallWardrobeFollowerMeshComponent::StaticClass(),
		TEXT("Wardrobe_MergedGarments"));

	USkeletalMeshComponent* Comp = NewObject<UAshfallWardrobeFollowerMeshComponent>(Owner, CompName);
	if (!Comp)
	{
		return nullptr;
	}

	Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Comp->SetGenerateOverlapEvents(false);
	Comp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;

	if (LeaderMesh)
	{
		Comp->SetupAttachment(LeaderMesh);
	}
	else if (USceneComponent* Root = Owner->GetRootComponent())
	{
		Comp->SetupAttachment(Root);
	}

	if (Owner->GetWorld() && !Comp->IsRegistered())
	{
		Comp->RegisterComponent();
	}

	MergedSlotComponent = Comp;
	return Comp;
}

void UAshfallWardrobeComponent::ApplySkinMaterialToLeader(USkeletalMeshComponent* Leader, UMaterialInterface* SkinMat) const
{
	if (!Leader || !SkinMat)
	{
		return;
	}
	const TArray<FName> SlotNames = Leader->GetMaterialSlotNames();
	const int32 MatCount = Leader->GetNumMaterials();
	for (int32 Index = 0; Index < MatCount; ++Index)
	{
		const FName SlotName = SlotNames.IsValidIndex(Index) ? SlotNames[Index] : NAME_None;
		if (!FAshfallWardrobeMaskHelper::IsSkinMaterialSlot(SlotName))
		{
			continue;
		}
		Leader->SetMaterial(Index, SkinMat);
	}
}

void UAshfallWardrobeComponent::ApplySkinTintToLeader(USkeletalMeshComponent* Leader, const FLinearColor& Tint) const
{
	if (!Leader)
	{
		return;
	}
	const TArray<FName> SlotNames = Leader->GetMaterialSlotNames();
	const int32 MatCount = Leader->GetNumMaterials();
	for (int32 Index = 0; Index < MatCount; ++Index)
	{
		const FName SlotName = SlotNames.IsValidIndex(Index) ? SlotNames[Index] : NAME_None;
		if (!FAshfallWardrobeMaskHelper::IsSkinMaterialSlot(SlotName))
		{
			continue;
		}
		if (UMaterialInterface* Mat = Leader->GetMaterial(Index))
		{
			UMaterialInstanceDynamic* Dyn = Cast<UMaterialInstanceDynamic>(Mat);
			if (!Dyn)
			{
				Dyn = Leader->CreateAndSetMaterialInstanceDynamic(Index);
			}
			if (Dyn)
			{
				Dyn->SetVectorParameterValue(TEXT("SkinTint"), Tint);
			}
		}
	}
}

void UAshfallWardrobeComponent::ApplyBodyMorphToLeader(USkeletalMeshComponent* Leader, FName MorphName, float Weight)
{
	if (MorphName.IsNone())
	{
		return;
	}
	ActiveBodyMorphs.Add(MorphName, Weight);
	if (Leader)
	{
		Leader->SetMorphTarget(MorphName, Weight);
	}
}

void UAshfallWardrobeComponent::ApplyStyleToMaterialSlot(UMeshComponent* Comp, int32 MaterialIndex, const FAshfallGarmentStyleOverride& Style) const
{
	if (!Comp)
	{
		return;
	}
	if (UMaterialInterface* Mat = Comp->GetMaterial(MaterialIndex))
	{
		UMaterialInstanceDynamic* Dyn = Cast<UMaterialInstanceDynamic>(Mat);
		if (!Dyn)
		{
			Dyn = Comp->CreateAndSetMaterialInstanceDynamic(MaterialIndex);
		}
		if (Dyn)
		{
			if (Style.bOverridePrimaryTint)
			{
				Dyn->SetVectorParameterValue(TEXT("PrimaryTint"), Style.PrimaryTint);
			}
			if (Style.bOverrideSecondaryTint)
			{
				Dyn->SetVectorParameterValue(TEXT("SecondaryTint"), Style.SecondaryTint);
			}
			Dyn->SetScalarParameterValue(TEXT("WearAmount"), Style.WearAmount);
			Dyn->SetScalarParameterValue(TEXT("DustAmount"), Style.DustAmount);
			Dyn->SetScalarParameterValue(TEXT("RoughnessBias"), Style.RoughnessBias);
		}
	}
}

void UAshfallWardrobeComponent::ApplyStyleToComponent(UMeshComponent* Comp, const FAshfallGarmentStyleOverride& Style) const
{
	if (!Comp)
	{
		return;
	}

	const int32 MatCount = Comp->GetNumMaterials();
	for (int32 Index = 0; Index < MatCount; ++Index)
	{
		ApplyStyleToMaterialSlot(Comp, Index, Style);
	}
}

void UAshfallWardrobeComponent::ApplyVisibilityToSlotComponent(USkeletalMeshComponent* Comp, bool bHasItem) const
{
	if (!Comp)
	{
		return;
	}

	const bool bShouldHide = !bHasItem || bBodyHidden || bUsingMergedMesh;
	Comp->SetCastHiddenShadow(bHasItem && !bUsingMergedMesh && bBodyCastHiddenShadow);
	Comp->SetHiddenInGame(bShouldHide);
	Comp->SetVisibility(!bShouldHide, false);
}

void UAshfallWardrobeComponent::UpdateMergedVisibility() const
{
	if (USkeletalMeshComponent* MergedComp = MergedSlotComponent.Get())
	{
		const bool bHasMerged = bUsingMergedMesh && MergedGarmentMesh != nullptr;
		const bool bShouldHide = !bHasMerged || bBodyHidden;
		MergedComp->SetCastHiddenShadow(bHasMerged && bBodyCastHiddenShadow);
		MergedComp->SetHiddenInGame(bShouldHide);
		MergedComp->SetVisibility(!bShouldHide, false);
	}
}

void UAshfallWardrobeComponent::ApplyVisibilityToPrimitive(UPrimitiveComponent* Comp, bool bHasAsset) const
{
	if (!Comp)
	{
		return;
	}
	const bool bShouldHide = !bHasAsset || bBodyHidden;
	Comp->SetCastHiddenShadow(bHasAsset && bBodyCastHiddenShadow);
	Comp->SetHiddenInGame(bShouldHide);
	Comp->SetVisibility(!bShouldHide, false);
}

USkeletalMeshComponent* UAshfallWardrobeComponent::FindOrCreateFaceMeshComponent(USkeletalMeshComponent* LeaderMesh)
{
	if (USkeletalMeshComponent* Existing = FaceMeshComponent.Get())
	{
		return Existing;
	}
	AActor* Owner = GetOwner();
	if (!Owner)
	{
		return nullptr;
	}
	const FName CompName = MakeUniqueObjectName(Owner, USkeletalMeshComponent::StaticClass(), TEXT("WardrobeFaceMesh"));
	USkeletalMeshComponent* Comp = NewObject<USkeletalMeshComponent>(Owner, CompName);
	if (!Comp)
	{
		return nullptr;
	}
	Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Comp->SetGenerateOverlapEvents(false);
	Comp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	if (LeaderMesh)
	{
		Comp->SetupAttachment(LeaderMesh);
	}
	else if (USceneComponent* Root = Owner->GetRootComponent())
	{
		Comp->SetupAttachment(Root);
	}
	if (Owner->GetWorld() && !Comp->IsRegistered())
	{
		Comp->RegisterComponent();
	}
	FaceMeshComponent = Comp;
	return Comp;
}

void UAshfallWardrobeComponent::ClearGroomComponents()
{
	for (const TObjectPtr<UGroomComponent>& GroomPtr : GroomComponents)
	{
		if (UGroomComponent* GroomComp = GroomPtr.Get())
		{
			GroomComp->DestroyComponent();
		}
	}
	GroomComponents.Reset();
}

void UAshfallWardrobeComponent::ClearOutfitMeshComponents()
{
	for (const TObjectPtr<USkeletalMeshComponent>& OutfitPtr : OutfitMeshComponents)
	{
		if (USkeletalMeshComponent* OutfitComp = OutfitPtr.Get())
		{
			OutfitComp->SetLeaderPoseComponent(nullptr);
			OutfitComp->SetSkeletalMeshAsset(nullptr);
			OutfitComp->DestroyComponent();
		}
	}
	OutfitMeshComponents.Reset();
}

void UAshfallWardrobeComponent::ConfigureOutfitClothSimulation(USkeletalMeshComponent* OutfitComp, USkeletalMeshComponent* Leader, bool bEnableCloth, float MaxDistanceScale) const
{
	if (!OutfitComp)
	{
		return;
	}

	OutfitComp->SetAllowClothActors(bEnableCloth);
	OutfitComp->bDisableClothSimulation = !bEnableCloth;

	if (!bEnableCloth)
	{
		return;
	}

	OutfitComp->bCollideWithEnvironment = false;
	OutfitComp->ClothBlendWeight = 1.0f;
	OutfitComp->SetClothMaxDistanceScale(MaxDistanceScale);
	OutfitComp->SetTeleportDistanceThreshold(120.0f);
	OutfitComp->SetTeleportRotationThreshold(60.0f);
	OutfitComp->bResetAfterTeleport = true;
	OutfitComp->PrimaryComponentTick.bCanEverTick = true;
	OutfitComp->SetComponentTickEnabled(true);
	if (Leader)
	{
		OutfitComp->AddTickPrerequisiteComponent(Leader);
	}
	OutfitComp->ForceClothNextUpdateTeleportAndReset();
	if (bBodyHidden)
	{
		OutfitComp->SuspendClothingSimulation();
	}
}

void UAshfallWardrobeComponent::ClearMetaHumanComponents()
{
	ClearGroomComponents();
	ClearOutfitMeshComponents();
	if (USkeletalMeshComponent* FaceComp = FaceMeshComponent.Get())
	{
		FaceComp->SetSkeletalMeshAsset(nullptr);
		FaceComp->DestroyComponent();
		FaceMeshComponent = nullptr;
	}
}
