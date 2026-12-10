// The Lattice wrist device (Unity Scripts/LatticeCatalog.cs and LatticeModel.cs): installed modules and programs, capacity
// from the character's latticeCapacity stat, priority admission, story discoveries and the boot flag. Plain C++.
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Internationalization/LocKeyFuncs.h"

class FAshfallCharacterModel;
class FAshfallShopModel;

enum class EAshfallLatticeCapability : uint8
{
	None,
	Minimap,
	ThreatAnalysis,
	LegacySignal
};

enum class EAshfallLatticeModuleKind : uint8
{
	Module,
	Program
};

/** C# LatticeModule. Module ids are strings; the chip is an item id. */
struct ASHFALL_API FAshfallLatticeModule
{
	FString Id;
	FString Label;
	FString Description;
	FName ChipItemId;
	EAshfallLatticeModuleKind Kind = EAshfallLatticeModuleKind::Module;
	EAshfallLatticeCapability Capability = EAshfallLatticeCapability::None;
	int32 CapacityCost = 0;
	int32 Tier = 0;
	int32 Priority = 0;
	bool Starter = false;
	FString RequiredModule;
	FString RequiredDiscovery;
};

/** C# LatticeCatalog. JSON: {"modules":[{C# field names}]}; kind/capability as enum names or numbers (Unity YAML). */
struct ASHFALL_API FAshfallLatticeCatalog
{
	TArray<FAshfallLatticeModule> Modules;

	static bool FromJson(const TSharedPtr<FJsonObject>& Object, FAshfallLatticeCatalog& OutCatalog, FString& OutError);
	static bool LoadFile(const FString& Path, FAshfallLatticeCatalog& OutCatalog, FString& OutError);
};

/** C# LatticeState (save rows). */
struct ASHFALL_API FAshfallLatticeState
{
	bool BootSeen = false;
	TArray<FString> UnlockedModules;
	TArray<FString> ActiveModules;
	TArray<FString> LoadedPrograms;
	TArray<FString> ScannedIds;

	TSharedRef<FJsonObject> ToJson() const;
	static FAshfallLatticeState FromJson(const TSharedPtr<FJsonObject>& Object);
};

class ASHFALL_API FAshfallLatticeModel
{
public:
	static const TCHAR* EmpPulse;
	static const TCHAR* NanoOvercharge;
	static const TCHAR* FieldScan;
	static const TCHAR* NanoRepair;
	static const TCHAR* NanoAegis;
	static const TCHAR* NanoMend;
	static const TCHAR* NanoSnare;
	static const TCHAR* NanoHijack;
	static const TCHAR* ReconDrone;

	/** Capacity from Character's latticeCapacity; follows Character.Changed until destroyed. Character and Pack may be null. */
	FAshfallLatticeModel(FAshfallCharacterModel* InCharacter, FAshfallShopModel* InPack, const FAshfallLatticeCatalog& Catalog);
	FAshfallLatticeModel(const TArray<FAshfallLatticeModule>& Definitions, FAshfallShopModel* InPack, TFunction<int32()> InCapacity);
	~FAshfallLatticeModel();
	FAshfallLatticeModel(const FAshfallLatticeModel&) = delete;
	FAshfallLatticeModel& operator=(const FAshfallLatticeModel&) = delete;

	TMulticastDelegate<void()> Changed;

	const TArray<FAshfallLatticeModule>& Modules() const { return ModuleList; }
	bool BootSeen() const { return bBootSeen; }
	int32 CapacityUsed() const { return CapacityUsedValue; }
	int32 CapacityMax() const { return CapacityMaxValue; }
	int32 SensorRange() const;

	const FAshfallLatticeModule* Definition(const FString& Id) const;
	bool Installed(const FString& Id) const { return InstalledSet.Contains(Id); }
	bool Enabled(const FString& Id) const { return EnabledSet.Contains(Id) || ProgramSet.Contains(Id); }
	bool Online(const FString& Id) const { return OnlineSet.Contains(Id); }
	bool Has(EAshfallLatticeCapability Capability) const { return Tier(Capability) > 0; }
	int32 Tier(EAshfallLatticeCapability Capability) const;
	bool TryInstall(const FString& Id, FString& OutReason);
	bool TrySetEnabled(const FString& Id, bool bValue, FString& OutReason);
	FString Status(const FString& Id) const;
	bool MarkBootSeen();
	bool HasDiscovery(const FString& Id) const { return Discoveries.Contains(Id); }
	bool Discover(const FString& Id);
	FAshfallLatticeState Capture() const;
	/** nullptr = no saved state (a new game, or a v4 save without Lattice data). */
	void Restore(const FAshfallLatticeState* State, bool bContinuing);

private:
	void Construct(const TArray<FAshfallLatticeModule>& Definitions);
	void OnHardwareChanged();
	int32 CurrentCapacity() const;
	void Reconcile();
	static FString CapacityReason(int32 Shortfall);
	static int32 Cost(const FAshfallLatticeModule& Module) { return FMath::Max(0, Module.CapacityCost); }

	FAshfallCharacterModel* Character = nullptr;
	FAshfallShopModel* Pack = nullptr;
	TFunction<int32()> Capacity;
	FDelegateHandle CharacterHandle;
	/** Case-sensitive sets (C# StringComparer.Ordinal). */
	TSet<FString, FLocKeySetFuncs> InstalledSet;
	TSet<FString, FLocKeySetFuncs> EnabledSet;
	TSet<FString, FLocKeySetFuncs> ProgramSet;
	TSet<FString, FLocKeySetFuncs> OnlineSet;
	TSet<FString, FLocKeySetFuncs> Discoveries;
	TArray<FAshfallLatticeModule> ModuleList;
	TArray<int32> PriorityOrder;
	bool bBootSeen = false;
	int32 CapacityUsedValue = 0;
	int32 CapacityMaxValue = 0;
};
