#include "UI/Anchor/AshfallAnchorCharacterApps.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Game/AshfallCarryMounts.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallItemLocks.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallWeaponLoadout.h"
#include "UI/Anchor/AshfallAnchorCells.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallAnchorCharacterApps)

using namespace AshfallStyle;
namespace R = AshfallAnchorRules;

namespace AshfallCharacterPages
{
	// Unity's pages: the backpack column on the left (31 %), the body map, the inspector on the right.
	constexpr float PackW = 248.f, MapX0 = 256.f, MapW = 318.f, InspX = 582.f;
	constexpr float BoxW = 92.f, BoxH = 52.f, MinBoxH = 40.f, BoxGap = 8.f;
	constexpr float PackCols = 4.f, PackGap = 5.f, PackCellH = 48.f;
	const FString SlotPrefix = TEXT("slot-"), CandPrefix = TEXT("cand-"), SocketPrefix = TEXT("socket-"), ModPrefix = TEXT("mod-");

	FString Signed(float V, const FString& Unit = FString())
	{
		const bool bWhole = FMath::IsNearlyEqual(V, FMath::RoundToFloat(V), 0.01f);
		return bWhole ? FString::Printf(TEXT("%+.0f%s"), V, *Unit) : FString::Printf(TEXT("%+.1f%s"), V, *Unit);
	}

	FString ModifierText(const FAshfallCharacterCatalog& Data, const FAshfallCharacterModifier& M)
	{
		FString S = Data.Label(M.Stat);
		if (M.Flat != 0.f) S += TEXT(" ") + Signed(M.Flat);
		if (M.Percent != 0.f) S += TEXT(" ") + Signed(M.Percent * (FMath::Abs(M.Percent) <= 1.f ? 100.f : 1.f), TEXT("%"));
		return S;
	}
}

// ================================================================ body app (armour & kit, implants, weapon pages)

void UAshfallAnchorBodyApp::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	using namespace AshfallCharacterPages;
	Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
	WidgetTree->RootWidget = Canvas;
	TWeakObjectPtr<UAshfallAnchorBodyApp> Weak(this);
	Cells = WidgetTree->ConstructWidget<UAshfallAnchorCells>(UAshfallAnchorCells::StaticClass());
	Place(Canvas, Cells, FVector2D::ZeroVector, FVector2D(BodyW, BodyH));
	SAshfallAnchorCells& S = Cells->Get();
	S.Desired = FVector2D(BodyW, BodyH);
	S.RowStep = 30.f;
	S.PaintBack = [Weak](AshfallDraw::FCtx& C, FVector2f Size) { if (Weak.IsValid()) Weak->Paint(C, Size); };
	S.PaintCell = [Weak](AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& St, const FBox2f& Rc) { if (Weak.IsValid()) Weak->PaintCell(C, Cell, St, Rc); };
	S.OnSelect = [Weak](const FString& Id)
	{
		UAshfallAnchorBodyApp* Self = Weak.Get();
		if (!Self) return;
		// Enter / click on a candidate equips or installs it; on a slot or socket it selects.
		if (Id.StartsWith(CandPrefix)) { Self->PackSel = Id; Self->Cells->Get().Selected = Self->SelectedCell; } else Self->Select(Id);
	};
	S.OnFocusCell = [Weak](const FString& Id) { if (Weak.IsValid() && !Id.StartsWith(CandPrefix)) Weak->Select(Id); else if (Weak.IsValid()) Weak->PackSel = Id; };
	S.OnKey = [Weak](const FString& Id, const FKeyEvent& K)
	{
		if (Weak.IsValid() && Id.StartsWith(CandPrefix) && (K.GetKey() == EKeys::Enter || K.GetKey() == EKeys::SpaceBar))
		{
			Weak->Activate(Id);
			return true;
		}
		return false;
	};
	S.OnActivate = [Weak](const FString& Id) { if (Weak.IsValid()) Weak->Activate(Id); };
	S.OnCanDrop = [](const FString& From, const FString& To) { return From.StartsWith(CandPrefix) && (To.StartsWith(SlotPrefix) || To.StartsWith(SocketPrefix) || To.StartsWith(ModPrefix)); };
	S.OnDrop = [Weak](const FString& From, const FString& To) { if (Weak.IsValid()) Weak->Drop(From, To); };
	S.PaintGhost = [Weak](AshfallDraw::FCtx& C, const FString& Id, FVector2f P)
	{
		const UAshfallAnchorBodyApp* Self = Weak.Get();
		const FAshfallSessionCore* Core = Self ? Self->Core() : nullptr;
		if (Core)
		{
			ItemBox(C, FBox2f(P - FVector2f(24.f, 18.f), P + FVector2f(24.f, 18.f)), Core->Shop().Spec(FName(*Id.Mid(CandPrefix.Len()))), TEXT("misc"), 0, true, false, false, false, false);
		}
	};
	RemoveButton = Chip(TEXT("REMOVE"), [Weak]()
	{
		UAshfallAnchorBodyApp* Self = Weak.Get();
		FAshfallSessionCore* Core = Self ? Self->Core() : nullptr;
		FAshfallCharacterModel* Ch = Core ? Core->Character() : nullptr;
		if (!Ch) return;
		FString Reason;
		bool bOk = false;
		const FString SlotId = Self->SelectedSlot();
		if (Self->IsWeaponPage() && Self->SelectedCell.StartsWith(ModPrefix))
		{
			const FAshfallCraftWeapon* W = Core->Crafting() ? Core->Crafting()->FindWeapon(Ch->Equipped(Self->WeaponSlotId())) : nullptr;
			bOk = W && Core->Crafting()->TryRemove(W->Id, Self->SelectedCell.Mid(ModPrefix.Len()), Reason);
		}
		else if (Self->Socket >= 0)
		{
			bOk = Ch->TryRemoveModification(SlotId, Self->Socket, Reason);
		}
		else
		{
			bOk = Ch->TryUnequip(SlotId, Reason);
		}
		Self->Cue(bOk ? EAshfallCue::AnchorUnequip : EAshfallCue::AnchorError);
		Self->Say(bOk ? FString(TEXT("Removed to your pack.")) : Reason, !bOk);
		Self->Refresh();
	}, TEXT("slot-remove"), 74.f);
	FitButton = Chip(TEXT("EQUIP SELECTED"), [Weak]() { if (Weak.IsValid()) Weak->Activate(Weak->PackSel); }, TEXT("slot-equip-selected"), 110.f);
	Place(Canvas, FitButton, FVector2D(InspX + 10.0, BodyH - 32.0), FitButton->MinSize);
	NameForQa(Cells, TEXT("character-loadout"));
}

TArray<FString> UAshfallAnchorBodyApp::MapSlots() const
{
	TArray<FString> Out;
	const FAshfallSessionCore* C = Core();
	if (!C || !C->Character())
	{
		return Out;
	}
	for (const FAshfallCharacterSlot& S : C->Character()->Data().Slots)
	{
		const bool bWant = IsImplants() ? S.Section == TEXT("IMPLANTS") : (S.Section == TEXT("ARMOUR") || S.Section == TEXT("STORAGE"));
		if (bWant)
		{
			Out.Add(S.Id);
		}
	}
	return Out;
}

FString UAshfallAnchorBodyApp::SelectedSlot() const
{
	if (IsWeaponPage())
	{
		return WeaponSlotId();
	}
	return SelectedCell.StartsWith(AshfallCharacterPages::SlotPrefix) ? SelectedCell.Mid(AshfallCharacterPages::SlotPrefix.Len()) : LastSlot;
}

void UAshfallAnchorBodyApp::Refresh()
{
	BuildCells();
}

