#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Animation/Skeleton.h"
#include "Characters/AshfallMetaHumanFaceAnimInstance.h"
#include "Characters/AshfallWardrobeComponent.h"
#include "Characters/AshfallWardrobeData.h"
#include "Characters/AshfallWardrobeTypes.h"
#include "Components/SkeletalMeshComponent.h"
#include "ControlRig.h"
#include "Dom/JsonObject.h"
#include "Engine/SkeletalMesh.h"
#include "Game/AshfallCharacterCatalog.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallShopModel.h"
#include "GroomAsset.h"
#include "GroomComponent.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "Npc/AshfallPerson.h"
#include "Npc/AshfallPersonAnimInstance.h"
#include "Player/AshfallCharacter.h"
#include "Rigs/RigHierarchy.h"
#include "Rigs/RigHierarchyController.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/Package.h"
#include "Units/RigUnitContext.h"

namespace AshfallWardrobeRuntimeTestHelpers
{
	inline UAshfallClothingItemData* MakeClothingItem(
		const TCHAR* Id,
		EAshfallClothingSlot Slot,
		int32 MaskBits,
		const TCHAR* LinkedEquipmentId = TEXT(""))
	{
		UAshfallClothingItemData* Item = NewObject<UAshfallClothingItemData>(GetTransientPackage(), FName(Id));
		Item->ItemId = FName(Id);
		Item->DisplayName = FText::FromString(Id);
		Item->Slot = Slot;
		Item->BodyMaskBits = MaskBits;
		if (LinkedEquipmentId && FCString::Strlen(LinkedEquipmentId) > 0)
		{
			Item->LinkedEquipmentId = FName(LinkedEquipmentId);
		}
		return Item;
	}

	inline TSharedPtr<FJsonObject> ParseJson(const FString& Text)
	{
		TSharedPtr<FJsonObject> Out;
		FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Out);
		return Out;
	}

	inline void AddBone(URigHierarchyController* Ctrl, const TCHAR* Name, const TCHAR* ParentName, const FVector& GlobalPos)
	{
		const FRigElementKey ParentKey = (ParentName && FCString::Strlen(ParentName) > 0)
			? FRigElementKey(FName(ParentName), ERigElementType::Bone)
			: FRigElementKey();
		const FTransform T(FQuat::Identity, GlobalPos, FVector::OneVector);
		Ctrl->AddBone(FName(Name), ParentKey, T, true, ERigBoneType::Imported);
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWardrobeModularJsonTest, "Ashfall.Wardrobe.ModularJsonConfigParsing", AshfallTests::Flags)
bool FAshfallWardrobeModularJsonTest::RunTest(const FString& Parameters)
{
	// Verify helper path normalization and eye/eyebrow skin-slot filtering.
	TestEqual(TEXT("normalize bare asset path"),
		FAshfallWardrobeMaskHelper::NormalizeAssetPath(TEXT("/Game/Ashfall/Characters/Presets/DA_Outfit_Player"), false),
		FString(TEXT("/Game/Ashfall/Characters/Presets/DA_Outfit_Player.DA_Outfit_Player")));
	TestEqual(TEXT("normalize bare ABP class path"),
		FAshfallWardrobeMaskHelper::NormalizeAssetPath(TEXT("/Game/Ashfall/Characters/Rig/ABP_AshfallMannequin"), true),
		FString(TEXT("/Game/Ashfall/Characters/Rig/ABP_AshfallMannequin.ABP_AshfallMannequin_C")));
	TestEqual(TEXT("keep full asset path"),
		FAshfallWardrobeMaskHelper::NormalizeAssetPath(TEXT("/Game/Ashfall/Characters/Presets/DA_Outfit_Player.DA_Outfit_Player"), false),
		FString(TEXT("/Game/Ashfall/Characters/Presets/DA_Outfit_Player.DA_Outfit_Player")));

	TestTrue(TEXT("MAT_Body_Head is skin"), FAshfallWardrobeMaskHelper::IsSkinMaterialSlot(TEXT("MAT_Body_Head")));
	TestTrue(TEXT("MAT_Body_Torso is skin"), FAshfallWardrobeMaskHelper::IsSkinMaterialSlot(TEXT("MAT_Body_Torso")));
	TestFalse(TEXT("MAT_Body_Eyes skipped for skin override"), FAshfallWardrobeMaskHelper::IsSkinMaterialSlot(TEXT("MAT_Body_Eyes")));
	TestFalse(TEXT("MAT_Body_Eyebrows skipped for skin override"), FAshfallWardrobeMaskHelper::IsSkinMaterialSlot(TEXT("MAT_Body_Eyebrows")));

	ACharacter* Char = NewObject<ACharacter>(GetTransientPackage());
	UAshfallWardrobeComponent* Wardrobe = NewObject<UAshfallWardrobeComponent>(Char, TEXT("Wardrobe"));
	Wardrobe->SetLeaderMesh(Char->GetMesh());

	const FString Json = TEXT(R"JSON({
		"presetId": "npc_mira_modular",
		"archetype": "AdultFemale",
		"mergeSlots": true,
		"skinTint": [0.85, 0.72, 0.62, 1.0],
		"morphs": {
			"Build_Heavy": 0.15,
			"Build_Lean": 0.35,
			"Age_Older": 0.20
		},
		"slotStyles": {
			"TorsoOuter": {
				"primaryTint": [0.42, 0.30, 0.20, 1.0],
				"secondaryTint": [0.18, 0.15, 0.12, 1.0],
				"wearAmount": 0.55,
				"dustAmount": 0.40,
				"roughnessBias": 0.10
			},
			"Legs": {
				"primaryTint": [0.22, 0.24, 0.28, 1.0],
				"wear": 0.65,
				"dust": 0.30
			}
		}
	})JSON");

	TestTrue(TEXT("ApplyModularConfigJsonString succeeded"), Wardrobe->ApplyModularConfigJsonString(Json, false));
	TestEqual(TEXT("preset id parsed"), Wardrobe->GetActivePresetId(), FName(TEXT("npc_mira_modular")));
	TestTrue(TEXT("mergeSlots flag updated"), Wardrobe->bMergeSlotsOnApply);
	TestTrue(TEXT("skin tint parsed"), Wardrobe->GetActiveSkinTint().Equals(FLinearColor(0.85f, 0.72f, 0.62f, 1.0f), 1e-4f));

	float MorphVal = 0.f;
	TestTrue(TEXT("Build_Heavy morph stored"), Wardrobe->HasBodyMorph(TEXT("Build_Heavy"), MorphVal) && FMath::IsNearlyEqual(MorphVal, 0.15f, 1e-4f));
	TestTrue(TEXT("Build_Lean morph stored"), Wardrobe->HasBodyMorph(TEXT("Build_Lean"), MorphVal) && FMath::IsNearlyEqual(MorphVal, 0.35f, 1e-4f));
	TestTrue(TEXT("Age_Older morph stored"), Wardrobe->HasBodyMorph(TEXT("Age_Older"), MorphVal) && FMath::IsNearlyEqual(MorphVal, 0.20f, 1e-4f));

	const FAshfallGarmentStyleOverride OuterStyle = Wardrobe->GetResolvedStyle(EAshfallClothingSlot::TorsoOuter);
	TestTrue(TEXT("TorsoOuter primary tint"), OuterStyle.bOverridePrimaryTint && OuterStyle.PrimaryTint.Equals(FLinearColor(0.42f, 0.30f, 0.20f, 1.0f), 1e-4f));
	TestTrue(TEXT("TorsoOuter secondary tint"), OuterStyle.bOverrideSecondaryTint && OuterStyle.SecondaryTint.Equals(FLinearColor(0.18f, 0.15f, 0.12f, 1.0f), 1e-4f));
	TestEqual(TEXT("TorsoOuter wearAmount"), OuterStyle.WearAmount, 0.55f, 1e-4f);
	TestEqual(TEXT("TorsoOuter dustAmount"), OuterStyle.DustAmount, 0.40f, 1e-4f);
	TestEqual(TEXT("TorsoOuter roughnessBias"), OuterStyle.RoughnessBias, 0.10f, 1e-4f);

	const FAshfallGarmentStyleOverride LegsStyle = Wardrobe->GetResolvedStyle(EAshfallClothingSlot::Legs);
	TestEqual(TEXT("Legs wear alias"), LegsStyle.WearAmount, 0.65f, 1e-4f);
	TestEqual(TEXT("Legs dust alias"), LegsStyle.DustAmount, 0.30f, 1e-4f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWardrobeCharacterIntegrationTest, "Ashfall.Wardrobe.CharacterFirstPersonHideAndEquipmentSync", AshfallTests::Flags)
