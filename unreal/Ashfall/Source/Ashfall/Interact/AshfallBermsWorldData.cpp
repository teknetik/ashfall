#include "Interact/AshfallBermsWorldData.h"

#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace AshfallBermsDataLocal
{
	TSharedPtr<FJsonObject> Obj(const TSharedPtr<FJsonObject>& O, const TCHAR* Key)
	{
		const TSharedPtr<FJsonObject>* Out = nullptr;
		return O.IsValid() && O->TryGetObjectField(Key, Out) && Out ? *Out : nullptr;
	}

	FString Str(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, const FString& Default = FString())
	{
		FString V;
		return O.IsValid() && O->TryGetStringField(Key, V) ? V : Default;
	}

	float Num(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, float Default)
	{
		double V = Default;
		return O.IsValid() && O->TryGetNumberField(Key, V) ? float(V) : Default;
	}

	int32 Int(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, int32 Default)
	{
		int32 V = Default;
		return O.IsValid() && O->TryGetNumberField(Key, V) ? V : Default;
	}

	bool Bool(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, bool Default)
	{
		bool V = Default;
		return O.IsValid() && O->TryGetBoolField(Key, V) ? V : Default;
	}

	FAshfallInteractPose Pose(const TSharedPtr<FJsonObject>& O, const FString& PathOverride = FString())
	{
		FAshfallInteractPose P;
		if (!O.IsValid()) return P;
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		P.bValid = true;
		if (O->TryGetArrayField(TEXT("position"), Arr) && Arr && Arr->Num() >= 3)
		{
			P.Position = FVector((*Arr)[0]->AsNumber(), (*Arr)[1]->AsNumber(), (*Arr)[2]->AsNumber());
		}
		if (O->TryGetArrayField(TEXT("rotation"), Arr) && Arr && Arr->Num() == 4)
		{
			P.Rotation = FQuat((*Arr)[0]->AsNumber(), (*Arr)[1]->AsNumber(), (*Arr)[2]->AsNumber(), (*Arr)[3]->AsNumber());
		}
		P.Yaw = Num(O, TEXT("yaw"), 0.f);
		P.Path = PathOverride.IsEmpty() ? Str(O, TEXT("path")) : PathOverride;
		return P;
	}

	FAshfallInteractPoint RescuePoint(const TSharedPtr<FJsonObject>& O, const TCHAR* DefaultPrompt)
	{
		FAshfallInteractPoint P;
		if (!O.IsValid()) return P;
		P.Pose = Pose(Obj(O, TEXT("transform")), Str(O, TEXT("path")));
		P.Prompt = Str(O, TEXT("prompt"), DefaultPrompt);
		P.Range = Num(O, TEXT("range"), 3.f);
		return P;
	}
}