void UAshfallAnchorBodyApp::BuildCells()
{
	using namespace AshfallCharacterPages;
	FAshfallSessionCore* C = Core();
	if (!C || !C->Character() || !Cells)
	{
		return;
	}
	const FAshfallCharacterModel& Ch = *C->Character();
	const FAshfallShopModel& Pack = C->Shop();
	SAshfallAnchorCells& S = Cells->Get();
	S.Cells.Reset();
	const float Top = IsA<UAshfallAnchorEquipmentApp>() ? 34.f : 0.f;
	MapArea = FBox2f(FVector2f(MapX0, Top), FVector2f(MapX0 + MapW, BodyH));
	InspectorArea = FBox2f(FVector2f(InspX, Top), FVector2f(BodyW, BodyH));
	Boxes.Reset();
	Candidates.Reset();

	if (IsWeaponPage())
	{
		const FString W = WeaponSlotId();
		FAshfallCell SlotCell;
		SlotCell.Id = SlotPrefix + W;
		SlotCell.Rect = FBox2f(FVector2f(MapX0, Top), FVector2f(MapX0 + MapW - 8.f, Top + 92.f));
		SlotCell.bDropTarget = true;
		S.Cells.Add(SlotCell);
		// The weapon's mod slots.
		const FAshfallCraftWeapon* Def = C->Crafting() ? C->Crafting()->FindWeapon(Ch.Equipped(W)) : nullptr;
		const FAshfallWeaponLoadout* L = Def ? C->Crafting()->GetLoadout(Def->Id) : nullptr;
		if (L)
		{
			for (int32 I = 0; I < L->Slots().Num(); ++I)
			{
				FAshfallCell M;
				M.Id = ModPrefix + L->Slots()[I];
				const float X = MapX0 + I * 104.f;
				M.Rect = FBox2f(FVector2f(X, Top + 130.f), FVector2f(X + 98.f, Top + 178.f));
				M.bDropTarget = true;
				S.Cells.Add(M);
			}
		}
		const bool bMod = SelectedCell.StartsWith(ModPrefix) && L;
		for (const TPair<FName, int32>& P : Pack.Carried())
		{
			bool bFits = false;
			if (bMod)
			{
				const FAshfallCraftModifier* Mod = C->Crafting()->Data().FindModifierByItem(P.Key);
				bFits = Mod && L->Accepts(Mod) && Mod->Slot == SelectedCell.Mid(ModPrefix.Len());
			}
			else
			{
				bFits = Ch.Accepts(P.Key, W);
			}
			if (bFits)
			{
				Candidates.Add(P.Key);
			}
		}
	}
	else
	{
		const float BoxHeight = LargerText() ? 64.f : BoxH;
		const TArray<FString> Slots = MapSlots();
		const FVector2f MapSize = MapArea.GetSize();
		const float FigH = MapSize.Y - 16.f;
		const float D = FigH * 24.f / 18.5f;
		const FVector2f IconPos(MapX0 + MapW * 0.5f - D * 0.5f, Top + 8.f - 2.5f / 24.f * D);
		FigureBox = FBox2f(IconPos + FVector2f(5.5f, 2.5f) / 24.f * D, IconPos + FVector2f(18.5f, 21.f) / 24.f * D);
		const FBox2f LocalFigure(FigureBox.Min - MapArea.Min, FigureBox.Max - MapArea.Min);
		Boxes = R::ArrangeBodyMap(Slots, IsImplants(), MapSize, LocalFigure, BoxW, BoxHeight, MinBoxH, BoxGap);
		for (FAshfallBodyBox& B : Boxes)
		{
			B.Box = FBox2f(B.Box.Min + MapArea.Min, B.Box.Max + MapArea.Min);
			B.Dot += MapArea.Min;
			B.LeaderStart += MapArea.Min;
			FAshfallCell Cell;
			Cell.Id = SlotPrefix + B.Slot;
			Cell.Rect = B.Box;
			Cell.bDropTarget = true;
			S.Cells.Add(Cell);
		}
		const FString SlotId = SelectedSlot();
		// Sockets of the selected piece.
		const TArray<FAshfallCharacterModificationSocket> Sockets = SlotId.IsEmpty() ? TArray<FAshfallCharacterModificationSocket>() : Ch.ModificationSockets(SlotId);
		for (int32 I = 0; I < Sockets.Num(); ++I)
		{
			FAshfallCell Sk;
			Sk.Id = SocketPrefix + FString::FromInt(I);
			const float X = InspX + 10.f + I * 80.f;
			Sk.Rect = FBox2f(FVector2f(X, Top + 190.f), FVector2f(X + 76.f, Top + 232.f));
			Sk.bDropTarget = true;
			S.Cells.Add(Sk);
		}
		if (Socket >= Sockets.Num())
		{
			Socket = -1;
		}
		// Candidates: pieces that fit the slot, or augmentations / components for the selected socket.
		for (const TPair<FName, int32>& P : Pack.Carried())
		{
			FString Why;
			const bool bFits = Socket >= 0 ? Ch.Modification(P.Key) != nullptr && (Ch.Modification(P.Key)->Slots.Num() == 0 || Ch.Modification(P.Key)->Slots.Contains(SlotId))
				: (!SlotId.IsEmpty() && Ch.Accepts(P.Key, SlotId));
			if (bFits)
			{
				Candidates.Add(P.Key);
			}
		}
	}
	// The backpack column: every carried item, four to a row; what fits the selection is bright, the rest dim.
	{
		const float CellW = (PackW - 8.f - (PackCols - 1.f) * PackGap) / PackCols;
		int32 I = 0;
		for (const FName Id : Pack.GetOrder())
		{
			if (Pack.Quantity(Id) <= 0)
			{
				continue;
			}
			FAshfallCell Cand;
			Cand.Id = CandPrefix + Id.ToString();
			const int32 Col = I % int32(PackCols), RowN = I / int32(PackCols);
			const FVector2f At(Col * (CellW + PackGap), RowN * (PackCellH + PackGap));
			Cand.Rect = FBox2f(At, At + FVector2f(CellW, PackCellH));
			Cand.bScrolls = true;
			Cand.bDraggable = true;
			S.Cells.Add(Cand);
			++I;
		}
		S.ScrollRect = FBox2f(FVector2f(0.f, Top + 26.f), FVector2f(PackW - 8.f, BodyH - 4.f));
		S.ScrollContent = FMath::DivideAndRoundUp(I, int32(PackCols)) * (PackCellH + PackGap);
		S.RowStep = PackCellH + PackGap;
	}
	S.ScrollY = R::ClampScroll(S.ScrollY, S.ScrollContent, S.ScrollRect.GetSize().Y);
	if (SelectedCell.IsEmpty() || !S.Cells.ContainsByPredicate([this](const FAshfallCell& X) { return X.Id == SelectedCell; }))
	{
		SelectedCell = S.Cells.Num() > 0 ? S.Cells[0].Id : FString();
	}
	S.Selected = SelectedCell;
	if (SelectedCell.StartsWith(SlotPrefix))
	{
		LastSlot = SelectedCell.Mid(SlotPrefix.Len());
	}
	// Remove: what it takes off (Unity CharacterSheet.RemoveLabel); off for an empty slot and a Lattice core unit.
	const FString SlotId = SelectedSlot();
	FString Label = TEXT("TAKE OFF");
	bool bCanRemove = !SlotId.IsEmpty() && !Ch.Equipped(SlotId).IsNone();
	if (IsWeaponPage() && SelectedCell.StartsWith(ModPrefix))
	{
		Label = TEXT("REMOVE MOD");
		const FAshfallCraftWeapon* Def = C->Crafting() ? C->Crafting()->FindWeapon(Ch.Equipped(WeaponSlotId())) : nullptr;
		const FAshfallWeaponLoadout* L = Def ? C->Crafting()->GetLoadout(Def->Id) : nullptr;
		bCanRemove = L && !L->Fitted(SelectedCell.Mid(ModPrefix.Len())).IsNone();
	}
	else if (IsWeaponPage())
	{
		Label = TEXT("UNEQUIP");
	}
	else if (Socket >= 0)
	{
		Label = IsImplants() ? TEXT("REMOVE AUGMENTATION") : TEXT("REMOVE COMPONENT");
		bCanRemove = !Ch.InstalledModification(SlotId, Socket).IsNone();
	}
	else if (IsImplants())
	{
		Label = TEXT("REMOVE IMPLANT");
		const FAshfallCharacterSlot* Def = Ch.Data().Slots.FindByPredicate([&SlotId](const FAshfallCharacterSlot& X) { return X.Id == SlotId; });
		bCanRemove = bCanRemove && !(Def && !Def->CoreEquipment.IsNone() && Def->CoreEquipment == Ch.Equipped(SlotId));
	}
	RemoveButton->Look = LookFor(EAshfallLook::StationChip, Label, FontPx(EFace::CapsSemiBold, 13.f, 0.3f, false), FString(), FString());
	RemoveButton->MinSize = FVector2D(AshfallDraw::Measure(Label, FontPx(EFace::CapsSemiBold, 13.f, 0.3f, false)).X + 22.f, 26.0);
	RemoveButton->SetIsEnabled(bCanRemove);
	if (UCanvasPanelSlot* CS = Cast<UCanvasPanelSlot>(RemoveButton->Slot))
	{
		CS->SetPosition(FVector2D(BodyW - 12.f - RemoveButton->MinSize.X, InspectorArea.Min.Y + 8.f));
		CS->SetSize(RemoveButton->MinSize);
	}
	else
	{
		UCanvasPanelSlot* NewSlot = Canvas->AddChildToCanvas(RemoveButton);
		NewSlot->SetAutoSize(false);
		NewSlot->SetPosition(FVector2D(BodyW - 12.f - RemoveButton->MinSize.X, InspectorArea.Min.Y + 8.f));
		NewSlot->SetSize(RemoveButton->MinSize);
	}
}