bool FAshfallWardrobeCharacterIntegrationTest::RunTest(const FString& Parameters)
{
	AAshfallCharacter* Player = NewObject<AAshfallCharacter>(GetTransientPackage());
	UAshfallWardrobeComponent* Wardrobe = Player->GetWardrobe();
	if (!TestNotNull(TEXT("AAshfallCharacter has Wardrobe subobject"), Wardrobe))
	{
		return false;
	}

	UAshfallClothingItemData* Undersuit = AshfallWardrobeRuntimeTestHelpers::MakeClothingItem(
		TEXT("rt_undersuit"), EAshfallClothingSlot::TorsoInner, static_cast<int32>(EAshfallBodyMaskZone::Torso));
	UAshfallClothingItemData* BaseJacket = AshfallWardrobeRuntimeTestHelpers::MakeClothingItem(
		TEXT("rt_base_jacket"), EAshfallClothingSlot::TorsoOuter, static_cast<int32>(EAshfallBodyMaskZone::Torso | EAshfallBodyMaskZone::UpperArms));
	UAshfallClothingItemData* FieldVest = AshfallWardrobeRuntimeTestHelpers::MakeClothingItem(
		TEXT("rt_field_vest"), EAshfallClothingSlot::TorsoOuter, static_cast<int32>(EAshfallBodyMaskZone::Torso), TEXT("field_vest"));
	UAshfallClothingItemData* CargoRig = AshfallWardrobeRuntimeTestHelpers::MakeClothingItem(
		TEXT("rt_cargo_rig"), EAshfallClothingSlot::BackGear, 0, TEXT("courier_cargo_rig"));

	UAshfallOutfitPresetData* PlayerPreset = NewObject<UAshfallOutfitPresetData>(GetTransientPackage());
	PlayerPreset->PresetId = TEXT("DA_Outfit_Player_Test");
	PlayerPreset->Slots.Add(EAshfallClothingSlot::TorsoInner, Undersuit);
	PlayerPreset->Slots.Add(EAshfallClothingSlot::TorsoOuter, BaseJacket);

	TestTrue(TEXT("Apply baseline player preset"), Wardrobe->ApplyOutfitPreset(PlayerPreset, false));
	Wardrobe->RegisterEquipmentItemObject(FieldVest);
	Wardrobe->RegisterEquipmentItemObject(CargoRig);

	// 1. Verify AAshfallCharacter::SetBodyHidden propagates to Wardrobe and all slot components.
	USkeletalMeshComponent* InnerComp = Wardrobe->GetSlotComponent(EAshfallClothingSlot::TorsoInner);
	USkeletalMeshComponent* OuterComp = Wardrobe->GetSlotComponent(EAshfallClothingSlot::TorsoOuter);
	if (!TestNotNull(TEXT("TorsoInner comp"), InnerComp) || !TestNotNull(TEXT("TorsoOuter comp"), OuterComp))
	{
		return false;
	}

	Player->SetBodyHidden(true);
	TestTrue(TEXT("Character reports body hidden"), Player->IsBodyHidden());
	TestTrue(TEXT("Wardrobe reports body hidden"), Wardrobe->IsBodyHidden());
	TestTrue(TEXT("TorsoInner hidden in first person"), InnerComp->bHiddenInGame != 0);
	TestTrue(TEXT("TorsoOuter hidden in first person"), OuterComp->bHiddenInGame != 0);
	TestTrue(TEXT("TorsoOuter casts hidden shadow"), OuterComp->bCastHiddenShadow != 0);

	Player->SetBodyHidden(false);
	TestFalse(TEXT("Wardrobe visible in third person"), Wardrobe->IsBodyHidden());
	TestFalse(TEXT("TorsoInner visible again"), InnerComp->bHiddenInGame != 0);
	TestFalse(TEXT("TorsoOuter visible again"), OuterComp->bHiddenInGame != 0);

	// 2. Verify FAshfallCharacterModel equipment changes automatically sync Wardrobe slots.
	FAshfallCharacterCatalog Catalog;
	FAshfallCharacterSlot ChestSlot; ChestSlot.Id = TEXT("armour_chest");
	FAshfallCharacterSlot StorageSlot; StorageSlot.Id = TEXT("storage");
	Catalog.Slots = { ChestSlot, StorageSlot };

	FAshfallCharacterDerivedStat CapStat; CapStat.Id = TEXT("carryCapacity"); CapStat.Initial = 50.f;
	FAshfallCharacterDerivedStat StorStat; StorStat.Id = TEXT("storageCapacity"); StorStat.Initial = 10.f;
	Catalog.DerivedStats = { CapStat, StorStat };

	FAshfallCharacterEquipment VestEquip; VestEquip.ItemId = TEXT("field_vest"); VestEquip.Slots = { TEXT("armour_chest") };
	FAshfallCharacterEquipment RigEquip; RigEquip.ItemId = TEXT("courier_cargo_rig"); RigEquip.Slots = { TEXT("storage") };
	Catalog.Equipment = { VestEquip, RigEquip };

	FAshfallShopModel Pack;
	FAshfallItemSpec VestSpec = AshfallTests::Item(TEXT("field_vest"), TEXT("Field Vest"), 0, 0, 1, 1);
	VestSpec.WeightKg = 2.f;
	FAshfallItemSpec RigSpec = AshfallTests::Item(TEXT("courier_cargo_rig"), TEXT("Courier Cargo Rig"), 0, 0, 1, 1);
	RigSpec.WeightKg = 1.f;
	Pack.Initialize({ VestSpec, RigSpec }, 0);

	FAshfallCharacterModel Model(Catalog, Pack);
	Model.HookPackCapacity();
	Player->BindCharacterModelEquipmentSync(&Model);

	// Nothing equipped in Model -> baseline preset jacket remains intact.
	TestEqual(TEXT("Baseline TorsoOuter preserved when no armor equipped"), Wardrobe->GetEquippedItem(EAshfallClothingSlot::TorsoOuter), const_cast<const UAshfallClothingItemData*>(BaseJacket));
	TestNull(TEXT("BackGear empty initially"), Wardrobe->GetEquippedItem(EAshfallClothingSlot::BackGear));

	FString Reason;
	TestTrue(TEXT("Equip field_vest in CharacterModel"), Model.TryEquip(TEXT("field_vest"), TEXT("armour_chest"), Reason));
	TestEqual(TEXT("Wardrobe synced field_vest onto TorsoOuter"), Wardrobe->GetEquippedItem(EAshfallClothingSlot::TorsoOuter), const_cast<const UAshfallClothingItemData*>(FieldVest));

	TestTrue(TEXT("Equip courier_cargo_rig in CharacterModel"), Model.TryEquip(TEXT("courier_cargo_rig"), TEXT("storage"), Reason));
	TestEqual(TEXT("Wardrobe synced courier_cargo_rig onto BackGear"), Wardrobe->GetEquippedItem(EAshfallClothingSlot::BackGear), const_cast<const UAshfallClothingItemData*>(CargoRig));

	TestTrue(TEXT("Unequip field_vest in CharacterModel"), Model.TryUnequip(TEXT("armour_chest"), Reason));
	TestEqual(TEXT("TorsoOuter restored to baseline jacket"), Wardrobe->GetEquippedItem(EAshfallClothingSlot::TorsoOuter), const_cast<const UAshfallClothingItemData*>(BaseJacket));

	TestTrue(TEXT("Unequip courier_cargo_rig in CharacterModel"), Model.TryUnequip(TEXT("storage"), Reason));
	TestNull(TEXT("BackGear cleared on unequip"), Wardrobe->GetEquippedItem(EAshfallClothingSlot::BackGear));

	// Clean up delegate before local Model goes out of scope.
	Player->BindCharacterModelEquipmentSync(nullptr);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWardrobePersonVariantTest, "Ashfall.Wardrobe.PersonModularVariantSwitching", AshfallTests::Flags)
