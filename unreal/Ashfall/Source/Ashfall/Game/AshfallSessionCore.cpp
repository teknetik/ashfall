#include "Game/AshfallSessionCore.h"

#include "Dom/JsonValue.h"
#include "Game/AshfallCarryMounts.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallCraftingText.h"
#include "Game/AshfallMerchantStock.h"
#include "Game/AshfallCraftTimer.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallFieldOrders.h"
#include "Game/AshfallGameLog.h"
#include "Game/AshfallHotbarModel.h"
#include "Game/AshfallItemLocks.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallLootBook.h"
#include "Game/AshfallQuestJournal.h"
#include "Game/AshfallStashModel.h"
#include "Game/AshfallSurvivalModel.h"
#include "HAL/FileManager.h"
#include "Misc/DateTime.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"

namespace AshfallCore
{
	static const TCHAR* Times = TEXT("×");

	using AshfallJson::Same;

	/** C# DevBridgeCommands.ItemId: ^[a-z][a-z0-9_]{1,63}$ */
	static bool IsId(const FString& Id)
	{
		if (Id.Len() < 2 || Id.Len() > 64 || !(Id[0] >= TEXT('a') && Id[0] <= TEXT('z'))) return false;
		for (const TCHAR C : Id)
		{
			if (!((C >= TEXT('a') && C <= TEXT('z')) || (C >= TEXT('0') && C <= TEXT('9')) || C == TEXT('_'))) return false;
		}
		return true;
	}

	/** ^[a-z][a-z0-9_]*:[a-z][a-z0-9_]*$ (dev.recipe.identify topic). */
	static bool IsTopic(const FString& Topic)
	{
		FString A, B;
		if (!Topic.Split(TEXT(":"), &A, &B) || B.Contains(TEXT(":"))) return false;
		auto Part = [](const FString& P)
		{
			if (P.IsEmpty() || !(P[0] >= TEXT('a') && P[0] <= TEXT('z'))) return false;
			for (const TCHAR C : P)
			{
				if (!((C >= TEXT('a') && C <= TEXT('z')) || (C >= TEXT('0') && C <= TEXT('9')) || C == TEXT('_'))) return false;
			}
			return true;
		};
		return Part(A) && Part(B);
	}

	/** C# DevBridgeCommands.Integer: a JSON integer in [Min, Max]. */
	static bool Integer(const TSharedPtr<FJsonObject>& Args, const TCHAR* Key, int32 Min, int32 Max, int32& Out)
	{
		Out = 0;
		const TSharedPtr<FJsonValue> V = Args.IsValid() ? Args->TryGetField(Key) : nullptr;
		if (!V.IsValid() || V->Type != EJson::Number) return false;
		const double N = V->AsNumber();
		if (N != FMath::RoundToDouble(N) || N < Min || N > Max) return false;
		Out = int32(N);
		return true;
	}

	/** C# DevBridgeCommands.Number: finite, in [Min, Max] (or [Min, Max) when bMaxExclusive). */
	static bool Number(const TSharedPtr<FJsonObject>& Args, const TCHAR* Key, double Min, double Max, bool bMaxExclusive, float& Out)
	{
		const TSharedPtr<FJsonValue> V = Args.IsValid() ? Args->TryGetField(Key) : nullptr;
		if (!V.IsValid() || V->Type != EJson::Number) return false;
		const double N = V->AsNumber();
		if (!FMath::IsFinite(N) || N < Min || (bMaxExclusive ? N >= Max : N > Max)) return false;
		Out = float(N);
		return true;
	}

	static bool String(const TSharedPtr<FJsonObject>& Args, const TCHAR* Key, FString& Out)
	{
		const TSharedPtr<FJsonValue> V = Args.IsValid() ? Args->TryGetField(Key) : nullptr;
		if (!V.IsValid() || V->Type != EJson::String) return false;
		Out = V->AsString();
		return true;
	}

	static bool Has(const TSharedPtr<FJsonObject>& Args, const TCHAR* Key)
	{
		return Args.IsValid() && Args->HasField(Key) && Args->TryGetField(Key)->Type != EJson::Null;
	}

	static FString Fail(const TCHAR* Code, const FString& Message) { return FString(Code) + TEXT(": ") + Message; }

	static int32 RoundToInt(float V) { return int32(FMath::RoundHalfToEven(V)); }
}
using AshfallCore::Same;

// ------------------------------------------------------------------ quest state

bool FAshfallSessionCore::FQuest::IsPrimerComplete() const { return Owner && Owner->PrimerComplete(); }
bool FAshfallSessionCore::FQuest::HasPistol() const { return Owner && Owner->HasPistol(); }
FString FAshfallSessionCore::FQuest::GetCurrentOrderId() const { return Owner ? FAshfallOrdersQuestState::CurrentOrderId(Owner->OrdersModel.Get()) : FString(); }
EAshfallOrderStage FAshfallSessionCore::FQuest::GetStage() const { return Owner ? FAshfallOrdersQuestState::Stage(Owner->OrdersModel.Get()) : EAshfallOrderStage::NotStarted; }
bool FAshfallSessionCore::FQuest::IsCurrentReported() const { return Owner && FAshfallOrdersQuestState::CurrentReported(Owner->OrdersModel.Get()); }
bool FAshfallSessionCore::FQuest::HasFlag(const FString& FlagId) const { return Owner && Owner->HasFlag(FlagId); }
bool FAshfallSessionCore::FQuest::HasItem(const FString& ItemId) const { return Owner && !ItemId.IsEmpty() && Owner->Pack.Quantity(FName(*ItemId)) > 0; }
bool FAshfallSessionCore::FQuest::KnowsRecipe(const FString& RecipeId) const { return Owner && Owner->CraftingModel && Owner->CraftingModel->Knows(RecipeId); }
bool FAshfallSessionCore::FQuest::IsBenchOpen() const { return Owner && Owner->CraftingModel && Owner->CraftingModel->OpenTicket() != nullptr; }
bool FAshfallSessionCore::FQuest::HandMade(const FString& RecipeId) const { return Owner && Owner->CraftingModel && !RecipeId.IsEmpty() && Owner->CraftingModel->HandMade(RecipeId); }
EAshfallOrderStage FAshfallSessionCore::FQuest::GetErrandStage(const FString& ErrandId) const
{
	return Owner ? FAshfallOrdersQuestState::ErrandStage(Owner->OrdersModel.Get(), ErrandId) : EAshfallOrderStage::NotStarted;
}

// ------------------------------------------------------------------ lifetime

FAshfallSessionCore::FAshfallSessionCore()
{
	Quest.Owner = this;
	LocksModel = MakeUnique<FAshfallItemLocks>();
	StashModel = MakeUnique<FAshfallStashModel>(LockerSlots);
}

FAshfallSessionCore::~FAshfallSessionCore()
{
	// Dependants first: orders and the journal hold the crafting model; crafting holds the character; all hold the pack.
	JournalModel.Reset();
	OrdersModel.Reset();
	Timer.Reset();
	LatticeModel.Reset();
	CraftingModel.Reset();
	CharacterModel.Reset();
	Pack.CapacityFailure = nullptr;
}

bool FAshfallSessionCore::LoadData(const FString& Dir, FString& OutError)
{
	bReady = false;
	FString Error;
	if (!FAshfallDataLoader::LoadCatalogFile(FPaths::Combine(Dir, TEXT("city_catalog.json")), CityData, Error))
	{
		OutError = TEXT("city_catalog.json: ") + Error;
		return false;
	}
	if (!FAshfallCharacterCatalog::LoadFile(FPaths::Combine(Dir, TEXT("character_catalog.json")), CharacterData, Error))
	{
		OutError = TEXT("character_catalog.json: ") + Error;
		return false;
	}
	TSharedRef<FAshfallCraftingCatalog> Crafting = MakeShared<FAshfallCraftingCatalog>();
	if (!FAshfallCraftingCatalog::LoadFile(FPaths::Combine(Dir, TEXT("ward_crafting.json")), *Crafting, Error))
	{
		OutError = TEXT("ward_crafting.json: ") + Error;
		return false;
	}
	CraftingData = Crafting;
	TSharedRef<FAshfallFieldOrderSet> Orders = MakeShared<FAshfallFieldOrderSet>();
	if (!FAshfallFieldOrderSet::LoadFile(FPaths::Combine(Dir, TEXT("ward_field_orders.json")), *Orders, Error))
	{
		OutError = TEXT("ward_field_orders.json: ") + Error;
		return false;
	}
	OrderData = Orders;
	// Not exported yet (Resources/LatticeCatalog.asset): optional; without it the device has no modules.
	LatticeData = FAshfallLatticeCatalog();
	const FString LatticePath = FPaths::Combine(Dir, TEXT("lattice_catalog.json"));
	if (IFileManager::Get().FileExists(*LatticePath) && !FAshfallLatticeCatalog::LoadFile(LatticePath, LatticeData, Error))
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("lattice_catalog.json not loaded: %s"), *Error);
	}
	JobBoardData = FAshfallJobBoardCatalog();
	const FString JobsPath = FPaths::Combine(Dir, TEXT("ward_jobs.json"));
	if (IFileManager::Get().FileExists(*JobsPath))
	{
		if (!FAshfallJobBoardCatalog::LoadFile(JobsPath, JobBoardData, Error))
		{
			OutError = TEXT("ward_jobs.json: ") + Error;
			return false;
		}
	}
	else
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("ward_jobs.json not found in %s; Ward Job Terminals will be empty."), *Dir);
	}
	NewSession();
	OutError.Reset();
	return bReady;
}

void FAshfallSessionCore::BuildModels(uint64 LootSeed)
{
	JournalModel.Reset();
	JobBoardModel.Reset();
	OrdersModel.Reset();
	Timer.Reset();
	LatticeModel.Reset();
	CraftingModel.Reset();
	CharacterModel.Reset();
	CarryCache.Reset();
	Pack.CapacityFailure = nullptr;

	FString Error;
	if (!Pack.Initialize(CityData.Items, FMath::Max(0, CityData.StartingCredits), &Error))
	{
		UE_LOG(LogAshfallGame, Error, TEXT("Pack not created: %s"), *Error);
		Pack.Initialize({}, 0);
		bReady = false;
		return;
	}
	CharacterModel = MakeUnique<FAshfallCharacterModel>(CharacterData, Pack);
	CharacterModel->HookPackCapacity();
	CraftingModel = MakeUnique<FAshfallCraftingModel>(CraftingData.ToSharedRef(), CityData.Items, Pack, [this]() { return HasPistol(); }, FString(), CharacterModel.Get());
	Timer = MakeUnique<FAshfallCraftTimer>(*CraftingModel);
	LootModel = MakeUnique<FAshfallLootBook>(LootSeed != 0 ? LootSeed : uint64(FDateTime::UtcNow().GetTicks()));
	LatticeModel = MakeUnique<FAshfallLatticeModel>(CharacterModel.Get(), &Pack, LatticeData);
	Hotbar = MakeUnique<FAshfallHotbarModel>(
		[this](FName Id) { return CityData.Consumable(Id) != nullptr && Pack.Spec(Id) != nullptr; },
		[this](const FString& Id)
		{
			const FAshfallLatticeModule* Module = LatticeModel ? LatticeModel->Definition(Id) : nullptr;
			return Module && Module->Kind == EAshfallLatticeModuleKind::Program && LatticeModel->Installed(Id);
		});
	LocksModel = MakeUnique<FAshfallItemLocks>();
	StashModel = MakeUnique<FAshfallStashModel>(LockerSlots);
	SurvivalModel = MakeUnique<FAshfallSurvivalModel>(CityData.Survival);
	OrdersModel = MakeUnique<FAshfallFieldOrders>(OrderData.ToSharedRef(), *CraftingModel, Pack);
	JobBoardModel = MakeUnique<FAshfallJobBoardModel>(JobBoardData);
	JournalModel = MakeUnique<FAshfallQuestJournal>();
	HookModels();
	bReady = true;
}

