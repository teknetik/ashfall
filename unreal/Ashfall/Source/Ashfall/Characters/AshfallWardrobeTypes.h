#pragma once

#include "CoreMinimal.h"
#include "AshfallWardrobeTypes.generated.h"

/** Modular garment slots supported across the player and Ward NPCs. */
UENUM(BlueprintType)
enum class EAshfallClothingSlot : uint8
{
	Hair,
	FacialHair,
	Headwear,
	TorsoInner,
	TorsoOuter,
	Legs,
	Footwear,
	Gloves,
	BackGear,
	BeltAccessory
};

/**
 * Anatomical body-zone bitmask used to hide covered base-body skin sections
 * (both via ShowMaterialSection and M_AshfallSkin scalar parameters).
 * Kept to 8 flags to satisfy UHT uint8 UENUM(BlueprintType) constraints.
 */
UENUM(BlueprintType, meta = (Bitflags, UseEnumValuesAsMaskValuesInEditor = "true"))
enum class EAshfallBodyMaskZone : uint8
{
	None = 0 UMETA(Hidden),
	Head = 1 << 0,
	Torso = 1 << 1,
	UpperArms = 1 << 2,
	Forearms = 1 << 3,
	Hands = 1 << 4,
	Pelvis = 1 << 5,
	Legs = 1 << 6,
	Feet = 1 << 7
};
ENUM_CLASS_FLAGS(EAshfallBodyMaskZone);

/** Canonical base mannequin body archetypes. */
UENUM(BlueprintType)
enum class EAshfallBodyArchetype : uint8
{
	AdultMale,
	AdultFemale,
	Child
};

/** Per-garment color, wear, dust, and roughness tuning for M_AshfallClothing. */
USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallGarmentStyleOverride
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Wardrobe")
	bool bOverridePrimaryTint = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Wardrobe")
	FLinearColor PrimaryTint = FLinearColor::White;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Wardrobe")
	bool bOverrideSecondaryTint = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Wardrobe")
	FLinearColor SecondaryTint = FLinearColor::White;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Wardrobe", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float WearAmount = 0.25f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Wardrobe", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float DustAmount = 0.20f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Wardrobe", meta = (ClampMin = "-0.5", ClampMax = "0.5"))
	float RoughnessBias = 0.0f;

	static FAshfallGarmentStyleOverride Resolve(const FAshfallGarmentStyleOverride& Base, const FAshfallGarmentStyleOverride& Override)
	{
		FAshfallGarmentStyleOverride Result = Base;
		if (Override.bOverridePrimaryTint)
		{
			Result.bOverridePrimaryTint = true;
			Result.PrimaryTint = Override.PrimaryTint;
		}
		if (Override.bOverrideSecondaryTint)
		{
			Result.bOverrideSecondaryTint = true;
			Result.SecondaryTint = Override.SecondaryTint;
		}
		Result.WearAmount = FMath::Clamp(Override.WearAmount, 0.0f, 1.0f);
		Result.DustAmount = FMath::Clamp(Override.DustAmount, 0.0f, 1.0f);
		Result.RoughnessBias = FMath::Clamp(Override.RoughnessBias, -0.5f, 0.5f);
		return Result;
	}
};

/** Morph target weight entry on a base mannequin mesh. */
USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallBodyMorphEntry
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Wardrobe")
	FName MorphTargetName = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|Wardrobe", meta = (ClampMin = "-1.0", ClampMax = "2.0"))
	float Weight = 0.0f;
};

/** Shared naming and bitmask helpers for modular wardrobe slots and skin masking. */
struct ASHFALL_API FAshfallWardrobeMaskHelper
{
	static FName GetMaterialParamName(EAshfallBodyMaskZone Zone)
	{
		switch (Zone)
		{
		case EAshfallBodyMaskZone::Head:
			return TEXT("HideHead");
		case EAshfallBodyMaskZone::Torso:
			return TEXT("HideTorso");
		case EAshfallBodyMaskZone::UpperArms:
			return TEXT("HideUpperArms");
		case EAshfallBodyMaskZone::Forearms:
			return TEXT("HideForearms");
		case EAshfallBodyMaskZone::Hands:
			return TEXT("HideHands");
		case EAshfallBodyMaskZone::Pelvis:
			return TEXT("HidePelvis");
		case EAshfallBodyMaskZone::Legs:
			return TEXT("HideLegs");
		case EAshfallBodyMaskZone::Feet:
			return TEXT("HideFeet");
		default:
			return NAME_None;
		}
	}