bool FAshfallWardrobePersonVariantTest::RunTest(const FString& Parameters)
{
	AAshfallPerson* Person = NewObject<AAshfallPerson>(GetTransientPackage());
	Person->PersonId = TEXT("npc_mira");
	Person->CharacterId = TEXT("mira");

	if (!TestNotNull(TEXT("AAshfallPerson has Wardrobe subobject"), Person->GetWardrobe()))
	{
		return false;
	}

	USkeletalMesh* OriginalMesh = NewObject<USkeletalMesh>(GetTransientPackage(), TEXT("SK_TestOriginalMira"));
	USkeletalMesh* ModularBodyMesh = NewObject<USkeletalMesh>(GetTransientPackage(), TEXT("SK_TestModularBodyFemale"));
	USkeleton* HumanoidSkel = NewObject<USkeleton>(GetTransientPackage(), TEXT("SKEL_AshfallHumanoid"));
	ModularBodyMesh->SetSkeleton(HumanoidSkel);

	Person->Mesh->SetSkeletalMeshAsset(OriginalMesh);

	// ResolveFamilyAnimBlueprintPath routes SKEL_AshfallHumanoid meshes to ABP_AshfallMannequin.
	TestEqual(TEXT("SKEL_AshfallHumanoid resolves to ABP_AshfallMannequin"),
		AAshfallPerson::ResolveFamilyAnimBlueprintPath(TEXT("mira"), ModularBodyMesh),
		FString(TEXT("/Game/Ashfall/Characters/Rig/ABP_AshfallMannequin.ABP_AshfallMannequin_C")));

	const FString EntryJson = FString::Printf(TEXT(R"JSON({
		"presetId": "DA_Outfit_mira",
		"baseBodyMesh": "%s",
		"scale": 1.04,
		"liftCm": 0.0,
		"yawDeg": -90.0,
		"skinTint": [0.92, 0.78, 0.68, 1.0],
		"morphs": { "Build_Lean": 0.30, "Age_Older": 0.25 },
		"slotStyles": {
			"TorsoOuter": { "primaryTint": [0.50, 0.35, 0.22, 1.0], "wearAmount": 0.45, "dustAmount": 0.30 }
		}
	})JSON"), *ModularBodyMesh->GetPathName());

	TSharedPtr<FJsonObject> Entry = AshfallWardrobeRuntimeTestHelpers::ParseJson(EntryJson);
	TestTrue(TEXT("Modular entry JSON parsed"), Entry.IsValid());
	Person->SetModularConfigOverride(Entry);

	// Switch original -> modular.
	TestTrue(TEXT("SetVariant(modular) succeeds"), Person->SetVariant(TEXT("modular")));
	TestEqual(TEXT("ActiveVariant is modular"), Person->GetActiveVariant(), FName(TEXT("modular")));
	TestEqual(TEXT("Mesh switched to modular body"), Person->Mesh->GetSkeletalMeshAsset(), ModularBodyMesh);
	TestEqual(TEXT("Modular scale applied"), float(Person->Mesh->GetRelativeScale3D().X), 1.04f, 1e-3f);
	float LeanWeight = 0.f;
	TestTrue(TEXT("Wardrobe applied Build_Lean morph"), Person->GetWardrobe()->HasBodyMorph(TEXT("Build_Lean"), LeanWeight) && FMath::IsNearlyEqual(LeanWeight, 0.30f, 1e-4f));

	// Switch modular -> original.
	TestTrue(TEXT("SetVariant(original) succeeds"), Person->SetVariant(TEXT("original")));
	TestEqual(TEXT("ActiveVariant restored to original"), Person->GetActiveVariant(), FName(TEXT("original")));
	TestEqual(TEXT("Mesh restored to original"), Person->Mesh->GetSkeletalMeshAsset(), OriginalMesh);
	TestEqual(TEXT("Wardrobe cleared on restore"), Person->GetWardrobe()->GetEquippedSlotCount(), 0);

	// Round-trip back to modular.
	TestTrue(TEXT("SetVariant(modular) round-trip succeeds"), Person->SetVariant(TEXT("modular")));
	TestEqual(TEXT("ActiveVariant back to modular"), Person->GetActiveVariant(), FName(TEXT("modular")));
	TestEqual(TEXT("Mesh back to modular body"), Person->Mesh->GetSkeletalMeshAsset(), ModularBodyMesh);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWardrobeMergeFallbackTest, "Ashfall.Wardrobe.SkeletalMergingFallbackSafety", AshfallTests::Flags)