void FAshfallSessionCore::HookModels()
{
	// Locker feeds the bench once leased (WardHome.lockerFeedsBench).
	CraftingModel->Reserve = StashModel.Get();
	CraftingModel->ReserveOpen = [this]() { return IsLeased(); };
	CharacterModel->SlotLocked = CraftingModel->SlotLockFor(CharacterModel.Get());
	CharacterModel->TakeQuality = [this](FName Id) { return CraftingModel->TakeForEquip(Id); };
	CharacterModel->ReturnQuality = [this](FName Id, EAshfallCraftQuality Q) { CraftingModel->ReturnFromEquip(Id, Q); };
	CharacterModel->InstallationAllowed = [this](const FAshfallCharacterEquipment& Item, const FString&)
	{
		if (Item.InstallationFacility.IsEmpty()) return true;
		if (Item.InstallationFacility.Contains(TEXT("Infirmary"))) return bInInfirmaryClinic;
		return false;
	};

	auto Dirty = [this]() { MarkDirty(); Changed.Broadcast(); };
	auto DirtyOrders = [this]() { if (OrdersModel) OrdersModel->MarkDirty(); MarkDirty(); Changed.Broadcast(); };
	auto DirtyCarry = [this]() { CarryCache.Reset(); MarkDirty(); Changed.Broadcast(); };
	auto DirtyCarryOrders = [this]() { CarryCache.Reset(); if (OrdersModel) OrdersModel->MarkDirty(); MarkDirty(); Changed.Broadcast(); };
	CraftingModel->Changed.AddLambda(DirtyOrders);
	CraftingModel->AssemblyCompleted.AddLambda([this](const FAshfallAssemblyResult& Result)
	{
		if (OrdersModel) OrdersModel->OnBenchBuilt(Result.RecipeId);
	});
	CharacterModel->Changed.AddLambda(DirtyCarryOrders);
	Hotbar->Changed.AddLambda(DirtyCarry);
	LatticeModel->Changed.AddLambda(Dirty);
	LocksModel->Changed.AddLambda(Dirty);
	StashModel->Changed.AddLambda(DirtyOrders);
	SurvivalModel->Changed.AddLambda([this]() { Changed.Broadcast(); });
	Timer->Notice.AddLambda([this](const FString& Text, const FString& By) { Notify(Text, By); });
	OrdersModel->Completed.AddLambda([this](const FAshfallFieldOrder&) { MarkDirty(); });
	OrdersModel->Changed.AddLambda([this]() { JournalTimer = 0.f; Changed.Broadcast(); });
	if (JobBoardModel)
	{
		JobBoardModel->Changed.AddLambda([this]() { JournalTimer = 0.f; MarkDirty(); Changed.Broadcast(); });
	}

	FAshfallFieldOrders::FHooks& H = OrdersModel->Hooks;
	H.Radio = [this](const FString& Line, const FString& Speaker, float Delay, const FString& Tag, bool bUrgent) { RadioSay(Line, Speaker, Delay, Tag, bUrgent); };
	H.RadioVoiced = [this](const FString& Line, const FString& Speaker, float Delay, const FString& Tag, bool bUrgent, const FString& VoiceClip) { RadioSay(Line, Speaker, Delay, Tag, bUrgent, VoiceClip); };
	H.DropRadio = [this]() { Radio.Drop(); };
	H.Notify = [this](const FString& Text, const FString& Title) { Notify(Text, Title); };
	H.HasFlag = [this](const FString& Flag) { return HasFlag(Flag); };
	H.SetFlag = [this](const FString& Flag) { SetFlag(Flag); };
	H.LootCollected = [this](FName Id) { return LootModel && LootModel->HasCollected(Id); };
	H.NpcName = [this](const FString& NpcId) { return Hooks.NpcName ? Hooks.NpcName(NpcId) : FString(); };
	H.Voice = [this](const FString& Clip, float Delay) { if (Hooks.PlayOrderVoice) Hooks.PlayOrderVoice(Clip, Delay); };
	Radio.IsStale = [this](const FString& Tag) { return OrdersModel && FAshfallRadioQueue::IsOrderTagStale(Tag, OrdersModel->Progress().Index()); };
}

void FAshfallSessionCore::NewSession(uint64 LootSeed)
{
	BuildModels(LootSeed);
	Flags.Reset();
	ResetCityVisit();
	BermsStep = TEXT("Approach");
	UnlockedTerminals.Reset();
	LastTerminalId.Reset();
	ClearSavedPlayerPose();
	Passthrough.Reset();
	for (TPair<FString, FSaveSection>& S : SaveSections) if (S.Value.Apply) S.Value.Apply(TSharedPtr<FJsonValue>());
	Radio.Clear();
	Log.Reset();
	Notice.Reset();
	NoticeTime = 0.f;
	ConsumableReady = 0.f;
	bStarted = false;
	bDirty = false;
	bInInfirmaryClinic = false;
	AddLog(TEXT("Linn"), TEXT("Meet me on the hill."));
	Changed.Broadcast();
}

void FAshfallSessionCore::ResetCityVisit()
{
	bVisitedHill = bBoughtFlask = bSoldScrap = bLinked = false;
	Spoken.Reset();
	SelectedDestination.Reset();
	LastDiscovery.Reset();
}

bool FAshfallSessionCore::IsAtHillTree(const FVector& PlayerFeetCm)
{
	// Unity GameSession.cs: hillPoint = (0,0,0), hillRadius = 7 m (+0.5 m tolerance), hillMinimumHeight = 1.0 m.
	const double HorizSq = PlayerFeetCm.X * PlayerFeetCm.X + PlayerFeetCm.Y * PlayerFeetCm.Y;
	return HorizSq < (750.0 * 750.0) && PlayerFeetCm.Z > 100.0;
}

bool FAshfallSessionCore::IsInInfirmaryClinic(const FVector& PlayerUnity)
{
	// Dr. Lee's Ward Nano-Infirmary center from infirmary_layout.json (39.5, 0, -31.5), 9.5 m radius.
	const double Dx = PlayerUnity.X - 39.5;
	const double Dz = PlayerUnity.Z - (-31.5);
	return (Dx * Dx + Dz * Dz) <= (9.5 * 9.5);
}

bool FAshfallSessionCore::MarkHillVisited()
{
	if (bVisitedHill)
	{
		return false;
	}
	bVisitedHill = true;
	if (OrdersModel)
	{
		OrdersModel->MarkDirty();
	}
	MarkDirty();
	Changed.Broadcast();
	return true;
}

const FAshfallCarryReport& FAshfallSessionCore::Carry()
{
	if (!CarryCache)
	{
		CarryCache = MakeUnique<FAshfallCarryReport>(FAshfallCarryMounts::Evaluate(CharacterModel.Get(), [this](int32 Slot) { return Hotbar ? Hotbar->Item(Slot) : FName(); }));
	}
	return *CarryCache;
}

// ------------------------------------------------------------------ notices

void FAshfallSessionCore::AddLog(const FString& Speaker, const FString& Text)
{
	++LogRevision;
	Log.Add(Speaker + TEXT(": ") + Text);
	if (Log.Num() > 16) Log.RemoveAt(0);
	Changed.Broadcast();
}

void FAshfallSessionCore::Notify(const FString& Text, const FString& Speaker)
{
	Notice = Text;
	// C#: 2.5 s + 0.25 s per word, clamped to 4-10 s.
	NoticeTime = FMath::Clamp(2.5f + .25f * FAshfallRadioQueue::Words(Text), 4.f, 10.f);
	AddLog(Speaker, Text);
	NoticeRaised.Broadcast(Text, Speaker);
	Changed.Broadcast();
}

void FAshfallSessionCore::RadioSay(const FString& Text, const FString& Speaker, float GapBefore, const FString& Tag, bool bUrgent, const FString& VoiceClip)
{
	if (FAshfallRadioQueue::Words(Text) == 0) return;
	AddLog(Speaker, Text);
	Radio.Say(Text, Speaker, GapBefore, Tag, bUrgent, VoiceClip);
	Changed.Broadcast();
}

void FAshfallSessionCore::Record(const FString& Text, const FString& Speaker)
{
	if (FAshfallRadioQueue::Words(Text) > 0) AddLog(Speaker, Text);
}

void FAshfallSessionCore::ClearFlag(const FString& Id)
{
	if (Flags.Remove(Id) == 0) return;
	if (OrdersModel) OrdersModel->MarkDirty();
	MarkDirty();
	Changed.Broadcast();
}

void FAshfallSessionCore::SetFlag(const FString& Id)
{
	if (Id.IsEmpty() || Flags.Contains(Id)) return;
	Flags.Add(Id);
	// C# FreightFieldNotes.IsDiscovery: the freight investigation's discovery flags.
	if (Id.StartsWith(TEXT("freight:"), ESearchCase::CaseSensitive)) LastDiscovery = Id;
	if (OrdersModel) OrdersModel->MarkDirty();
	MarkDirty();
	FlagSet.Broadcast(Id);
	Changed.Broadcast();
}

bool FAshfallSessionCore::HasPistol() const
{
	if (Hooks.HasNanoWeapon) return Hooks.HasNanoWeapon();
	const int32 Step = AshfallBermsSteps().IndexOfByPredicate([this](const FString& S) { return Same(S, BermsStep); });
	return Step >= 2; // Draw and later (C# RestorePistol(step >= Draw))
}

void FAshfallSessionCore::SetBermsStep(const FString& Step)
{
	if (!AshfallBermsSteps().ContainsByPredicate([&Step](const FString& S) { return Same(S, Step); }) || Same(Step, BermsStep)) return;
	BermsStep = Step;
	if (OrdersModel) OrdersModel->MarkDirty();
	MarkDirty();
	Changed.Broadcast();
}

