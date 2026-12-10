#include "Game/AshfallLatticeModel.h"

#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallShopModel.h"

const TCHAR* FAshfallLatticeModel::EmpPulse = TEXT("emp_pulse");
const TCHAR* FAshfallLatticeModel::NanoOvercharge = TEXT("nano_overcharge");
const TCHAR* FAshfallLatticeModel::FieldScan = TEXT("field_scan_ping");
const TCHAR* FAshfallLatticeModel::NanoRepair = TEXT("nano_repair");
const TCHAR* FAshfallLatticeModel::NanoAegis = TEXT("nano_aegis");
const TCHAR* FAshfallLatticeModel::NanoMend = TEXT("nano_mend");
const TCHAR* FAshfallLatticeModel::NanoSnare = TEXT("nano_snare");
const TCHAR* FAshfallLatticeModel::NanoHijack = TEXT("nano_hijack");
const TCHAR* FAshfallLatticeModel::ReconDrone = TEXT("recon_drone");

namespace AshfallLattice
{
	template <typename E>
	static E Enum(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, std::initializer_list<const TCHAR*> Names)
	{
		const TSharedPtr<FJsonValue> Value = Object.IsValid() ? Object->TryGetField(Field) : nullptr;
		if (!Value.IsValid())
		{
			return E(0);
		}
		if (Value->Type == EJson::Number)
		{
			return E(FMath::Clamp(int32(Value->AsNumber()), 0, int32(Names.size()) - 1));
		}
		const FString Text = Value->AsString();
		int32 Index = 0;
		for (const TCHAR* Name : Names)
		{
			if (Text.Equals(Name, ESearchCase::CaseSensitive))
			{
				return E(Index);
			}
			++Index;
		}
		return E(0);
	}

	static TArray<TSharedPtr<FJsonValue>> Strings(const TArray<FString>& List)
	{
		TArray<TSharedPtr<FJsonValue>> Out;
		for (const FString& S : List)
		{
			Out.Add(MakeShared<FJsonValueString>(S));
		}
		return Out;
	}

	static TArray<FString> Sorted(const TSet<FString, FLocKeySetFuncs>& Set)
	{
		TArray<FString> Out = Set.Array();
		Out.Sort([](const FString& A, const FString& B) { return A.Compare(B, ESearchCase::CaseSensitive) < 0; });
		return Out;
	}

	static void RestoreIds(TSet<FString, FLocKeySetFuncs>& Target, const TArray<FString>* Ids)
	{
		Target.Reset();
		if (Ids)
		{
			for (const FString& Id : *Ids)
			{
				if (!Id.TrimStartAndEnd().IsEmpty())
				{
					Target.Add(Id);
				}
			}
		}
	}
}

// ------------------------------------------------------------------ catalog and state JSON

bool FAshfallLatticeCatalog::FromJson(const TSharedPtr<FJsonObject>& Object, FAshfallLatticeCatalog& OutCatalog, FString& OutError)
{
	using namespace AshfallJson;
	OutCatalog = FAshfallLatticeCatalog();
	if (!Object.IsValid())
	{
		OutError = TEXT("lattice catalog: no object");
		return false;
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("modules")))
	{
		FAshfallLatticeModule M;
		M.Id = GetString(Row, TEXT("id"));
		M.Label = GetString(Row, TEXT("label"));
		M.Description = GetString(Row, TEXT("description"));
		const FString Chip = GetString(Row, TEXT("chipItemId"));
		M.ChipItemId = Chip.IsEmpty() ? NAME_None : FName(*Chip);
		M.Kind = AshfallLattice::Enum<EAshfallLatticeModuleKind>(Row, TEXT("kind"), { TEXT("Module"), TEXT("Program") });
		M.Capability = AshfallLattice::Enum<EAshfallLatticeCapability>(Row, TEXT("capability"),
			{ TEXT("None"), TEXT("Minimap"), TEXT("ThreatAnalysis"), TEXT("LegacySignal") });
		M.CapacityCost = GetInt(Row, TEXT("capacityCost"));
		M.Tier = GetInt(Row, TEXT("tier"));
		M.Priority = GetInt(Row, TEXT("priority"));
		M.Starter = GetBool(Row, TEXT("starter"));
		M.RequiredModule = GetString(Row, TEXT("requiredModule"));
		M.RequiredDiscovery = GetString(Row, TEXT("requiredDiscovery"));
		OutCatalog.Modules.Add(M);
	}
	return true;
}