const TArray<FAshfallFieldSlateEntry>& FAshfallFieldSlateCatalog::All()
{
	static const TArray<FAshfallFieldSlateEntry> Entries = {
		{ TEXT("slate_northgate_watch"), TEXT("Northgate Patrol Log 14"), TEXT("Warden Cpl. Halv"), TEXT("Northgate scrap · inner redoubt"),
			TEXT("Worker frames at Northgate are still running old ore-sorting schedules from before the Fall. They ignore scrap heaps until you step inside their sorting lane. Stashed spare plates in the redoubt strongbox before pulling back to the West Gate. Cipher 417."),
			TEXT("417"), TEXT("cache_northgate_cipher"), 1 },
		{ TEXT("slate_karaveen_manifest"), TEXT("Karaveen Waybill · Hauler Nine"), TEXT("Caravan Master Taro"), TEXT("Caravan ambush · east wash"),
			TEXT("Two crates of glazed cistern ware and bolt cloth bound for the south settlements that have no Quantum Tube branch. Lost our lead tractor to ranged gunners past the ambush ridge. If Warders find this wreck, leave the harness bolts\u2014take the dressings."),
			TEXT(""), TEXT(""), 1 },
		{ TEXT("slate_waystation_handoff"), TEXT("Waystation Relay Shift Note"), TEXT("Warden Sgt. Rell"), TEXT("Warden waystation · mid-Berms"),
			TEXT("Mid-Berms Lattice terminal dropped off the Ward link after third watch lost the relay key near the machine depot. Locked the spare supply crate before cycling back to the gate post. Anyone with the key: reset the crate latch with cipher 803."),
			TEXT("803"), TEXT("cache_waystation_cipher"), 2 },
		{ TEXT("slate_tube_branch_09"), TEXT("Cargo Conduit Log · Branch 09"), TEXT("Pre-Fall Logistics Tech"), TEXT("Fallen Tube pylon · southwest dunes"),
			TEXT("Automated goods-shunt on Branch 09 aborted mid-transfer when orbital receivers stopped answering. Vacuum containment held for six days before the pylon sheared. Freight canisters spilled across the lee slope\u2014refined alloy and sealed nanite stock."),
			TEXT(""), TEXT(""), 2 },
		{ TEXT("slate_nanofab_scrap_audit"), TEXT("Salvage Yield Memo"), TEXT("Brann · Salvage Bench"), TEXT("Scrapper camp · south road"),
			TEXT("Unarmoured runners do not last two bursts against mid-Berms gunners. Pull ballistic plates and canvas webbing from the inner wrecks first; once you have a base chest rig on, hunt ceramic inserts and nanoweave from the deeper strongboxes."),
			TEXT(""), TEXT(""), 2 },
		{ TEXT("slate_relay_knoll_stand"), TEXT("Last Watch at Relay Knoll"), TEXT("Warden Scout Dera"), TEXT("Relay knoll · high ridge"),
			TEXT("Dust front rolled in off the western rim and cut the gunners' optics in half. Used the squall to slip the line and bury our spare optics and trauma supplies in the knoll cipher box. Code 269. Hold the ridge when the wind rises."),
			TEXT("269"), TEXT("cache_knoll_cipher"), 2 },
		{ TEXT("slate_aquifer_loop"), TEXT("Automated Pump Schedule 4412"), TEXT("Corrupted Industrial AI"), TEXT("Aquifer derrick · north basin"),
			TEXT("DIRECTIVE 4412-B: MAINTAIN EXTRACTION QUOTA. UNSCHEDULED BIOLOGICAL OBSTRUCTIONS DETECTED AT PERIMETER. DISPATCHING SENTINEL UNITS TO CLEAR CONVEYOR RIGHT-OF-WAY. AWAITING CORPORATE OVERRIDE... [NO CARRIER]"),
			TEXT(""), TEXT(""), 3 },
		{ TEXT("slate_orbital_silence"), TEXT("Long-Band Telemetry Fragment"), TEXT("Unattributed Relay Archive"), TEXT("West fans outpost · outer rim"),
			TEXT("Supply freighters are forty-two cycles overdue. No corporate acknowledgement on any band. Half the engineers think the conglomerate collapsed; the rest argue Tir was quarantined once the factory AIs went feral. Either way, no one is coming to pull us out."),
			TEXT(""), TEXT(""), 3 },
	};
	return Entries;
}

const FAshfallFieldSlateEntry* FAshfallFieldSlateCatalog::Find(const FString& Id)
{
	for (const FAshfallFieldSlateEntry& E : All())
	{
		if (E.Id.Equals(Id, ESearchCase::CaseSensitive)) return &E;
	}
	return nullptr;
}

FString FAshfallBermsWorldData::DefaultPath()
{
	return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/Interact/berms_world.json"));
}

bool FAshfallBermsWorldData::LoadFile(const FString& Path)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		Error = FString::Printf(TEXT("cannot read %s"), *Path);
		return false;
	}
	return LoadString(Text);
}