void UAshfallAnchorBodyApp::Select(const FString& CellId)
{
	if (CellId == SelectedCell)
	{
		return;
	}
	if (CellId.StartsWith(AshfallCharacterPages::SlotPrefix))
	{
		LastSlot = CellId.Mid(AshfallCharacterPages::SlotPrefix.Len());
		Socket = -1;
	}
	else if (CellId.StartsWith(AshfallCharacterPages::SocketPrefix))
	{
		Socket = FCString::Atoi(*CellId.Mid(AshfallCharacterPages::SocketPrefix.Len()));
	}
	SelectedCell = CellId;
	Cue(EAshfallCue::AnchorInspect);
	BuildCells();
}

void UAshfallAnchorBodyApp::Activate(const FString& CellId)
{
	using namespace AshfallCharacterPages;
	FAshfallSessionCore* C = Core();
	FAshfallCharacterModel* Ch = C ? C->Character() : nullptr;
	if (!Ch || !CellId.StartsWith(CandPrefix))
	{
		return;
	}
	const FName Item(*CellId.Mid(CandPrefix.Len()));
	const FString Name = C->Shop().Spec(Item) ? C->Shop().Spec(Item)->Name : Item.ToString();
	FString Reason;
	bool bOk = false;
	if (IsWeaponPage() && SelectedCell.StartsWith(ModPrefix))
	{
		const FAshfallCraftWeapon* Def = C->Crafting() ? C->Crafting()->FindWeapon(Ch->Equipped(WeaponSlotId())) : nullptr;
		bOk = Def && C->Crafting()->TryFit(Def->Id, Item, Reason);
	}
	else if (!IsWeaponPage() && Socket >= 0)
	{
		bOk = Ch->TryInstallModification(SelectedSlot(), Socket, Item, Reason);
	}
	else
	{
		bOk = Ch->TryEquip(Item, SelectedSlot(), Reason);
	}
	if (bOk)
	{
		++Equips;
		Cue(EAshfallCue::AnchorEquip);
		Say(FString::Printf(TEXT("%s fitted."), *Name));
	}
	else
	{
		Cue(EAshfallCue::AnchorError);
		Say(Reason.IsEmpty() ? FString::Printf(TEXT("%s does not fit there."), *Name) : Reason, true);
	}
	BuildCells();
}

bool UAshfallAnchorBodyApp::Drop(const FString& From, const FString& To)
{
	if (To.IsEmpty())
	{
		return false;
	}
	if (To != SelectedCell)
	{
		Select(To);
	}
	Activate(From);
	return true;
}

void UAshfallAnchorBodyApp::FocusContent()
{
	if (Cells)
	{
		Cells->Focus(GetOwningPlayer());
		if (!SelectedCell.IsEmpty())
		{
			Cells->Get().FocusCell(SelectedCell);
		}
	}
}

void UAshfallAnchorBodyApp::PaintPack(AshfallDraw::FCtx& C) const
{
	using namespace AshfallCharacterPages;
	const FAshfallSessionCore* Core = this->Core();
	const FAshfallCharacterModel* Ch = Core ? Core->Character() : nullptr;
	if (!Ch)
	{
		return;
	}
	Section(C, FVector2f(-4.f, MapArea.Min.Y - 4.f), FVector2f(PackW, BodyH - MapArea.Min.Y + 4.f));
	const FSlateFontInfo Head = FontPx(EFace::CapsSemiBold, 14.f, 0.4f, false);
	const FString Slots = FString::Printf(TEXT("%d / %d SLOTS"), Ch->PackSlotsUsed(), Ch->PackSlotCapacity());
	AshfallDraw::Text(C, TEXT("BACKPACK"), Head, FVector2f(6.f, MapArea.Min.Y + 2.f), White());
	AshfallDraw::Text(C, Slots, Head, FVector2f(14.f + AshfallDraw::Measure(TEXT("BACKPACK"), Head).X, MapArea.Min.Y + 2.f), Ch->PackSlotsUsed() > Ch->PackSlotCapacity() ? AmberText() : Cyan());
}

