#include "UI/AshfallInterfaceAudio.h"

#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "UI/AshfallSettings.h"
#include "UObject/StrongObjectPtr.h"

namespace AshfallInterfaceAudio
{
	namespace
	{
		struct FCueSpec { const TCHAR* Name; const TCHAR* Asset; bool bVariants; };
		const FCueSpec Specs[] = {
			{ TEXT("SystemOpen"), TEXT("system_open"), false }, { TEXT("SystemClose"), TEXT("system_close"), false },
			{ TEXT("SystemMove"), TEXT("system_move"), true }, { TEXT("SystemSelect"), TEXT("system_select"), false },
			{ TEXT("SystemToggle"), TEXT("system_toggle"), false }, { TEXT("SystemSlider"), TEXT("system_slider"), true },
			{ TEXT("LatticeNotice"), TEXT("lattice_notice"), false }, { TEXT("LatticeWarning"), TEXT("lattice_warning"), false },
			{ TEXT("LatticeCritical"), TEXT("lattice_critical"), false }, { TEXT("LatticeSync"), TEXT("lattice_sync"), false },
			{ TEXT("LatticeObjective"), TEXT("lattice_objective"), false }, { TEXT("LatticeWaypoint"), TEXT("lattice_waypoint"), false },
			{ TEXT("LatticeLevelUp"), TEXT("lattice_level_up"), false }, { TEXT("LatticeScanStart"), TEXT("lattice_scan_start"), false },
			{ TEXT("LatticeScanLock"), TEXT("lattice_scan_lock"), false }, { TEXT("LatticeScanLost"), TEXT("lattice_scan_lost"), false },
			{ TEXT("LatticeCombatIn"), TEXT("lattice_combat_in"), false }, { TEXT("LatticeCombatOut"), TEXT("lattice_combat_out"), false },
			{ TEXT("AnchorRaise"), TEXT("anchor_raise"), false }, { TEXT("AnchorProjectOn"), TEXT("anchor_project_on"), false },
			{ TEXT("AnchorProjectOff"), TEXT("anchor_project_off"), false }, { TEXT("AnchorLower"), TEXT("anchor_lower"), false },
			{ TEXT("AnchorApp"), TEXT("anchor_app"), false }, { TEXT("AnchorHover"), TEXT("anchor_hover"), true },
			{ TEXT("AnchorSelect"), TEXT("anchor_select"), false }, { TEXT("AnchorBack"), TEXT("anchor_back"), false },
			{ TEXT("AnchorError"), TEXT("anchor_error"), false }, { TEXT("AnchorEquip"), TEXT("anchor_equip"), false },
			{ TEXT("AnchorUnequip"), TEXT("anchor_unequip"), false }, { TEXT("AnchorDrop"), TEXT("anchor_drop"), false },
			{ TEXT("AnchorDragStart"), TEXT("anchor_drag_start"), false }, { TEXT("AnchorDragEnd"), TEXT("anchor_drag_end"), false },
			{ TEXT("AnchorInspect"), TEXT("anchor_inspect"), false }, { TEXT("AnchorRotateTick"), TEXT("anchor_rotate_tick"), true },
			{ TEXT("AnchorInstall"), TEXT("anchor_install"), false },
			{ TEXT("Trade"), TEXT("legacy_trade_click"), false }, { TEXT("Unavailable"), TEXT("legacy_access_denied"), false },
			{ TEXT("Confirmation"), TEXT("legacy_terminal_click"), false }, { TEXT("LatticeOpen"), TEXT("legacy_lattice_open"), false },
		};
		static_assert(UE_ARRAY_COUNT(Specs) == static_cast<int32>(EAshfallCue::Count), "one spec per cue");

		TArray<TStrongObjectPtr<USoundBase>> Takes[static_cast<int32>(EAshfallCue::Count)];
		int32 LastTake[static_cast<int32>(EAshfallCue::Count)] = {};
		bool bLoaded = false;
		int32 Loaded = 0;
		TArray<FString> RecentCues;

		USoundBase* LoadSound(const FString& Name)
		{
			const FString Path = FString::Printf(TEXT("/Game/Ashfall/UI/Audio/%s.%s"), *Name, *Name);
			return LoadObject<USoundBase>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
		}

		void EnsureLoaded()
		{
			if (bLoaded)
			{
				return;
			}
			bLoaded = true;
			for (int32 I = 0; I < static_cast<int32>(EAshfallCue::Count); ++I)
			{
				const FCueSpec& Spec = Specs[I];
				if (USoundBase* Base = LoadSound(Spec.Asset))
				{
					Takes[I].Emplace(Base);
					++Loaded;
				}
				if (Spec.bVariants)
				{
					for (const TCHAR* Suffix : { TEXT("_b"), TEXT("_c"), TEXT("_d") })
					{
						if (USoundBase* Take = LoadSound(FString(Spec.Asset) + Suffix))
						{
							Takes[I].Emplace(Take);
						}
					}
				}
				LastTake[I] = -1;
			}
		}
	}

	const TCHAR* CueName(EAshfallCue Cue)
	{
		const int32 I = static_cast<int32>(Cue);
		return I >= 0 && I < static_cast<int32>(EAshfallCue::Count) ? Specs[I].Name : TEXT("?");
	}

	void Play(const UObject* WorldContext, EAshfallCue Cue)
	{
		EnsureLoaded();
		const int32 I = static_cast<int32>(Cue);
		if (I < 0 || I >= static_cast<int32>(EAshfallCue::Count))
		{
			return;
		}
		RecentCues.Add(Specs[I].Name);
		if (RecentCues.Num() > 32)
		{
			RecentCues.RemoveAt(0);
		}
		const float Volume = FAshfallSettings::Get().InterfaceVolume();
		if (Takes[I].Num() == 0 || Volume <= 0.f || !WorldContext)
		{
			return;
		}
		int32 Take = 0;
		if (Takes[I].Num() > 1)
		{
			Take = FMath::RandRange(0, Takes[I].Num() - 2);
			if (Take >= LastTake[I] && LastTake[I] >= 0)
			{
				++Take;
			}
		}
		LastTake[I] = Take;
		UGameplayStatics::PlaySound2D(WorldContext, Takes[I][Take].Get(), Volume, 1.f, 0.f, nullptr, nullptr, /*bIsUISound*/ true);
	}

	const TArray<FString>& Recent()
	{
		return RecentCues;
	}

	int32 LoadedCount()
	{
		EnsureLoaded();
		return Loaded;
	}
}
