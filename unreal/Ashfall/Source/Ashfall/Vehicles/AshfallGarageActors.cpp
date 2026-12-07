#include "Vehicles/AshfallGarageActors.h"

#include "Companion/AshfallPip.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Player/AshfallCharacter.h"
#include "UI/Stations/AshfallStations.h"
#include "Vehicles/AshfallVehicle.h"
#include "Vehicles/AshfallVehicleDirector.h"

namespace
{
	FAshfallSessionCore* SessionCore(const UObject* WorldContext)
	{
		UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(WorldContext);
		return S ? &S->GetCore() : nullptr;
	}

	bool CanInteractNow(const UObject* WorldContext)
	{
		const UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(WorldContext);
		return S && S->GetCore().bStarted && !S->IsModalOpen() && !AAshfallVehicle::Driven();
	}

	EAshfallMuleSlot SlotForWheelKind(EAshfallMulePartPointKind Kind)
	{
		switch (Kind)
		{
		case EAshfallMulePartPointKind::WheelFL: return EAshfallMuleSlot::WheelFL;
		case EAshfallMulePartPointKind::WheelFR: return EAshfallMuleSlot::WheelFR;
		case EAshfallMulePartPointKind::WheelRL: return EAshfallMuleSlot::WheelRL;
		default: return EAshfallMuleSlot::WheelRR;
		}
	}

	AAshfallPip* FindPip(const UWorld* World)
	{
		if (!World) return nullptr;
		if (TActorIterator<AAshfallPip> It(World); It) return *It;
		return nullptr;
	}
}

// ------------------------------------------------------------------ AAshfallMulePartPoint

AAshfallMulePartPoint::AAshfallMulePartPoint()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

FName AAshfallMulePartPoint::FindCarriedItemForSlot(EAshfallMuleSlot Slot) const
{
	const FAshfallSessionCore* C = SessionCore(this);
	if (!C) return NAME_None;
	const TArray<FName> Candidates = FAshfallMuleModularState::CandidateItemsForSlot(Slot);
	for (int32 I = Candidates.Num() - 1; I >= 0; --I)
	{
		if (C->Shop().Quantity(Candidates[I]) > 0) return Candidates[I];
	}
	return NAME_None;
}

FVector AAshfallMulePartPoint::GetInteractionLocation() const
{
	return Vehicle.IsValid() ? Vehicle->OriginTransform().TransformPosition(LocalOffset) : GetActorLocation();
}

float AAshfallMulePartPoint::GetInteractionRadius() const
{
	if (!Vehicle.IsValid() || !CanInteractNow(this) || !Vehicle->Parked()) return 0.f;
	if (Vehicle->CargoBlocks && Vehicle->CargoBlocks()) return 0.f;
	if (Kind == EAshfallMulePartPointKind::PipHardpoint && Vehicle->IsPrimary())
	{
		const FAshfallSessionCore* C = SessionCore(this);
		const bool bHasKit = C && C->Shop().Quantity(TEXT("mule_pip_bracket")) > 0;
		const AAshfallPip* Pip = FindPip(GetWorld());
		if (!Vehicle->Model().HasPipBracket() && !bHasKit) return 0.f;
		if (Vehicle->Model().HasPipBracket() && (!Pip || !Pip->Available())) return 0.f;
	}
	return RangeCm;
}