bool FAshfallLatticeCatalog::LoadFile(const FString& Path, FAshfallLatticeCatalog& OutCatalog, FString& OutError)
{
	TSharedPtr<FJsonObject> Object;
	return AshfallJson::LoadObjectFile(Path, Object, OutError) && FromJson(Object, OutCatalog, OutError);
}

TSharedRef<FJsonObject> FAshfallLatticeState::ToJson() const
{
	TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetBoolField(TEXT("bootSeen"), BootSeen);
	O->SetArrayField(TEXT("unlockedModules"), AshfallLattice::Strings(UnlockedModules));
	O->SetArrayField(TEXT("activeModules"), AshfallLattice::Strings(ActiveModules));
	O->SetArrayField(TEXT("loadedPrograms"), AshfallLattice::Strings(LoadedPrograms));
	O->SetArrayField(TEXT("scannedIds"), AshfallLattice::Strings(ScannedIds));
	return O;
}

FAshfallLatticeState FAshfallLatticeState::FromJson(const TSharedPtr<FJsonObject>& Object)
{
	using namespace AshfallJson;
	FAshfallLatticeState S;
	S.BootSeen = GetBool(Object, TEXT("bootSeen"));
	S.UnlockedModules = GetStringArray(Object, TEXT("unlockedModules"));
	S.ActiveModules = GetStringArray(Object, TEXT("activeModules"));
	S.LoadedPrograms = GetStringArray(Object, TEXT("loadedPrograms"));
	S.ScannedIds = GetStringArray(Object, TEXT("scannedIds"));
	return S;
}

// ------------------------------------------------------------------ model

FAshfallLatticeModel::FAshfallLatticeModel(FAshfallCharacterModel* InCharacter, FAshfallShopModel* InPack, const FAshfallLatticeCatalog& Catalog)
	: Character(InCharacter), Pack(InPack)
{
	Capacity = [InCharacter]() { return FMath::FloorToInt(InCharacter ? InCharacter->Stat(TEXT("latticeCapacity")) : 0.f); };
	Construct(Catalog.Modules);
	if (Character)
	{
		CharacterHandle = Character->Changed.AddRaw(this, &FAshfallLatticeModel::OnHardwareChanged);
	}
}

FAshfallLatticeModel::FAshfallLatticeModel(const TArray<FAshfallLatticeModule>& Definitions, FAshfallShopModel* InPack, TFunction<int32()> InCapacity)
	: Pack(InPack), Capacity(MoveTemp(InCapacity))
{
	Construct(Definitions);
}

FAshfallLatticeModel::~FAshfallLatticeModel()
{
	if (Character && CharacterHandle.IsValid())
	{
		Character->Changed.Remove(CharacterHandle);
	}
}

void FAshfallLatticeModel::Construct(const TArray<FAshfallLatticeModule>& Definitions)
{
	for (const FAshfallLatticeModule& Entry : Definitions)
	{
		if (!Entry.Id.IsEmpty() && !Definition(Entry.Id))
		{
			ModuleList.Add(Entry);
		}
	}
	for (int32 I = 0; I < ModuleList.Num(); ++I)
	{
		PriorityOrder.Add(I);
	}
	PriorityOrder.Sort([this](int32 A, int32 B)
	{
		const FAshfallLatticeModule& MA = ModuleList[A];
		const FAshfallLatticeModule& MB = ModuleList[B];
		if (MA.Priority != MB.Priority)
		{
			return MA.Priority > MB.Priority;
		}
		return MA.Id.Compare(MB.Id, ESearchCase::CaseSensitive) < 0;
	});
	Restore(nullptr, false);
}

int32 FAshfallLatticeModel::SensorRange() const
{
	return 36 + FMath::FloorToInt(Character ? Character->Stat(TEXT("latticeSignalRange")) : 0.f);
}