FString FAshfallSessionCore::CityObjective() const
{
	if (!bVisitedHill) return TEXT("Reach the Hill Tree.");
	if (Spoken.Num() < 4) return FString::Printf(TEXT("Meet the colonists · %d/4 conversations"), Spoken.Num());
	if (!bBoughtFlask || !bSoldScrap) return TEXT("Buy a flask and sell your scrap at Basic General.");
	if (!bLinked) return TEXT("Use the Lattice Jack in the north court.");
	return TEXT("A place on the hill. City visit complete.");
}

FString FAshfallSessionCore::ItemName(FName Id) const
{
	const FAshfallItemSpec* Spec = Pack.Spec(Id);
	return Spec ? Spec->Name : Id.ToString();
}

// ------------------------------------------------------------------ play rules

float FAshfallSessionCore::HealingScale() const
{
	if (!CharacterModel) return 1.f;
	const bool bHas = CharacterModel->Data().DerivedStats.ContainsByPredicate([](const FAshfallCharacterDerivedStat& D) { return D.Id == TEXT("healingEfficiency"); });
	return bHas ? FMath::Max(0.f, CharacterModel->Stat(TEXT("healingEfficiency"))) : 1.f;
}

bool FAshfallSessionCore::UseItem(FName Id)
{
	if (!bReady) return false;
	const FAshfallConsumableSpec* Spec = CityData.Consumable(Id);
	const FAshfallItemSpec* Item = Pack.Spec(Id);
	FString Message;
	bool bOk = false;
	if (!Spec || !Item)
	{
		Message = TEXT("That item cannot be used.");
	}
	else if (Pack.Quantity(Id) < 1)
	{
		Message = FString::Printf(TEXT("No %s carried."), *Item->Name)
			+ (Item->HasTag(TEXT("field_supply")) ? TEXT(" Field Supply stocks them.") : Item->HasTag(TEXT("nano")) ? TEXT(" Basic General stocks them.") : Item->HasTag(TEXT("provisions")) ? TEXT(" Nadje sells them at the caravan market by the West Gate.") : TEXT(""));
	}
	else if (Clock < ConsumableReady)
	{
		Message = TEXT("Still steadying from the last one.");
	}
	else
	{
		float Current = 0.f, Max = 0.f;
		const bool bCombat = Hooks.Health && Hooks.Health(Current, Max);
		const float Missing = bCombat ? Max - Current : 0.f;
		const bool bHeals = Spec->RestoreHealth > 0 && bCombat && Current > 0 && Missing > .5f;
		const bool bWeapon = Hooks.HasNanoWeapon ? Hooks.HasNanoWeapon() : false;
		const bool bHasLattice = LatticeModel && LatticeModel->CapacityMax() > 0;
		const bool bCharges = (Spec->RestoreNano > 0 || Spec->OverclockSeconds > 0) && Hooks.Recharge && (bWeapon || bHasLattice);
		FAshfallSurvivalModel* Meters = SurvivalModel && SurvivalModel->Rules.bEnabled ? SurvivalModel.Get() : nullptr;
		const bool bFeeds = Meters && Spec->RestoreFood > 0 && !Meters->FoodFull();
		const bool bWaters = Meters && Spec->RestoreWater > 0 && !Meters->WaterFull();
		if (!(bHeals || bCharges || bFeeds || bWaters))
		{
			Message = Spec->RestoreHealth > 0 ? TEXT("You are not hurt.")
				: Spec->RestoreWater > 0 && Spec->RestoreFood <= 0 ? TEXT("You are not thirsty.")
				: Spec->RestoreFood > 0 ? TEXT("You are not hungry.")
				: Hooks.HasNanoWeapon && !bWeapon && !bHasLattice ? TEXT("You have no nano weapon or Lattice interface to charge.")
				: FString::Printf(TEXT("%s would do nothing now."), *Item->Name);
		}
		else
		{
			FString Reason;
			if (!Pack.TryApply({ FAshfallShopModel::FChange(Id, -1) }, 0, Reason))
			{
				Message = TEXT("That item cannot be used.");
			}
			else
			{
				bOk = true;
				ConsumableReady = Clock + CityData.ConsumableCooldown;
				TArray<FString> Parts;
				if (bHeals && Hooks.Heal)
				{
					const float Gained = Hooks.Heal(FMath::Min(Spec->RestoreHealth * HealingScale(), Missing));
					Parts.Add(FString::Printf(TEXT("+%d health"), AshfallCore::RoundToInt(Gained)));
				}
				if (bFeeds) Parts.Add(FString::Printf(TEXT("+%d food"), AshfallCore::RoundToInt(Meters->Eat(Spec->RestoreFood))));
				if (bWaters) Parts.Add(FString::Printf(TEXT("+%d water"), AshfallCore::RoundToInt(Meters->Drink(Spec->RestoreWater))));
				if (bCharges)
				{
					const float Gained = Hooks.Recharge(Spec->RestoreNano, Spec->OverclockSeconds, Spec->OverclockRegen);
					if (Gained >= .5f) Parts.Add(FString::Printf(TEXT("+%d nano"), AshfallCore::RoundToInt(Gained)));
					if (Spec->OverclockSeconds > 0) Parts.Add(FString::Printf(TEXT("regulator overclocked %d s"), AshfallCore::RoundToInt(Spec->OverclockSeconds)));
				}
				Message = FString::Printf(TEXT("Used %s: %s. %d left."), *Item->Name, *FString::Join(Parts, TEXT(", ")), Pack.Quantity(Id));
			}
		}
	}
	Notify(Message, TEXT("Field Pack"));
	if (bOk)
	{
		if (OrdersModel) OrdersModel->MarkDirty();
		MarkDirty();
		ItemUsed.Broadcast(Id);
		CueSound(TEXT("trade"));
	}
	else
	{
		CueSound(TEXT("unavailable"));
	}
	return bOk;
}

void FAshfallSessionCore::UseHotbar(int32 Slot)
{
	if (!bReady) return;
	const FString Weapon = FAshfallHotbarModel::WeaponSlot(Slot);
	if (!Weapon.IsEmpty())
	{
		if (Hooks.ToggleDraw) Hooks.ToggleDraw(Weapon);
		return;
	}
	if (!FAshfallHotbarModel::IsItemSlot(Slot)) return;
	const FString Program = Hotbar->Program(Slot);
	if (!Program.IsEmpty())
	{
		const FAshfallLatticeModule* Def = LatticeModel ? LatticeModel->Definition(Program) : nullptr;
		if (!LatticeModel || !Def || !LatticeModel->Installed(Program))
		{
			Notify(TEXT("That nanoprogram is not installed on your Lattice."), TEXT("Lattice"));
			CueSound(TEXT("unavailable"));
			return;
		}
		if (!LatticeModel->Online(Program))
		{
			Notify(FString::Printf(TEXT("%s is offline (%s). Open Lattice (N) to load it."), *Def->Label, *LatticeModel->Status(Program)), TEXT("Lattice"));
			CueSound(TEXT("unavailable"));
			return;
		}
		if (Hooks.RunProgram)
		{
			const bool bCast = Hooks.RunProgram(Program);
			CueSound(bCast ? TEXT("trade") : TEXT("unavailable"));
			return;
		}
		Notify(TEXT("Program unavailable."), TEXT("Lattice"));
		CueSound(TEXT("unavailable"));
		return;
	}
	const FName Id = Hotbar->Item(Slot);
	const FString Key = FAshfallHotbarModel::Key(Slot);
	if (!Id.IsNone() && !Carry().HotbarReady(Slot))
	{
		Notify(FString::Printf(TEXT("%s on hotbar %s has nowhere to ride: it needs %s. Fit one to your belt or pack in your loadout."),
			*ItemName(Id), *Key, *FAshfallCarryMounts::Needs(CharacterData, Id)), TEXT("Field Pack"));
		CueSound(TEXT("unavailable"));
		return;
	}
	if (!Id.IsNone())
	{
		UseItem(Id);
		return;
	}
	Notify(FString::Printf(TEXT("Hotbar %s is empty. In your field pack (Tab), drag a medkit or nano recharge onto the hotbar strip, select one and press %s, or bind a Lattice program (N)."), *Key, *Key), TEXT("Field Pack"));
	CueSound(TEXT("unavailable"));
}

bool FAshfallSessionCore::AssignHotbar(int32 Slot, FName ItemId)
{
	if (!Hotbar) return false;
	const FString Name = ItemName(ItemId);
	FString CarryReason;
	if (Hotbar->CanHold(ItemId) && FAshfallHotbarModel::IsItemSlot(Slot)
		&& !FAshfallCarryMounts::CanAssign(CharacterModel.Get(), [this](int32 S) { return Hotbar->Item(S); }, Slot, ItemId, CarryReason))
	{
		Notify(CarryReason, TEXT("Field Pack"));
		CueSound(TEXT("unavailable"));
		return false;
	}
	FString Reason;
	const bool bOk = Hotbar->Assign(Slot, ItemId, Reason);
	if (bOk)
	{
		Notify(FString::Printf(TEXT("%s on hotbar %s."), *Name, *FAshfallHotbarModel::Key(Slot)), TEXT("Field Pack"));
	}
	else
	{
		Notify(Reason == TEXT("weapon_slot") ? FString(TEXT("Hotbar 1 and 2 hold your primary weapon and sidearm."))
			: Reason == TEXT("not_usable") ? FString::Printf(TEXT("%s cannot be used from the hotbar. Medkits and nano recharges can."), *Name)
			: FString(TEXT("That is not a hotbar slot.")), TEXT("Field Pack"));
	}
	CueSound(bOk ? TEXT("trade") : TEXT("unavailable"));
	return bOk;
}

bool FAshfallSessionCore::AssignHotbarProgram(int32 Slot, const FString& ProgramId)
{
	if (!Hotbar) return false;
	const FAshfallLatticeModule* Def = LatticeModel ? LatticeModel->Definition(ProgramId) : nullptr;
	const FString Label = Def ? Def->Label : ProgramId;
	FString Reason;
	const bool bOk = Hotbar->AssignProgram(Slot, ProgramId, Reason);
	if (bOk)
	{
		Notify(FString::Printf(TEXT("%s on hotbar %s."), *Label, *FAshfallHotbarModel::Key(Slot)), TEXT("Lattice"));
		MarkDirty();
	}
	else
	{
		Notify(Reason == TEXT("weapon_slot") ? FString(TEXT("Hotbar 1 and 2 hold your primary weapon and sidearm."))
			: Reason == TEXT("not_usable") ? FString::Printf(TEXT("%s is not an installed Lattice program."), *Label)
			: FString(TEXT("That is not a hotbar slot.")), TEXT("Lattice"));
	}
	CueSound(bOk ? TEXT("trade") : TEXT("unavailable"));
	return bOk;
}

