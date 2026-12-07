#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Characters/AshfallWardrobeComponent.h"
#include "Characters/AshfallWardrobeData.h"
#include "Characters/AshfallWardrobeTypes.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Character.h"
#include "UObject/Package.h"

namespace AshfallWardrobeTests
{
	inline UAshfallClothingItemData* MakeItem(
		const TCHAR* Id,
		EAshfallClothingSlot Slot,
		int32 MaskBits,
		const FLinearColor& DefaultTint = FLinearColor::White,
		float DefaultWear = 0.25f,
		const TCHAR* LinkedEquipId = TEXT(""))
	{
		UAshfallClothingItemData* Item = NewObject<UAshfallClothingItemData>(GetTransientPackage());
		Item->ItemId = FName(Id);
		Item->DisplayName = FText::FromString(Id);
		Item->Slot = Slot;
		Item->BodyMaskBits = MaskBits;
		Item->DefaultStyle.bOverridePrimaryTint = true;
		Item->DefaultStyle.PrimaryTint = DefaultTint;
		Item->DefaultStyle.WearAmount = DefaultWear;
		if (LinkedEquipId && FCString::Strlen(LinkedEquipId) > 0)
		{
			Item->LinkedEquipmentId = FName(LinkedEquipId);
		}
		return Item;
	}