FText AAshfallMulePartPoint::GetInteractionPrompt() const
{
	if (!Vehicle.IsValid()) return FText::GetEmpty();
	const FAshfallVehicleModel& M = Vehicle->Model();
	const FAshfallMuleModularState& Mod = M.Modular();

	switch (Kind)
	{
	case EAshfallMulePartPointKind::HoodEngine:
	{
		if (!Mod.bHoodOpen) return FText::FromString(TEXT("E · Open Mule hood"));
		const FName Carried = FindCarriedItemForSlot(EAshfallMuleSlot::Engine);
		if (Carried != NAME_None && M.IsOwned())
		{
			return FText::FromString(TEXT("E · Fit drive controller · close hood via Bay 1"));
		}
		return FText::FromString(FString::Printf(TEXT("E · Close hood (%s)"),
			*FAshfallMuleModularState::VariantDisplayName(EAshfallMuleSlot::Engine, Mod.Engine)));
	}
	case EAshfallMulePartPointKind::NanoCellTray:
	{
		if (!Mod.bCassetteExtracted) return FText::FromString(TEXT("E · Pull nano-cell cassette"));
		const FName Carried = FindCarriedItemForSlot(EAshfallMuleSlot::PowerCell);
		if (Carried != NAME_None && M.IsOwned())
		{
			return FText::FromString(TEXT("E · Insert nano-cell cassette"));
		}
		return FText::FromString(TEXT("E · Slide nano-cell tray closed"));
	}
	case EAshfallMulePartPointKind::WheelFL:
	case EAshfallMulePartPointKind::WheelFR:
	case EAshfallMulePartPointKind::WheelRL:
	case EAshfallMulePartPointKind::WheelRR:
	{
		const EAshfallMuleSlot Slot = SlotForWheelKind(Kind);
		const FName Cur = Mod.GetSlot(Slot);
		const FName Carried = FindCarriedItemForSlot(Slot);
		if (Cur == TEXT("none") || Cur == NAME_None)
		{
			return FText::FromString(Carried != NAME_None
				? FString::Printf(TEXT("E · Fit %s"), *FAshfallMuleModularState::SlotDisplayName(Slot))
				: FString::Printf(TEXT("E · Inspect %s (missing)"), *FAshfallMuleModularState::SlotDisplayName(Slot)));
		}
		if (Carried == TEXT("mule_wheel_allterrain") && Cur != TEXT("allterrain"))
		{
			return FText::FromString(FString::Printf(TEXT("E · Upgrade %s (All-Terrain)"), *FAshfallMuleModularState::SlotDisplayName(Slot)));
		}
		return FText::FromString(FString::Printf(TEXT("E · Inspect / Remove %s"), *FAshfallMuleModularState::SlotDisplayName(Slot)));
	}
	case EAshfallMulePartPointKind::BedFrame:
	{
		for (EAshfallMuleSlot S : { EAshfallMuleSlot::Bed, EAshfallMuleSlot::Armor, EAshfallMuleSlot::WeaponMount, EAshfallMuleSlot::LuggageRack })
		{
			if (Mod.GetSlot(S) == TEXT("none") && FindCarriedItemForSlot(S) != NAME_None)
			{
				return FText::FromString(FString::Printf(TEXT("E · Fit %s (or open Bay)"), *FAshfallMuleModularState::SlotDisplayName(S)));
			}
		}
		return FText::FromString(TEXT("E · Open Mule modular bay"));
	}
	case EAshfallMulePartPointKind::PipHardpoint:
	{
		if (!M.HasPipBracket())
		{
			return FText::FromString(FindCarriedItemForSlot(EAshfallMuleSlot::PipMount) != NAME_None
				? TEXT("E · Fit Pip docking bracket")
				: TEXT("E · Inspect Pip mount point"));
		}
		const AAshfallPip* Pip = FindPip(GetWorld());
		if (Pip && Pip->IsMountedOn(Vehicle.Get()))
		{
			return FText::FromString(TEXT("E · Unmount Pip from Mule"));
		}
		return FText::FromString(TEXT("E · Mount Pip on Mule hardpoint"));
	}
	}
	return FText::GetEmpty();
}