bool FAshfallWardrobeMergeFallbackTest::RunTest(const FString& Parameters)
{
	ACharacter* Char = NewObject<ACharacter>(GetTransientPackage());
	UAshfallWardrobeComponent* Wardrobe = NewObject<UAshfallWardrobeComponent>(Char, TEXT("Wardrobe"));
	Wardrobe->bMergeSlotsOnApply = true;
	Wardrobe->SetLeaderMesh(Char->GetMesh());

	UAshfallClothingItemData* Coat = AshfallWardrobeRuntimeTestHelpers::MakeClothingItem(
		TEXT("merge_coat"), EAshfallClothingSlot::TorsoOuter, static_cast<int32>(EAshfallBodyMaskZone::Torso));
	UAshfallClothingItemData* Pants = AshfallWardrobeRuntimeTestHelpers::MakeClothingItem(
		TEXT("merge_pants"), EAshfallClothingSlot::Legs, static_cast<int32>(EAshfallBodyMaskZone::Legs));

	// Transient items with no renderable USkeletalMesh must fall back safely to per-slot SetLeaderPoseComponent.
	TestTrue(TEXT("Equip coat with bMergeSlotsOnApply"), Wardrobe->EquipItem(Coat));
	TestTrue(TEXT("Equip pants with bMergeSlotsOnApply"), Wardrobe->EquipItem(Pants));
	TestFalse(TEXT("Merge safely declined when meshes unavailable"), Wardrobe->IsUsingMergedMesh());

	USkeletalMeshComponent* CoatComp = Wardrobe->GetSlotComponent(EAshfallClothingSlot::TorsoOuter);
	USkeletalMeshComponent* PantsComp = Wardrobe->GetSlotComponent(EAshfallClothingSlot::Legs);
	TestNotNull(TEXT("Coat slot component kept"), CoatComp);
	TestNotNull(TEXT("Pants slot component kept"), PantsComp);
	TestFalse(TEXT("Coat remains visible via fallback"), CoatComp->bHiddenInGame != 0);
	TestFalse(TEXT("Pants remain visible via fallback"), PantsComp->bHiddenInGame != 0);
	TestEqual(TEXT("Coat bound via LeaderPoseComponent"), CoatComp->LeaderPoseComponent.Get(), Cast<USkinnedMeshComponent>(Char->GetMesh()));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallRigGameEngineBonesTest, "Ashfall.Rig.ControlRigUnits.GameEngineBones", AshfallTests::Flags)