FString FAshfallSessionCore::PlaceProvisionOnHotbar(FName Id)
{
	const FAshfallConsumableSpec* C = CityData.Consumable(Id);
	const bool bAutoSlot = C && (C->RestoreFood > 0 || C->RestoreWater > 0 || (C->RestoreNano > 0 && !FAshfallCarryMounts::NeedsMount(&CharacterData, Id)));
	if (!bAutoSlot || !Hotbar || Hotbar->SlotOf(Id) > 0) return FString();
	for (int32 Slot = FAshfallHotbarModel::FirstItemSlot; Slot <= FAshfallHotbarModel::Slots; ++Slot)
	{
		FString Reason;
		if (!Hotbar->Occupied(Slot) && Hotbar->Assign(Slot, Id, Reason)) return FString::Printf(TEXT(" On hotbar %s."), *FAshfallHotbarModel::Key(Slot));
	}
	return FString();
}

FString FAshfallSessionCore::AfterTrade(FName Id, bool bBuy)
{
	FString Extra;
	if (bBuy && Id == FName(TEXT("water_flask"))) bBoughtFlask = true;
	if (bBuy)
	{
		Extra += PlaceProvisionOnHotbar(Id);
		if (LatticeData.Modules.ContainsByPredicate([Id](const FAshfallLatticeModule& M) { return M.ChipItemId == Id; }))
		{
			Extra += TEXT(" Open Lattice (N) after leaving the counter to install it.");
		}
	}
	const FAshfallItemSpec* Spec = Pack.Spec(Id);
	if (!bBuy && Spec && (Spec->Id == FName(TEXT("scrap_coil")) || Spec->bSellOnly || Spec->HasTag(TEXT("salvage")))) bSoldScrap = true;
	if (OrdersModel) OrdersModel->MarkDirty();
	MarkDirty();
	return Extra;
}

bool FAshfallSessionCore::ToggleLock(FName Id)
{
	const FAshfallItemSpec* Spec = Pack.Spec(Id);
	if (!Spec) return false;
	const bool bOn = LocksModel->Toggle(Id);
	Notify(bOn ? FString::Printf(TEXT("%s locked: Store all and selling skip it."), *Spec->Name) : FString::Printf(TEXT("%s unlocked."), *Spec->Name), TEXT("Field Pack"));
	return bOn;
}

bool FAshfallSessionCore::MoveStash(FName Id, int32 Count, bool bStore)
{
	const FAshfallItemSpec* Spec = Pack.Spec(Id);
	const FString Name = Spec ? Spec->Name : Id.ToString();
	FString Reason;
	const bool bOk = bStore ? StashModel->Store(Pack, Id, Count, Reason) : StashModel->Take(Pack, Id, Count, Reason);
	FString Message;
	if (bOk)
	{
		Message = bStore ? FString::Printf(TEXT("Stored %d %s %s in the locker."), Count, AshfallCore::Times, *Name)
			: FString::Printf(TEXT("Took %d %s %s from the locker."), Count, AshfallCore::Times, *Name);
	}
	else if (Reason == TEXT("locker_full")) Message = FString::Printf(TEXT("The locker is full (%d stacks). Take something out first."), StashModel->GetSlotCapacity());
	else if (Reason == TEXT("not_carried")) Message = FString::Printf(TEXT("You do not carry that many %s."), *Name);
	else if (Reason == TEXT("not_stored")) Message = FString::Printf(TEXT("The locker does not hold that many %s."), *Name);
	else if (Reason == TEXT("stack_full")) Message = FString::Printf(TEXT("Your pack cannot hold more %s (limit %d)."), *Name, Spec ? Spec->MaxStack : 0);
	else Message = Reason.Contains(TEXT("capacity")) ? Reason : FString(TEXT("That cannot be moved."));
	Notify(Message, TEXT("Home locker"));
	CueSound(bOk ? TEXT("trade") : TEXT("unavailable"));
	if (bOk)
	{
		if (bStore) SetFlag(StoredFlag);
		MarkDirty();
	}
	return bOk;
}

bool FAshfallSessionCore::LeaseHome(const FString& Speaker)
{
	if (HasFlag(LeasedFlag))
	{
		Notify(TEXT("The container home is already yours."), Speaker);
		return false;
	}
	if (Pack.GetCredits() < LeasePrice)
	{
		Notify(FString::Printf(TEXT("The lease is %d credits. You need %d more."), LeasePrice, LeasePrice - Pack.GetCredits()), Speaker);
		CueSound(TEXT("unavailable"));
		return false;
	}
	FString Reason;
	if (!Pack.TryApply({}, -LeasePrice, Reason))
	{
		Notify(TEXT("The lease cannot be paid right now."), Speaker);
		return false;
	}
	SetFlag(LeasedFlag);
	Notify(FString::Printf(TEXT("Lease taken for %d credits. The rust-red container home on the south wall, behind the Nanofab yard, is yours."), LeasePrice), TEXT("Ward"));
	CueSound(TEXT("trade"));
	MarkDirty();
	return true;
}

void FAshfallSessionCore::Rest(float Hour)
{
	const bool bSlept = Hour >= 0;
	if (bSlept && Hooks.GetHour)
	{
		const float Now = Hooks.GetHour();
		if (SurvivalModel) SurvivalModel->Sleep(FMath::Fmod(FMath::Fmod(Hour - Now, 24.f) + 24.f, 24.f));
		if (Hooks.SetHour) Hooks.SetHour(Hour);
	}
	if (Hooks.RestoreHealth) Hooks.RestoreHealth();
	if (Hooks.Recharge) Hooks.Recharge(100000.f, 0.f, 0.f);
	SetFlag(RestedFlag);
	LastTerminalId.Reset();
	Notify(bSlept ? FString::Printf(TEXT("You sleep until %s. Rested; your progress is saved, and Continue starts here."), Hour < 12 ? TEXT("morning") : TEXT("evening"))
		: FString(TEXT("You rest a while. Rested; your progress is saved, and Continue starts here.")), TEXT("Home"));
	MarkDirty();
}

void FAshfallSessionCore::Reward(int32 Credits, FName ItemId, int32 Quantity, const FString& Speaker, const FString& Text)
{
	FString Message;
	if (!Pack.Grant(ItemId, Quantity, Credits, Message))
	{
		Notify(Message);
		return;
	}
	if (Speaker == TEXT("System")) Notify(Text, Speaker);
	else
	{
		RadioSay(Text, Speaker);
		Notify(Message);
	}
	CueSound(TEXT("trade"));
	if (OrdersModel) OrdersModel->MarkDirty();
	MarkDirty();
}

void FAshfallSessionCore::DialogueNodeShown(const FString& NpcId, const FString& NodeId, const FString& DisplayName)
{
	if (!CraftingModel || NpcId.IsEmpty()) return;
	const FString Topic = NpcId + TEXT(":") + NodeId;
	const TArray<const FAshfallCraftRecipe*> Learned = CraftingModel->Identify(Topic);
	if (Learned.Num() > 0) Notify(FAshfallCraftingText::Discovered(Learned) + TEXT(" Make it at Brann's workbench in Salvage."), TEXT("Salvage"));
	FString GiftFlag;
	const FAshfallItemSpec* Gift = CraftingModel->Gift(Topic, [this](const FString& F) { return HasFlag(F); }, GiftFlag);
	if (Gift)
	{
		SetFlag(GiftFlag);
		Notify(FString::Printf(TEXT("%s gives you a %s."), *DisplayName, *Gift->Name), DisplayName);
	}
}

void FAshfallSessionCore::Talked(const FString& NpcId, bool bCountsForCityVisit)
{
	if (LatticeModel) LatticeModel->Discover(TEXT("npc:") + NpcId);
	if (bCountsForCityVisit) Spoken.Add(NpcId);
	if (OrdersModel) OrdersModel->OnTalked(NpcId);
	MarkDirty();
}

void FAshfallSessionCore::Tick(float Dt, bool bPlaying, bool bRunning, bool bOutside, const TOptional<FVector>& PlayerPosition)
{
	if (!bReady || !(Dt >= 0.f)) return;
	Clock += Dt;
	if (bPlaying && SurvivalModel && SurvivalModel->Rules.bEnabled)
	{
		SurvivalModel->Tick(Dt, bRunning, bOutside);
		const float Loss = SurvivalModel->HealthLossPerSecond();
		float Current = 0.f, Max = 0.f;
		if (Loss > 0 && Hooks.Health && Hooks.Heal && Hooks.Health(Current, Max))
		{
			// Health.Drain(amount, floor): never below the floor, never a kill.
			const float Floor = FMath::Max(1.f, Max * SurvivalModel->Rules.HealthFloor);
			const float Drop = FMath::Min(Loss * Dt, FMath::Max(0.f, Current - Floor));
			if (Drop > 0) Hooks.Heal(-Drop);
		}
		const FString Warning = SurvivalModel->Announce();
		if (!Warning.IsEmpty())
		{
			Notify(Warning, TEXT("Field Pack"));
			CueSound(TEXT("unavailable"));
		}
	}
	if (NoticeTime > 0)
	{
		NoticeTime -= Dt;
		if (NoticeTime <= 0)
		{
			Notice.Reset();
			Changed.Broadcast();
		}
	}
	if (Radio.Tick(Dt, bPlaying)) Changed.Broadcast();
	if (PlayerPosition.IsSet() && CharacterModel)
	{
		const bool bNowInClinic = IsInInfirmaryClinic(PlayerPosition.GetValue());
		if (bNowInClinic != bInInfirmaryClinic)
		{
			bInInfirmaryClinic = bNowInClinic;
			if (bInInfirmaryClinic)
			{
				const TArray<FAshfallCharacterModifier> ClinicMods = {
					{ TEXT("medicine"), 20.f, 0.f },
					{ TEXT("nanotechnology"), 10.f, 0.f }
				};
				CharacterModel->SetEffects(TEXT("facility:infirmary_clinic"), &ClinicMods);
				Notify(TEXT("Nano-Infirmary Surgery Clinic active (+20 Medicine, +10 Nanotechnology — Mk II/III implants enabled)."), TEXT("Dr. Lee"));
			}
			else
			{
				CharacterModel->SetEffects(TEXT("facility:infirmary_clinic"), nullptr);
			}
		}
	}
	if (OrdersModel) OrdersModel->Tick(PrimerComplete(), Clock, PlayerPosition);
	JournalTimer -= Dt;
	if (JournalTimer <= 0.f)
	{
		JournalTimer = .25f;
		RebuildJournal();
	}
}