void AAshfallMulePartPoint::Interact(AAshfallCharacter*)
{
	if (!Vehicle.IsValid() || !CanInteractNow(this)) return;
	FAshfallSessionCore* C = SessionCore(this);
	if (!C) return;
	FAshfallVehicleModel& M = Vehicle->Model();
	FString Msg;

	switch (Kind)
	{
	case EAshfallMulePartPointKind::HoodEngine:
		if (!M.Modular().bHoodOpen)
		{
			M.ToggleHood();
			C->Notify(TEXT("Mule hood propped open. Controller bay exposed."), Vehicle->DisplayName);
			return;
		}
		if (M.IsOwned())
		{
			const FName Carried = FindCarriedItemForSlot(EAshfallMuleSlot::Engine);
			FName DesiredVariant = NAME_None;
			if (Carried != NAME_None && FAshfallMuleModularState::VariantForItem(EAshfallMuleSlot::Engine, Carried, DesiredVariant) && DesiredVariant != M.Modular().Engine)
			{
				M.TryInstallItem(EAshfallMuleSlot::Engine, Carried, Msg);
				C->Notify(Msg, Vehicle->DisplayName);
				if (C->Hooks.Cue) C->Hooks.Cue(TEXT("trade"));
				return;
			}
		}
		M.ToggleHood();
		C->Notify(TEXT("Mule hood latched closed."), Vehicle->DisplayName);
		return;

	case EAshfallMulePartPointKind::NanoCellTray:
		if (!M.Modular().bCassetteExtracted)
		{
			M.ToggleCassette();
			C->Notify(TEXT("Nano-cell cassette slid out on rear rails."), Vehicle->DisplayName);
			return;
		}
		if (M.IsOwned())
		{
			const FName Carried = FindCarriedItemForSlot(EAshfallMuleSlot::PowerCell);
			FName DesiredVariant = NAME_None;
			if (Carried != NAME_None && FAshfallMuleModularState::VariantForItem(EAshfallMuleSlot::PowerCell, Carried, DesiredVariant) && DesiredVariant != M.Modular().PowerCell)
			{
				M.TryInstallItem(EAshfallMuleSlot::PowerCell, Carried, Msg);
				C->Notify(Msg, Vehicle->DisplayName);
				if (C->Hooks.Cue) C->Hooks.Cue(TEXT("trade"));
				return;
			}
		}
		M.ToggleCassette();
		C->Notify(TEXT("Nano-cell cassette locked into tray."), Vehicle->DisplayName);
		return;

	case EAshfallMulePartPointKind::WheelFL:
	case EAshfallMulePartPointKind::WheelFR:
	case EAshfallMulePartPointKind::WheelRL:
	case EAshfallMulePartPointKind::WheelRR:
	{
		const EAshfallMuleSlot Slot = SlotForWheelKind(Kind);
		const FName Cur = M.Modular().GetSlot(Slot);
		const FName Carried = FindCarriedItemForSlot(Slot);
		if (!M.IsOwned())
		{
			C->Notify(TEXT("Speak with Kess in the East Gate garage to purchase this starter Mule (2,725 credits)."), Vehicle->DisplayName);
			return;
		}
		if ((Cur == TEXT("none") || Cur == NAME_None) || (Carried == TEXT("mule_wheel_allterrain") && Cur != TEXT("allterrain")))
		{
			if (Carried != NAME_None)
			{
				M.TryInstallItem(Slot, Carried, Msg);
				C->Notify(Msg, Vehicle->DisplayName);
				if (C->Hooks.Cue) C->Hooks.Cue(TEXT("trade"));
				return;
			}
		}
		if (UAshfallStations* Stations = UAshfallStations::Get(this))
		{
			Stations->OpenGarageBay(Vehicle.Get(), Slot);
		}
		return;
	}

	case EAshfallMulePartPointKind::BedFrame:
		if (!M.IsOwned())
		{
			C->Notify(TEXT("Speak with Kess in the East Gate garage to purchase this starter Mule (2,725 credits)."), Vehicle->DisplayName);
			return;
		}
		for (EAshfallMuleSlot S : { EAshfallMuleSlot::Bed, EAshfallMuleSlot::Armor, EAshfallMuleSlot::WeaponMount, EAshfallMuleSlot::LuggageRack })
		{
			const FName Carried = FindCarriedItemForSlot(S);
			if (M.Modular().GetSlot(S) == TEXT("none") && Carried != NAME_None)
			{
				M.TryInstallItem(S, Carried, Msg);
				C->Notify(Msg, Vehicle->DisplayName);
				if (C->Hooks.Cue) C->Hooks.Cue(TEXT("trade"));
				return;
			}
		}
		if (UAshfallStations* Stations = UAshfallStations::Get(this))
		{
			Stations->OpenGarageBay(Vehicle.Get(), EAshfallMuleSlot::Bed);
		}
		return;

	case EAshfallMulePartPointKind::PipHardpoint:
		if (!M.HasPipBracket())
		{
			if (!M.IsOwned())
			{
				C->Notify(TEXT("Purchase this Mule from Kess before fitting hardpoints."), Vehicle->DisplayName);
				return;
			}
			const FName Carried = FindCarriedItemForSlot(EAshfallMuleSlot::PipMount);
			if (Carried != NAME_None)
			{
				M.TryInstallItem(EAshfallMuleSlot::PipMount, Carried, Msg);
				C->Notify(Msg, Vehicle->DisplayName);
				if (C->Hooks.Cue) C->Hooks.Cue(TEXT("trade"));
			}
			else
			{
				C->Notify(TEXT("Craft or buy a Pip Latch Cradle to dock Pip onto this Mule."), TEXT("Pip mount"));
			}
			return;
		}
		if (AAshfallPip* Pip = FindPip(GetWorld()))
		{
			if (Pip->IsMountedOn(Vehicle.Get()))
			{
				Pip->TryUnmountFromVehicle(Msg);
			}
			else
			{
				Pip->TryMountOnVehicle(Vehicle.Get(), Msg);
			}
			C->Notify(Msg, TEXT("Pip"));
		}
		else
		{
			C->Notify(TEXT("Pip is not present in the area yet."), TEXT("Pip mount"));
		}
		return;
	}
}