void UAshfallAnchorBodyApp::Paint(AshfallDraw::FCtx& C, FVector2f Size) const
{
	PaintPack(C);
	using namespace AshfallCharacterPages;
	const FAshfallSessionCore* Core = this->Core();
	const FAshfallCharacterModel* Ch = Core ? Core->Character() : nullptr;
	if (!Ch)
	{
		return;
	}
	if (IsWeaponPage())
	{
		PaintWeapon(C, Size);
		return;
	}
	const FAshfallCharacterCatalog& Data = Ch->Data();
	Section(C, MapArea.Min - FVector2f(4.f, 4.f), MapArea.GetSize() + FVector2f(8.f, 4.f));
	// Holographic figure pedestal + emitter cone + layered volumetric body scan + live equipped gear silhouette accents.
	const FVector2f FigMin = FigureBox.Min;
	const FVector2f FigSize = FigureBox.GetSize();
	const FVector2f PedCentre(FigMin.X + FigSize.X * 0.5f, FigureBox.Max.Y - 6.f);
	const float PedRx = FigSize.X * 0.44f, PedRy = 8.f;
	const TArray<FVector2f> PedRing = {
		PedCentre + FVector2f(-PedRx, 0.f),
		PedCentre + FVector2f(-PedRx * 0.65f, -PedRy),
		PedCentre + FVector2f(PedRx * 0.65f, -PedRy),
		PedCentre + FVector2f(PedRx, 0.f),
		PedCentre + FVector2f(PedRx * 0.65f, PedRy),
		PedCentre + FVector2f(-PedRx * 0.65f, PedRy),
	};
	AshfallDraw::FillPoly(C, PedRing, WithAlpha(CyanFaint(), 0.28f));
	AshfallDraw::Lines(C, PedRing, WithAlpha(CyanBright(), 0.72f), 1.2f, true);
	AshfallDraw::Line(C, PedCentre + FVector2f(-PedRx * 0.85f, 0.f), FVector2f(FigMin.X + FigSize.X * 0.24f, FigMin.Y + 12.f), WithAlpha(Cyan(), 0.14f), 1.f);
	AshfallDraw::Line(C, PedCentre + FVector2f(PedRx * 0.85f, 0.f), FVector2f(FigMin.X + FigSize.X * 0.76f, FigMin.Y + 12.f), WithAlpha(Cyan(), 0.14f), 1.f);

	const float D = FigSize.X * 24.f / 13.f;
	const FVector2f FigPos = FigMin - FVector2f(5.5f, 2.5f) / 24.f * D;
	AshfallDraw::Icon(C, TEXT("vitals-figure"), FigPos, FVector2f(D, D), WithAlpha(Cyan(), 0.24f), false, 3.6f);
	AshfallDraw::Icon(C, TEXT("vitals-figure"), FigPos, FVector2f(D, D), WithAlpha(CyanBright(), 0.92f), false, 1.4f);
	// Horizontal scanline ribs across the hologram silhouette.
	for (int32 Rib = 0; Rib < 9; ++Rib)
	{
		const float RY = FigMin.Y + 18.f + float(Rib) * ((FigSize.Y - 34.f) / 8.f);
		const float HalfW = FigSize.X * (Rib == 0 ? 0.18f : (Rib < 4 ? 0.34f : 0.26f));
		AshfallDraw::Line(C, FVector2f(PedCentre.X - HalfW, RY), FVector2f(PedCentre.X + HalfW, RY), WithAlpha(Cyan(), 0.22f), 1.f);
	}
	// Live worn gear highlights on the figure.
	auto GearPlate = [&](const TCHAR* SlotId, float RelY, float W, float H)
	{
		if (Ch->Equipped(SlotId).IsNone()) return;
		const FVector2f BoxPos(PedCentre.X - W * 0.5f, FigMin.Y + FigSize.Y * RelY - H * 0.5f);
		AshfallDraw::CutFrame(C, BoxPos, FVector2f(W, H), FVector4f(3.f, 3.f, 3.f, 3.f), WithAlpha(CyanBright(), 0.16f), WithAlpha(CyanBright(), 0.72f), 1.f);
	};
	if (!IsImplants())
	{
		GearPlate(TEXT("head_armour"), 0.11f, FigSize.X * 0.34f, 18.f);
		GearPlate(TEXT("chest_armour"), 0.33f, FigSize.X * 0.48f, 38.f);
		GearPlate(TEXT("back_pack"), 0.34f, FigSize.X * 0.60f, 30.f);
		GearPlate(TEXT("boots"), 0.87f, FigSize.X * 0.44f, 18.f);
	}
	if (IsImplants())
	{
		// The Lattice line through the core units (Unity AnatomyLayout.CorePath: eye, head, chest, arms, wrist).
		TArray<FVector2f> Line;
		for (const TCHAR* Part : { TEXT("implant_eye"), TEXT("implant_head"), TEXT("implant_chest"), TEXT("implant_arms"), TEXT("implant_wrist") })
		{
			if (const FAshfallBodyBox* B = Boxes.FindByPredicate([Part](const FAshfallBodyBox& X) { return X.Slot == Part; }))
			{
				Line.Add(B->Dot);
				AshfallDraw::Diamond(C, B->Dot, 9.f, WithAlpha(Amber(), 0.45f), false, 1.2f);
			}
		}
		AshfallDraw::Lines(C, Line, WithAlpha(Amber(), 0.72f), 1.8f);
	}
	for (const FAshfallBodyBox& B : Boxes)
	{
		const bool bSel = SelectedCell == SlotPrefix + B.Slot || (Socket >= 0 && LastSlot == B.Slot);
		const bool bFilled = !Ch->Equipped(B.Slot).IsNone();
		AshfallDraw::Lines(C, R::Route(B.LeaderStart, B.Dot, false, 10.f), WithAlpha(bSel ? CyanBright() : Cyan(), bSel ? 0.95f : (bFilled ? 0.6f : 0.3f)), bSel ? 1.5f : 1.f);
		AshfallDraw::Diamond(C, B.Dot, bSel ? 7.f : 4.5f, WithAlpha(bSel ? CyanBright() : Cyan(), bSel ? 1.f : 0.75f), true);
	}
	// Summary strip (CARRY then ARMOUR, or AUGMENTATIONS n / n).
	const FSlateFontInfo Small = FontPx(EFace::CapsMedium, 12.f, 0.3f, false);
	FString Summary;
	if (IsImplants())
	{
		int32 Fitted = 0, Total = 0;
		for (const FAshfallBodyBox& B : Boxes)
		{
			const TArray<FAshfallCharacterModificationSocket> Sk = Ch->ModificationSockets(B.Slot);
			Total += Sk.Num();
			for (int32 I = 0; I < Sk.Num(); ++I) Fitted += Ch->InstalledModification(B.Slot, I).IsNone() ? 0 : 1;
		}
		Summary = FString::Printf(TEXT("AUGMENTATIONS %d / %d"), Fitted, Total);
	}
	else
	{
		Summary = FString::Printf(TEXT("CARRY %.1f / %.0f kg  ·  ARMOUR %.0f"), Ch->CarriedWeightKg(), Ch->CarryCapacityKg(), Ch->Stat(TEXT("armour")));
	}
	AshfallDraw::Text(C, Summary, Small, FVector2f(MapArea.Min.X + 4.f, MapArea.Max.Y - 18.f), WhiteDim());

	// Inspector.
	Section(C, InspectorArea.Min, InspectorArea.GetSize());
	const FString SlotId = SelectedSlot();
	if (SlotId.IsEmpty())
	{
		return;
	}
	const FVector2f P = InspectorArea.Min + FVector2f(12.f, 8.f);
	const FSlateFontInfo Head = FontPx(EFace::CapsSemiBold, 15.f, 0.4f, false);
	AshfallDraw::Text(C, SlotLabel(Data, SlotId).ToUpper(), Head, P, Cyan());
	const FName Item = Ch->Equipped(SlotId);
	const FAshfallItemSpec* Spec = Core->Shop().Spec(Item);
	const FSlateFontInfo NameFont = FontPx(EFace::TextSemiBold, 19.f, 0.f, false);
	AshfallDraw::Text(C, Spec ? Spec->Name : FString(TEXT("Empty")), NameFont, P + FVector2f(0.f, 22.f), Spec ? White() : Grey());
	const FSlateFontInfo Body = FontPx(EFace::TextRegular, 13.f, 0.f, false);
	float Y = P.Y + 52.f;
	if (const FAshfallCharacterEquipment* Eq = Ch->Equipment(Item))
	{
		for (int32 I = 0; I < FMath::Min(3, Eq->Modifiers.Num()); ++I)
		{
			AshfallDraw::Text(C, ModifierText(Data, Eq->Modifiers[I]), Body, FVector2f(P.X, Y), Mint());
			Y += 17.f;
		}
		for (const FAshfallCharacterCarryMount& M : Eq->CarryMounts)
		{
			AshfallDraw::Text(C, FString::Printf(TEXT("Carries %d × %s"), M.Count, *FAshfallCarryMounts::Name(M.Type)), Body, FVector2f(P.X, Y), WhiteDim());
			Y += 17.f;
		}
		FString Why;
		if (!Ch->IsOperating(SlotId, Why) && !Why.IsEmpty())
		{
			AshfallDraw::Icon(C, TEXT("lock"), FVector2f(P.X, Y), FVector2f(14.f, 14.f), AmberText());
			AshfallDraw::Text(C, Why, Body, FVector2f(P.X + 18.f, Y), AmberText());
		}
	}
	// Sockets heading.
	const TArray<FAshfallCharacterModificationSocket> Sockets = Ch->ModificationSockets(SlotId);
	AshfallDraw::Text(C, Sockets.Num() > 0 ? FString::Printf(TEXT("SOCKETS  %d"), Sockets.Num()) : FString(TEXT("NO SOCKETS")), Small, FVector2f(P.X, InspectorArea.Min.Y + 170.f), Cyan());
	// Candidates heading with the comparison of the focused one.
	// The backpack item picked in the column, against the worn piece.
	const FName Picked = PackSel.StartsWith(CandPrefix) ? FName(*PackSel.Mid(CandPrefix.Len())) : NAME_None;
	FString Pick = Candidates.Num() > 0 ? FString(TEXT("Pick a lit item in the backpack.")) : FString(TEXT("Nothing in your pack fits here."));
	if (const FAshfallItemSpec* PickSpec = Core->Shop().Spec(Picked))
	{
		Pick = PickSpec->Name;
		const FAshfallCharacterEquipment* New = Ch->Equipment(Picked);
		const FAshfallCharacterEquipment* Old = Ch->Equipment(Item);
		if (New && New->Modifiers.Num() > 0 && Socket < 0)
		{
			const FAshfallCharacterModifier& M = New->Modifiers[0];
			float Was = 0.f;
			if (Old) for (const FAshfallCharacterModifier& O : Old->Modifiers) if (O.Stat == M.Stat) Was += O.Flat;
			Pick += FString::Printf(TEXT("  ·  %s %s vs worn"), *Data.Label(M.Stat), *Signed(M.Flat - Was));
		}
	}
	AshfallDraw::Text(C, Pick, Body, FVector2f(P.X, BodyH - 58.f), Candidates.Contains(Picked) ? White() : WhiteDim());
}