	static FName GetBodyMaterialSlotName(EAshfallBodyMaskZone Zone)
	{
		switch (Zone)
		{
		case EAshfallBodyMaskZone::Head:
			return TEXT("MAT_Body_Head");
		case EAshfallBodyMaskZone::Torso:
		case EAshfallBodyMaskZone::Pelvis:
			return TEXT("MAT_Body_Torso");
		case EAshfallBodyMaskZone::UpperArms:
		case EAshfallBodyMaskZone::Forearms:
			return TEXT("MAT_Body_Arms");
		case EAshfallBodyMaskZone::Hands:
			return TEXT("MAT_Body_Hands");
		case EAshfallBodyMaskZone::Legs:
			return TEXT("MAT_Body_Legs");
		case EAshfallBodyMaskZone::Feet:
			return TEXT("MAT_Body_Feet");
		default:
			return NAME_None;
		}
	}

	static FName GetSlotComponentName(EAshfallClothingSlot Slot)
	{
		switch (Slot)
		{
		case EAshfallClothingSlot::Hair:
			return TEXT("Wardrobe_Hair");
		case EAshfallClothingSlot::FacialHair:
			return TEXT("Wardrobe_FacialHair");
		case EAshfallClothingSlot::Headwear:
			return TEXT("Wardrobe_Headwear");
		case EAshfallClothingSlot::TorsoInner:
			return TEXT("Wardrobe_TorsoInner");
		case EAshfallClothingSlot::TorsoOuter:
			return TEXT("Wardrobe_TorsoOuter");
		case EAshfallClothingSlot::Legs:
			return TEXT("Wardrobe_Legs");
		case EAshfallClothingSlot::Footwear:
			return TEXT("Wardrobe_Footwear");
		case EAshfallClothingSlot::Gloves:
			return TEXT("Wardrobe_Gloves");
		case EAshfallClothingSlot::BackGear:
			return TEXT("Wardrobe_BackGear");
		case EAshfallClothingSlot::BeltAccessory:
			return TEXT("Wardrobe_BeltAccessory");
		default:
			return TEXT("Wardrobe_Slot");
		}
	}

	static bool IsZoneMasked(int32 MaskBits, EAshfallBodyMaskZone Zone)
	{
		const int32 ZoneBit = static_cast<int32>(Zone);
		return ZoneBit != 0 && (MaskBits & ZoneBit) == ZoneBit;
	}

	/** Returns false for eyes/eyebrows/eyelashes/teeth so skin overrides and SkinTint never overwrite them. */
	static bool IsSkinMaterialSlot(FName SlotName)
	{
		return SlotName != TEXT("MAT_Body_Eyes")
			&& SlotName != TEXT("MAT_Body_Eyebrows")
			&& SlotName != TEXT("MAT_Body_Eyelashes")
			&& SlotName != TEXT("MAT_Body_Teeth");
	}