	inline ACharacter* MakeTestCharacterWithWardrobe(UAshfallWardrobeComponent*& OutWardrobe)
	{
		ACharacter* Char = NewObject<ACharacter>(GetTransientPackage());
		OutWardrobe = NewObject<UAshfallWardrobeComponent>(Char, TEXT("Wardrobe"));
		return Char;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWardrobeBodyMaskTest, "Ashfall.Wardrobe.BodyMaskBitwiseCombination", AshfallTests::Flags)
bool FAshfallWardrobeBodyMaskTest::RunTest(const FString& Parameters)
{
	UAshfallWardrobeComponent* Wardrobe = nullptr;
	AshfallWardrobeTests::MakeTestCharacterWithWardrobe(Wardrobe);

	const int32 JacketMask = static_cast<int32>(
		EAshfallBodyMaskZone::Torso |
		EAshfallBodyMaskZone::UpperArms |
		EAshfallBodyMaskZone::Forearms);
	const int32 PantsMask = static_cast<int32>(
		EAshfallBodyMaskZone::Pelvis |
		EAshfallBodyMaskZone::Legs);
	const int32 BootsMask = static_cast<int32>(EAshfallBodyMaskZone::Feet);

	UAshfallClothingItemData* Jacket = AshfallWardrobeTests::MakeItem(TEXT("ward_jacket"), EAshfallClothingSlot::TorsoOuter, JacketMask);
	UAshfallClothingItemData* Pants = AshfallWardrobeTests::MakeItem(TEXT("ward_pants"), EAshfallClothingSlot::Legs, PantsMask);
	UAshfallClothingItemData* Boots = AshfallWardrobeTests::MakeItem(TEXT("ward_boots"), EAshfallClothingSlot::Footwear, BootsMask);

	TestTrue(TEXT("equip jacket"), Wardrobe->EquipItem(Jacket));
	TestTrue(TEXT("equip pants"), Wardrobe->EquipItem(Pants));
	TestTrue(TEXT("equip boots"), Wardrobe->EquipItem(Boots));

	const int32 Combined = Wardrobe->GetActiveBodyMask();
	TestEqual(TEXT("combined mask bits"), Combined, JacketMask | PantsMask | BootsMask);
	TestTrue(TEXT("torso masked"), FAshfallWardrobeMaskHelper::IsZoneMasked(Combined, EAshfallBodyMaskZone::Torso));
	TestTrue(TEXT("legs masked"), FAshfallWardrobeMaskHelper::IsZoneMasked(Combined, EAshfallBodyMaskZone::Legs));
	TestTrue(TEXT("feet masked"), FAshfallWardrobeMaskHelper::IsZoneMasked(Combined, EAshfallBodyMaskZone::Feet));
	TestFalse(TEXT("head remains unmasked"), FAshfallWardrobeMaskHelper::IsZoneMasked(Combined, EAshfallBodyMaskZone::Head));
	TestFalse(TEXT("hands remain unmasked"), FAshfallWardrobeMaskHelper::IsZoneMasked(Combined, EAshfallBodyMaskZone::Hands));

	TestTrue(TEXT("unequip boots"), Wardrobe->UnequipSlot(EAshfallClothingSlot::Footwear));
	TestFalse(TEXT("feet unmasked after removing boots"), FAshfallWardrobeMaskHelper::IsZoneMasked(Wardrobe->GetActiveBodyMask(), EAshfallBodyMaskZone::Feet));
	TestEqual(TEXT("2 slots remain"), Wardrobe->GetEquippedSlotCount(), 2);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWardrobeLeaderPoseTest, "Ashfall.Wardrobe.EquipAndLeaderPose", AshfallTests::Flags)
bool FAshfallWardrobeLeaderPoseTest::RunTest(const FString& Parameters)
{
	UAshfallWardrobeComponent* Wardrobe = nullptr;
	ACharacter* Char = AshfallWardrobeTests::MakeTestCharacterWithWardrobe(Wardrobe);
	USkeletalMeshComponent* Leader = Char->GetMesh();
	TestNotNull(TEXT("character leader mesh"), Leader);

	UAshfallClothingItemData* CoatA = AshfallWardrobeTests::MakeItem(TEXT("coat_a"), EAshfallClothingSlot::TorsoOuter, static_cast<int32>(EAshfallBodyMaskZone::Torso));
	UAshfallClothingItemData* CoatB = AshfallWardrobeTests::MakeItem(TEXT("coat_b"), EAshfallClothingSlot::TorsoOuter, static_cast<int32>(EAshfallBodyMaskZone::Torso | EAshfallBodyMaskZone::UpperArms));

	TestTrue(TEXT("equip coat A"), Wardrobe->EquipItem(CoatA));
	USkeletalMeshComponent* SlotComp = Wardrobe->GetSlotComponent(EAshfallClothingSlot::TorsoOuter);
	TestNotNull(TEXT("slot component created"), SlotComp);
	TestEqual(TEXT("leader pose points to character mesh"), SlotComp->LeaderPoseComponent.Get(), Cast<USkinnedMeshComponent>(Leader));

	// Re-equipping same slot reuses component and swaps item cleanly.
	TestTrue(TEXT("equip coat B"), Wardrobe->EquipItem(CoatB));
	TestEqual(TEXT("slot component reused"), Wardrobe->GetSlotComponent(EAshfallClothingSlot::TorsoOuter), SlotComp);
	TestEqual(TEXT("equipped item updated to CoatB"), Wardrobe->GetEquippedItem(EAshfallClothingSlot::TorsoOuter), const_cast<const UAshfallClothingItemData*>(CoatB));
	TestTrue(TEXT("upper arms now masked"), FAshfallWardrobeMaskHelper::IsZoneMasked(Wardrobe->GetActiveBodyMask(), EAshfallBodyMaskZone::UpperArms));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWardrobePresetStyleTest, "Ashfall.Wardrobe.PresetApplicationAndStyleOverride", AshfallTests::Flags)
bool FAshfallWardrobePresetStyleTest::RunTest(const FString& Parameters)
{
	UAshfallWardrobeComponent* Wardrobe = nullptr;
	AshfallWardrobeTests::MakeTestCharacterWithWardrobe(Wardrobe);

	const FLinearColor DefaultOlive(0.25f, 0.32f, 0.18f, 1.0f);
	const FLinearColor OverrideRust(0.55f, 0.22f, 0.12f, 1.0f);

	UAshfallClothingItemData* Vest = AshfallWardrobeTests::MakeItem(
		TEXT("colonist_vest"),
		EAshfallClothingSlot::TorsoOuter,
		static_cast<int32>(EAshfallBodyMaskZone::Torso),
		DefaultOlive,
		0.30f);

	UAshfallOutfitPresetData* Preset = NewObject<UAshfallOutfitPresetData>(GetTransientPackage());
	Preset->PresetId = TEXT("preset_colonist_pilot");
	Preset->Archetype = EAshfallBodyArchetype::AdultMale;
	Preset->Slots.Add(EAshfallClothingSlot::TorsoOuter, Vest);

	FAshfallGarmentStyleOverride OverrideStyle;
	OverrideStyle.bOverridePrimaryTint = true;
	OverrideStyle.PrimaryTint = OverrideRust;
	OverrideStyle.WearAmount = 0.75f;
	OverrideStyle.DustAmount = 0.60f;
	Preset->SlotStyleOverrides.Add(EAshfallClothingSlot::TorsoOuter, OverrideStyle);

	TestTrue(TEXT("apply preset"), Wardrobe->ApplyOutfitPreset(Preset, false));
	TestEqual(TEXT("active preset id"), Wardrobe->GetActivePresetId(), FName(TEXT("preset_colonist_pilot")));
	TestEqual(TEXT("equipped slot count"), Wardrobe->GetEquippedSlotCount(), 1);

	const FAshfallGarmentStyleOverride Resolved = Wardrobe->GetResolvedStyle(EAshfallClothingSlot::TorsoOuter);
	TestTrue(TEXT("primary tint overridden"), Resolved.bOverridePrimaryTint);
	TestTrue(TEXT("resolved tint matches override"), Resolved.PrimaryTint.Equals(OverrideRust, 1e-4f));
	TestEqual(TEXT("resolved wear"), Resolved.WearAmount, 0.75f, 1e-4f);
	TestEqual(TEXT("resolved dust"), Resolved.DustAmount, 0.60f, 1e-4f);

	Wardrobe->ClearAllSlots();
	TestEqual(TEXT("clear all slots empties count"), Wardrobe->GetEquippedSlotCount(), 0);
	TestEqual(TEXT("clear all slots resets mask"), Wardrobe->GetActiveBodyMask(), 0);
	TestTrue(TEXT("clear all slots resets preset id"), Wardrobe->GetActivePresetId().IsNone());

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWardrobeFirstPersonHideTest, "Ashfall.Wardrobe.FirstPersonBodyHiddenPropagation", AshfallTests::Flags)
bool FAshfallWardrobeFirstPersonHideTest::RunTest(const FString& Parameters)
{
	UAshfallWardrobeComponent* Wardrobe = nullptr;
	AshfallWardrobeTests::MakeTestCharacterWithWardrobe(Wardrobe);

	UAshfallClothingItemData* Shirt = AshfallWardrobeTests::MakeItem(TEXT("shirt"), EAshfallClothingSlot::TorsoInner, static_cast<int32>(EAshfallBodyMaskZone::Torso));
	UAshfallClothingItemData* Gloves = AshfallWardrobeTests::MakeItem(TEXT("gloves"), EAshfallClothingSlot::Gloves, static_cast<int32>(EAshfallBodyMaskZone::Hands));

	TestTrue(TEXT("equip shirt"), Wardrobe->EquipItem(Shirt));
	USkeletalMeshComponent* ShirtComp = Wardrobe->GetSlotComponent(EAshfallClothingSlot::TorsoInner);
	TestNotNull(TEXT("shirt component"), ShirtComp);
	TestFalse(TEXT("shirt visible in third person"), ShirtComp->bHiddenInGame != 0);

	// Enter first person -> hides existing slots and remembers state for newly equipped slots.
	Wardrobe->SetBodyHidden(true, true);
	TestTrue(TEXT("wardrobe reports body hidden"), Wardrobe->IsBodyHidden());
	TestTrue(TEXT("shirt hidden in first person"), ShirtComp->bHiddenInGame != 0);
	TestTrue(TEXT("shirt casts hidden shadow"), ShirtComp->bCastHiddenShadow != 0);

	TestTrue(TEXT("equip gloves while hidden"), Wardrobe->EquipItem(Gloves));
	USkeletalMeshComponent* GlovesComp = Wardrobe->GetSlotComponent(EAshfallClothingSlot::Gloves);
	TestNotNull(TEXT("gloves component"), GlovesComp);
	TestTrue(TEXT("newly equipped gloves inherit hidden state"), GlovesComp->bHiddenInGame != 0);

	// Exit first person -> both slots visible again.
	Wardrobe->SetBodyHidden(false, true);
	TestFalse(TEXT("shirt visible after exit"), ShirtComp->bHiddenInGame != 0);
	TestFalse(TEXT("gloves visible after exit"), GlovesComp->bHiddenInGame != 0);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWardrobeDataAssetTest, "Ashfall.Wardrobe.DataAssetPrimaryIdAndEquipmentBridge", AshfallTests::Flags)
bool FAshfallWardrobeDataAssetTest::RunTest(const FString& Parameters)
{
	UAshfallClothingItemData* Item = AshfallWardrobeTests::MakeItem(
		TEXT("armour_vest_olive"),
		EAshfallClothingSlot::TorsoOuter,
		static_cast<int32>(EAshfallBodyMaskZone::Torso),
		FLinearColor::Green,
		0.4f,
		TEXT("field_vest_mk1"));

	const FPrimaryAssetId Id = Item->GetPrimaryAssetId();
	TestEqual(TEXT("primary asset type"), Id.PrimaryAssetType, FPrimaryAssetType(TEXT("AshfallClothingItem")));
	TestEqual(TEXT("primary asset name"), Id.PrimaryAssetName, FName(TEXT("armour_vest_olive")));
	TestEqual(TEXT("linked equipment id"), Item->LinkedEquipmentId, FName(TEXT("field_vest_mk1")));
	TestEqual(TEXT("slot component naming"), FAshfallWardrobeMaskHelper::GetSlotComponentName(EAshfallClothingSlot::BackGear), FName(TEXT("Wardrobe_BackGear")));
	TestEqual(TEXT("body material slot naming"), FAshfallWardrobeMaskHelper::GetBodyMaterialSlotName(EAshfallBodyMaskZone::Feet), FName(TEXT("MAT_Body_Feet")));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWardrobeChaosClothToggleTest, "Ashfall.Wardrobe.ChaosClothConfigToggle", AshfallTests::Flags)
bool FAshfallWardrobeChaosClothToggleTest::RunTest(const FString& Parameters)
{
	UAshfallWardrobeComponent* Wardrobe = nullptr;
	AshfallWardrobeTests::MakeTestCharacterWithWardrobe(Wardrobe);

	// 1. Enabled via modular config JSON ("chaosCloth": true)
	const FString EnabledJson = TEXT(R"({
		"preset": "test_hero_cloth",
		"chaosCloth": true,
		"clothMaxDistanceScale": 0.85,
		"outfitMeshes": ["/Game/Ashfall/NonExistent/TestOutfit.TestOutfit"]
	})");
	TestTrue(TEXT("apply enabled cloth config"), Wardrobe->ApplyModularConfigJsonString(EnabledJson, false));
	TestTrue(TEXT("wardrobe reports chaos cloth enabled"), Wardrobe->IsChaosClothEnabled());
	TestEqual(TEXT("one outfit component spawned"), Wardrobe->GetOutfitMeshComponents().Num(), 1);