void UAshfallAnchorBodyApp::PaintWeapon(AshfallDraw::FCtx& C, FVector2f Size) const
{
	using namespace AshfallCharacterPages;
	const FAshfallSessionCore* Core = this->Core();
	const FAshfallCharacterModel* Ch = Core->Character();
	const float Top = MapArea.Min.Y;
	const FName Item = Ch->Equipped(WeaponSlotId());
	const FAshfallItemSpec* Spec = Core->Shop().Spec(Item);
	const FSlateFontInfo Small = FontPx(EFace::CapsMedium, 12.f, 0.3f, false);
	PaintPack(C);
	Section(C, InspectorArea.Min, InspectorArea.GetSize());
	const FVector2f P = InspectorArea.Min + FVector2f(12.f, 8.f);
	AshfallDraw::Text(C, Spec ? Spec->Name : FString(TEXT("No weapon")), FontPx(EFace::TextSemiBold, 19.f, 0.f, false), P, Spec ? White() : Grey());
	const FAshfallCraftWeapon* Def = Core->Crafting() ? Core->Crafting()->FindWeapon(Item) : nullptr;
	const FAshfallWeaponLoadout* L = Def ? Core->Crafting()->GetLoadout(Def->Id) : nullptr;
	if (!L)
	{
		AshfallDraw::Text(C, Spec ? FString(TEXT("No firing record for this weapon.")) : FString(TEXT("Drag a weapon from your pack onto the slot, or press Enter on it.")),
			FontPx(EFace::TextRegular, 13.f, 0.f, false), P + FVector2f(0.f, 30.f), WhiteDim());
		return;
	}
	const FAshfallWeaponStats St = L->WithCharacter(Ch);
	const FSlateFontInfo Big = FontPx(EFace::NumSemiBold, 22.f, 0.f, false);
	struct FNum { const TCHAR* Label; FString Value; };
	const FNum Nums[] = {
		{ TEXT("DMG"), FString::Printf(TEXT("%.0f"), St.Damage) },
		{ TEXT("RPM"), FString::Printf(TEXT("%.0f"), St.FireInterval > 0.f ? 60.f / St.FireInterval : 0.f) },
		{ TEXT("RNG"), FString::Printf(TEXT("%.0f m"), St.Range) },
		{ TEXT("ACC"), FString::Printf(TEXT("%.0f"), St.Accuracy) },
		{ TEXT("WT"), FString::Printf(TEXT("%.1f kg"), Ch->Data().Weight(Item)) } };
	for (int32 I = 0; I < 5; ++I)
	{
		const FVector2f At = P + FVector2f((I % 3) * 80.f, 32.f + (I / 3) * 42.f);
		AshfallDraw::Text(C, Nums[I].Label, Small, At, WhiteDim());
		AshfallDraw::Text(C, Nums[I].Value, Big, At + FVector2f(0.f, 14.f), White());
	}
	AshfallDraw::Text(C, TEXT("WITH YOUR SKILLS AND FITTED MODS"), FontPx(EFace::CapsMedium, 10.f, 0.3f, false), P + FVector2f(0.f, 118.f), Grey());
	const FAshfallWeaponStats MaxS = FAshfallWeaponStats::DefaultMax();
	AshfallDraw::Text(C, TEXT("RECOIL"), Small, P + FVector2f(0.f, 138.f), WhiteDim());
	Meter(C, P + FVector2f(90.f, 144.f), FVector2f(130.f, 5.f), MaxS.Recoil > 0.f ? St.Recoil / MaxS.Recoil : 0.f, 0.75f);
	AshfallDraw::Text(C, TEXT("CONDITION"), Small, P + FVector2f(0.f, 158.f), WhiteDim());
	const float Cond = L->HasCondition() ? L->Durability() / FMath::Max(1.f, L->MaxDurability()) : 1.f;
	AshfallDraw::Rect(C, P + FVector2f(90.f, 164.f), FVector2f(130.f, 5.f), WithAlpha(CyanFaint(), 0.7f));
	AshfallDraw::Rect(C, P + FVector2f(90.f, 164.f), FVector2f(130.f * Cond, 5.f), Cond < 0.4f ? Amber() : Mint());
	AshfallDraw::Text(C, L->Jammed() ? FString(TEXT("JAMMED")) : FString::Printf(TEXT("%.0f%%"), Cond * 100.f), Small, P + FVector2f(90.f, 172.f), Cond < 0.4f ? AmberText() : White());
	int32 Fitted = 0;
	for (const FString& S : L->Slots()) Fitted += L->Fitted(S).IsNone() ? 0 : 1;
	AshfallDraw::Text(C, FString::Printf(TEXT("MOD SLOTS  %d / %d"), Fitted, L->Slots().Num()), Small, FVector2f(MapX0, Top + 110.f), Cyan());
}

void UAshfallAnchorBodyApp::PaintCell(AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& S, const FBox2f& Rc) const
{
	using namespace AshfallCharacterPages;
	const FAshfallSessionCore* Core = this->Core();
	const FAshfallCharacterModel* Ch = Core ? Core->Character() : nullptr;
	if (!Ch)
	{
		return;
	}
	const FSlateFontInfo Small = FontPx(EFace::CapsMedium, 11.f, 0.2f, false);
	const FSlateFontInfo Name = FontPx(EFace::TextMedium, 13.f, 0.f, false);
	if (Cell.Id.StartsWith(SlotPrefix))
	{
		const FString SlotId = Cell.Id.Mid(SlotPrefix.Len());
		const FName Item = Ch->Equipped(SlotId);
		const FAshfallItemSpec* Spec = Core->Shop().Spec(Item);
		const FVector2f Sz = Rc.GetSize();
		// Name top left, pips under it, a square picture on the right (Unity 10.2).
		FLinearColor Outline = S.bSelected ? Cyan() : WithAlpha(CyanDim(), 0.6f);
		float Width = S.bSelected ? 1.5f : 1.f;
		if (S.bDropOk) { Outline = Mint(); Width = 2.f; }
		if (S.bFocused) { Outline = White(); Width = 2.5f; }
		AshfallDraw::CutFrame(C, Rc.Min, Sz, FVector4f(5.f, 0.f, 5.f, 0.f), S.bSelected ? WithAlpha(CyanFaint(), 0.5f) : BgCell(), Outline, Width); C.Layer += 1;
		AshfallDraw::Text(C, SlotLabel(Ch->Data(), SlotId).ToUpper(), Small, Rc.Min + FVector2f(6.f, 4.f), Cyan());
		const float Pic = Sz.Y - 8.f;
		const FBox2f PicBox(FVector2f(Rc.Max.X - Pic - 4.f, Rc.Min.Y + 4.f), FVector2f(Rc.Max.X - 4.f, Rc.Max.Y - 4.f));
		if (UTexture2D* Tex = ItemPicture(Spec))
		{
			AshfallDraw::Texture(C, Tex, PicBox.Min, PicBox.GetSize(), FLinearColor::White);
		}
		else
		{
			AshfallDraw::Icon(C, Spec ? R::KindIcon(*Spec) : FString(TEXT("plus")), PicBox.Min + PicBox.GetSize() * 0.2f, PicBox.GetSize() * 0.6f, WithAlpha(CyanDim(), Spec ? 1.f : 0.6f));
		}
		if (Spec)
		{
			FString N = Spec->Name;
			bool bCut = false;
			while (N.Len() > 4 && AshfallDraw::Measure(N + (bCut ? TEXT("…") : TEXT("")), Name).X > Sz.X - Pic - 16.f) { N = N.LeftChop(1); bCut = true; }
			if (bCut) { N += TEXT("…"); }
			AshfallDraw::Text(C, N, Name, Rc.Min + FVector2f(6.f, 18.f), White());
		}
		const TArray<FAshfallCharacterModificationSocket> Sk = Ch->ModificationSockets(SlotId);
		for (int32 I = 0; I < Sk.Num(); ++I)
		{
			AshfallDraw::Rect(C, FVector2f(Rc.Min.X + 6.f + I * 9.f, Rc.Max.Y - 8.f), FVector2f(7.f, 3.f), Ch->InstalledModification(SlotId, I).IsNone() ? WithAlpha(AmberDim(), 0.6f) : Amber());
		}
		const FAshfallCharacterSlot* Def = Ch->Data().Slots.FindByPredicate([&SlotId](const FAshfallCharacterSlot& X) { return X.Id == SlotId; });
		if (Def && !Def->CoreEquipment.IsNone() && Def->CoreEquipment == Item)
		{
			AshfallDraw::Text(C, TEXT("CORE"), Small, FVector2f(Rc.Min.X + 6.f + Sk.Num() * 9.f + 4.f, Rc.Max.Y - 15.f), AmberText());
		}
		return;
	}
	if (Cell.Id.StartsWith(SocketPrefix))
	{
		const int32 I = FCString::Atoi(*Cell.Id.Mid(SocketPrefix.Len()));
		const FString SlotId = SelectedSlot();
		const FName Mod = Ch->InstalledModification(SlotId, I);
		const FAshfallItemSpec* Spec = Core->Shop().Spec(Mod);
		ItemBox(C, FBox2f(Rc.Min, FVector2f(Rc.Min.X + Rc.GetSize().Y, Rc.Max.Y)), Spec, TEXT("module"), 0, S.bSelected, S.bFocused, S.bHovered, S.bDropOk, S.bDropRefused);
		const TArray<FAshfallCharacterModificationSocket> Sk = Ch->ModificationSockets(SlotId);
		const FString Cap = IsImplants() ? FString::Printf(TEXT("AUG %d"), I + 1) : (Sk.IsValidIndex(I) && !Sk[I].Label.IsEmpty() ? Sk[I].Label.ToUpper() : FString::Printf(TEXT("SOCKET %d"), I + 1));
		AshfallDraw::Text(C, Cap, Small, FVector2f(Rc.Min.X + Rc.GetSize().Y + 6.f, Rc.Min.Y + 4.f), Cyan());
		AshfallDraw::Text(C, Spec ? Spec->Name.Left(12) : FString(TEXT("Empty")), Name, FVector2f(Rc.Min.X + Rc.GetSize().Y + 6.f, Rc.Min.Y + 20.f), Spec ? White() : Grey());
		return;
	}
	if (Cell.Id.StartsWith(ModPrefix))
	{
		const FString LoadoutSlot = Cell.Id.Mid(ModPrefix.Len());
		const FAshfallCraftWeapon* Def = Core->Crafting() ? Core->Crafting()->FindWeapon(Ch->Equipped(WeaponSlotId())) : nullptr;
		const FAshfallWeaponLoadout* L = Def ? Core->Crafting()->GetLoadout(Def->Id) : nullptr;
		const FName Fitted = L ? L->Fitted(LoadoutSlot) : NAME_None;
		const FAshfallItemSpec* Spec = Core->Shop().Spec(Fitted);
		ItemBox(C, FBox2f(Rc.Min, FVector2f(Rc.Min.X + Rc.GetSize().Y, Rc.Max.Y)), Spec, TEXT("module"), 0, S.bSelected, S.bFocused, S.bHovered, S.bDropOk, S.bDropRefused);
		AshfallDraw::Text(C, LoadoutSlot.ToUpper(), Small, FVector2f(Rc.Min.X + Rc.GetSize().Y + 6.f, Rc.Min.Y + 4.f), Cyan());
		AshfallDraw::Text(C, Spec ? Spec->Name.Left(11) : FString(TEXT("Empty")), Name, FVector2f(Rc.Min.X + Rc.GetSize().Y + 6.f, Rc.Min.Y + 20.f), Spec ? White() : Grey());
		return;
	}
	if (Cell.Id.StartsWith(CandPrefix))
	{
		// Backpack column: what fits the selection is lit, the rest dim; the picked item is selected.
		const FName Item(*Cell.Id.Mid(CandPrefix.Len()));
		const bool bFits = Candidates.Contains(Item);
		AshfallDraw::FCtx Dim(C.Out, C.Layer, C.Geo, C.Opacity * (bFits ? 1.f : 0.45f));
		ItemBox(Dim, Rc, Core->Shop().Spec(Item), TEXT("misc"), Core->Shop().Quantity(Item), PackSel == Cell.Id, S.bFocused, S.bHovered, false, false, Core->Locks().IsLocked(Item));
		C.Layer = Dim.Layer;
	}
}