// ------------------------------------------------------------------ AAshfallGarageBayTerminal

AAshfallGarageBayTerminal::AAshfallGarageBayTerminal()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

float AAshfallGarageBayTerminal::GetInteractionRadius() const
{
	return CanInteractNow(this) ? RangeCm : 0.f;
}

FText AAshfallGarageBayTerminal::GetInteractionPrompt() const
{
	if (!Director || !Director->PersonalMule) return FText::FromString(TEXT("E · Bay 1 Mule Assembly"));
	const AAshfallVehicle* PM = Director->PersonalMule.Get();
	if (!PM->Model().IsOwned())
	{
		return FText::FromString(TEXT("E · Inspect Bay 1 Starter Mule (speak with Kess to buy)"));
	}
	if (FVector::Dist2D(PM->OriginTransform().GetLocation(), Director->GarageBay1Center) > 550.f)
	{
		return FText::FromString(TEXT("E · Recall Mule to Bay 1 & Open Assembly"));
	}
	return FText::FromString(TEXT("E · Bay 1 Mule Assembly & Diagnostics"));
}

void AAshfallGarageBayTerminal::Interact(AAshfallCharacter*)
{
	if (!CanInteractNow(this)) return;
	FAshfallSessionCore* C = SessionCore(this);
	if (!C) return;
	AAshfallVehicle* Target = Director ? Director->PersonalMule.Get() : AAshfallVehicle::FindById(GetWorld(), TEXT("personal_mule"));
	if (!Target)
	{
		C->Notify(TEXT("Bay 1 Mule is offline."), TEXT("Bay 1 Terminal"));
		return;
	}
	if (Director && Target->Model().IsOwned() && FVector::Dist2D(Target->OriginTransform().GetLocation(), Director->GarageBay1Center) > 550.f)
	{
		FString Msg;
		Target->TryRecover(Msg);
		C->Notify(Msg, TEXT("Bay 1 Terminal"));
	}
	if (UAshfallStations* Stations = UAshfallStations::Get(this))
	{
		Stations->OpenGarageBay(Target, EAshfallMuleSlot::WheelFL);
	}
}

// ------------------------------------------------------------------ AAshfallGarageWorkbench

AAshfallGarageWorkbench::AAshfallGarageWorkbench()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

float AAshfallGarageWorkbench::GetInteractionRadius() const
{
	return CanInteractNow(this) ? RangeCm : 0.f;
}

FText AAshfallGarageWorkbench::GetInteractionPrompt() const
{
	return FText::FromString(TEXT("E · Engineering Bay Workbench"));
}

void AAshfallGarageWorkbench::Interact(AAshfallCharacter*)
{
	if (!CanInteractNow(this)) return;
	if (UAshfallStations* Stations = UAshfallStations::Get(this))
	{
		Stations->OpenFabricator(StationId, StationTitle, StationSubtitle);
	}
}