void FAshfallSessionCore::RebuildJournal()
{
	if (!JournalModel) return;
	FAshfallJournalInputs In;
	In.bCityComplete = bVisitedHill && Spoken.Num() >= 4 && bBoughtFlask && bSoldScrap && bLinked;
	In.CityObjective = CityObjective();
	In.bVisitedHill = bVisitedHill;
	In.SpokenCount = Spoken.Num();
	In.bBoughtFlask = bBoughtFlask;
	In.bSoldScrap = bSoldScrap;
	In.bLinked = bLinked;
	// The primer itself (BermsTutorial) is not ported; its step is the saved one.
	In.bHasPrimer = true;
	const int32 Step = AshfallBermsSteps().IndexOfByPredicate([this](const FString& S) { return Same(S, BermsStep); });
	In.PrimerStep = EAshfallPrimerStep(FMath::Clamp(Step, 0, int32(EAshfallPrimerStep::Complete)));
	PrimerGuidance(BermsStep, In.PrimerGuidanceKey, In.PrimerGuidanceLabel);
	In.LeasePrice = LeasePrice;
	In.HasFlag = [this](const FString& F) { return HasFlag(F); };
	In.NpcName = [this](const FString& Id) { return Hooks.NpcName ? Hooks.NpcName(Id) : FString(); };
	In.Orders = OrdersModel.Get();
	In.bCanDispatchPip = CanDispatchPip ? CanDispatchPip() : false;
	if (JobBoardModel || MissionSources.Num() > 0)
	{
		In.AddMissions = [this](TArray<FAshfallMission>& Missions)
		{
			if (JobBoardModel) JobBoardModel->AddJournalMissions(Missions, Pack);
			for (TPair<FString, TFunction<void(TArray<FAshfallMission>&)>>& S : MissionSources)
			{
				if (S.Value) S.Value(Missions);
			}
		};
	}
	JournalModel->Rebuild(In);
	for (const FString& Text : JournalModel->TakeNotices()) Notify(Text, TEXT("Journal"));
	if (JournalModel->ConsumeChanged())
	{
		const FString Tracked = JournalModel->TrackedId() + (JournalModel->TrackedChosen() ? TEXT("!") : TEXT(""));
		// Only a different tracked mission needs a save (C# WardSaveGame.OnJournal).
		if (Tracked != SavedTracked)
		{
			SavedTracked = Tracked;
			MarkDirty();
		}
		Changed.Broadcast();
	}
}

// ------------------------------------------------------------------ save

FString FAshfallSessionCore::SavePath() const
{
	return FPaths::Combine(SaveDirectory, SaveFileName);
}

void FAshfallSessionCore::UpdateLivePlayerPose(const FVector& FeetUnity, float YawUnity, float PitchUnity)
{
	if (!bStarted || bSavedPlayerPosePending)
	{
		return;
	}
	if (!FMath::IsFinite(FeetUnity.X) || !FMath::IsFinite(FeetUnity.Y) || !FMath::IsFinite(FeetUnity.Z)
		|| !FMath::IsFinite(YawUnity) || !FMath::IsFinite(PitchUnity))
	{
		return;
	}
	SavedPlayerFeetUnityValue = FeetUnity;
	SavedPlayerYawUnityValue = YawUnity;
	SavedPlayerPitchUnityValue = PitchUnity;
	bHasSavedPlayerPose = true;
}

void FAshfallSessionCore::ClearSavedPlayerPose()
{
	bHasSavedPlayerPose = false;
	bSavedPlayerPosePending = false;
	SavedPlayerFeetUnityValue = FVector::ZeroVector;
	SavedPlayerYawUnityValue = 0.f;
	SavedPlayerPitchUnityValue = 8.f;
}

bool FAshfallSessionCore::HasSave() const
{
	return !SaveDirectory.IsEmpty() && IFileManager::Get().FileExists(*SavePath());
}

FAshfallSaveData FAshfallSessionCore::Capture() const
{
	FAshfallSaveData Data;
	Data.Sections = Passthrough;
	for (const TPair<FString, FSaveSection>& S : SaveSections)
	{
		if (!S.Value.Capture) continue;
		const TSharedPtr<FJsonValue> V = S.Value.Capture();
		if (V.IsValid()) Data.Sections.Add(S.Key, V); else Data.Sections.Remove(S.Key);
	}
	Data.Version = FAshfallSaveData::CurrentVersion;
	Data.SavedUtc = FDateTime::UtcNow().ToIso8601();
	Data.Build = TEXT("unreal");
	Data.Credits = Pack.GetCredits();
	Data.Purchases = Pack.GetPurchases();
	Data.Sales = Pack.GetSales();
	TArray<FAshfallShopModel::FChange> Carried = Pack.Carried();
	Carried.Sort([](const FAshfallShopModel::FChange& A, const FAshfallShopModel::FChange& B) { return A.Key.ToString().Compare(B.Key.ToString(), ESearchCase::CaseSensitive) < 0; });
	for (const FAshfallShopModel::FChange& C : Carried) Data.Items.Emplace(C.Key, C.Value);
	Data.BermsStep = BermsStep;
	Data.bHasPistol = HasPistol();
	if (!bReady) return Data;
	Data.SetObject(TEXT("crafting"), CraftingModel->Capture().ToJson());
	Data.SetObject(TEXT("loot"), LootModel->Capture().ToJson());
	Data.SetObject(TEXT("orders"), OrdersModel->Capture().ToJson());
	if (JobBoardModel) Data.SetObject(TEXT("jobs"), JobBoardModel->Capture());
	Data.SetObject(TEXT("character"), CharacterModel->Capture().ToJson());
	Data.SetObject(TEXT("lattice"), LatticeModel->Capture().ToJson());
	TArray<TSharedPtr<FJsonValue>> HotbarRows;
	for (const FAshfallHotbarEntry& E : Hotbar->Capture()) HotbarRows.Add(MakeShared<FJsonValueObject>(E.ToJson()));
	Data.SetArray(TEXT("hotbar"), HotbarRows);
	Data.Stash = StashModel->Capture();
	Data.SetObject(TEXT("survival"), SurvivalModel->Capture().ToJson());
	if (JournalModel) Data.SetObject(TEXT("journal"), JournalModel->Capture().ToJson());
	// City visit (C# CityVisitState).
	TSharedRef<FJsonObject> City = MakeShared<FJsonObject>();
	City->SetBoolField(TEXT("visitedHill"), bVisitedHill);
	City->SetBoolField(TEXT("boughtFlask"), bBoughtFlask);
	City->SetBoolField(TEXT("soldScrap"), bSoldScrap);
	City->SetBoolField(TEXT("linked"), bLinked);
	auto Sorted = [](const TSet<FString>& Set)
	{
		TArray<FString> A = Set.Array();
		A.Sort([](const FString& X, const FString& Y) { return X.Compare(Y, ESearchCase::CaseSensitive) < 0; });
		TArray<TSharedPtr<FJsonValue>> Out;
		for (const FString& S : A) Out.Add(MakeShared<FJsonValueString>(S));
		return Out;
	};
	City->SetArrayField(TEXT("spoken"), Sorted(Spoken));
	City->SetStringField(TEXT("selectedDestination"), SelectedDestination);
	City->SetStringField(TEXT("lastDiscovery"), LastDiscovery);
	City->SetArrayField(TEXT("flags"), Sorted(Flags));
	Data.SetObject(TEXT("city"), City);
	const FAshfallAssemblyTicket* Ticket = CraftingModel->OpenTicket();
	Data.BenchJob = Ticket && !CraftingModel->AssemblyBlob.IsEmpty() ? CraftingModel->AssemblyBlob : FString();
	Data.UnlockedTerminals = UnlockedTerminals.Array();
	Data.UnlockedTerminals.Sort([](const FString& X, const FString& Y) { return X.Compare(Y, ESearchCase::CaseSensitive) < 0; });
	Data.LastTerminalId = LastTerminalId;
	Data.LockedItems = LocksModel->Capture();
	if (bHasSavedPlayerPose)
	{
		TSharedRef<FJsonObject> Pose = MakeShared<FJsonObject>();
		Pose->SetNumberField(TEXT("x"), SavedPlayerFeetUnityValue.X);
		Pose->SetNumberField(TEXT("y"), SavedPlayerFeetUnityValue.Y);
		Pose->SetNumberField(TEXT("z"), SavedPlayerFeetUnityValue.Z);
		Pose->SetNumberField(TEXT("yaw"), SavedPlayerYawUnityValue);
		Pose->SetNumberField(TEXT("pitch"), SavedPlayerPitchUnityValue);
		Data.SetObject(TEXT("playerPose"), Pose);
	}
	return Data;
}