void UAshfallAnchorBodyApp::AppendHints(TArray<FAshfallAnchorHint>& Out) const
{
	const FString Focus = Cells && Cells->GetSlate().IsValid() ? Cells->GetSlate()->GetFocusedCell() : FString();
	if (Focus.StartsWith(AshfallCharacterPages::CandPrefix))
	{
		Out.Add(Hint({ TEXT("Enter") }, IsWeaponPage() && SelectedCell.StartsWith(AshfallCharacterPages::ModPrefix) ? TEXT("Fit mod") : TEXT("Equip")));
		Out.Add(Hint({ TEXT("mouse-left") }, TEXT("Drag to fit")));
	}
	else
	{
		Out.Add(Hint({ TEXT("Enter") }, TEXT("Select")));
	}
	Out.Add(Hint({ TEXT("↑"), TEXT("↓") }, TEXT("Move")));
}

void UAshfallAnchorBodyApp::AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const
{
	if (Cells)
	{
		Cells->AppendQa(const_cast<UAshfallAnchorBodyApp*>(this), FString(), Out);
	}
}

void UAshfallAnchorBodyApp::AppendStateQa(const TSharedRef<FJsonObject>& Out) const
{
	const FAshfallSessionCore* C = Core();
	Out->SetStringField(TEXT("selected"), SelectedCell);
	Out->SetStringField(TEXT("slot"), SelectedSlot());
	Out->SetNumberField(TEXT("socket"), Socket);
	Out->SetNumberField(TEXT("equips"), Equips);
	TArray<TSharedPtr<FJsonValue>> Cands, Slots;
	for (const FName N : Candidates) Cands.Add(MakeShared<FJsonValueString>(N.ToString()));
	Out->SetArrayField(TEXT("candidates"), Cands);
	if (C && C->Character())
	{
		TSharedRef<FJsonObject> Worn = MakeShared<FJsonObject>();
		for (const FAshfallBodyBox& B : Boxes)
		{
			Worn->SetStringField(B.Slot, C->Character()->Equipped(B.Slot).ToString());
			// leader end on its part, start on its box edge (QA: every leader ends on its dot)
			TSharedRef<FJsonObject> L = MakeShared<FJsonObject>();
			L->SetArrayField(TEXT("box"), { MakeShared<FJsonValueNumber>(B.Box.Min.X), MakeShared<FJsonValueNumber>(B.Box.Min.Y), MakeShared<FJsonValueNumber>(B.Box.Max.X), MakeShared<FJsonValueNumber>(B.Box.Max.Y) });
			L->SetArrayField(TEXT("dot"), { MakeShared<FJsonValueNumber>(B.Dot.X), MakeShared<FJsonValueNumber>(B.Dot.Y) });
			L->SetBoolField(TEXT("right"), B.bRight);
			Slots.Add(MakeShared<FJsonValueObject>(L));
		}
		Out->SetObjectField(TEXT("worn"), Worn);
		Out->SetArrayField(TEXT("map"), Slots);
	}
}

bool UAshfallAnchorBodyApp::HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError)
{
	if (Verb == TEXT("select"))
	{
		FString Id;
		if (!Args.IsValid() || !Args->TryGetStringField(TEXT("cell"), Id))
		{
			OutError = TEXT("bad_args: {cell}");
			return true;
		}
		Select(Id);
		return true;
	}
	return false;
}

// ================================================================ equipment (page chips)

void UAshfallAnchorEquipmentApp::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	TWeakObjectPtr<UAshfallAnchorEquipmentApp> Weak(this);
	static const TCHAR* Names[] = { TEXT("PRIMARY"), TEXT("SECONDARY"), TEXT("ARMOUR & KIT") };
	static const TCHAR* Ids[] = { TEXT("character-tab-primary"), TEXT("character-tab-secondary"), TEXT("character-tab-armour") };
	float X = 0.f;
	for (int32 I = 0; I < 3; ++I)
	{
		const FString Label = Names[I];
		UAshfallButton* B = Chip(Label, [Weak, I]() { if (Weak.IsValid()) { Weak->Cue(EAshfallCue::AnchorSelect); Weak->SetSubPage(I); } }, Ids[I]);
		B->Look = [Weak, I, Label](AshfallDraw::FCtx& C, FVector2f Sz, const FAshfallButtonState& St)
		{
			const bool bOn = Weak.IsValid() && Weak->Page == I;
			AshfallDraw::CutFrame(C, FVector2f::ZeroVector, Sz, FVector4f(4.f, 0.f, 4.f, 0.f), bOn ? WithAlpha(CyanFaint(), 0.7f) : BgCell(),
				St.FocusAlpha > 0.01f ? White() : (bOn ? Cyan() : WithAlpha(CyanDim(), St.bHovered ? 0.9f : 0.5f)), St.FocusAlpha > 0.01f ? 2.f : 1.f); C.Layer += 1;
			const FSlateFontInfo F = FontPx(EFace::CapsSemiBold, 13.f, 0.3f, false);
			const FVector2f TS = AshfallDraw::Measure(Label, F);
			AshfallDraw::Text(C, Label, F, (Sz - TS) * 0.5f, bOn ? White() : WhiteDim());
		};
		B->MinSize = FVector2D(AshfallDraw::Measure(Label, FontPx(EFace::CapsSemiBold, 13.f, 0.3f, false)).X + 28.f, 26.0);
		Place(Canvas, B, FVector2D(X, 0.0), B->MinSize);
		X += B->MinSize.X + 8.f;
		PageButtons.Add(B);
	}
}

void UAshfallAnchorEquipmentApp::SetSubPage(int32 InPage)
{
	Page = FMath::Clamp(InPage, 0, 2);
	SelectedCell.Reset();
	Socket = -1;
	Refresh();
}

void UAshfallAnchorEquipmentApp::AppendStateQa(const TSharedRef<FJsonObject>& Out) const
{
	Super::AppendStateQa(Out);
	static const TCHAR* Names[] = { TEXT("primary"), TEXT("secondary"), TEXT("armour") };
	Out->SetStringField(TEXT("page"), Names[FMath::Clamp(Page, 0, 2)]);
}

bool UAshfallAnchorEquipmentApp::HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError)
{
	if (Verb == TEXT("page"))
	{
		int32 P = 2;
		if (Args.IsValid())
		{
			Args->TryGetNumberField(TEXT("page"), P);
		}
		SetSubPage(P);
		return true;
	}
	return Super::HandleQa(Verb, Args, OutError);
}

