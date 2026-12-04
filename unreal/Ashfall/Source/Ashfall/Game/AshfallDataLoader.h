// Reads port/data JSON (copied by the importer to Content/Ashfall/Data/Json) into the game data structs.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallGameTypes.h"

struct ASHFALL_API FAshfallDataLoader
{
	/** FPaths::ProjectContentDir() / "Ashfall/Data/Json" (staged as non-UFS, contract section 5). */
	static FString JsonDirectory();

	static bool ParseCatalog(const FString& JsonText, FAshfallCityCatalog& OutCatalog, FString& OutError);
	static bool ParseNpcDefinition(const FString& JsonText, FAshfallNpcDefinition& OutDefinition, FString& OutError);

	static bool LoadCatalogFile(const FString& Path, FAshfallCityCatalog& OutCatalog, FString& OutError);
	static bool LoadNpcDefinitionFile(const FString& Path, FAshfallNpcDefinition& OutDefinition, FString& OutError);
	/** Every npc_*.json in Directory, keyed by definition id. Files that fail to parse are reported in OutErrors. */
	static TMap<FName, FAshfallNpcDefinition> LoadAllNpcDefinitions(const FString& Directory, TArray<FString>& OutErrors);

	/**
	 * Contract audio rule: strip everything up to and including "Assets/AthenHill/Audio/", drop the extension, replace each
	 * character outside [A-Za-z0-9_/] with '_', prefix /Game/Ashfall/Ported/Audio/. Returns a null path for an empty or
	 * unmatched source (anything not under Assets/AthenHill/Audio/).
	 */
	static FSoftObjectPath AudioAssetPath(const FString& UnityAssetPath);
};