const FAshfallLatticeModule* FAshfallLatticeModel::Definition(const FString& Id) const
{
	return ModuleList.FindByPredicate([&Id](const FAshfallLatticeModule& M) { return M.Id.Equals(Id, ESearchCase::CaseSensitive); });
}

int32 FAshfallLatticeModel::Tier(EAshfallLatticeCapability InCapability) const
{
	if (InCapability == EAshfallLatticeCapability::None)
	{
		return 0;
	}
	int32 Result = 0;
	for (const FString& Id : OnlineSet)
	{
		const FAshfallLatticeModule* Module = Definition(Id);
		if (Module && (Module->Capability == InCapability
			|| (InCapability == EAshfallLatticeCapability::Minimap && Module->Capability == EAshfallLatticeCapability::ThreatAnalysis)))
		{
			Result = FMath::Max(Result, Module->Tier);
		}
	}
	return Result;
}

bool FAshfallLatticeModel::TryInstall(const FString& Id, FString& OutReason)
{
	const FAshfallLatticeModule* Module = Definition(Id);
	if (!Module)
	{
		OutReason = TEXT("Unknown Lattice module.");
		return false;
	}
	if (Installed(Id))
	{
		OutReason = TEXT("This software is already installed.");
		return false;
	}
	if (!Module->RequiredDiscovery.IsEmpty() && !HasDiscovery(Module->RequiredDiscovery))
	{
		OutReason = TEXT("No compatible signal on file.");
		return false;
	}
	const bool bChipRequired = !Module->ChipItemId.IsNone();
	if (bChipRequired && (!Pack || Pack->Quantity(Module->ChipItemId) < 1))
	{
		const FAshfallItemSpec* Chip = Pack ? Pack->Spec(Module->ChipItemId) : nullptr;
		OutReason = Chip && Chip->HasTag(TEXT("field_supply_only"))
			? FString::Printf(TEXT("Tamsin stocks the %s at Field Supply."), *Chip->Name)
			: FString::Printf(TEXT("Carry the %s to install this module."), Chip ? *Chip->Name : TEXT("installation chip"));
		return false;
	}
	if (!bChipRequired && Module->RequiredDiscovery.IsEmpty())
	{
		OutReason = TEXT("No installation source available.");
		return false;
	}
	if (!Module->RequiredModule.IsEmpty() && !Installed(Module->RequiredModule))
	{
		const FAshfallLatticeModule* Required = Definition(Module->RequiredModule);
		OutReason = FString::Printf(TEXT("Install %s first."), Required ? *Required->Label : *Module->RequiredModule);
		return false;
	}
	if (bChipRequired && !Pack->TryApply({ TPair<FName, int32>(Module->ChipItemId, -1) }, 0, OutReason))
	{
		return false;
	}
	InstalledSet.Add(Id);
	OutReason = TEXT("Installed. Enable it to reserve capacity.");
	Changed.Broadcast();
	return true;
}

bool FAshfallLatticeModel::TrySetEnabled(const FString& Id, bool bValue, FString& OutReason)
{
	const FAshfallLatticeModule* Module = Definition(Id);
	if (!Module || !Installed(Id))
	{
		OutReason = TEXT("Module not installed.");
		return false;
	}
	TSet<FString, FLocKeySetFuncs>& Requested = Module->Kind == EAshfallLatticeModuleKind::Program ? ProgramSet : EnabledSet;
	if (Requested.Contains(Id) == bValue)
	{
		OutReason = Status(Id);
		return true;
	}
	if (bValue)
	{
		const int32 Shortfall = Cost(*Module) - (CapacityMaxValue - CapacityUsedValue);
		if (Shortfall > 0)
		{
			OutReason = CapacityReason(Shortfall);
			return false;
		}
		Requested.Add(Id);
	}
	else
	{
		Requested.Remove(Id);
	}
	Reconcile();
	OutReason = Status(Id);
	Changed.Broadcast();
	return true;
}

