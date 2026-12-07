#include "Interact/AshfallBermsWorldData.h"

#include "Dom/JsonObject.h"
#include "Game/AshfallJson.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace AshfallBermsDataLocal
{
	FAshfallInteractPose Pose(const TSharedPtr<FJsonObject>& O, const FString& PathOverride = FString())
	{
		FAshfallInteractPose P;
		if (!O.IsValid()) return P;
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		P.bValid = true;
		P.Position = AshfallJson::GetVector3(O, TEXT("position"));
		if (O->TryGetArrayField(TEXT("rotation"), Arr) && Arr && Arr->Num() == 4)
		{
			P.Rotation = FQuat((*Arr)[0]->AsNumber(), (*Arr)[1]->AsNumber(), (*Arr)[2]->AsNumber(), (*Arr)[3]->AsNumber());
		}
		P.Yaw = AshfallJson::GetFloat(O, TEXT("yaw"), 0.f);
		P.Path = PathOverride.IsEmpty() ? AshfallJson::GetString(O, TEXT("path")) : PathOverride;
		return P;
	}

	FAshfallInteractPoint RescuePoint(const TSharedPtr<FJsonObject>& O, const TCHAR* DefaultPrompt)
	{
		FAshfallInteractPoint P;
		if (!O.IsValid()) return P;
		P.Pose = Pose(AshfallJson::GetObject(O, TEXT("transform")), AshfallJson::GetString(O, TEXT("path")));
		P.Prompt = AshfallJson::GetString(O, TEXT("prompt"), DefaultPrompt);
		P.Range = AshfallJson::GetFloat(O, TEXT("range"), 3.f);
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

FString FAshfallFieldSlateCatalog::ArchiveFootnote(const FString& Id, bool bHasConflict, bool bHasListening)
{
	if (!bHasConflict && !bHasListening)
	{
		return TEXT("WARD ARCHIVE · LOCAL LOG SYNCED TO ANCHOR");
	}
	if (Id == TEXT("slate_aquifer_loop") || Id == TEXT("slate_tube_branch_09") || Id == TEXT("slate_orbital_silence"))
	{
		return bHasListening
			? TEXT("ANCHOR TELEMETRY CROSS-REF: UNATTRIBUTED RETURN PULSE MATCHED · AUTHORITY LEVEL: OBSOLETE [INFIRMARY REVIEW PENDING]")
			: TEXT("ANCHOR TELEMETRY CROSS-REF: PARTIAL SIGNATURE OVERLAP WITH LOCAL WRIST PROCESSOR · LOGGED FOR DR. LEE");
	}
	return TEXT("WARD ARCHIVE · LOCAL LOG SYNCED · TELEMETRY INTEGRITY NOMINAL");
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
			S.Path = AshfallJson::GetString(O, TEXT("path"));
			S.SlateId = AshfallJson::GetString(O, TEXT("slateId"));
			S.Prompt = AshfallJson::GetString(O, TEXT("prompt"), TEXT("E · Read field data slate"));
			S.UnreadPrompt = AshfallJson::GetString(O, TEXT("unreadPrompt"), TEXT("E · Read field data slate"));
			S.ReadPrompt = AshfallJson::GetString(O, TEXT("readPrompt"), TEXT("E · Re-read field data slate"));
			S.Range = AshfallJson::GetFloat(O, TEXT("range"), 2.4f);
			S.bActive = AshfallJson::GetBool(O, TEXT("active"), true);
			S.Pose = Pose(AshfallJson::GetObject(O, TEXT("transform")), S.Path);
			if (!S.SlateId.IsEmpty() && S.Pose.bValid) Slates.Add(S);
		}
	}
	if (Root->TryGetArrayField(TEXT("cairns"), Arr) && Arr)
	{
		for (const TSharedPtr<FJsonValue>& V : *Arr)
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			FAshfallBermsCairnDef C;
			C.Path = AshfallJson::GetString(O, TEXT("path"));
			C.CairnId = AshfallJson::GetString(O, TEXT("cairnId"));
			C.DisplayName = AshfallJson::GetString(O, TEXT("displayName"), TEXT("Warden survey cairn"));
			C.SurveyRadius = AshfallJson::GetFloat(O, TEXT("surveyRadius"), 140.f);
			C.Prompt = AshfallJson::GetString(O, TEXT("prompt"), TEXT("E · Survey the Berms from this ridge"));
			C.ReadyPrompt = AshfallJson::GetString(O, TEXT("readyPrompt"), TEXT("E · Survey the Berms from this ridge"));
			C.SurveyedPrompt = AshfallJson::GetString(O, TEXT("surveyedPrompt"), TEXT("E · Re-check survey cairn"));
			C.Range = AshfallJson::GetFloat(O, TEXT("range"), 2.4f);
			C.bActive = AshfallJson::GetBool(O, TEXT("active"), true);
			C.Pose = Pose(AshfallJson::GetObject(O, TEXT("transform")), C.Path);
			if (!C.CairnId.IsEmpty() && C.Pose.bValid) Cairns.Add(C);
		}
	}
	if (Root->TryGetArrayField(TEXT("lockedCaches"), Arr) && Arr)
	{
		for (const TSharedPtr<FJsonValue>& V : *Arr)
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			FAshfallBermsLockedCacheDef L;
			L.Path = AshfallJson::GetString(O, TEXT("path"));
			L.CacheId = AshfallJson::GetString(O, TEXT("cacheId"));
			L.DisplayName = AshfallJson::GetString(O, TEXT("displayName"), TEXT("Locked supply crate"));
			L.LockType = AshfallJson::GetInt(O, TEXT("lockType"), 0);
			L.LootTableId = AshfallJson::GetString(O, TEXT("lootTableId"), TEXT("loot_strongbox"));
			L.RequiredItemId = AshfallJson::GetString(O, TEXT("requiredItemId"), TEXT("micro_capacitor"));
			L.RequiredItemCount = FMath::Max(1, AshfallJson::GetInt(O, TEXT("requiredItemCount"), 1));
			L.RequiredCipherCode = AshfallJson::GetString(O, TEXT("requiredCipherCode"));
			L.PadlockHealth = AshfallJson::GetFloat(O, TEXT("padlockHealth"), 20.f);
			L.Prompt = AshfallJson::GetString(O, TEXT("prompt"));
			L.Range = AshfallJson::GetFloat(O, TEXT("range"), 2.4f);
			L.bActive = AshfallJson::GetBool(O, TEXT("active"), true);
			L.Pose = Pose(AshfallJson::GetObject(O, TEXT("transform")), L.Path);
			if (!L.CacheId.IsEmpty() && L.Pose.bValid) LockedCaches.Add(L);
		}
	}
	if (Root->TryGetArrayField(TEXT("freightPoints"), Arr) && Arr)
	{
		for (const TSharedPtr<FJsonValue>& V : *Arr)
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			FAshfallBermsFreightPointDef F;
			F.Path = AshfallJson::GetString(O, TEXT("path"));
			F.Action = AshfallJson::GetInt(O, TEXT("action"), 0);
			F.TargetLabel = AshfallJson::GetString(O, TEXT("targetLabel"));
			F.Prompt = AshfallJson::GetString(O, TEXT("prompt"), TEXT("E · Use"));
			F.Range = AshfallJson::GetFloat(O, TEXT("range"), 2.4f);
			F.bActive = AshfallJson::GetBool(O, TEXT("active"), true);
			F.Pose = Pose(AshfallJson::GetObject(O, TEXT("transform")), F.Path);
			if (F.Pose.bValid) FreightPoints.Add(F);
		}
	}
	if (Root->TryGetArrayField(TEXT("notices"), Arr) && Arr)
	{
		for (const TSharedPtr<FJsonValue>& V : *Arr)
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			FAshfallBermsNoticeDef N;
			N.Kind = AshfallJson::GetString(O, TEXT("kind"));
			N.ZoneId = AshfallJson::GetString(O, TEXT("zoneId"));
			N.Path = AshfallJson::GetString(O, TEXT("path"));
			N.Speaker = AshfallJson::GetString(O, TEXT("speaker"), TEXT("West Gate checkpoint"));
			N.Message = AshfallJson::GetString(O, TEXT("message"));
			N.Prompt = AshfallJson::GetString(O, TEXT("prompt"), TEXT("E · Read notice"));
			N.Range = AshfallJson::GetFloat(O, TEXT("range"), 2.4f);
			N.bActive = AshfallJson::GetBool(O, TEXT("active"), true);
			N.Pose = Pose(AshfallJson::GetObject(O, TEXT("transform")), N.Path);
			if (!N.Message.IsEmpty() && N.Pose.bValid) Notices.Add(N);
		}
	}
	if (const TSharedPtr<FJsonObject> WR = AshfallJson::GetObject(Root, TEXT("wardenRescue")); WR.IsValid())
	{
		WardenRescue.bPresent = true;
		WardenRescue.bActive = AshfallJson::GetBool(WR, TEXT("active"), true);
		WardenRescue.Path = AshfallJson::GetString(WR, TEXT("path"));
		WardenRescue.AttackersPath = AshfallJson::GetString(WR, TEXT("attackersPath"));
		WardenRescue.Wave2AttackersPath = AshfallJson::GetString(WR, TEXT("wave2AttackersPath"));
		WardenRescue.RewardCredits = AshfallJson::GetInt(WR, TEXT("rewardCredits"), 40);
		WardenRescue.RewardRounds = AshfallJson::GetInt(WR, TEXT("rewardRounds"), 24);
		WardenRescue.Wave2BonusXp = AshfallJson::GetInt(WR, TEXT("wave2BonusXp"), 40);
		WR->TryGetStringArrayField(TEXT("requiredOrders"), WardenRescue.RequiredOrders);
		WardenRescue.DistressPost = RescuePoint(AshfallJson::GetObject(WR, TEXT("distressPost")), TEXT("E · Take Warden outpost rescue"));
		WardenRescue.FallenRifle = RescuePoint(AshfallJson::GetObject(WR, TEXT("fallenRifle")), TEXT("E · Recover the fallen Warden's rifle"));
		const TArray<TSharedPtr<FJsonValue>>* WArr = nullptr;
		if (WR->TryGetArrayField(TEXT("wardens"), WArr) && WArr)
		{
			for (const TSharedPtr<FJsonValue>& V : *WArr)
			{
				const TSharedPtr<FJsonObject> O = V->AsObject();
				FAshfallBermsWardenDef W;
				W.Index = AshfallJson::GetInt(O, TEXT("index"), WardenRescue.Wardens.Num());
				W.Name = AshfallJson::GetString(O, TEXT("name"), FString::Printf(TEXT("Warden %d"), W.Index + 1));
				W.Path = AshfallJson::GetString(O, TEXT("path"));
				W.Prompt = AshfallJson::GetString(O, TEXT("prompt"), FString::Printf(TEXT("E · Check on %s"), *W.Name));
				W.Range = AshfallJson::GetFloat(O, TEXT("range"), 3.f);
				W.Pose = Pose(AshfallJson::GetObject(O, TEXT("transform")), W.Path);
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