TArray<FString> FAshfallSessionCore::Apply(const FAshfallSaveData& Data)
{
	TArray<FString> Skipped;
	if (!bReady) return Skipped;
	TGuardValue<bool> Applying(bApplying, true);
	auto Known = [this](FName Id) { return KnownItem(Id); };

	TArray<FAshfallShopModel::FChange> Items;
	for (const FAshfallItemStack& S : Data.Items)
	{
		if (S.ItemId.IsNone()) continue;
		if (!KnownItem(S.ItemId)) Skipped.Add(S.ItemId.ToString());
		Items.Emplace(S.ItemId, S.Quantity);
	}
	Pack.Restore(Data.Credits, Data.Purchases, Data.Sales, Items);

	const TSharedPtr<FJsonObject> CharacterJson = Data.Object(TEXT("character"));
	if (CharacterJson.IsValid())
	{
		const FAshfallCharacterState State = FAshfallCharacterState::FromJson(CharacterJson);
		Skipped.Append(CharacterModel->Restore(&State));
	}
	else
	{
		Skipped.Append(CharacterModel->Restore(nullptr));
	}
	const TSharedPtr<FJsonObject> CraftingJson = Data.Object(TEXT("crafting"));
	if (CraftingJson.IsValid())
	{
		const FAshfallCraftingState State = FAshfallCraftingState::FromJson(CraftingJson);
		Skipped.Append(CraftingModel->Restore(&State));
	}
	else
	{
		Skipped.Append(CraftingModel->Restore(nullptr));
	}
	// The bench job's own record goes with its ticket (a blob without a ticket is dropped).
	CraftingModel->AssemblyBlob = CraftingModel->OpenTicket() ? Data.BenchJob : FString();
	const TSharedPtr<FJsonObject> LootJson = Data.Object(TEXT("loot"));
	if (LootJson.IsValid())
	{
		const FAshfallLootState State = FAshfallLootState::FromJson(LootJson);
		if (!LootModel->Restore(&State)) Skipped.Add(TEXT("loot generator state"));
	}
	BermsStep = Data.BermsStep.IsEmpty() ? FString(TEXT("Approach")) : Data.BermsStep;
	const TSharedPtr<FJsonObject> OrdersJson = Data.Object(TEXT("orders"));
	if (OrdersJson.IsValid())
	{
		const FAshfallFieldOrderState State = FAshfallFieldOrderState::FromJson(OrdersJson);
		OrdersModel->Restore(&State);
	}
	else
	{
		OrdersModel->Restore(nullptr);
	}
	if (JobBoardModel)
	{
		JobBoardModel->Apply(Data.Object(TEXT("jobs")));
	}
	// A field rifle from an earlier catalog's starting pack is withdrawn until Ossa's Long Arm order builds one.
	if (!OrdersModel->Progress().Completed(TEXT("order_long_arm")) && Pack.Quantity(TEXT("field_rifle")) > 0 && CharacterModel->Equipped(TEXT("primary")) != FName(TEXT("field_rifle")))
	{
		FString Reason;
		if (Pack.TryApply({ FAshfallShopModel::FChange(TEXT("field_rifle"), -Pack.Quantity(TEXT("field_rifle"))) }, 0, Reason))
		{
			Skipped.Add(TEXT("a test-issue field rifle (Ossa's Long Arm order builds yours)"));
		}
	}
	// City visit and flags.
	ResetCityVisit();
	Flags.Reset();
	if (const TSharedPtr<FJsonObject> City = Data.Object(TEXT("city")))
	{
		bVisitedHill = AshfallJson::GetBool(City, TEXT("visitedHill"));
		bBoughtFlask = AshfallJson::GetBool(City, TEXT("boughtFlask"));
		bSoldScrap = AshfallJson::GetBool(City, TEXT("soldScrap"));
		bLinked = AshfallJson::GetBool(City, TEXT("linked"));
		for (const FString& S : AshfallJson::GetStringArray(City, TEXT("spoken"))) if (!S.IsEmpty()) Spoken.Add(S);
		SelectedDestination = AshfallJson::GetString(City, TEXT("selectedDestination"));
		LastDiscovery = AshfallJson::GetString(City, TEXT("lastDiscovery"));
		for (const FString& F : AshfallJson::GetStringArray(City, TEXT("flags"))) if (!F.IsEmpty()) Flags.Add(F);
	}
	if (const TSharedPtr<FJsonObject> LatticeJson = Data.Object(TEXT("lattice")))
	{
		const FAshfallLatticeState State = FAshfallLatticeState::FromJson(LatticeJson);
		LatticeModel->Restore(&State, true);
	}
	else
	{
		LatticeModel->Restore(nullptr, true);
	}
	if (Data.Sections.Contains(TEXT("hotbar")))
	{
		TArray<FAshfallHotbarEntry> Entries;
		for (const TSharedPtr<FJsonValue>& V : Data.Array(TEXT("hotbar")))
		{
			if (V.IsValid() && V->Type == EJson::Object) Entries.Add(FAshfallHotbarEntry::FromJson(V->AsObject()));
		}
		Hotbar->Restore(&Entries);
	}
	else
	{
		Hotbar->Restore(nullptr);
	}
	for (const FName& Id : StashModel->Restore(Data.Stash, Known)) Skipped.Add(Id.ToString());
	if (JournalModel)
	{
		const FAshfallJournalState State = FAshfallJournalState::FromJson(Data.Object(TEXT("journal")));
		JournalModel->Restore(&State);
		SavedTracked = JournalModel->TrackedId() + (JournalModel->TrackedChosen() ? TEXT("!") : TEXT(""));
	}
	UnlockedTerminals.Reset();
	for (const FString& T : Data.UnlockedTerminals) if (!T.IsEmpty()) UnlockedTerminals.Add(T);
	LastTerminalId = UnlockedTerminals.Contains(Data.LastTerminalId) ? Data.LastTerminalId : FString();
	for (const FName& Id : LocksModel->Restore(Data.LockedItems, Known)) Skipped.Add(TEXT("lock on ") + Id.ToString());
	if (const TSharedPtr<FJsonObject> SurvivalJson = Data.Object(TEXT("survival")))
	{
		const FAshfallSurvivalState State = FAshfallSurvivalState::FromJson(SurvivalJson);
		SurvivalModel->Restore(&State);
	}
	else
	{
		SurvivalModel->Restore(nullptr);
	}
	ClearSavedPlayerPose();
	if (const TSharedPtr<FJsonObject> PoseJson = Data.Object(TEXT("playerPose")))
	{
		double PX = 0.0, PY = 0.0, PZ = 0.0;
		if (PoseJson->TryGetNumberField(TEXT("x"), PX)
			&& PoseJson->TryGetNumberField(TEXT("y"), PY)
			&& PoseJson->TryGetNumberField(TEXT("z"), PZ)
			&& FMath::IsFinite(PX) && FMath::IsFinite(PY) && FMath::IsFinite(PZ))
		{
			const float PYaw = float(AshfallJson::GetNumber(PoseJson, TEXT("yaw"), 0.0));
			const float PPitch = float(AshfallJson::GetNumber(PoseJson, TEXT("pitch"), 8.0));
			SavedPlayerFeetUnityValue = FVector(PX, PY, PZ);
			SavedPlayerYawUnityValue = FMath::IsFinite(PYaw) ? PYaw : 0.f;
			SavedPlayerPitchUnityValue = FMath::IsFinite(PPitch) ? PPitch : 8.f;
			bHasSavedPlayerPose = true;
			bSavedPlayerPosePending = true;
		}
	}
	// Sections this build does not own yet (map, expedition, yardMule, vehicles, pip, ...) are kept for the next save.
	Passthrough.Reset();
	static const TCHAR* Owned[] = { TEXT("crafting"), TEXT("loot"), TEXT("orders"), TEXT("jobs"), TEXT("character"), TEXT("lattice"), TEXT("hotbar"),
		TEXT("survival"), TEXT("city"), TEXT("journal"), TEXT("playerPose") };
	for (const TPair<FString, TSharedPtr<FJsonValue>>& S : Data.Sections)
	{
		bool bOwned = false;
		for (const TCHAR* O : Owned) bOwned |= Same(S.Key, O);
		if (!bOwned) Passthrough.Add(S.Key, S.Value);
	}
	CarryCache.Reset();
	OrdersModel->MarkDirty();
	// Owned extension sections (vehicles, Pip): still inside the Apply guard, so they mark nothing dirty.
	for (TPair<FString, FSaveSection>& S : SaveSections)
	{
		if (!S.Value.Apply) continue;
		const TSharedPtr<FJsonValue>* V = Data.Sections.Find(S.Key);
		S.Value.Apply(V ? *V : TSharedPtr<FJsonValue>());
	}
	bDirty = false;
	Changed.Broadcast();
	return Skipped;
}

bool FAshfallSessionCore::SaveNow(const FString& Reason)
{
	if (!bReady || SaveDirectory.IsEmpty()) return false;
	FString Error;
	if (!FAshfallSaveFile::Write(SavePath(), Capture(), Error))
	{
		LastSaveError = Error;
		UE_LOG(LogAshfallGame, Warning, TEXT("Ward save failed: %s"), *Error);
		return false;
	}
	LastSaveError.Reset();
	LastSaveReason = Reason;
	++SaveCount;
	Saved.Broadcast(Reason);
	return true;
}

void FAshfallSessionCore::AutosaveIfDirty()
{
	if (bDirty && bStarted)
	{
		bDirty = false;
		SaveNow(TEXT("autosave"));
	}
}

bool FAshfallSessionCore::Continue()
{
	if (!bReady || bStarted) return false;
	FAshfallSaveData Data;
	FString Error;
	if (!FAshfallSaveFile::TryRead(SavePath(), Data, Error))
	{
		const FString Kept = FAshfallSaveFile::Quarantine(SavePath());
		bStarted = true;
		Notify(FString::Printf(TEXT("Your saved game could not be loaded (%s), so a new game has started."), *Error)
			+ (Kept.IsEmpty() ? TEXT("") : TEXT(" The unreadable file was kept beside your saves, not deleted.")), TEXT("Ward"));
		SaveNow(TEXT("new game after unreadable save"));
		return false;
	}
	TArray<FString> Skipped = Apply(Data);
	bStarted = true;
	const FAshfallFieldOrder* Order = OrdersModel->Progress().Current();
	FString Unique;
	{
		TArray<FString> Distinct;
		for (const FString& S : Skipped) Distinct.AddUnique(S);
		Unique = FString::Join(Distinct, TEXT(", "));
	}
	const bool bAtHome = !bHasSavedPlayerPose && HasFlag(LeasedFlag) && HasFlag(RestedFlag);
	Notify(FString(bAtHome ? TEXT("You wake in your container home.") : TEXT("Welcome back to Ward.")) + TEXT(" Progress restored")
		+ (Order ? FString::Printf(TEXT(" · field order: %s"), *Order->Title) : FString()) + TEXT(".")
		+ (Skipped.Num() > 0 ? FString::Printf(TEXT(" Some saved entries no longer exist and were skipped: %s."), *Unique) : FString()), TEXT("Ward"));
	return true;
}

void FAshfallSessionCore::NewGame()
{
	if (!bReady) return;
	FAshfallSaveFile::KeepPrevious(SavePath());
	if (bStarted)
	{
		NewSession();
	}
	ClearSavedPlayerPose();
	bStarted = true;
	RebuildJournal();
	SaveNow(TEXT("new game"));
}

FString FAshfallSessionCore::Summary() const
{
	if (!HasSave()) return FString();
	FAshfallSaveData Data;
	FString Error;
	if (!FAshfallSaveFile::TryRead(SavePath(), Data, Error)) return TEXT("The saved game cannot be read; Continue starts a new game.");
	const TSharedPtr<FJsonObject> Orders = Data.Object(TEXT("orders"));
	const int32 Index = Orders.IsValid() ? AshfallJson::GetInt(Orders, TEXT("index"), -1) : -1;
	FString Progress;
	const int32 Count = OrderData.IsValid() ? OrderData->Orders.Num() : 0;
	if (Count > 0 && Index >= 0 && Index < Count) Progress = FString::Printf(TEXT("Field order %d/%d · %s"), Index + 1, Count, *OrderData->Orders[Index].Title);
	else if (Count > 0 && Index >= Count) Progress = TEXT("Free hunting in the Outer Berms");
	else Progress = !Data.BermsStep.IsEmpty() && !Same(Data.BermsStep, TEXT("Approach")) ? TEXT("Outer Berms primer") : TEXT("Arrived at East Gate");
	FString When;
	FDateTime SavedAt;
	if (FDateTime::ParseIso8601(*Data.SavedUtc, SavedAt))
	{
		When = TEXT(" · saved ") + SavedWhen(SavedAt + (FDateTime::Now() - FDateTime::UtcNow()));
	}
	return Progress + FString::Printf(TEXT(" · %d cr"), Data.Credits) + When;
}

// ------------------------------------------------------------------ dev commands