bool FAshfallBermsWorldData::LoadString(const FString& Json)
{
	using namespace AshfallBermsDataLocal;
	TSharedPtr<FJsonObject> Root;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root.IsValid())
	{
		Error = TEXT("berms_world.json is not valid JSON");
		return false;
	}
	Slates.Reset(); Cairns.Reset(); LockedCaches.Reset(); FreightPoints.Reset(); Notices.Reset();
	WardenRescue = FAshfallBermsRescueDef();

	const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
	if (Root->TryGetArrayField(TEXT("slates"), Arr) && Arr)
	{
		for (const TSharedPtr<FJsonValue>& V : *Arr)
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			FAshfallBermsSlateDef S;
			S.Path = Str(O, TEXT("path"));
			S.SlateId = Str(O, TEXT("slateId"));
			S.Prompt = Str(O, TEXT("prompt"), TEXT("E · Read field data slate"));
			S.UnreadPrompt = Str(O, TEXT("unreadPrompt"), TEXT("E · Read field data slate"));
			S.ReadPrompt = Str(O, TEXT("readPrompt"), TEXT("E · Re-read field data slate"));
			S.Range = Num(O, TEXT("range"), 2.4f);
			S.bActive = Bool(O, TEXT("active"), true);
			S.Pose = Pose(Obj(O, TEXT("transform")), S.Path);
			if (!S.SlateId.IsEmpty() && S.Pose.bValid) Slates.Add(S);
		}
	}
	if (Root->TryGetArrayField(TEXT("cairns"), Arr) && Arr)
	{
		for (const TSharedPtr<FJsonValue>& V : *Arr)
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			FAshfallBermsCairnDef C;
			C.Path = Str(O, TEXT("path"));
			C.CairnId = Str(O, TEXT("cairnId"));
			C.DisplayName = Str(O, TEXT("displayName"), TEXT("Warden survey cairn"));
			C.SurveyRadius = Num(O, TEXT("surveyRadius"), 140.f);
			C.Prompt = Str(O, TEXT("prompt"), TEXT("E · Survey the Berms from this ridge"));
			C.ReadyPrompt = Str(O, TEXT("readyPrompt"), TEXT("E · Survey the Berms from this ridge"));
			C.SurveyedPrompt = Str(O, TEXT("surveyedPrompt"), TEXT("E · Re-check survey cairn"));
			C.Range = Num(O, TEXT("range"), 2.4f);
			C.bActive = Bool(O, TEXT("active"), true);
			C.Pose = Pose(Obj(O, TEXT("transform")), C.Path);
			if (!C.CairnId.IsEmpty() && C.Pose.bValid) Cairns.Add(C);
		}
	}
	if (Root->TryGetArrayField(TEXT("lockedCaches"), Arr) && Arr)
	{
		for (const TSharedPtr<FJsonValue>& V : *Arr)
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			FAshfallBermsLockedCacheDef L;
			L.Path = Str(O, TEXT("path"));
			L.CacheId = Str(O, TEXT("cacheId"));
			L.DisplayName = Str(O, TEXT("displayName"), TEXT("Locked supply crate"));
			L.LockType = Int(O, TEXT("lockType"), 0);
			L.LootTableId = Str(O, TEXT("lootTableId"), TEXT("loot_strongbox"));
			L.RequiredItemId = Str(O, TEXT("requiredItemId"), TEXT("micro_capacitor"));
			L.RequiredItemCount = FMath::Max(1, Int(O, TEXT("requiredItemCount"), 1));
			L.RequiredCipherCode = Str(O, TEXT("requiredCipherCode"));
			L.PadlockHealth = Num(O, TEXT("padlockHealth"), 20.f);
			L.Prompt = Str(O, TEXT("prompt"));
			L.Range = Num(O, TEXT("range"), 2.4f);
			L.bActive = Bool(O, TEXT("active"), true);
			L.Pose = Pose(Obj(O, TEXT("transform")), L.Path);
			if (!L.CacheId.IsEmpty() && L.Pose.bValid) LockedCaches.Add(L);
		}
	}
	if (Root->TryGetArrayField(TEXT("freightPoints"), Arr) && Arr)
	{
		for (const TSharedPtr<FJsonValue>& V : *Arr)
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			FAshfallBermsFreightPointDef F;
			F.Path = Str(O, TEXT("path"));
			F.Action = Int(O, TEXT("action"), 0);
			F.TargetLabel = Str(O, TEXT("targetLabel"));
			F.Prompt = Str(O, TEXT("prompt"), TEXT("E · Use"));
			F.Range = Num(O, TEXT("range"), 2.4f);
			F.bActive = Bool(O, TEXT("active"), true);
			F.Pose = Pose(Obj(O, TEXT("transform")), F.Path);
			if (F.Pose.bValid) FreightPoints.Add(F);
		}
	}
	if (Root->TryGetArrayField(TEXT("notices"), Arr) && Arr)
	{
		for (const TSharedPtr<FJsonValue>& V : *Arr)
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			FAshfallBermsNoticeDef N;
			N.Kind = Str(O, TEXT("kind"));
			N.ZoneId = Str(O, TEXT("zoneId"));
			N.Path = Str(O, TEXT("path"));
			N.Speaker = Str(O, TEXT("speaker"), TEXT("West Gate checkpoint"));
			N.Message = Str(O, TEXT("message"));
			N.Prompt = Str(O, TEXT("prompt"), TEXT("E · Read notice"));
			N.Range = Num(O, TEXT("range"), 2.4f);
			N.bActive = Bool(O, TEXT("active"), true);
			N.Pose = Pose(Obj(O, TEXT("transform")), N.Path);
			if (!N.Message.IsEmpty() && N.Pose.bValid) Notices.Add(N);
		}
	}
	if (const TSharedPtr<FJsonObject> WR = Obj(Root, TEXT("wardenRescue")); WR.IsValid())
	{
		WardenRescue.bPresent = true;
		WardenRescue.bActive = Bool(WR, TEXT("active"), true);
		WardenRescue.Path = Str(WR, TEXT("path"));
		WardenRescue.AttackersPath = Str(WR, TEXT("attackersPath"));
		WardenRescue.Wave2AttackersPath = Str(WR, TEXT("wave2AttackersPath"));
		WardenRescue.RewardCredits = Int(WR, TEXT("rewardCredits"), 40);
		WardenRescue.RewardRounds = Int(WR, TEXT("rewardRounds"), 24);
		WardenRescue.Wave2BonusXp = Int(WR, TEXT("wave2BonusXp"), 40);
		WR->TryGetStringArrayField(TEXT("requiredOrders"), WardenRescue.RequiredOrders);
		WardenRescue.DistressPost = RescuePoint(Obj(WR, TEXT("distressPost")), TEXT("E · Take Warden outpost rescue"));
		WardenRescue.FallenRifle = RescuePoint(Obj(WR, TEXT("fallenRifle")), TEXT("E · Recover the fallen Warden's rifle"));
		const TArray<TSharedPtr<FJsonValue>>* WArr = nullptr;
		if (WR->TryGetArrayField(TEXT("wardens"), WArr) && WArr)
		{
			for (const TSharedPtr<FJsonValue>& V : *WArr)
			{
				const TSharedPtr<FJsonObject> O = V->AsObject();
				FAshfallBermsWardenDef W;
				W.Index = Int(O, TEXT("index"), WardenRescue.Wardens.Num());
				W.Name = Str(O, TEXT("name"), FString::Printf(TEXT("Warden %d"), W.Index + 1));
				W.Path = Str(O, TEXT("path"));
				W.Prompt = Str(O, TEXT("prompt"), FString::Printf(TEXT("E · Check on %s"), *W.Name));
				W.Range = Num(O, TEXT("range"), 3.f);
				W.Pose = Pose(Obj(O, TEXT("transform")), W.Path);
				if (W.Pose.bValid) WardenRescue.Wardens.Add(W);
			}
		}
	}
	Error.Reset();
	bLoaded = true;
	return true;
}

const FAshfallBermsWorldData& FAshfallBermsWorldData::Get()
{
	static FAshfallBermsWorldData Instance;
	static bool bTried = false;
	if (!bTried)
	{
		bTried = true;
		Instance.LoadFile(DefaultPath());
	}
	return Instance;
}