// ================================================================ stats

namespace AshfallStatsPage
{
	constexpr float Top = 54.f, ColW = 270.f, RowH = 24.f;
}

void UAshfallAnchorStatsApp::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
	WidgetTree->RootWidget = Canvas;
	TWeakObjectPtr<UAshfallAnchorStatsApp> Weak(this);
	Cells = WidgetTree->ConstructWidget<UAshfallAnchorCells>(UAshfallAnchorCells::StaticClass());
	Place(Canvas, Cells, FVector2D::ZeroVector, FVector2D(BodyW, BodyH));
	SAshfallAnchorCells& S = Cells->Get();
	S.Desired = FVector2D(BodyW, BodyH);
	S.RowStep = AshfallStatsPage::RowH;
	S.PaintBack = [Weak](AshfallDraw::FCtx& C, FVector2f Size) { if (Weak.IsValid()) Weak->Paint(C, Size); };
	S.PaintCell = [Weak](AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& St, const FBox2f& Rc) { if (Weak.IsValid()) Weak->PaintRow(C, Cell, St, Rc); };
	S.OnSelect = [Weak](const FString& Id)
	{
		if (UAshfallAnchorStatsApp* Self = Weak.Get())
		{
			Self->SelectedCell = Id;   // a click selects; Enter, + or the RAISE chip spend the point
			Self->Cells->Get().Selected = Id;
		}
	};
	S.OnFocusCell = [Weak](const FString& Id) { if (UAshfallAnchorStatsApp* Self = Weak.Get()) { Self->SelectedCell = Id; Self->Cells->Get().Selected = Id; } };
	S.OnKey = [Weak](const FString& Id, const FKeyEvent& K)
	{
		const FKey Key = K.GetKey();
		if ((Key == EKeys::Add || Key == EKeys::Equals || Key == EKeys::Enter) && Weak.IsValid())
		{
			return Weak->Raise(Id);
		}
		return false;
	};
	RaiseButton = Chip(TEXT("+ RAISE"), [Weak]() { if (Weak.IsValid()) Weak->Raise(Weak->SelectedCell); }, TEXT("stats-raise"), 80.f);
	Place(Canvas, RaiseButton, FVector2D(BodyW - 92.0, 2.0), RaiseButton->MinSize);
	NameForQa(Cells, TEXT("stats-panel"));
}

void UAshfallAnchorStatsApp::Refresh()
{
	using namespace AshfallStatsPage;
	const FAshfallSessionCore* C = Core();
	if (!C || !C->Character() || !Cells)
	{
		return;
	}
	const FAshfallCharacterCatalog& Data = C->Character()->Data();
	SAshfallAnchorCells& S = Cells->Get();
	S.Cells.Reset();
	// Column 1: attributes (fixed). Column 2: skills by category (scrolls). Column 3: derived values (scrolls with it).
	for (int32 I = 0; I < Data.Attributes.Num(); ++I)
	{
		FAshfallCell Row;
		Row.Id = TEXT("stat-attr-") + Data.Attributes[I].Id;
		Row.Rect = FBox2f(FVector2f(0.f, Top + 22.f + I * (RowH + 4.f)), FVector2f(ColW - 12.f, Top + 22.f + I * (RowH + 4.f) + RowH));
		S.Cells.Add(Row);
	}
	float Y = 0.f;
	FString LastCategory;
	for (const FAshfallCharacterSkill& Skill : Data.Skills)
	{
		if (Skill.Category != LastCategory)
		{
			LastCategory = Skill.Category;
			Y += Y > 0.f ? 22.f : 18.f;
		}
		FAshfallCell Row;
		Row.Id = TEXT("stat-skill-") + Skill.Id;
		Row.Rect = FBox2f(FVector2f(0.f, Y), FVector2f(ColW, Y + RowH));
		Row.bScrolls = true;
		S.Cells.Add(Row);
		Y += RowH + 2.f;
	}
	S.ScrollRect = FBox2f(FVector2f(ColW + 8.f, Top + 4.f), FVector2f(2.f * ColW + 8.f, BodyH - 4.f));
	S.ScrollContent = Y;
	S.ScrollY = AshfallAnchorRules::ClampScroll(S.ScrollY, S.ScrollContent, S.ScrollRect.GetSize().Y);
	if (SelectedCell.IsEmpty() && S.Cells.Num() > 0)
	{
		SelectedCell = S.Cells[0].Id;
	}
	S.Selected = SelectedCell;
}

bool UAshfallAnchorStatsApp::Raise(const FString& CellId)
{
	FAshfallSessionCore* C = Core();
	FAshfallCharacterModel* Ch = C ? C->Character() : nullptr;
	if (!Ch)
	{
		return false;
	}
	FString Reason;
	bool bOk = false;
	if (CellId.StartsWith(TEXT("stat-attr-")))
	{
		bOk = Ch->TryRaiseAttribute(CellId.Mid(10), Reason);
	}
	else if (CellId.StartsWith(TEXT("stat-skill-")))
	{
		bOk = Ch->TryRaiseSkill(CellId.Mid(11), Reason);
	}
	else
	{
		return false;
	}
	if (bOk)
	{
		++Raised;
		Cue(EAshfallCue::AnchorInstall);
		Say(FString::Printf(TEXT("%s raised."), *Ch->Data().Label(CellId.StartsWith(TEXT("stat-attr-")) ? CellId.Mid(10) : CellId.Mid(11))));
	}
	else
	{
		Cue(EAshfallCue::AnchorError);
		Say(Reason, true);
	}
	return true;
}