bool FAshfallRigGameEngineBonesTest::RunTest(const FString& Parameters)
{
	UControlRig* Rig = NewObject<UControlRig>(GetTransientPackage());
	Rig->Initialize(true);
	URigHierarchy* Hierarchy = Rig->GetHierarchy();
	if (!TestNotNull(TEXT("RigHierarchy initialized"), Hierarchy))
	{
		return false;
	}
	URigHierarchyController* Ctrl = Hierarchy->GetController();
	if (!TestNotNull(TEXT("RigHierarchyController available"), Ctrl))
	{
		return false;
	}

	// Build canonical MPFB game_engine humanoid bone layout (pelvis, spine_01..03, neck_01, head, upperarm_l/r, lowerarm_l/r, hand_l/r, fingers, thigh_l/r, calf_l/r, foot_l/r, ball_l/r).
	using AshfallWardrobeRuntimeTestHelpers::AddBone;
	AddBone(Ctrl, TEXT("Root"), TEXT(""), FVector(0.f, 0.f, 0.f));
	AddBone(Ctrl, TEXT("pelvis"), TEXT("Root"), FVector(0.f, 0.f, 95.f));
	AddBone(Ctrl, TEXT("spine_01"), TEXT("pelvis"), FVector(0.f, 0.f, 108.f));
	AddBone(Ctrl, TEXT("spine_02"), TEXT("spine_01"), FVector(0.f, 0.f, 122.f));
	AddBone(Ctrl, TEXT("spine_03"), TEXT("spine_02"), FVector(0.f, 0.f, 138.f));
	AddBone(Ctrl, TEXT("neck_01"), TEXT("spine_03"), FVector(0.f, 0.f, 152.f));
	AddBone(Ctrl, TEXT("head"), TEXT("neck_01"), FVector(0.f, 0.f, 165.f));

	// Flared arms (~45 deg abduction) so ArmPoseCorrect pulls them inward cleanly.
	AddBone(Ctrl, TEXT("clavicle_l"), TEXT("spine_03"), FVector(8.f, 0.f, 145.f));
	AddBone(Ctrl, TEXT("upperarm_l"), TEXT("clavicle_l"), FVector(18.f, 0.f, 144.f));
	AddBone(Ctrl, TEXT("lowerarm_l"), TEXT("upperarm_l"), FVector(38.f, 0.f, 124.f));
	AddBone(Ctrl, TEXT("hand_l"), TEXT("lowerarm_l"), FVector(56.f, 0.f, 106.f));
	AddBone(Ctrl, TEXT("index_01_l"), TEXT("hand_l"), FVector(62.f, 2.f, 102.f));
	AddBone(Ctrl, TEXT("thumb_01_l"), TEXT("hand_l"), FVector(60.f, 4.f, 104.f));

	AddBone(Ctrl, TEXT("clavicle_r"), TEXT("spine_03"), FVector(-8.f, 0.f, 145.f));
	AddBone(Ctrl, TEXT("upperarm_r"), TEXT("clavicle_r"), FVector(-18.f, 0.f, 144.f));
	AddBone(Ctrl, TEXT("lowerarm_r"), TEXT("upperarm_r"), FVector(-38.f, 0.f, 124.f));
	AddBone(Ctrl, TEXT("hand_r"), TEXT("lowerarm_r"), FVector(-56.f, 0.f, 106.f));
	AddBone(Ctrl, TEXT("index_01_r"), TEXT("hand_r"), FVector(-62.f, 2.f, 102.f));
	AddBone(Ctrl, TEXT("thumb_01_r"), TEXT("hand_r"), FVector(-60.f, 4.f, 104.f));

	AddBone(Ctrl, TEXT("thigh_l"), TEXT("pelvis"), FVector(10.f, 0.f, 90.f));
	AddBone(Ctrl, TEXT("calf_l"), TEXT("thigh_l"), FVector(10.f, 2.f, 48.f));
	AddBone(Ctrl, TEXT("foot_l"), TEXT("calf_l"), FVector(10.f, 0.f, 8.f));
	AddBone(Ctrl, TEXT("ball_l"), TEXT("foot_l"), FVector(10.f, 12.f, 2.f));

	AddBone(Ctrl, TEXT("thigh_r"), TEXT("pelvis"), FVector(-10.f, 0.f, 90.f));
	AddBone(Ctrl, TEXT("calf_r"), TEXT("thigh_r"), FVector(-10.f, 2.f, 48.f));
	AddBone(Ctrl, TEXT("foot_r"), TEXT("calf_r"), FVector(-10.f, 0.f, 8.f));
	AddBone(Ctrl, TEXT("ball_r"), TEXT("foot_r"), FVector(-10.f, 12.f, 2.f));

	FControlRigExecuteContext Ctx;
	Ctx.Hierarchy = Hierarchy;

	// 1. ArmPoseCorrect resolves upperarm_l/r, lowerarm_l/r, hand_l/r and thumb_01_l/index_01_l.
	const int32 UpperLIdx = Hierarchy->GetIndex(FRigElementKey(TEXT("upperarm_l"), ERigElementType::Bone));
	const int32 IndexLIdx = Hierarchy->GetIndex(FRigElementKey(TEXT("index_01_l"), ERigElementType::Bone));
	const FQuat UpperBefore = Hierarchy->GetGlobalTransform(UpperLIdx).GetRotation();
	const FQuat FingerBefore = Hierarchy->GetGlobalTransform(IndexLIdx).GetRotation();
	FRigUnit_AshfallArmPoseCorrect::StaticExecute(Ctx, 1.0f, 18.f, 12.f, 18.f, 0.f);
	TestFalse(TEXT("ArmPoseCorrect rotated flared upperarm_l"), UpperBefore.Equals(Hierarchy->GetGlobalTransform(UpperLIdx).GetRotation(), 1e-4f));
	TestFalse(TEXT("ArmPoseCorrect curled index_01_l"), FingerBefore.Equals(Hierarchy->GetGlobalTransform(IndexLIdx).GetRotation(), 1e-4f));

	// 2. HandTwoBoneIK resolves upperarm_l/r -> lowerarm_l/r -> hand_l/r within < 2 cm.
	const FVector ShoulderL = Hierarchy->GetGlobalTransform(UpperLIdx).GetLocation();
	const int32 UpperRIdx = Hierarchy->GetIndex(FRigElementKey(TEXT("upperarm_r"), ERigElementType::Bone));
	const FVector ShoulderR = Hierarchy->GetGlobalTransform(UpperRIdx).GetLocation();
	const FTransform TargetL(FQuat::Identity, ShoulderL + FVector(10.f, 28.f, -18.f));
	const FTransform TargetR(FQuat::Identity, ShoulderR + FVector(-10.f, 28.f, -18.f));
	const FVector PoleL = ShoulderL + FVector(20.f, -35.f, -20.f);
	const FVector PoleR = ShoulderR + FVector(-20.f, -35.f, -20.f);

	float LeftErr = -1.f;
	float RightErr = -1.f;
	float CounterOut = 0.f;
	int32 InternalCounter = 0;
	FRigUnit_AshfallHandTwoBoneIK::StaticExecute(Ctx, 1.0f, TargetL, TargetR, PoleL, PoleR, LeftErr, RightErr, CounterOut, InternalCounter);
	TestTrue(FString::Printf(TEXT("game_engine LeftHandErrorCm < 2 cm (got %.3f)"), LeftErr), LeftErr >= 0.f && LeftErr < 2.0f);
	TestTrue(FString::Printf(TEXT("game_engine RightHandErrorCm < 2 cm (got %.3f)"), RightErr), RightErr >= 0.f && RightErr < 2.0f);
	TestEqual(TEXT("HandSampleCounter incremented"), int32(CounterOut), 1);

	// 3. HeadLookAt resolves neck_01 and head.
	const int32 NeckIdx = Hierarchy->GetIndex(FRigElementKey(TEXT("neck_01"), ERigElementType::Bone));
	const int32 HeadIdx = Hierarchy->GetIndex(FRigElementKey(TEXT("head"), ERigElementType::Bone));
	const FQuat NeckBefore = Hierarchy->GetGlobalTransform(NeckIdx).GetRotation();
	const FQuat HeadBefore = Hierarchy->GetGlobalTransform(HeadIdx).GetRotation();
	FRigUnit_AshfallHeadLookAt::StaticExecute(Ctx, 1.0f, 32.f, 8.f, 0.35f, 0.14f, 0.f, 0.f, FVector::ZeroVector);
	TestFalse(TEXT("HeadLookAt rotated neck_01"), NeckBefore.Equals(Hierarchy->GetGlobalTransform(NeckIdx).GetRotation(), 1e-4f));
	TestFalse(TEXT("HeadLookAt rotated head"), HeadBefore.Equals(Hierarchy->GetGlobalTransform(HeadIdx).GetRotation(), 1e-4f));

	// 4. FootGroundIK safely resolves pelvis/thigh/calf/foot (no world -> clean zero offsets, no crash).
	float PelvisZ = 99.f, LeftZ = 99.f, RightZ = 99.f;
	FRigUnit_AshfallFootGroundIK::StaticExecute(Ctx, 1.0f, 45.f, 55.f, 8.f, 35.f, 1.0f, PelvisZ, LeftZ, RightZ);
	TestEqual(TEXT("FootGroundIK clean zero offset without world"), PelvisZ, 0.f, 1e-4f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWardrobeMetaHumanSupportTest, "Ashfall.Wardrobe.MetaHumanFaceGroomOutfits", AshfallTests::Flags)
bool FAshfallWardrobeMetaHumanSupportTest::RunTest(const FString& Parameters)
{
	USkeleton* MetaSkel = NewObject<USkeleton>(GetTransientPackage(), TEXT("TestMetaHumanSkel"));
	USkeleton* LegacySkel = NewObject<USkeleton>(GetTransientPackage(), TEXT("TestLegacySkel"));

	USkeletalMesh* BodyMesh = NewObject<USkeletalMesh>(GetTransientPackage(), TEXT("TestMHBodyMesh"));
	BodyMesh->SetSkeleton(MetaSkel);
	USkeletalMesh* FaceMesh = NewObject<USkeletalMesh>(GetTransientPackage(), TEXT("TestMHFaceMesh"));
	FaceMesh->SetSkeleton(MetaSkel);
	USkeletalMesh* OutfitMesh = NewObject<USkeletalMesh>(GetTransientPackage(), TEXT("TestMHOutfitMesh"));
	OutfitMesh->SetSkeleton(MetaSkel);
	USkeletalMesh* LegacyMesh = NewObject<USkeletalMesh>(GetTransientPackage(), TEXT("TestLegacyClothMesh"));
	LegacyMesh->SetSkeleton(LegacySkel);
	UGroomAsset* GroomAsset = NewObject<UGroomAsset>(GetTransientPackage(), TEXT("TestMHGroom"));

	ACharacter* Char = NewObject<ACharacter>(GetTransientPackage());
	UAshfallWardrobeComponent* Wardrobe = NewObject<UAshfallWardrobeComponent>(Char, TEXT("Wardrobe"));
	Wardrobe->SetLeaderMesh(Char->GetMesh());

	const FString Json = FString::Printf(TEXT(R"JSON({
		"presetId": "mh_pilot_test",
		"baseBodyMesh": "%s",
		"faceMesh": "%s",
		"outfitMeshes": [
			{
				"mesh": "%s",
				"materialParams": { "JacketDirt": 0.25 }
			}
		],
		"grooms": [
			{
				"asset": "%s",
				"useCards": true,
				"forcedLod": 3,
				"materials": {}
			}
		]
	})JSON"),
		*BodyMesh->GetPathName(),
		*FaceMesh->GetPathName(),
		*OutfitMesh->GetPathName(),
		*GroomAsset->GetPathName());

	TestTrue(TEXT("ApplyModularConfigJsonString with MetaHuman fields succeeded"), Wardrobe->ApplyModularConfigJsonString(Json, false));
	TestTrue(TEXT("Wardrobe reports IsMetaHuman"), Wardrobe->IsMetaHuman());
	TestEqual(TEXT("Leader mesh set to MetaHuman BodyMesh"), Char->GetMesh()->GetSkeletalMeshAsset(), BodyMesh);
	TestTrue(TEXT("Leader PostProcessAnimBP disabled on MetaHuman setup"), Char->GetMesh()->GetDisablePostProcessBlueprint());

	USkeletalMeshComponent* FaceComp = Wardrobe->GetFaceMeshComponent();
	TestNotNull(TEXT("FaceMeshComponent created"), FaceComp);
	TestEqual(TEXT("FaceMeshComponent mesh assigned"), FaceComp->GetSkeletalMeshAsset(), FaceMesh);
	TestTrue(TEXT("FaceMeshComponent PostProcessAnimBP disabled"), FaceComp->GetDisablePostProcessBlueprint());
	TestEqual(TEXT("FaceMeshComponent uses AshfallMetaHumanFaceAnimInstance"),
		FaceComp->GetAnimClass(), UAshfallMetaHumanFaceAnimInstance::StaticClass());
	TestEqual(TEXT("FaceMeshComponent attached to leader"), FaceComp->GetAttachParent(), Cast<USceneComponent>(Char->GetMesh()));

	TestEqual(TEXT("One GroomComponent created"), Wardrobe->GetGroomComponents().Num(), 1);
	UGroomComponent* GroomComp = Wardrobe->GetGroomComponents()[0].Get();
	TestNotNull(TEXT("GroomComponent valid"), GroomComp);
	TestTrue(TEXT("GroomComponent cards forced"), GroomComp->bUseCards);
	TestEqual(TEXT("GroomComponent attached to FaceMeshComponent"), GroomComp->GetAttachParent(), Cast<USceneComponent>(FaceComp));
	TestTrue(TEXT("GroomComponent simulation override enabled"), GroomComp->SimulationSettings.bOverrideSettings);
	TestFalse(TEXT("GroomComponent simulation disabled"), GroomComp->SimulationSettings.SolverSettings.bEnableSimulation);
	const bool bHasFacePrereq = GroomComp->PrimaryComponentTick.GetPrerequisites().ContainsByPredicate(
		[FaceComp](const FTickPrerequisite& P) { return P.PrerequisiteObject.Get() == FaceComp; });
	TestTrue(TEXT("GroomComponent ticks after FaceMeshComponent"), bHasFacePrereq);

	TestEqual(TEXT("One OutfitMeshComponent created"), Wardrobe->GetOutfitMeshComponents().Num(), 1);
	USkeletalMeshComponent* OutfitComp = Wardrobe->GetOutfitMeshComponents()[0].Get();
	TestNotNull(TEXT("OutfitMeshComponent valid"), OutfitComp);
	TestEqual(TEXT("OutfitMeshComponent mesh assigned"), OutfitComp->GetSkeletalMeshAsset(), OutfitMesh);
	TestEqual(TEXT("OutfitMeshComponent follows leader pose"), OutfitComp->LeaderPoseComponent.Get(), Cast<USkinnedMeshComponent>(Char->GetMesh()));

	Wardrobe->SetBodyHidden(true, true);
	TestTrue(TEXT("FaceMeshComponent hidden in first-person"), FaceComp->bHiddenInGame != 0);
	TestTrue(TEXT("GroomComponent hidden in first-person"), GroomComp->bHiddenInGame != 0);
	TestTrue(TEXT("OutfitMeshComponent hidden in first-person"), OutfitComp->bHiddenInGame != 0);

	Wardrobe->SetBodyHidden(false, true);
	TestFalse(TEXT("FaceMeshComponent restored in third-person"), FaceComp->bHiddenInGame != 0);
	TestFalse(TEXT("GroomComponent restored in third-person"), GroomComp->bHiddenInGame != 0);
	TestFalse(TEXT("OutfitMeshComponent restored in third-person"), OutfitComp->bHiddenInGame != 0);

	UAshfallClothingItemData* MismatchedItem = AshfallWardrobeRuntimeTestHelpers::MakeClothingItem(TEXT("LegacyItem"), EAshfallClothingSlot::TorsoOuter, 0);
	MismatchedItem->Mesh = TSoftObjectPtr<USkeletalMesh>(LegacyMesh);
	TestFalse(TEXT("Mismatched legacy skeleton declined on MetaHuman leader"), Wardrobe->EquipItem(MismatchedItem, nullptr, false));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWardrobeFollowerRequiredBonesTest, "Ashfall.Wardrobe.FollowerRequiredBones", AshfallTests::Flags)