bool FAshfallSessionCore::HandleDevCommand(const FString& Name, const TSharedPtr<FJsonObject>& Args, bool bAdjustable, FString& OutError)
{
	using namespace AshfallCore;
	OutError.Reset();
	for (TPair<FString, TFunction<bool(const FString&, const TSharedPtr<FJsonObject>&, FString&)>>& H : CommandHandlers)
		if (H.Value && H.Value(Name, Args, OutError)) return true;
	static const TCHAR* NeedState = TEXT("This adjustment needs Play, Paused, Inventory or Shop.");
	if (!bReady)
	{
		if (Name.StartsWith(TEXT("dev."))) { OutError = Fail(TEXT("unavailable"), TEXT("The session data is not loaded.")); return true; }
		return false;
	}
	const bool bItem = Name == TEXT("dev.item.grant") || Name == TEXT("dev.item.remove");
	const bool bCredits = Name == TEXT("dev.credits.grant") || Name == TEXT("dev.credits.remove") || Name == TEXT("dev.credits.set");
	if (bItem || bCredits)
	{
		if (!bAdjustable) { OutError = Fail(TEXT("invalid_state"), NeedState); return true; }
		FString Message;
		bool bOk = false;
		if (bItem)
		{
			FString Id;
			if (!String(Args, TEXT("itemId"), Id) || !IsId(Id) || !Pack.Spec(FName(*Id))) { OutError = Fail(TEXT("unknown_item"), TEXT("Only items in the catalogue can be adjusted.")); return true; }
			int32 N = 0;
			if (!Integer(Args, TEXT("quantity"), 1, 99, N)) { OutError = Fail(TEXT("invalid_range"), TEXT("Use an integer from 1-99 items or 1-10000 credits.")); return true; }
			bOk = Name == TEXT("dev.item.grant") ? Pack.Grant(FName(*Id), N, 0, Message) : Pack.Remove(FName(*Id), N, Message);
		}
		else if (Name == TEXT("dev.credits.set"))
		{
			int32 N = 0;
			if (!Integer(Args, TEXT("amount"), 0, 1000000, N)) { OutError = Fail(TEXT("invalid_range"), TEXT("Use an integer from 0-1000000 credits.")); return true; }
			bOk = Pack.TryApply({}, N - Pack.GetCredits(), Message);
			if (bOk) Message = FString::Printf(TEXT("Credits set to %d."), N);
		}
		else
		{
			int32 N = 0;
			if (!Integer(Args, TEXT("amount"), 1, 10000, N)) { OutError = Fail(TEXT("invalid_range"), TEXT("Use an integer from 1-99 items or 1-10000 credits.")); return true; }
			bOk = Name == TEXT("dev.credits.grant") ? Pack.Grant(NAME_None, 0, N, Message) : Pack.RemoveCredits(N, Message);
		}
		if (!bOk) { OutError = Fail(Name.EndsWith(TEXT("remove")) ? TEXT("insufficient") : TEXT("overflow"), Message); return true; }
		if (OrdersModel) OrdersModel->MarkDirty();
		MarkDirty();
		Notify(Message, TEXT("Dev"));
		return true;
	}
	if (Name == TEXT("dev.ui.xp"))
	{
		const TSharedPtr<FJsonValue> V = Args.IsValid() ? Args->TryGetField(TEXT("amount")) : nullptr;
		if (!V.IsValid() || V->Type != EJson::Number || V->AsNumber() != FMath::RoundToDouble(V->AsNumber())) { OutError = Fail(TEXT("invalid_argument"), TEXT("amount must be an integer.")); return true; }
		int32 N = 0;
		if (!Integer(Args, TEXT("amount"), 1, 10000, N)) { OutError = Fail(TEXT("invalid_range"), TEXT("amount is 1-10000.")); return true; }
		FString Reason;
		if (!CharacterModel->GrantExperience(N, Reason)) { OutError = Fail(TEXT("refused"), Reason); return true; }
		Notify(FString::Printf(TEXT("+%d XP"), N), TEXT("Dev"));
		return true;
	}
	if (Name == TEXT("dev.survival.set"))
	{
		float Food = SurvivalModel->Food(), Water = SurvivalModel->Water();
		if (Has(Args, TEXT("food")) && !Number(Args, TEXT("food"), 0, 100, false, Food)) { OutError = Fail(TEXT("invalid_range"), TEXT("Food must be finite, from 0 to 100.")); return true; }
		if (Has(Args, TEXT("water")) && !Number(Args, TEXT("water"), 0, 100, false, Water)) { OutError = Fail(TEXT("invalid_range"), TEXT("Water must be finite, from 0 to 100.")); return true; }
		FAshfallSurvivalState State;
		State.Food = Food;
		State.Water = Water;
		State.bSaved = true;
		SurvivalModel->Restore(&State);
		Notify(FString::Printf(TEXT("survival food %d water %d"), RoundToInt(Food), RoundToInt(Water)), TEXT("Dev"));
		return true;
	}
	if (Name == TEXT("dev.recipe.identify"))
	{
		FString Topic, Recipe;
		const bool bTopic = String(Args, TEXT("topic"), Topic);
		const bool bRecipe = String(Args, TEXT("recipeId"), Recipe);
		if (bTopic == bRecipe) { OutError = Fail(TEXT("invalid_argument"), TEXT("Give exactly one of topic (npc_ossa:servo_look) or recipeId.")); return true; }
		if (bTopic)
		{
			if (!IsTopic(Topic)) { OutError = Fail(TEXT("invalid_argument"), TEXT("Topic is npc id:dialogue node id.")); return true; }
			CraftingModel->Identify(Topic);
		}
		else if (!IsId(Recipe) || !CraftingModel->Recipe(Recipe)) { OutError = Fail(TEXT("unknown_recipe"), TEXT("Only recipes in the live crafting catalogue can be unlocked.")); return true; }
		else CraftingModel->Unlock(Recipe);
		Notify(TEXT("Schematic identified."), TEXT("Dev"));
		return true;
	}
	if (Name == TEXT("dev.weapon.condition"))
	{
		FString WeaponId = TEXT("weapon_scrap_pistol");
		String(Args, TEXT("weaponId"), WeaponId);
		FAshfallWeaponLoadout* Loadout = CraftingModel->GetLoadout(WeaponId);
		if (!Loadout || !Loadout->HasCondition()) { OutError = Fail(TEXT("unknown_weapon"), TEXT("That weapon has no condition.")); return true; }
		bool bFull = false;
		if (Args.IsValid() && Args->TryGetBoolField(TEXT("full"), bFull) && bFull)
		{
			Loadout->ResetCondition();
			Notify(TEXT("Weapon condition restored."), TEXT("Dev"));
			return true;
		}
		float Max = Loadout->MaxDurability(), Dur = Loadout->Durability();
		int32 Repairs = Loadout->Repairs();
		if (Has(Args, TEXT("maxDurability")) && !Number(Args, TEXT("maxDurability"), 0, 100000, false, Max)) { OutError = Fail(TEXT("invalid_range"), TEXT("maxDurability must be finite and 0..100000.")); return true; }
		if (Has(Args, TEXT("durability")) && !Number(Args, TEXT("durability"), 0, 100000, false, Dur)) { OutError = Fail(TEXT("invalid_range"), TEXT("durability must be finite and 0..100000.")); return true; }
		if (Has(Args, TEXT("repairs")) && !Integer(Args, TEXT("repairs"), 1, 100, Repairs)) { OutError = Fail(TEXT("invalid_range"), TEXT("repairs must be an integer 1..100.")); return true; }
		Loadout->SetCondition(Dur, Max, Repairs);
		Notify(TEXT("Weapon condition set."), TEXT("Dev"));
		return true;
	}
	if (Name == TEXT("dev.carry.remove") || Name == TEXT("dev.carry.equip") || Name == TEXT("dev.carry.fit"))
	{
		if (!bAdjustable) { OutError = Fail(TEXT("invalid_state"), NeedState); return true; }
		FString Slot, Id, Message;
		String(Args, TEXT("slot"), Slot);
		String(Args, TEXT("itemId"), Id);
		int32 Socket = 0;
		bool bOk = false;
		if (Name == TEXT("dev.carry.remove"))
		{
			if (Slot.IsEmpty() || !Integer(Args, TEXT("socketIndex"), 0, 32, Socket)) { OutError = Fail(TEXT("invalid_argument"), TEXT("Give slot and socketIndex (0 to 32).")); return true; }
			bOk = CharacterModel->TryRemoveModification(Slot, Socket, Message);
		}
		else
		{
			if (Slot.IsEmpty() || Id.IsEmpty()) { OutError = Fail(TEXT("invalid_argument"), TEXT("Give itemId and slot.")); return true; }
			if (Name == TEXT("dev.carry.equip")) bOk = CharacterModel->TryEquip(FName(*Id), Slot, Message);
			else
			{
				if (!Integer(Args, TEXT("socketIndex"), 0, 32, Socket)) { OutError = Fail(TEXT("invalid_range"), TEXT("socketIndex must be an integer from 0 to 32.")); return true; }
				bOk = CharacterModel->TryInstallModification(Slot, Socket, FName(*Id), Message);
			}
		}
		if (!bOk) { OutError = Fail(TEXT("refused"), Message); return true; }
		Notify(Name + TEXT(" ") + (Id.IsEmpty() ? FString::Printf(TEXT("%s[%d]"), *Slot, Socket) : Id + TEXT(" on ") + Slot), TEXT("Dev"));
		return true;
	}
	if (FAshfallCraftDevCommands::Handles(Name))
	{
		if (!bAdjustable) { OutError = Fail(TEXT("invalid_state"), NeedState); return true; }
		TMap<FString, FString> Flat;
		if (Args.IsValid())
		{
			for (const auto& F : Args->Values)
			{
				FString S;
				if (F.Value.IsValid() && F.Value->TryGetString(S)) Flat.Add(FString(F.Key), S);
			}
		}
		FString Code, Error, DevNotice;
		bool bCool = false;
		if (!FAshfallCraftDevCommands::Execute(*CraftingModel, Name, Flat, Code, Error, DevNotice, bCool)) { OutError = Fail(*Code, Error); return true; }
		if (!DevNotice.IsEmpty()) Notify(DevNotice, TEXT("Dev"));
		return true;
	}
	if (Name == TEXT("dev.ui.save") || Name == TEXT("dev.save"))
	{
		FString Reason = TEXT("qa");
		String(Args, TEXT("reason"), Reason);
		if (!SaveNow(Reason)) OutError = Fail(TEXT("unavailable"), TEXT("The save is not ready."));
		return true;
	}
	if (Name == TEXT("dev.interaction.resetCityVisit"))
	{
		if (!bAdjustable) { OutError = Fail(TEXT("invalid_state"), TEXT("City visit reset requires Play or Paused.")); return true; }
		bVisitedHill = bBoughtFlask = bSoldScrap = bLinked = false;
		Spoken.Reset();
		SelectedDestination.Reset();
		Notify(TEXT("City visit and dialogue flags reset; inventory and tutorial unchanged."), TEXT("Dev"));
		return true;
	}
	if (Name.StartsWith(TEXT("dev.jobs.")))
	{
		if (!bAdjustable) { OutError = Fail(TEXT("invalid_state"), NeedState); return true; }
		if (!JobBoardModel) { OutError = Fail(TEXT("unavailable"), TEXT("Job board is not initialized.")); return true; }
		FString Msg;
		if (Name == TEXT("dev.jobs.accept"))
		{
			FString Id;
			if (!String(Args, TEXT("id"), Id)) { OutError = Fail(TEXT("bad_args"), TEXT("Missing job id.")); return true; }
			if (!JobBoardModel->Accept(Id, Msg)) { OutError = Fail(TEXT("refused"), Msg); return true; }
			MarkDirty();
			Notify(Msg, TEXT("Dev"));
			return true;
		}
		if (Name == TEXT("dev.jobs.abandon"))
		{
			FString Id;
			if (!String(Args, TEXT("id"), Id)) { OutError = Fail(TEXT("bad_args"), TEXT("Missing job id.")); return true; }
			if (!JobBoardModel->Abandon(Id, Msg)) { OutError = Fail(TEXT("refused"), Msg); return true; }
			MarkDirty();
			Notify(Msg, TEXT("Dev"));
			return true;
		}
		if (Name == TEXT("dev.jobs.turn_in"))
		{
			FString Id;
			if (!String(Args, TEXT("id"), Id)) { OutError = Fail(TEXT("bad_args"), TEXT("Missing job id.")); return true; }
			int32 Credits = 0; FName RewardItem; int32 RewardQty = 0;
			if (!JobBoardModel->TurnIn(Id, Pack, CraftingModel.Get(), LootModel.Get(), Credits, RewardItem, RewardQty, Msg))
			{
				OutError = Fail(TEXT("refused"), Msg);
				return true;
			}
			MarkDirty();
			Notify(Msg, TEXT("Dev"));
			return true;
		}
		if (Name == TEXT("dev.jobs.kill"))
		{
			FString DroidId;
			if (!String(Args, TEXT("droidId"), DroidId)) { OutError = Fail(TEXT("bad_args"), TEXT("Missing droidId.")); return true; }
			const TArray<FString> Notices = JobBoardModel->RecordKill(DroidId);
			MarkDirty();
			Notify(Notices.Num() > 0 ? FString::Join(Notices, TEXT(" ")) : FString::Printf(TEXT("Recorded kill: %s."), *DroidId), TEXT("Dev"));
			return true;
		}
	}
	return false;
}