void UAshfallAnchorStatsApp::Paint(AshfallDraw::FCtx& C, FVector2f Size) const
{
	using namespace AshfallStatsPage;
	const FAshfallSessionCore* Core = this->Core();
	const FAshfallCharacterModel* Ch = Core ? Core->Character() : nullptr;
	if (!Ch)
	{
		return;
	}
	const FAshfallCharacterCatalog& Data = Ch->Data();
	// Head: level, experience, points.
	const FSlateFontInfo Big = FontPx(EFace::NumSemiBold, 24.f, 0.f, false);
	const FSlateFontInfo Lab = FontPx(EFace::CapsSemiBold, 13.f, 0.4f, false);
	const FSlateFontInfo Small = FontPx(EFace::CapsMedium, 12.f, 0.3f, false);
	AshfallDraw::Text(C, TEXT("LEVEL"), Lab, FVector2f(0.f, 2.f), Cyan());
	AshfallDraw::Text(C, FString::FromInt(Ch->Level()), Big, FVector2f(0.f, 16.f), White());
	const int32 Per = FMath::Max(1, Data.ExperiencePerLevel);
	const int32 Into = Ch->Experience() % Per;
	AshfallDraw::Text(C, FString::Printf(TEXT("XP  %d / %d"), Into, Per), Small, FVector2f(60.f, 6.f), WhiteDim());
	Meter(C, FVector2f(60.f, 26.f), FVector2f(200.f, 4.f), float(Into) / Per);
	const FString Points = FString::Printf(TEXT("ATTRIBUTE POINTS %d   ·   SKILL POINTS %d"), Ch->AttributePoints(), Ch->SkillPoints());
	AshfallDraw::Text(C, Points, Lab, FVector2f(290.f, 10.f), Ch->AttributePoints() + Ch->SkillPoints() > 0 ? AmberText() : WhiteDim());
	AshfallDraw::Rect(C, FVector2f(0.f, Top - 6.f), FVector2f(Size.X, 1.f), WithAlpha(CyanDim(), 0.5f));
	// Column heads.
	int32 MaxAttr = 0;
	bool bShared = true;
	for (const FAshfallCharacterAttribute& A : Data.Attributes)
	{
		bShared &= MaxAttr == 0 || MaxAttr == A.Maximum;
		MaxAttr = A.Maximum;
	}
	AshfallDraw::Text(C, bShared ? FString::Printf(TEXT("ATTRIBUTES  ·  OF %d"), MaxAttr) : FString(TEXT("ATTRIBUTES  ·  OF MAX")), Lab, FVector2f(0.f, Top), Cyan());
	AshfallDraw::Text(C, TEXT("SKILLS"), Lab, FVector2f(ColW + 8.f, Top - 16.f), Cyan());
	// Skill categories (drawn in the scroll region's space).
	{
		float Y = 0.f;
		FString LastCategory;
		const SAshfallAnchorCells* S = Cells ? Cells->GetSlate().Get() : nullptr;
		const float Scroll = S ? S->ScrollY : 0.f;
		for (const FAshfallCharacterSkill& Skill : Data.Skills)
		{
			if (Skill.Category != LastCategory)
			{
				LastCategory = Skill.Category;
				Y += Y > 0.f ? 22.f : 18.f;
				const float Drawn = Top + 4.f + Y - Scroll - 16.f;
				if (Drawn > Top && Drawn < BodyH - 14.f)
				{
					AshfallDraw::Text(C, Skill.Category.ToUpper(), Small, FVector2f(ColW + 8.f, Drawn), Mint());
				}
			}
			Y += RowH + 2.f;
		}
	}
	// Column 3: derived values and the selected row's breakdown.
	const float X3 = 2.f * ColW + 26.f;
	Section(C, FVector2f(X3, Top - 2.f), FVector2f(Size.X - X3, BodyH - Top + 2.f));
	const FSlateFontInfo Row = FontPx(EFace::TextRegular, 13.f, 0.f, false);
	const FSlateFontInfo Val = FontPx(EFace::NumSemiBold, 13.f, 0.f, false);
	FString Id = SelectedCell;
	Id.RemoveFromStart(TEXT("stat-attr-"));
	Id.RemoveFromStart(TEXT("stat-skill-"));
	float Y = Top + 6.f;
	AshfallDraw::Text(C, Data.Label(Id).ToUpper(), Lab, FVector2f(X3 + 12.f, Y), White());
	Y += 20.f;
	const FAshfallCharacterStatBreakdown B = Ch->Breakdown(Id);
	const TPair<const TCHAR*, float> Parts[] = { { TEXT("Base"), B.BaseValue }, { TEXT("Growth"), B.Progression }, { TEXT("Linked"), B.Dependencies },
		{ TEXT("Flat"), B.Flat }, { TEXT("Scale"), B.Percent }, { TEXT("Total"), B.FinalValue } };
	for (const auto& P : Parts)
	{
		AshfallDraw::Text(C, P.Key, Row, FVector2f(X3 + 12.f, Y), WhiteDim());
		const FString V = FString::Printf(TEXT("%.1f"), P.Value);
		AshfallDraw::Text(C, V, Val, FVector2f(Size.X - 14.f - AshfallDraw::Measure(V, Val).X, Y), White());
		Y += 17.f;
	}
	if (SelectedCell.StartsWith(TEXT("stat-skill-")))
	{
		AshfallDraw::Text(C, FString::Printf(TEXT("TRAINED +%d  ·  CAP +%d"), Ch->TrainedSkill(Id), Ch->SkillTrainingCap(Id)), Small, FVector2f(X3 + 12.f, Y + 2.f), WhiteDim());
		Y += 18.f;
	}
	Y += 8.f;
	AshfallDraw::Text(C, TEXT("DERIVED"), Lab, FVector2f(X3 + 12.f, Y), Cyan());
	Y += 18.f;
	for (const FAshfallCharacterDerivedStat& D : Data.DerivedStats)
	{
		if (Y > BodyH - 18.f)
		{
			break;
		}
		const FString Label = D.Id == TEXT("nano") ? FString(TEXT("Nano rating")) : D.Label;
		AshfallDraw::Text(C, Label, Row, FVector2f(X3 + 12.f, Y), WhiteDim());
		const FString V = FString::Printf(TEXT("%.0f%s"), Ch->Stat(D.Id), *D.Unit);
		AshfallDraw::Text(C, V, Val, FVector2f(Size.X - 14.f - AshfallDraw::Measure(V, Val).X, Y), White());
		Y += 16.f;
	}
}

void UAshfallAnchorStatsApp::PaintRow(AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& S, const FBox2f& Rc) const
{
	const FAshfallSessionCore* Core = this->Core();
	const FAshfallCharacterModel* Ch = Core ? Core->Character() : nullptr;
	if (!Ch)
	{
		return;
	}
	const bool bAttr = Cell.Id.StartsWith(TEXT("stat-attr-"));
	const FString Id = bAttr ? Cell.Id.Mid(10) : Cell.Id.Mid(11);
	if (S.bSelected || S.bFocused || S.bHovered)
	{
		AshfallDraw::CutFrame(C, Rc.Min, Rc.GetSize(), FVector4f(3.f, 0.f, 3.f, 0.f), S.bSelected ? WithAlpha(CyanFaint(), 0.5f) : FLinearColor::Transparent,
			S.bFocused ? White() : (S.bSelected ? Cyan() : WithAlpha(CyanDim(), 0.6f)), S.bFocused ? 2.f : 1.f); C.Layer += 1;
	}
	const FSlateFontInfo Row = FontPx(EFace::TextMedium, 14.f, 0.f, false);
	const FSlateFontInfo Val = FontPx(EFace::NumSemiBold, 14.f, 0.f, false);
	AshfallDraw::Text(C, Ch->Data().Label(Id), Row, Rc.Min + FVector2f(8.f, 3.f), White());
	const float Value = Ch->Stat(Id);
	const FString V = FString::Printf(TEXT("%.0f"), Value);
	const float VX = Rc.Max.X - 34.f - AshfallDraw::Measure(V, Val).X;
	AshfallDraw::Text(C, V, Val, FVector2f(VX, Rc.Min.Y + 3.f), White());
	if (bAttr)
	{
		const FAshfallCharacterAttribute* A = Ch->Data().Attributes.FindByPredicate([&Id](const FAshfallCharacterAttribute& X) { return X.Id == Id; });
		Meter(C, FVector2f(Rc.Min.X + 110.f, Rc.Min.Y + 11.f), FVector2f(VX - Rc.Min.X - 122.f, 3.f), A && A->Maximum > 0 ? Value / A->Maximum : 0.f);
	}
	else
	{
		// A skill's meter is its practice toward the next point (Unity PRACTICE column); the cap is a line in the side panel.
		Meter(C, FVector2f(Rc.Min.X + 130.f, Rc.Min.Y + 11.f), FVector2f(FMath::Max(10.f, VX - Rc.Min.X - 142.f), 3.f), Ch->SkillUseProgress(Id));
	}
	const bool bCan = bAttr ? Ch->AttributePoints() > 0 : Ch->SkillPoints() > 0;
	AshfallDraw::Icon(C, TEXT("plus"), FVector2f(Rc.Max.X - 24.f, Rc.Min.Y + 4.f), FVector2f(16.f, 16.f), bCan ? AmberText() : WithAlpha(Grey(), 0.5f));
}

void UAshfallAnchorStatsApp::FocusContent()
{
	if (Cells)
	{
		Cells->Focus(GetOwningPlayer());
	}
}

void UAshfallAnchorStatsApp::AppendHints(TArray<FAshfallAnchorHint>& Out) const
{
	Out.Add(Hint({ TEXT("Enter") }, TEXT("Raise")));
	Out.Add(Hint({ TEXT("↑"), TEXT("↓") }, TEXT("Move")));
}

void UAshfallAnchorStatsApp::AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const
{
	if (Cells)
	{
		Cells->AppendQa(const_cast<UAshfallAnchorStatsApp*>(this), FString(), Out);
	}
}

void UAshfallAnchorStatsApp::AppendStateQa(const TSharedRef<FJsonObject>& Out) const
{
	const FAshfallSessionCore* C = Core();
	Out->SetStringField(TEXT("selected"), SelectedCell);
	Out->SetNumberField(TEXT("raised"), Raised);
	if (const FAshfallCharacterModel* Ch = C ? C->Character() : nullptr)
	{
		Out->SetNumberField(TEXT("level"), Ch->Level());
		Out->SetNumberField(TEXT("experience"), Ch->Experience());
		Out->SetNumberField(TEXT("attributePoints"), Ch->AttributePoints());
		Out->SetNumberField(TEXT("skillPoints"), Ch->SkillPoints());
		TSharedRef<FJsonObject> Attr = MakeShared<FJsonObject>();
		for (const FAshfallCharacterAttribute& A : Ch->Data().Attributes)
		{
			Attr->SetNumberField(A.Id, Ch->BaseAttribute(A.Id));
		}
		Out->SetObjectField(TEXT("attributes"), Attr);
	}
}

bool UAshfallAnchorStatsApp::HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError)
{
	if (Verb == TEXT("select"))
	{
		FString Id;
		if (!Args.IsValid() || !Args->TryGetStringField(TEXT("cell"), Id))
		{
			OutError = TEXT("bad_args: {cell}");
			return true;
		}
		SelectedCell = Id;
		if (Cells) { Cells->Get().Selected = Id; Cells->Get().FocusCell(Id); }
		return true;
	}
	return false;
}