bool FAshfallWardrobeFollowerRequiredBonesTest::RunTest(const FString& Parameters)
{
	const FString BodyPkg = TEXT("/Game/Ashfall/MetaHumans/Assembled/MHC_Pilot_Female/Body/SKM_MHC_Pilot_Female_BodyMesh");
	const FString OutfitPkg = TEXT("/Game/Ashfall/MetaHumans/Assembled/MHC_Pilot_Female/Clothing/MHC_Pilot_Female_Outfits");
	if (!FPackageName::DoesPackageExist(BodyPkg) || !FPackageName::DoesPackageExist(OutfitPkg))
	{
		AddInfo(TEXT("Skipping FollowerRequiredBones test: MHC_Pilot_Female assets not present."));
		return true;
	}

	USkeletalMesh* BodyMesh = LoadObject<USkeletalMesh>(nullptr, *(BodyPkg + TEXT(".SKM_MHC_Pilot_Female_BodyMesh")));
	USkeletalMesh* OutfitMesh = LoadObject<USkeletalMesh>(nullptr, *(OutfitPkg + TEXT(".MHC_Pilot_Female_Outfits")));
	if (!TestNotNull(TEXT("MHC_Pilot_Female_BodyMesh loaded"), BodyMesh)
		|| !TestNotNull(TEXT("MHC_Pilot_Female_Outfits loaded"), OutfitMesh))
	{
		return false;
	}

	ACharacter* Char = NewObject<ACharacter>(GetTransientPackage());
	USkeletalMeshComponent* Leader = Char->GetMesh();
	UAshfallWardrobeComponent* Wardrobe = NewObject<UAshfallWardrobeComponent>(Char, TEXT("Wardrobe"));
	Wardrobe->SetLeaderMesh(Leader);

	const FString Json = FString::Printf(TEXT(R"JSON({
		"presetId": "mh_follower_bones_test",
		"baseBodyMesh": "%s",
		"outfitMeshes": [ "%s" ]
	})JSON"), *BodyMesh->GetPathName(), *OutfitMesh->GetPathName());

	TestTrue(TEXT("ApplyModularConfigJsonString succeeded"), Wardrobe->ApplyModularConfigJsonString(Json, true));
	TestEqual(TEXT("One OutfitMeshComponent created"), Wardrobe->GetOutfitMeshComponents().Num(), 1);
	if (Wardrobe->GetOutfitMeshComponents().Num() < 1)
	{
		return false;
	}

	USkeletalMeshComponent* OutfitComp = Wardrobe->GetOutfitMeshComponents()[0].Get();
	TestTrue(TEXT("OutfitMeshComponent is UAshfallWardrobeFollowerMeshComponent"),
		OutfitComp && OutfitComp->IsA<UAshfallWardrobeFollowerMeshComponent>());

	Leader->RecalcRequiredBones(1);

	const FReferenceSkeleton& RefSkel = BodyMesh->GetRefSkeleton();
	const TCHAR* FollowerWristBones[] = { TEXT("wrist_outer_l"), TEXT("wrist_inner_l"), TEXT("pinky_metacarpal_slide_l") };
	for (const TCHAR* BoneName : FollowerWristBones)
	{
		const int32 BoneIdx = RefSkel.FindBoneIndex(FName(BoneName));
		TestTrue(FString::Printf(TEXT("RefSkeleton contains %s"), BoneName), BoneIdx != INDEX_NONE);
		TestTrue(FString::Printf(TEXT("Leader LOD1 RequiredBones includes follower bone %s"), BoneName),
			BoneIdx != INDEX_NONE && Leader->RequiredBones.Contains(static_cast<FBoneIndexType>(BoneIdx)));
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWardrobeClearsStaleOverrideMaterialsTest, "Ashfall.Wardrobe.ClearsStaleLeaderOverrideMaterials", AshfallTests::Flags)
bool FAshfallWardrobeClearsStaleOverrideMaterialsTest::RunTest(const FString& Parameters)
{
	const FString MalePkg = TEXT("/Game/Ashfall/MetaHumans/Assembled/MHC_Pilot_Male/Body/SKM_MHC_Pilot_Male_BodyMesh");
	const FString FemalePkg = TEXT("/Game/Ashfall/MetaHumans/Assembled/MHC_Pilot_Female/Body/SKM_MHC_Pilot_Female_BodyMesh");
	if (!FPackageName::DoesPackageExist(MalePkg) || !FPackageName::DoesPackageExist(FemalePkg))
	{
		AddInfo(TEXT("Skipping ClearsStaleLeaderOverrideMaterials test: MetaHuman pilot meshes not present."));
		return true;
	}

	USkeletalMesh* MaleMesh = LoadObject<USkeletalMesh>(nullptr, *(MalePkg + TEXT(".SKM_MHC_Pilot_Male_BodyMesh")));
	USkeletalMesh* FemaleMesh = LoadObject<USkeletalMesh>(nullptr, *(FemalePkg + TEXT(".SKM_MHC_Pilot_Female_BodyMesh")));
	if (!TestNotNull(TEXT("MHC_Pilot_Male_BodyMesh loaded"), MaleMesh)
		|| !TestNotNull(TEXT("MHC_Pilot_Female_BodyMesh loaded"), FemaleMesh))
	{
		return false;
	}

	ACharacter* Char = NewObject<ACharacter>(GetTransientPackage());
	USkeletalMeshComponent* Leader = Char->GetMesh();
	UAshfallWardrobeComponent* Wardrobe = NewObject<UAshfallWardrobeComponent>(Char, TEXT("Wardrobe"));

	Leader->SetSkeletalMeshAsset(MaleMesh);
	UMaterialInstanceDynamic* StaleMat = UMaterialInstanceDynamic::Create(UMaterial::GetDefaultMaterial(MD_Surface), Char);
	TestNotNull(TEXT("Stale MID created"), StaleMat);
	Leader->SetMaterial(0, StaleMat);
	TestEqual(TEXT("Stale override installed before switch"), Leader->GetNumOverrideMaterials(), 1);

	Wardrobe->SetLeaderMesh(Leader);

	const FString Json = FString::Printf(TEXT(R"JSON({
		"presetId": "mh_clear_override_test",
		"baseBodyMesh": "%s"
	})JSON"), *FemaleMesh->GetPathName());

	TestTrue(TEXT("ApplyModularConfigJsonString succeeded"), Wardrobe->ApplyModularConfigJsonString(Json, true));
	TestEqual(TEXT("Leader mesh switched to FemaleMesh"), Leader->GetSkeletalMeshAsset(), FemaleMesh);
	TestEqual(TEXT("OverrideMaterials cleared on Leader mesh swap"), Leader->GetNumOverrideMaterials(), 0);
	TestTrue(TEXT("Slot 0 material is FemaleMesh default, not StaleMat"),
		FemaleMesh->GetMaterials().Num() > 0
		&& Leader->GetMaterial(0) == FemaleMesh->GetMaterials()[0].MaterialInterface
		&& Leader->GetMaterial(0) != StaleMat);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWardrobeOutfitMaterialSlotParamsTest, "Ashfall.Wardrobe.OutfitMaterialSlotParams", AshfallTests::Flags)
bool FAshfallWardrobeOutfitMaterialSlotParamsTest::RunTest(const FString& Parameters)
{
	const FString BodyPkg = TEXT("/Game/Ashfall/MetaHumans/Assembled/MHC_Pilot_Female/Body/SKM_MHC_Pilot_Female_BodyMesh");
	const FString OutfitPkg = TEXT("/Game/Ashfall/MetaHumans/Assembled/MHC_Pilot_Female/Clothing/MHC_Pilot_Female_Outfits");
	if (!FPackageName::DoesPackageExist(BodyPkg) || !FPackageName::DoesPackageExist(OutfitPkg))
	{
		AddInfo(TEXT("Skipping OutfitMaterialSlotParams test: MHC_Pilot_Female assets not present."));
		return true;
	}

	USkeletalMesh* BodyMesh = LoadObject<USkeletalMesh>(nullptr, *(BodyPkg + TEXT(".SKM_MHC_Pilot_Female_BodyMesh")));
	USkeletalMesh* OutfitMesh = LoadObject<USkeletalMesh>(nullptr, *(OutfitPkg + TEXT(".MHC_Pilot_Female_Outfits")));
	if (!TestNotNull(TEXT("MHC_Pilot_Female_BodyMesh loaded"), BodyMesh)
		|| !TestNotNull(TEXT("MHC_Pilot_Female_Outfits loaded"), OutfitMesh))
	{
		return false;
	}

	ACharacter* Char = NewObject<ACharacter>(GetTransientPackage());
	USkeletalMeshComponent* Leader = Char->GetMesh();
	UAshfallWardrobeComponent* Wardrobe = NewObject<UAshfallWardrobeComponent>(Char, TEXT("Wardrobe"));
	Wardrobe->SetLeaderMesh(Leader);

	const FString Json = FString::Printf(TEXT(R"JSON({
		"presetId": "mh_slot_params_test",
		"baseBodyMesh": "%s",
		"outfitMeshes": [
			{
				"mesh": "%s",
				"materialSlotParams": {
					"Jacket": { "Color1": [0.19, 0.085, 0.055, 1.0] },
					"Pants": { "Color1": [0.055, 0.06, 0.065, 1.0] }
				}
			}
		]
	})JSON"), *BodyMesh->GetPathName(), *OutfitMesh->GetPathName());

	TestTrue(TEXT("ApplyModularConfigJsonString succeeded"), Wardrobe->ApplyModularConfigJsonString(Json, true));
	if (Wardrobe->GetOutfitMeshComponents().Num() < 1)
	{
		AddError(TEXT("Expected OutfitMeshComponent created"));
		return false;
	}

	USkeletalMeshComponent* OutfitComp = Wardrobe->GetOutfitMeshComponents()[0].Get();
	const TArray<FName> SlotNames = OutfitComp->GetMaterialSlotNames();
	int32 JacketIdx = INDEX_NONE, PantsIdx = INDEX_NONE, ShoesIdx = INDEX_NONE;
	for (int32 i = 0; i < SlotNames.Num(); ++i)
	{
		const FString S = SlotNames[i].ToString();
		if (S.Contains(TEXT("Jacket"), ESearchCase::IgnoreCase)) { JacketIdx = i; }
		else if (S.Contains(TEXT("Pants"), ESearchCase::IgnoreCase)) { PantsIdx = i; }
		else if (S.Contains(TEXT("Shoes"), ESearchCase::IgnoreCase)) { ShoesIdx = i; }
	}
	TestTrue(TEXT("Found Jacket, Pants, Shoes slots"), JacketIdx != INDEX_NONE && PantsIdx != INDEX_NONE && ShoesIdx != INDEX_NONE);

	UMaterialInstanceDynamic* JacketDyn = Cast<UMaterialInstanceDynamic>(OutfitComp->GetMaterial(JacketIdx));
	UMaterialInstanceDynamic* PantsDyn = Cast<UMaterialInstanceDynamic>(OutfitComp->GetMaterial(PantsIdx));
	UMaterialInstanceDynamic* ShoesDyn = Cast<UMaterialInstanceDynamic>(OutfitComp->GetMaterial(ShoesIdx));
	TestNotNull(TEXT("Jacket converted to MID"), JacketDyn);
	TestNotNull(TEXT("Pants converted to MID"), PantsDyn);
	TestNull(TEXT("Shoes left untouched (not MID)"), ShoesDyn);

	if (JacketDyn)
	{
		FLinearColor Col = FLinearColor::Black;
		TestTrue(TEXT("Jacket has Color1 vector param"), JacketDyn->GetVectorParameterValue(FMaterialParameterInfo(TEXT("Color1")), Col));
		TestTrue(TEXT("Jacket Color1 matches"), Col.Equals(FLinearColor(0.19f, 0.085f, 0.055f, 1.0f), 1e-4f));
	}
	if (PantsDyn)
	{
		FLinearColor Col = FLinearColor::Black;
		TestTrue(TEXT("Pants has Color1 vector param"), PantsDyn->GetVectorParameterValue(FMaterialParameterInfo(TEXT("Color1")), Col));
		TestTrue(TEXT("Pants Color1 matches"), Col.Equals(FLinearColor(0.055f, 0.06f, 0.065f, 1.0f), 1e-4f));
	}

	return true;
}

#endif