FString FAshfallLatticeModel::Status(const FString& Id) const
{
	if (!Installed(Id))
	{
		return TEXT("Module not installed.");
	}
	const FAshfallLatticeModule* Module = Definition(Id);
	if (!Module)
	{
		return TEXT("Software unavailable.");
	}
	if (!Enabled(Id))
	{
		return Module->Kind == EAshfallLatticeModuleKind::Program ? TEXT("Program unloaded.") : TEXT("Module disabled.");
	}
	if (Online(Id))
	{
		return TEXT("Online.");
	}
	return CapacityReason(FMath::Max(1, Cost(*Module) - (CapacityMaxValue - CapacityUsedValue)));
}

FString FAshfallLatticeModel::CapacityReason(int32 Shortfall)
{
	return FString::Printf(TEXT("Needs %d more capacity."), Shortfall);
}

void FAshfallLatticeModel::OnHardwareChanged()
{
	// Capacity comes from committed character stats; other pack changes do not rebuild the device.
	if (CurrentCapacity() == CapacityMaxValue)
	{
		return;
	}
	Reconcile();
	Changed.Broadcast();
}

int32 FAshfallLatticeModel::CurrentCapacity() const
{
	return FMath::Max(0, Capacity ? Capacity() : 0);
}

void FAshfallLatticeModel::Reconcile()
{
	CapacityMaxValue = CurrentCapacity();
	CapacityUsedValue = 0;
	OnlineSet.Reset();
	for (const int32 Index : PriorityOrder)
	{
		const FAshfallLatticeModule& Module = ModuleList[Index];
		const bool bRequested = Module.Kind == EAshfallLatticeModuleKind::Program ? ProgramSet.Contains(Module.Id) : EnabledSet.Contains(Module.Id);
		if (!bRequested || !Installed(Module.Id))
		{
			continue;
		}
		const int32 ModuleCost = Cost(Module);
		if (ModuleCost > CapacityMaxValue - CapacityUsedValue)
		{
			continue;
		}
		CapacityUsedValue += ModuleCost;
		OnlineSet.Add(Module.Id);
	}
}

bool FAshfallLatticeModel::MarkBootSeen()
{
	if (bBootSeen)
	{
		return false;
	}
	bBootSeen = true;
	Changed.Broadcast();
	return true;
}

bool FAshfallLatticeModel::Discover(const FString& Id)
{
	if (Id.TrimStartAndEnd().IsEmpty() || Discoveries.Contains(Id))
	{
		return false;
	}
	Discoveries.Add(Id);
	Changed.Broadcast();
	return true;
}

FAshfallLatticeState FAshfallLatticeModel::Capture() const
{
	FAshfallLatticeState S;
	S.BootSeen = bBootSeen;
	S.UnlockedModules = AshfallLattice::Sorted(InstalledSet);
	S.ActiveModules = AshfallLattice::Sorted(EnabledSet);
	S.LoadedPrograms = AshfallLattice::Sorted(ProgramSet);
	S.ScannedIds = AshfallLattice::Sorted(Discoveries);
	return S;
}

void FAshfallLatticeModel::Restore(const FAshfallLatticeState* State, bool bContinuing)
{
	bBootSeen = bContinuing || (State && State->BootSeen);
	// A v4 save without Lattice data reads as an empty state; captures from this model always record the starters.
	const bool bLegacy = !State || State->UnlockedModules.Num() == 0;
	AshfallLattice::RestoreIds(InstalledSet, State ? &State->UnlockedModules : nullptr);
	AshfallLattice::RestoreIds(EnabledSet, State ? &State->ActiveModules : nullptr);
	AshfallLattice::RestoreIds(ProgramSet, State ? &State->LoadedPrograms : nullptr);
	AshfallLattice::RestoreIds(Discoveries, State ? &State->ScannedIds : nullptr);
	for (const FAshfallLatticeModule& Module : ModuleList)
	{
		if (Module.Starter)
		{
			const bool bNewStarter = bLegacy || !State->UnlockedModules.Contains(Module.Id);
			InstalledSet.Add(Module.Id);
			if (bNewStarter)
			{
				(Module.Kind == EAshfallLatticeModuleKind::Program ? ProgramSet : EnabledSet).Add(Module.Id);
			}
		}
	}
	Reconcile();
	Changed.Broadcast();
}
