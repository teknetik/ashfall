// Exported Outer Berms world interactables data: port/export/interact/berms_world.json
// (staged at Content/Ashfall/Data/Json/Interact/berms_world.json). Unity space throughout.
#pragma once

#include "CoreMinimal.h"
#include "Interact/AshfallInteractData.h"

struct ASHFALL_API FAshfallFieldSlateEntry
{
	FString Id, Title, Author, LocationHint, Body, CipherCode, CipherTargetCacheId;
	int32 Band = 1;
	bool HasCipher() const { return !CipherCode.IsEmpty(); }
	FString Flag() const { return Id.IsEmpty() ? FString() : TEXT("slate:") + Id; }
	FString CipherFlag() const { return CipherCode.IsEmpty() ? FString() : TEXT("cipher:") + CipherCode; }
};

struct ASHFALL_API FAshfallFieldSlateCatalog
{
	static const TArray<FAshfallFieldSlateEntry>& All();
	static const FAshfallFieldSlateEntry* Find(const FString& Id);
	static FString ArchiveFootnote(const FString& Id, bool bHasConflict, bool bHasListening);
};

struct ASHFALL_API FAshfallBermsSlateDef
{
	FString Path, SlateId, Prompt, UnreadPrompt, ReadPrompt;
	float Range = 2.4f;
	bool bActive = true;
	FAshfallInteractPose Pose;
};

struct ASHFALL_API FAshfallBermsCairnDef
{
	FString Path, CairnId, DisplayName, Prompt, ReadyPrompt, SurveyedPrompt;
	float SurveyRadius = 140.f, Range = 2.4f;
	bool bActive = true;
	FAshfallInteractPose Pose;
};

struct ASHFALL_API FAshfallBermsLockedCacheDef
{
	FString Path, CacheId, DisplayName, LootTableId, RequiredItemId, RequiredCipherCode, Prompt;
	int32 LockType = 0; // 0 = Padlock, 1 = JunctionBox, 2 = CipherCrate
	int32 RequiredItemCount = 1;
	float PadlockHealth = 20.f, Range = 2.4f;
	bool bActive = true;
	FAshfallInteractPose Pose;
};

struct ASHFALL_API FAshfallBermsFreightPointDef
{
	FString Path, TargetLabel, Prompt;
	int32 Action = 0; // 0 Page..9 Lane
	float Range = 2.4f;
	bool bActive = true;
	FAshfallInteractPose Pose;
};

struct ASHFALL_API FAshfallBermsNoticeDef
{
	FString Kind, ZoneId, Path, Speaker, Message, Prompt;
	float Range = 2.4f;
	bool bActive = true;
	FAshfallInteractPose Pose;
};

struct ASHFALL_API FAshfallBermsWardenDef
{
	int32 Index = 0;
	FString Name, Path, Prompt;
	float Range = 3.f;
	FAshfallInteractPose Pose;
};

struct ASHFALL_API FAshfallBermsRescueDef
{
	bool bPresent = false, bActive = true;
	FString Path, AttackersPath, Wave2AttackersPath;
	TArray<FString> RequiredOrders;
	int32 RewardCredits = 40, RewardRounds = 24, Wave2BonusXp = 40;
	FAshfallInteractPoint DistressPost, FallenRifle;
	TArray<FAshfallBermsWardenDef> Wardens;
};

struct ASHFALL_API FAshfallBermsWorldData
{
	bool bLoaded = false;
	FString Error;
	TArray<FAshfallBermsSlateDef> Slates;
	TArray<FAshfallBermsCairnDef> Cairns;
	TArray<FAshfallBermsLockedCacheDef> LockedCaches;
	TArray<FAshfallBermsFreightPointDef> FreightPoints;
	TArray<FAshfallBermsNoticeDef> Notices;
	FAshfallBermsRescueDef WardenRescue;

	static FString DefaultPath();
	bool LoadFile(const FString& Path);
	bool LoadString(const FString& Json);
	static const FAshfallBermsWorldData& Get();
};