	USkeletalMeshComponent* EnabledComp = Wardrobe->GetOutfitMeshComponents()[0].Get();
	TestNotNull(TEXT("enabled outfit comp"), EnabledComp);
	TestTrue(TEXT("cloth actors allowed when chaosCloth=true"), EnabledComp->GetAllowClothActors() != 0);
	TestFalse(TEXT("cloth simulation enabled when chaosCloth=true"), EnabledComp->bDisableClothSimulation != 0);

	// First-person body hide suspends/resumes cloth simulation cleanly
	Wardrobe->SetBodyHidden(true, true);
	TestTrue(TEXT("cloth suspended when body hidden"), EnabledComp->IsClothingSimulationSuspended());
	Wardrobe->SetBodyHidden(false, true);
	TestFalse(TEXT("cloth resumed when body visible"), EnabledComp->IsClothingSimulationSuspended());

	// 2. Disabled via modular config JSON (omitted / false)
	const FString DisabledJson = TEXT(R"({
		"preset": "test_crowd_no_cloth",
		"outfitMeshes": ["/Game/Ashfall/NonExistent/TestOutfit.TestOutfit"]
	})");
	TestTrue(TEXT("apply disabled cloth config"), Wardrobe->ApplyModularConfigJsonString(DisabledJson, false));
	TestFalse(TEXT("wardrobe reports chaos cloth disabled"), Wardrobe->IsChaosClothEnabled());
	TestEqual(TEXT("one outfit component spawned for disabled"), Wardrobe->GetOutfitMeshComponents().Num(), 1);

	USkeletalMeshComponent* DisabledComp = Wardrobe->GetOutfitMeshComponents()[0].Get();
	TestNotNull(TEXT("disabled outfit comp"), DisabledComp);
	TestFalse(TEXT("cloth actors disallowed when chaosCloth omitted"), DisabledComp->GetAllowClothActors() != 0);
	TestTrue(TEXT("cloth simulation disabled when chaosCloth omitted"), DisabledComp->bDisableClothSimulation != 0);

	return true;
}

#endif