	static bool TryParseSlotName(const FString& InName, EAshfallClothingSlot& OutSlot)
	{
		if (InName.Equals(TEXT("Hair"), ESearchCase::IgnoreCase)) { OutSlot = EAshfallClothingSlot::Hair; return true; }
		if (InName.Equals(TEXT("FacialHair"), ESearchCase::IgnoreCase)) { OutSlot = EAshfallClothingSlot::FacialHair; return true; }
		if (InName.Equals(TEXT("Headwear"), ESearchCase::IgnoreCase)) { OutSlot = EAshfallClothingSlot::Headwear; return true; }
		if (InName.Equals(TEXT("TorsoInner"), ESearchCase::IgnoreCase)) { OutSlot = EAshfallClothingSlot::TorsoInner; return true; }
		if (InName.Equals(TEXT("TorsoOuter"), ESearchCase::IgnoreCase)) { OutSlot = EAshfallClothingSlot::TorsoOuter; return true; }
		if (InName.Equals(TEXT("Legs"), ESearchCase::IgnoreCase)) { OutSlot = EAshfallClothingSlot::Legs; return true; }
		if (InName.Equals(TEXT("Footwear"), ESearchCase::IgnoreCase)) { OutSlot = EAshfallClothingSlot::Footwear; return true; }
		if (InName.Equals(TEXT("Gloves"), ESearchCase::IgnoreCase)) { OutSlot = EAshfallClothingSlot::Gloves; return true; }
		if (InName.Equals(TEXT("BackGear"), ESearchCase::IgnoreCase)) { OutSlot = EAshfallClothingSlot::BackGear; return true; }
		if (InName.Equals(TEXT("BeltAccessory"), ESearchCase::IgnoreCase)) { OutSlot = EAshfallClothingSlot::BeltAccessory; return true; }
		return false;
	}

	static bool TryParseArchetype(const FString& InName, EAshfallBodyArchetype& OutArchetype)
	{
		if (InName.Equals(TEXT("AdultMale"), ESearchCase::IgnoreCase) || InName.Equals(TEXT("Male"), ESearchCase::IgnoreCase))
		{
			OutArchetype = EAshfallBodyArchetype::AdultMale;
			return true;
		}
		if (InName.Equals(TEXT("AdultFemale"), ESearchCase::IgnoreCase) || InName.Equals(TEXT("Female"), ESearchCase::IgnoreCase))
		{
			OutArchetype = EAshfallBodyArchetype::AdultFemale;
			return true;
		}
		if (InName.Equals(TEXT("Child"), ESearchCase::IgnoreCase))
		{
			OutArchetype = EAshfallBodyArchetype::Child;
			return true;
		}
		return false;
	}

	static FString GetDefaultBodyMeshPath(EAshfallBodyArchetype Archetype)
	{
		switch (Archetype)
		{
		case EAshfallBodyArchetype::AdultFemale:
			return TEXT("/Game/Ashfall/Characters/Bodies/SK_Body_Female.SK_Body_Female");
		case EAshfallBodyArchetype::Child:
			return TEXT("/Game/Ashfall/Characters/Bodies/SK_Body_Child.SK_Body_Child");
		case EAshfallBodyArchetype::AdultMale:
		default:
			return TEXT("/Game/Ashfall/Characters/Bodies/SK_Body_Male.SK_Body_Male");
		}
	}

	/** Normalizes bare package paths like /Game/Foo/Bar to /Game/Foo/Bar.Bar (or .Bar_C for Blueprint classes). */
	static FString NormalizeAssetPath(const FString& InPath, bool bBlueprintClass = false)
	{
		FString Trimmed = InPath;
		Trimmed.TrimStartAndEndInline();
		if (Trimmed.IsEmpty())
		{
			return FString();
		}
		int32 SlashIdx = INDEX_NONE;
		Trimmed.FindLastChar(TEXT('/'), SlashIdx);
		int32 DotIdx = INDEX_NONE;
		Trimmed.FindLastChar(TEXT('.'), DotIdx);
		if (DotIdx != INDEX_NONE && (SlashIdx == INDEX_NONE || DotIdx > SlashIdx))
		{
			if (bBlueprintClass && !Trimmed.EndsWith(TEXT("_C")))
			{
				return Trimmed + TEXT("_C");
			}
			return Trimmed;
		}
		const FString Leaf = SlashIdx != INDEX_NONE ? Trimmed.Mid(SlashIdx + 1) : Trimmed;
		if (Leaf.IsEmpty())
		{
			return Trimmed;
		}
		return bBlueprintClass
			? FString::Printf(TEXT("%s.%s_C"), *Trimmed, *Leaf)
			: FString::Printf(TEXT("%s.%s"), *Trimmed, *Leaf);
	}
};