void FAshfallSessionCore::AppendSnapshot(const TSharedRef<FJsonObject>& Session) const
{
	if (!bReady) return;
	for (const TPair<FString, TFunction<void(const TSharedRef<FJsonObject>&)>>& C : SnapshotContributors) if (C.Value) C.Value(Session);
	Session->SetNumberField(TEXT("level"), CharacterModel->Level());
	Session->SetNumberField(TEXT("experience"), CharacterModel->Experience());
	Session->SetNumberField(TEXT("packWeight"), Pack.PackWeightKg());
	Session->SetNumberField(TEXT("carryCapacity"), CharacterModel->CarryCapacity());
	Session->SetNumberField(TEXT("food"), SurvivalModel->Food());
	Session->SetNumberField(TEXT("water"), SurvivalModel->Water());
	Session->SetStringField(TEXT("bermsStep"), BermsStep);
	Session->SetBoolField(TEXT("visitedHill"), bVisitedHill);
	Session->SetBoolField(TEXT("linked"), bLinked);
	Session->SetBoolField(TEXT("leased"), IsLeased());
	Session->SetStringField(TEXT("objective"), CityObjective());
	const FAshfallFieldOrder* Order = OrdersModel->Progress().Current();
	Session->SetStringField(TEXT("order"), Order ? Order->Id : FString());
	Session->SetStringField(TEXT("orderStage"), AshfallOrderStageName(FAshfallOrdersQuestState::Stage(OrdersModel.Get())));
	Session->SetStringField(TEXT("radio"), Radio.Text());
	Session->SetStringField(TEXT("radioSpeaker"), Radio.Speaker());
	TArray<TSharedPtr<FJsonValue>> Bar;
	for (int32 Slot = 1; Slot <= FAshfallHotbarModel::Slots; ++Slot)
	{
		const FName Id = Hotbar->Item(Slot);
		Bar.Add(MakeShared<FJsonValueString>(Id.IsNone() ? Hotbar->Program(Slot) : Id.ToString()));
	}
	Session->SetArrayField(TEXT("hotbar"), Bar);
	TSharedRef<FJsonObject> Locker = MakeShared<FJsonObject>();
	for (const TPair<FName, int32>& S : StashModel->Stored()) Locker->SetNumberField(S.Key.ToString(), S.Value);
	Session->SetObjectField(TEXT("stash"), Locker);
	TArray<TSharedPtr<FJsonValue>> Known;
	for (const FString& R : CraftingModel->KnownRecipes()) Known.Add(MakeShared<FJsonValueString>(R));
	Session->SetArrayField(TEXT("knownRecipes"), Known);
	Session->SetNumberField(TEXT("saveCount"), SaveCount);
	Session->SetStringField(TEXT("lastSave"), LastSaveReason);
	Session->SetStringField(TEXT("savePath"), SavePath());
	if (JobBoardModel)
	{
		TSharedRef<FJsonObject> JobsObj = MakeShared<FJsonObject>();
		JobsObj->SetNumberField(TEXT("activeCount"), JobBoardModel->ActiveJobs().Num());
		JobsObj->SetNumberField(TEXT("totalCompleted"), JobBoardModel->TotalCompleted());
		TArray<TSharedPtr<FJsonValue>> ActiveArr;
		for (const FAshfallActiveJobState& S : JobBoardModel->ActiveJobs())
		{
			const FAshfallJobDefinition* Def = JobBoardModel->Catalog().FindJob(S.Id);
			if (!Def) continue;
			TSharedRef<FJsonObject> Entry = MakeShared<FJsonObject>();
			Entry->SetStringField(TEXT("id"), S.Id);
			Entry->SetNumberField(TEXT("kills"), S.Kills);
			Entry->SetNumberField(TEXT("needKills"), Def->RequiredKillCount);
			Entry->SetNumberField(TEXT("haveItems"), !Def->RequiredItemId.IsNone() ? Pack.Quantity(Def->RequiredItemId) : 0);
			Entry->SetNumberField(TEXT("needItems"), Def->RequiredItemCount);
			Entry->SetBoolField(TEXT("ready"), JobBoardModel->IsReadyToTurnIn(S.Id, Pack));
			ActiveArr.Add(MakeShared<FJsonValueObject>(Entry));
		}
		JobsObj->SetArrayField(TEXT("active"), ActiveArr);
		Session->SetObjectField(TEXT("jobs"), JobsObj);
	}
}

FString FAshfallSessionCore::SavedWhen(const FDateTime& LocalTime)
{
	// strftime style: FDateTime::ToString knows neither %e nor %b (it printed "e b 05:18").
	return LocalTime.ToFormattedString(TEXT("%e %b %H:%M")).TrimStart();
}

void FAshfallSessionCore::DriveCraftTimer(bool bAtBench, bool bRepairState)
{
	if (Timer)
	{
		Timer->Update(Clock, bAtBench, bRepairState);
	}
}

bool FAshfallSessionCore::BuyMagazine(FName Id, const FAshfallShopProfile& Profile, const FString& Vendor, FString& OutMessage)
{
	const FAshfallItemSpec* Spec = Pack.Spec(Id);
	FAshfallCraftingModel* Model = CraftingModel.Get();
	const TArray<const FAshfallCraftRecipe*> Taught = Model && Spec ? Model->MagazineRecipes(Id) : TArray<const FAshfallCraftRecipe*>();
	bool bOk = false;
	if (!Profile.bMagazines) { OutMessage = FString::Printf(TEXT("%s has no magazine shelf."), *Vendor); }
	else if (!Spec || !FAshfallMerchantStock::IsMagazine(*Spec) || Spec->BuyPrice <= 0 || Spec->bExcludeFromTrade) { OutMessage = TEXT("That magazine is not on the shelf."); }
	else if (!Model || Taught.Num() == 0) { OutMessage = FString::Printf(TEXT("%s has nothing your field slate can use yet."), *Spec->Name); }
	else if (Model->OwnsMagazine(Id)) { OutMessage = FString::Printf(TEXT("%s is already on your field slate."), *Spec->Name); }
	else if (Pack.GetCredits() < Spec->BuyPrice) { OutMessage = FString::Printf(TEXT("You need %d more credits for %s."), Spec->BuyPrice - Pack.GetCredits(), *Spec->Name); }
	else
	{
		FString Why;
		if (!Pack.TryApply({}, -Spec->BuyPrice, Why)) { OutMessage = TEXT("This trade cannot be completed."); }
		else
		{
			const TArray<const FAshfallCraftRecipe*> Learned = Model->ReadMagazine(Id);
			bOk = true;
			OutMessage = FString::Printf(TEXT("Downloaded %s for %d credits. "), *Spec->Name, Spec->BuyPrice) + FAshfallCraftingText::Discovered(Learned.Num() > 0 ? Learned : Taught)
				+ TEXT(" Make them at Brann's workbench in Salvage.");
			MarkDirty();
		}
	}
	Notify(OutMessage, Vendor);
	return bOk;
}

// ---- Anchor additions (2 Dec 2026, anchor area): Drop, and the primer's guidance keys for the journal's marker.

bool FAshfallSessionCore::DropItem(FName Id, int32 Count)
{
	const int32 Have = Pack.Quantity(Id);
	const FString Name = ItemName(Id);
	if (Have <= 0 || Count <= 0)
	{
		Notify(TEXT("You are not carrying that."), TEXT("Field Pack"));
		return false;
	}
	if (LocksModel && LocksModel->IsLocked(Id))
	{
		Notify(FString::Printf(TEXT("%s is locked. Unlock it to drop it."), *Name), TEXT("Field Pack"));
		CueSound(TEXT("unavailable"));
		return false;
	}
	const int32 N = FMath::Min(Count, Have);
	FString Message;
	if (!Pack.Remove(Id, N, Message))
	{
		Notify(Message, TEXT("Field Pack"));
		return false;
	}
	Notify(FString::Printf(TEXT("Dropped %d × %s."), N, *Name), TEXT("Field Pack"));
	if (OrdersModel) OrdersModel->MarkDirty();
	MarkDirty();
	Changed.Broadcast();
	return true;
}

void FAshfallSessionCore::PrimerGuidance(const FString& Step, FString& OutKey, FString& OutLabel)
{
	// Unity BermsTutorial: Approach -> the briefing Warden (Ossa), TakePistol -> the arms locker, FirstContact -> the
	// nearest live scrap drone (its encounter's place), Depot -> the machine depot; nothing after the primer.
	OutKey.Reset();
	OutLabel.Reset();
	if (Step == TEXT("Approach")) { OutKey = TEXT("npc:npc_ossa"); OutLabel = TEXT("WARDEN OSSA"); }
	else if (Step == TEXT("TakePistol")) { OutKey = TEXT("checkpoint_locker"); OutLabel = TEXT("ARMS LOCKER"); }
	else if (Step == TEXT("FirstContact")) { OutKey = TEXT("berms_first_contact"); OutLabel = TEXT("SCRAP DRONE"); }
	else if (Step == TEXT("Depot")) { OutKey = TEXT("depot_yard"); OutLabel = TEXT("MACHINE DEPOT"); }
}
