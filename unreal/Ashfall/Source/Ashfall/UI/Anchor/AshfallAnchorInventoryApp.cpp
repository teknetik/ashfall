#include "UI/Anchor/AshfallAnchorInventoryApp.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/TextBlock.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Game/AshfallCarryMounts.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallHotbarModel.h"
#include "Game/AshfallItemLocks.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "UI/Anchor/AshfallAnchorCells.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallAnchorInventoryApp)

using namespace AshfallStyle;
namespace R = AshfallAnchorRules;

namespace AshfallInventory
{
	constexpr float LeftW = 296.f, RightX = 306.f, RightW = 532.f;
	constexpr float StageH = 300.f, StripTop = 312.f, StripCellH = 40.f, StripGap = 6.f;
	constexpr float GridTop = 64.f, GridBottom = 232.f, CellH = 52.f, CellGap = 6.f;
	constexpr float CardTop = 242.f;
	const TCHAR* InvPrefix = TEXT("inv-");
	const TCHAR* StripPrefix = TEXT("packbar-slot");
	const TCHAR* WornPrefix = TEXT("pack-worn-");

	FString SlotGlyph(const FString& SlotNo)
	{
		if (SlotNo == TEXT("primary")) return TEXT("primary");
		if (SlotNo == TEXT("secondary")) return TEXT("secondary");
		if (SlotNo == TEXT("storage")) return TEXT("back-pack");
		if (SlotNo == TEXT("belt")) return TEXT("waist");
		if (SlotNo == TEXT("sling")) return TEXT("sling");
		FString P = SlotNo;
		P.RemoveFromStart(TEXT("armour_"));
		return P;   // head, chest, arms, hands, legs, feet are icons.json names
	}

	FLinearColor RarityColour(EAshfallItemRarity Rarity)
	{
		switch (Rarity)
		{
		case EAshfallItemRarity::Rare: return AmberText();
		case EAshfallItemRarity::Uncommon: return Mint();
		default: return White();
		}
	}
}

void UAshfallAnchorInventoryApp::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	using namespace AshfallInventory;
	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
	WidgetTree->RootWidget = Canvas;
	TWeakObjectPtr<UAshfallAnchorInventoryApp> Weak(this);

	Stage = FBox2f(FVector2f(0.f, 0.f), FVector2f(LeftW, StageH));
	StripArea = FBox2f(FVector2f(0.f, StripTop), FVector2f(LeftW, BodyH));
	GridArea = FBox2f(FVector2f(RightX + 10.f, GridTop), FVector2f(RightX + RightW - 18.f, GridBottom));
	CardArea = FBox2f(FVector2f(RightX, CardTop), FVector2f(RightX + RightW, BodyH));

	Cells = WidgetTree->ConstructWidget<UAshfallAnchorCells>(UAshfallAnchorCells::StaticClass());
	Place(Canvas, Cells, FVector2D::ZeroVector, FVector2D(BodyW, BodyH));
	SAshfallAnchorCells& S = Cells->Get();
	S.Desired = FVector2D(BodyW, BodyH);
	S.ScrollRect = GridArea;
	S.RowStep = CellH + CellGap;
	S.PaintBack = [Weak](AshfallDraw::FCtx& C, FVector2f Size) { if (Weak.IsValid()) Weak->Paint(C, Size); };
	S.PaintCell = [Weak](AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& St, const FBox2f& R) { if (Weak.IsValid()) Weak->PaintCell(C, Cell, St, R); };
	S.PaintGhost = [Weak](AshfallDraw::FCtx& C, const FString& Id, FVector2f P)
	{
		const UAshfallAnchorInventoryApp* Self = Weak.Get();
		const FAshfallSessionCore* Core = Self ? Self->Core() : nullptr;
		if (!Core)
		{
			return;
		}
		const FAshfallItemSpec* Spec = Core->Shop().Spec(Self->ItemOf(Id));
		ItemBox(C, FBox2f(P - FVector2f(26.f, 20.f), P + FVector2f(26.f, 20.f)), Spec, TEXT("misc"), 0, true, false, false, false, false);
	};
	S.OnSelect = [Weak](const FString& Id) { if (Weak.IsValid()) Weak->Select(Id); };
	S.OnFocusCell = [Weak](const FString& Id) { if (Weak.IsValid() && !Id.StartsWith(TEXT("inv-empty"))) Weak->Select(Id); };
	S.OnActivate = [Weak](const FString& Id)
	{
		UAshfallAnchorInventoryApp* Self = Weak.Get();
		if (Self && Id.StartsWith(InvPrefix))
		{
			Self->Wear(Self->ItemOf(Id));
		}
	};
	S.OnContext = [Weak](const FString& Id)
	{
		UAshfallAnchorInventoryApp* Self = Weak.Get();
		UAshfallSessionSubsystem* Session = Self ? Self->GetSession() : nullptr;
		if (!Session)
		{
			return;
		}
		if (Id.StartsWith(InvPrefix))
		{
			Session->ToggleLock(Self->ItemOf(Id));
		}
		else if (const int32 SlotNo = Self->StripSlotOf(Id); SlotNo >= FAshfallHotbarModel::FirstItemSlot && Self->Core())
		{
			Self->Core()->Quickbar()->Clear(SlotNo);   // Unity: strip right-click clears
		}
	};
	S.OnCanDrop = [Weak](const FString& From, const FString& To) { return Weak.IsValid() && Weak->CanDrop(From, To); };
	S.OnDrop = [Weak](const FString& From, const FString& To) { if (Weak.IsValid()) Weak->Drop(From, To); };
	S.OnDragStart = [Weak](const FString&) { if (Weak.IsValid()) Weak->Cue(EAshfallCue::AnchorDragStart); };
	S.OnKey = [Weak](const FString& Id, const FKeyEvent& K) { return Weak.IsValid() && Weak->KeyOnCell(Id, K); };

	// Tools row: the five filter chips and the order.
	float X = RightX + 10.f;
	for (const FString& Id : R::FilterIds())
	{
		const FString FilterId = Id;
		UAshfallButton* B = Chip(R::FilterLabel(Id).ToUpper(), [Weak, FilterId]()
		{
			if (UAshfallAnchorInventoryApp* Self = Weak.Get())
			{
				Self->Filter = FilterId;
				Self->Cue(EAshfallCue::AnchorSelect);
				Self->Refresh();
			}
		}, TEXT("pack-filter-") + Id);
		const FString Captured = Id;
		B->Look = [Weak, Captured, Label = R::FilterLabel(Id).ToUpper()](AshfallDraw::FCtx& C, FVector2f Sz, const FAshfallButtonState& St)
		{
			const bool bOn = Weak.IsValid() && Weak->Filter == Captured;
			AshfallDraw::CutFrame(C, FVector2f::ZeroVector, Sz, FVector4f(4.f, 0.f, 4.f, 0.f), bOn ? WithAlpha(CyanFaint(), 0.7f) : BgCell(),
				St.FocusAlpha > 0.01f ? White() : (bOn ? Cyan() : WithAlpha(CyanDim(), St.bHovered ? 0.9f : 0.5f)), St.FocusAlpha > 0.01f ? 2.f : 1.f); C.Layer += 1;
			const FSlateFontInfo F = FontPx(EFace::CapsSemiBold, 12.f, 0.f, false);
			const FVector2f TS = AshfallDraw::Measure(Label, F);
			AshfallDraw::Text(C, Label, F, (Sz - TS) * 0.5f, bOn ? White() : WhiteDim());
		};
		B->MinSize = FVector2D(FMath::Max(54.f, AshfallDraw::Measure(R::FilterLabel(Id).ToUpper(), FontPx(EFace::CapsSemiBold, 12.f, 0.f, false)).X + 18.f), 24.0);
		Place(Canvas, B, FVector2D(X, 34.0), B->MinSize);
		X += B->MinSize.X + 6.f;
		FilterButtons.Add(B);
	}
	SortButton = Chip(TEXT("ORDER"), [Weak]()
	{
		if (UAshfallAnchorInventoryApp* Self = Weak.Get())
		{
			Self->Sort = R::NextSort(Self->Sort);
			Self->Cue(EAshfallCue::AnchorSelect);
			Self->Say(FString::Printf(TEXT("Order: %s"), *R::SortLabel(Self->Sort)));
			Self->Refresh();
		}
	}, TEXT("pack-sort"));
	SortButton->Look = [Weak](AshfallDraw::FCtx& C, FVector2f Sz, const FAshfallButtonState& St)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, Sz, FVector4f(4.f, 0.f, 4.f, 0.f), BgCell(), St.FocusAlpha > 0.01f ? White() : WithAlpha(CyanDim(), St.bHovered ? 0.9f : 0.5f), St.FocusAlpha > 0.01f ? 2.f : 1.f); C.Layer += 1;
		AshfallDraw::Icon(C, TEXT("sort"), FVector2f(6.f, (Sz.Y - 16.f) * 0.5f), FVector2f(16.f, 16.f), Cyan());
		const FString L = Weak.IsValid() ? R::SortLabel(Weak->Sort).ToUpper() : FString();
		const FSlateFontInfo F = FontPx(EFace::CapsSemiBold, 12.f, 0.f, false);
		AshfallDraw::Text(C, L, F, FVector2f(26.f, (Sz.Y - AshfallDraw::Measure(L, F).Y) * 0.5f), WhiteDim());
	};
	Place(Canvas, SortButton, FVector2D(RightX + RightW - 18.f - 92.f, 34.0), FVector2D(92.0, 24.0));

	// Item card: actions (right end of its heading) and the description.
	Actions = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UCanvasPanelSlot* ActionSlot = Canvas->AddChildToCanvas(Actions);
	ActionSlot->SetAutoSize(true);
	ActionSlot->SetAlignment(FVector2D(1.0, 0.0));
	ActionSlot->SetPosition(FVector2D(RightX + RightW - 12.f, CardTop + 8.f));
	auto AddAction = [&](const FString& Label, const FString& Qa, TFunction<void()> Fn)
	{
		UAshfallButton* B = Chip(Label, MoveTemp(Fn), Qa, 58.f);
		Actions->AddChildToHorizontalBox(B)->SetPadding(FMargin(6.f, 0.f, 0.f, 0.f));
		return B;
	};
	EquipButton = AddAction(TEXT("EQUIP"), TEXT("details-action-equip"), [Weak]() { if (Weak.IsValid()) Weak->Wear(Weak->ItemOf(Weak->SelectedCell)); });
	UnequipButton = AddAction(TEXT("UNEQUIP"), TEXT("details-action-unequip"), [Weak]()
	{
		UAshfallAnchorInventoryApp* Self = Weak.Get();
		FAshfallSessionCore* Core = Self ? Self->Core() : nullptr;
		if (!Core || !Core->Character())
		{
			return;
		}
		FString Reason;
		FString Worn = Self->WornSlotOf(Self->SelectedCell);
		if (Worn.IsEmpty() && FAshfallHotbarModel::IsWeaponSlot(Self->StripSlotOf(Self->SelectedCell)))
		{
			Worn = FAshfallHotbarModel::WeaponSlot(Self->StripSlotOf(Self->SelectedCell));
		}
		if (Core->Character()->TryUnequip(Worn, Reason))
		{
			Self->Cue(EAshfallCue::AnchorUnequip);
		}
		else
		{
			Self->Cue(EAshfallCue::AnchorError);
			Self->Say(Reason, true);
		}
		Self->Refresh();
	});
	UseButton = AddAction(TEXT("USE"), TEXT("details-action-use"), [Weak]()
	{
		UAshfallAnchorInventoryApp* Self = Weak.Get();
		FAshfallSessionCore* Core = Self ? Self->Core() : nullptr;
		if (Core)
		{
			Core->UseItem(Self->ItemOf(Self->SelectedCell));
			Self->Say(Core->GetNotice());
			Self->Refresh();
		}
	});
	DropButton = AddAction(TEXT("DROP"), TEXT("details-action-drop"), [Weak]()
	{
		UAshfallAnchorInventoryApp* Self = Weak.Get();
		if (UAshfallSessionSubsystem* Session = Self ? Self->GetSession() : nullptr)
		{
			const bool bOk = Session->DropItem(Self->ItemOf(Self->SelectedCell), 1);
			Self->Cue(bOk ? EAshfallCue::AnchorDrop : EAshfallCue::AnchorError);
			Self->Say(Session->GetLastNotice(), !bOk);
			Self->Refresh();
		}
	});
	LockButton = AddAction(TEXT("LOCK"), TEXT("details-action-lock"), [Weak]()
	{
		UAshfallAnchorInventoryApp* Self = Weak.Get();
		if (UAshfallSessionSubsystem* Session = Self ? Self->GetSession() : nullptr)
		{
			Session->ToggleLock(Self->ItemOf(Self->SelectedCell));
			Self->Refresh();
		}
	});
	Description = MakeText(FString(), FontPx(EFace::TextRegular, 13.f, 0.f, false), WhiteDim(), false);
	Description->SetAutoWrapText(false);
	Description->SetWrapTextAt(RightW - 160.f - 16.f);
	Place(Canvas, Description, FVector2D(RightX + 150.f, CardTop + 106.f), FVector2D(RightW - 164.f, 52.0));
	NameForQa(Description, TEXT("details-description"));
	NameForQa(Cells, TEXT("inventory-panel"));
}

FName UAshfallAnchorInventoryApp::ItemOf(const FString& CellId) const
{
	if (CellId.StartsWith(AshfallInventory::InvPrefix))
	{
		return FName(*CellId.Mid(FCString::Strlen(AshfallInventory::InvPrefix)));
	}
	const FAshfallSessionCore* C = Core();
	if (!C)
	{
		return NAME_None;
	}
	if (const int32 SlotNo = StripSlotOf(CellId))
	{
		if (FAshfallHotbarModel::IsWeaponSlot(SlotNo))
		{
			return C->Character() ? C->Character()->Equipped(FAshfallHotbarModel::WeaponSlot(SlotNo)) : NAME_None;
		}
		return C->Quickbar() ? C->Quickbar()->Item(SlotNo) : NAME_None;
	}
	const FString Worn = WornSlotOf(CellId);
	return !Worn.IsEmpty() && C->Character() ? C->Character()->Equipped(Worn) : NAME_None;
}

int32 UAshfallAnchorInventoryApp::StripSlotOf(const FString& CellId) const
{
	return CellId.StartsWith(AshfallInventory::StripPrefix) ? FCString::Atoi(*CellId.Mid(FCString::Strlen(AshfallInventory::StripPrefix))) : 0;
}

FString UAshfallAnchorInventoryApp::WornSlotOf(const FString& CellId) const
{
	return CellId.StartsWith(AshfallInventory::WornPrefix) ? CellId.Mid(FCString::Strlen(AshfallInventory::WornPrefix)) : FString();
}

FString UAshfallAnchorInventoryApp::EquipSlotFor(FName ItemId) const
{
	const FAshfallSessionCore* C = Core();
	const FAshfallCharacterModel* Ch = C ? C->Character() : nullptr;
	if (!Ch || ItemId.IsNone())
	{
		return FString();
	}
	FString First;
	for (const FAshfallCharacterSlot& SlotNo : Ch->Data().Slots)
	{
		if (Ch->Accepts(ItemId, SlotNo.Id))
		{
			if (Ch->Equipped(SlotNo.Id).IsNone())
			{
				return SlotNo.Id;
			}
			if (First.IsEmpty())
			{
				First = SlotNo.Id;
			}
		}
	}
	return First;
}

bool UAshfallAnchorInventoryApp::Wear(FName ItemId, const FString& PreferSlot)
{
	FAshfallSessionCore* C = Core();
	FAshfallCharacterModel* Ch = C ? C->Character() : nullptr;
	if (!Ch || ItemId.IsNone())
	{
		return false;
	}
	const FString SlotNo = PreferSlot.IsEmpty() ? EquipSlotFor(ItemId) : PreferSlot;
	FString Reason;
	if (SlotNo.IsEmpty())
	{
		Reason = FString::Printf(TEXT("%s is not something you wear."), *C->Shop().Spec(ItemId)->Name);
	}
	else if (Ch->TryEquip(ItemId, SlotNo, Reason))
	{
		Cue(EAshfallCue::AnchorEquip);
		Say(FString::Printf(TEXT("%s worn: %s."), *C->Shop().Spec(ItemId)->Name, *SlotLabel(Ch->Data(), SlotNo)));
		SelectedCell = AshfallInventory::WornPrefix + SlotNo;
		Refresh();
		return true;
	}
	Cue(EAshfallCue::AnchorError);
	Say(Reason, true);
	return false;
}

bool UAshfallAnchorInventoryApp::CanDrop(const FString& From, const FString& To) const
{
	const FAshfallSessionCore* C = Core();
	if (!C)
	{
		return false;
	}
	const FName Item = ItemOf(From);
	if (const int32 SlotNo = StripSlotOf(To))
	{
		if (FAshfallHotbarModel::IsWeaponSlot(SlotNo))
		{
			const FString W = FAshfallHotbarModel::WeaponSlot(SlotNo);
			return From.StartsWith(AshfallInventory::InvPrefix) && C->Character() && C->Character()->Accepts(Item, W);
		}
		if (StripSlotOf(From) >= FAshfallHotbarModel::FirstItemSlot)
		{
			return true;
		}
		return From.StartsWith(AshfallInventory::InvPrefix) && C->Quickbar() && C->Quickbar()->CanHold(Item);
	}
	const FString Worn = WornSlotOf(To);
	return !Worn.IsEmpty() && From.StartsWith(AshfallInventory::InvPrefix) && C->Character() && C->Character()->Accepts(Item, Worn);
}

bool UAshfallAnchorInventoryApp::Drop(const FString& From, const FString& To)
{
	FAshfallSessionCore* C = Core();
	UAshfallSessionSubsystem* Session = GetSession();
	if (!C || !Session)
	{
		return false;
	}
	const int32 FromSlot = StripSlotOf(From);
	bool bOk = false;
	if (To.IsEmpty())
	{
		// Off the strip: the cell is cleared (Unity strip drag-out); a pack item dropped nowhere goes back.
		if (FromSlot >= FAshfallHotbarModel::FirstItemSlot && C->Quickbar())
		{
			bOk = C->Quickbar()->Clear(FromSlot);
			if (bOk) Say(FString::Printf(TEXT("Hotbar %s cleared."), *FAshfallHotbarModel::Key(FromSlot)));
		}
		Cue(EAshfallCue::AnchorDragEnd);
	}
	else if (const int32 ToSlot = StripSlotOf(To))
	{
		if (FAshfallHotbarModel::IsWeaponSlot(ToSlot))
		{
			bOk = Wear(ItemOf(From), FAshfallHotbarModel::WeaponSlot(ToSlot));
		}
		else if (FromSlot >= FAshfallHotbarModel::FirstItemSlot && C->Quickbar())
		{
			bOk = C->Quickbar()->Swap(FromSlot, ToSlot);
			if (bOk) Say(FString::Printf(TEXT("Hotbar %s moved to %s."), *FAshfallHotbarModel::Key(FromSlot), *FAshfallHotbarModel::Key(ToSlot)));
		}
		else
		{
			bOk = Session->AssignHotbar(ToSlot, ItemOf(From));
			Say(C->GetNotice(), !bOk);
		}
		Cue(bOk ? EAshfallCue::AnchorDrop : EAshfallCue::AnchorError);
	}
	else if (const FString Worn = WornSlotOf(To); !Worn.IsEmpty())
	{
		bOk = Wear(ItemOf(From), Worn);
	}
	++Drops;
	RefusedDrops += bOk ? 0 : 1;
	Refresh();
	return bOk;
}

bool UAshfallAnchorInventoryApp::KeyOnCell(const FString& CellId, const FKeyEvent& K)
{
	FAshfallSessionCore* C = Core();
	UAshfallSessionSubsystem* Session = GetSession();
	if (!C || !Session || K.IsControlDown() || K.IsAltDown())
	{
		return false;
	}
	const FKey Key = K.GetKey();
	static const FKey Digits[] = { EKeys::Zero, EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
	for (int32 D = 0; D < 10; ++D)
	{
		if (Key != Digits[D])
		{
			continue;
		}
		const int32 SlotNo = D == 0 ? 10 : D;
		if (const int32 FromSlot = StripSlotOf(CellId); FromSlot >= FAshfallHotbarModel::FirstItemSlot)
		{
			if (FAshfallHotbarModel::IsItemSlot(SlotNo) && C->Quickbar()->Swap(FromSlot, SlotNo))
			{
				Cue(EAshfallCue::AnchorDrop);
				Say(FString::Printf(TEXT("Hotbar %s moved to %s."), *FAshfallHotbarModel::Key(FromSlot), *FAshfallHotbarModel::Key(SlotNo)));
				Cells->Get().FocusCell(FString(AshfallInventory::StripPrefix) + FString::FromInt(SlotNo));
			}
			else
			{
				Cue(EAshfallCue::AnchorError);
				Say(TEXT("Hotbar 1 and 2 hold your primary weapon and sidearm."), true);
			}
			Refresh();
			return true;
		}
		if (CellId.StartsWith(AshfallInventory::InvPrefix))
		{
			const bool bOk = Session->AssignHotbar(SlotNo, ItemOf(CellId));
			Cue(bOk ? EAshfallCue::AnchorDrop : EAshfallCue::AnchorError);
			Say(C->GetNotice(), !bOk);
			Refresh();
			return true;
		}
		return false;
	}
	if (Key == EKeys::L && CellId.StartsWith(AshfallInventory::InvPrefix))
	{
		Session->ToggleLock(ItemOf(CellId));
		Refresh();
		return true;
	}
	if ((Key == EKeys::Delete || Key == EKeys::BackSpace) && StripSlotOf(CellId) >= FAshfallHotbarModel::FirstItemSlot)
	{
		C->Quickbar()->Clear(StripSlotOf(CellId));
		Refresh();
		return true;
	}
	return false;
}

void UAshfallAnchorInventoryApp::Select(const FString& CellId)
{
	if (SelectedCell != CellId)
	{
		SelectedCell = CellId;
		Cue(EAshfallCue::AnchorInspect);
	}
	if (Cells)
	{
		Cells->Get().Selected = CellId;
	}
	UpdateCard();
}

void UAshfallAnchorInventoryApp::FocusContent()
{
	if (Cells)
	{
		Cells->Focus(GetOwningPlayer());
		if (Cells->Get().GetFocusedCell().IsEmpty() && GridItems.Num() > 0)
		{
			Cells->Get().FocusCell(AshfallInventory::InvPrefix + GridItems[0].ToString());
		}
	}
}

void UAshfallAnchorInventoryApp::Refresh()
{
	Rebuild();
	UpdateCard();
}

void UAshfallAnchorInventoryApp::TickApp(float Dt)
{
	// Pack changes have no event of their own: compare a cheap signature at most four times a second.
	const double Now = FPlatformTime::Seconds();
	if (Now < NextCheck)
	{
		return;
	}
	NextCheck = Now + 0.25;
	const FAshfallSessionCore* C = Core();
	if (!C)
	{
		return;
	}
	FString Sig;
	for (const TPair<FName, int32>& P : C->Shop().Carried())
	{
		Sig += P.Key.ToString() + TEXT(":") + FString::FromInt(P.Value) + TEXT(",");
	}
	if (const FAshfallHotbarModel* Bar = C->Quickbar())
	{
		for (int32 S = 1; S <= 10; ++S) Sig += Bar->BindingId(S) + TEXT("|");
	}
	if (Sig != Signature)
	{
		Refresh();
	}
}

void UAshfallAnchorInventoryApp::Rebuild()
{
	using namespace AshfallInventory;
	const FAshfallSessionCore* C = Core();
	if (!C || !Cells)
	{
		return;
	}
	const FAshfallShopModel& Pack = C->Shop();
	const FAshfallCharacterModel* Ch = C->Character();
	Signature.Reset();
	for (const TPair<FName, int32>& P : Pack.Carried())
	{
		Signature += P.Key.ToString() + TEXT(":") + FString::FromInt(P.Value) + TEXT(",");
	}
	if (const FAshfallHotbarModel* Bar = C->Quickbar())
	{
		for (int32 S = 1; S <= 10; ++S) Signature += Bar->BindingId(S) + TEXT("|");
	}

	// Grid: carried items in the filter, in the chosen order, then empty cells to the pack's capacity.
	TArray<const FAshfallItemSpec*> Items;
	for (const FName Id : Pack.GetOrder())
	{
		const FAshfallItemSpec* Spec = Pack.Spec(Id);
		if (Spec && Pack.Quantity(Id) > 0 && R::FilterContains(Filter, *Spec))
		{
			Items.Add(Spec);
		}
	}
	Items = R::Sorted(Items, Sort, [&Pack](FName Id) { return Pack.Quantity(Id); });
	GridItems.Reset();
	for (const FAshfallItemSpec* Spec : Items)
	{
		GridItems.Add(Spec->Id);
	}
	Capacity = Ch ? Ch->PackSlotCapacity() : 0;
	const bool bFiltered = Filter != TEXT("all");
	const int32 Count = R::CellCount(GridItems.Num(), Capacity, bFiltered);
	SAshfallAnchorCells& S = Cells->Get();
	S.Cells.Reset();
	const float GridW = GridArea.GetSize().X;
	const float CellW = (GridW - (R::GridColumns - 1) * CellGap) / R::GridColumns;
	for (int32 I = 0; I < Count; ++I)
	{
		FAshfallCell Cell;
		const int32 Row = I / R::GridColumns, Col = I % R::GridColumns;
		Cell.Rect = FBox2f(FVector2f(Col * (CellW + CellGap), Row * (CellH + CellGap)), FVector2f(Col * (CellW + CellGap) + CellW, Row * (CellH + CellGap) + CellH));
		Cell.bScrolls = true;
		if (I < GridItems.Num())
		{
			Cell.Id = InvPrefix + GridItems[I].ToString();
			Cell.bDraggable = true;
		}
		else
		{
			Cell.Id = FString::Printf(TEXT("inv-empty-%d"), I - GridItems.Num());
			Cell.bFocusable = false;
		}
		S.Cells.Add(Cell);
	}
	const int32 Rows = FMath::DivideAndRoundUp(Count, R::GridColumns);
	S.ScrollContent = Rows > 0 ? Rows * (CellH + CellGap) - CellGap : 0.f;
	S.ScrollY = R::ClampScroll(S.ScrollY, S.ScrollContent, GridArea.GetSize().Y);

	// Worn-kit boxes in two columns round the figure.
	WornBoxes.Reset();
	const float Box = R::BoxFor(Stage.GetSize(), FMath::Max(R::WornLeft().Num(), R::WornRight().Num()));
	const TArray<FBox2f> Rects = R::FigureBoxes(Stage.GetSize(), Box, R::WornLeft().Num(), R::WornRight().Num());
	const FBox2f Area = R::FigureArea(Stage.GetSize(), Box, R::FigureGap);
	const float D = FMath::Min(Area.GetSize().Y * 0.96f * 24.f / 18.5f, Area.GetSize().X * 24.f / 13.f);
	const FVector2f IconPos = Area.GetCenter() - FVector2f(D, D) * 0.5f + FVector2f(0.f, -D * 0.5f * (11.75f / 24.f - 0.5f) * 2.f);
	FigureBox = FBox2f(IconPos + FVector2f(5.5f, 2.5f) / 24.f * D, IconPos + FVector2f(18.5f, 21.f) / 24.f * D);
	for (int32 I = 0; I < Rects.Num(); ++I)
	{
		const bool bRight = I >= R::WornLeft().Num();
		const FString SlotNo = bRight ? R::WornRight()[I - R::WornLeft().Num()] : R::WornLeft()[I];
		FAshfallBodyBox B;
		B.Slot = SlotNo;
		B.bRight = bRight;
		B.Box = Rects[I];
		B.LeaderStart = R::LeaderStart(B.Box, bRight);
		FVector2f Uv(0.5f, 0.5f);
		bool bSide = false;
		const FString Part = SlotNo == TEXT("primary") ? FString(TEXT("sling")) : SlotNo == TEXT("secondary") ? FString(TEXT("belt")) : SlotNo;
		R::BodyAnchor(Part, false, Uv, bSide);
		B.Dot = FigureBox.Min + Uv * FigureBox.GetSize();
		WornBoxes.Add(B);
		FAshfallCell Cell;
		Cell.Id = WornPrefix + SlotNo;
		Cell.Rect = B.Box;
		Cell.bDropTarget = true;
		Cell.bEnabled = !Ch || Ch->Data().Slots.ContainsByPredicate([&SlotNo](const FAshfallCharacterSlot& X) { return X.Id == SlotNo; });
		S.Cells.Add(Cell);
	}

	// Hotbar strip: two rows of five under the figure (CONTENT option A).
	const float StripW = (LeftW - 4.f * StripGap) / 5.f;
	for (int32 SlotNo = 1; SlotNo <= 10; ++SlotNo)
	{
		const int32 I = SlotNo - 1, Row = I / 5, Col = I % 5;
		FAshfallCell Cell;
		Cell.Id = StripPrefix + FString::FromInt(SlotNo);
		const FVector2f P(Col * (StripW + StripGap), StripTop + Row * (StripCellH + StripGap));
		Cell.Rect = FBox2f(P, P + FVector2f(StripW, StripCellH));
		Cell.bDropTarget = true;
		Cell.bDraggable = FAshfallHotbarModel::IsItemSlot(SlotNo) && C->Quickbar() && C->Quickbar()->Occupied(SlotNo);
		S.Cells.Add(Cell);
	}
	if (!SelectedCell.IsEmpty() && !S.Cells.ContainsByPredicate([this](const FAshfallCell& X) { return X.Id == SelectedCell; }))
	{
		SelectedCell.Reset();
	}
	if (SelectedCell.IsEmpty() && GridItems.Num() > 0)
	{
		SelectedCell = InvPrefix + GridItems[0].ToString();
	}
	S.Selected = SelectedCell;
}

void UAshfallAnchorInventoryApp::UpdateCard()
{
	const FAshfallSessionCore* C = Core();
	if (!C || !EquipButton)
	{
		return;
	}
	const FName Item = ItemOf(SelectedCell);
	const FAshfallItemSpec* Spec = C->Shop().Spec(Item);
	const bool bPack = SelectedCell.StartsWith(AshfallInventory::InvPrefix);
	const FString Worn = WornSlotOf(SelectedCell);
	const bool bWornWeapon = StripSlotOf(SelectedCell) == 1 || StripSlotOf(SelectedCell) == 2;
	auto Show = [](UWidget* W, bool bOn) { W->SetVisibility(bOn ? ESlateVisibility::Visible : ESlateVisibility::Collapsed); };
	Show(EquipButton, bPack && Spec && !EquipSlotFor(Item).IsEmpty());
	Show(UnequipButton, Spec && (!Worn.IsEmpty() || bWornWeapon) && C->Character());
	Show(UseButton, bPack && Spec && C->Catalog().Consumable(Item) != nullptr);
	Show(LockButton, bPack && Spec);
	Show(DropButton, bPack && Spec);
	if (LockButton && Spec)
	{
		LockButton->Look = LookFor(EAshfallLook::StationChip, C->Locks().IsLocked(Item) ? TEXT("UNLOCK") : TEXT("LOCK"), FontPx(EFace::CapsSemiBold, 13.f, 0.3f, false), FString(), FString());
	}
	Description->SetText(FText::FromString(Spec ? (Spec->Description.IsEmpty() ? FString(TEXT("No description recorded.")) : Spec->Description) : FString()));
}

// ---------------------------------------------------------------- painting

void UAshfallAnchorInventoryApp::Paint(AshfallDraw::FCtx& C, FVector2f Size) const
{
	using namespace AshfallInventory;
	const FAshfallSessionCore* Core = this->Core();
	if (!Core)
	{
		return;
	}
	const FAshfallShopModel& Pack = Core->Shop();
	const FAshfallCharacterModel* Ch = Core->Character();
	// Figure section.
	Section(C, FVector2f(-4.f, -4.f), FVector2f(LeftW + 8.f, StageH + 8.f));
	const FBox2f Area = FigureBox;
	// Floor rings and grid under the feet.
	const FVector2f Feet(Area.GetCenter().X, Area.Max.Y + 2.f);
	for (int32 Ring = 0; Ring < 2; ++Ring)
	{
		const float Rx = Area.GetSize().X * (0.45f + 0.18f * Ring), Ry = Rx * 0.22f;
		TArray<FVector2f> Pts;
		for (int32 I = 0; I <= 40; ++I)
		{
			const float A = 2.f * PI * I / 40.f;
			Pts.Add(Feet + FVector2f(FMath::Cos(A) * Rx, FMath::Sin(A) * Ry));
		}
		AshfallDraw::Lines(C, Pts, WithAlpha(Cyan(), Ring == 0 ? 0.55f : 0.3f), 1.f);
	}
	const float D = Area.GetSize().X * 24.f / 13.f;
	AshfallDraw::Icon(C, TEXT("vitals-figure"), Area.Min - FVector2f(5.5f, 2.5f) / 24.f * D, FVector2f(D, D), WithAlpha(CyanBright(), 0.85f), false, 1.2f);
	// Leaders: bright for the selected box, dim otherwise; a dot on the part.
	for (const FAshfallBodyBox& B : WornBoxes)
	{
		const bool bSel = SelectedCell == FString(WornPrefix) + B.Slot;
		const FName Item = Ch ? Ch->Equipped(B.Slot) : NAME_None;
		const TArray<FVector2f> Route = R::Route(B.LeaderStart, B.Dot, false, 10.f);
		AshfallDraw::Lines(C, Route, WithAlpha(bSel ? CyanBright() : Cyan(), bSel ? 0.95f : (Item.IsNone() ? 0.3f : 0.6f)), bSel ? 1.5f : 1.f);
		AshfallDraw::Diamond(C, B.Dot, bSel ? 6.f : 4.f, WithAlpha(CyanBright(), bSel ? 1.f : 0.7f), true);
	}
	AshfallDraw::Text(C, TEXT("HOTBAR"), FontPx(EFace::CapsSemiBold, 12.f, 0.4f, false), FVector2f(0.f, StripTop - 16.f), Cyan());

	// Backpack section and header.
	Section(C, FVector2f(RightX, -4.f), FVector2f(RightW, GridBottom + 10.f));
	const FSlateFontInfo Head = FontPx(EFace::CapsSemiBold, 16.f, 0.4f, false);
	const FSlateFontInfo Num = FontPx(EFace::NumSemiBold, 15.f, 0.f, false);
	const FSlateFontInfo Small = FontPx(EFace::CapsMedium, 12.f, 0.3f, false);
	float X = RightX + 12.f;
	AshfallDraw::Text(C, TEXT("BACKPACK"), Head, FVector2f(X, 4.f), White());
	X += AshfallDraw::Measure(TEXT("BACKPACK"), Head).X + 14.f;
	if (Ch)
	{
		const int32 Used = Ch->PackSlotsUsed(), Cap = Ch->PackSlotCapacity();
		const FString Slots = FString::Printf(TEXT("%d / %d SLOTS"), Used, Cap);
		AshfallDraw::Text(C, Slots, Head, FVector2f(X, 4.f), Used > Cap ? AmberText() : Cyan());
		X += AshfallDraw::Measure(Slots, Head).X + 12.f;
	}
	int32 Units = 0;
	for (const TPair<FName, int32>& P : Pack.Carried())
	{
		Units += P.Value;
	}
	const FString Kinds = FString::Printf(TEXT("%d KINDS  ·  %d ITEMS"), Pack.Carried().Num(), Units);
	float KindsRoom = RightX + RightW - 14.f - X;
	if (Ch)
	{
		const FString KgText = FString::Printf(TEXT("PACK %.1f / %.0f kg"), Ch->PackWeightKg(), FMath::Max(0.1f, Ch->StorageCapacity()));
		KindsRoom -= 78.f + AshfallDraw::Measure(KgText, Small).X + 34.f;
	}
	// Larger Text: the counts give way to the pack weight rather than run into it.
	if (AshfallDraw::Measure(Kinds, Small).X <= KindsRoom)
	{
		AshfallDraw::Text(C, Kinds, Small, FVector2f(X, 8.f), WhiteDim());
	}
	if (Ch)
	{
		const float W = Ch->PackWeightKg(), Cap = FMath::Max(0.1f, Ch->StorageCapacity());
		const bool bOver = W > Cap + 0.05f;
		const FString Kg = FString::Printf(TEXT("%sPACK %.1f / %.0f kg"), bOver ? TEXT("OVER  ") : TEXT(""), W, Cap);
		const FVector2f TS = AshfallDraw::Measure(Kg, Small);
		const float Right = RightX + RightW - 14.f;
		Meter(C, FVector2f(Right - 70.f, 12.f), FVector2f(70.f, 4.f), W / Cap, 0.9f);
		AshfallDraw::Icon(C, TEXT("carry"), FVector2f(Right - 78.f - TS.X - 20.f, 4.f), FVector2f(16.f, 16.f), bOver ? AmberText() : Cyan());
		AshfallDraw::Text(C, Kg, Small, FVector2f(Right - 78.f - TS.X, 6.f), bOver ? AmberText() : White());
	}
	if (GridItems.Num() == 0)
	{
		const FString Empty = Filter == TEXT("all") ? FString(TEXT("Your pack is empty.")) : FString::Printf(TEXT("Nothing under %s."), *R::FilterLabel(Filter));
		AshfallDraw::Text(C, Empty, FontPx(EFace::TextRegular, 14.f, 0.f, false), GridArea.Min + FVector2f(4.f, -2.f), WhiteDim());
	}

	// Item card.
	Section(C, CardArea.Min, CardArea.GetSize());
	const FName Item = ItemOf(SelectedCell);
	const FAshfallItemSpec* Spec = Pack.Spec(Item);
	if (!Spec)
	{
		AshfallDraw::Text(C, TEXT("Select an item to inspect it."), FontPx(EFace::TextRegular, 14.f, 0.f, false), CardArea.Min + FVector2f(14.f, 14.f), WhiteDim());
		return;
	}
	const FVector2f P = CardArea.Min + FVector2f(12.f, 8.f);
	AshfallDraw::CutFrame(C, P, FVector2f(26.f, 26.f), FVector4f(4.f, 0.f, 4.f, 0.f), WithAlpha(CyanFaint(), 0.6f), Cyan(), 1.f); C.Layer += 1;
	AshfallDraw::Icon(C, R::KindIcon(*Spec), P + FVector2f(4.f, 4.f), FVector2f(18.f, 18.f), CyanBright());
	const FSlateFontInfo NameFont = FontPx(EFace::TextSemiBold, 19.f, 0.f, false);
	AshfallDraw::Text(C, Spec->Name, NameFont, P + FVector2f(34.f, 1.f), RarityColour(Spec->Rarity));
	const float NameW = AshfallDraw::Measure(Spec->Name, NameFont).X;
	AshfallDraw::Text(C, R::KindOf(*Spec), FontPx(EFace::TextRegular, 13.f, 0.f, false), P + FVector2f(42.f + NameW, 6.f), WhiteDim());
	// Tag: IN PACK (· HOTBAR n) or WORN · slot.
	FString Tag;
	const FString Worn = WornSlotOf(SelectedCell);
	if (!Worn.IsEmpty() && Ch)
	{
		Tag = TEXT("WORN  ·  ") + SlotLabel(Ch->Data(), Worn).ToUpper();
	}
	else if (const int32 SlotNo = StripSlotOf(SelectedCell))
	{
		Tag = FString::Printf(TEXT("HOTBAR %s"), *FAshfallHotbarModel::Key(SlotNo));
	}
	else
	{
		Tag = TEXT("IN PACK");
		if (const int32 OnBar = Core->Quickbar() ? Core->Quickbar()->SlotOf(Item) : 0)
		{
			Tag += FString::Printf(TEXT("  ·  HOTBAR %s"), *FAshfallHotbarModel::Key(OnBar));
		}
	}
	AshfallDraw::Text(C, Tag, Small, P + FVector2f(34.f, 28.f), Mint());
	// Picture.
	const FBox2f Pic(CardArea.Min + FVector2f(12.f, 52.f), CardArea.Min + FVector2f(132.f, CardArea.GetSize().Y - 10.f));
	AshfallDraw::CutFrame(C, Pic.Min, Pic.GetSize(), FVector4f(6.f, 0.f, 6.f, 0.f), BgCell(), WithAlpha(CyanDim(), 0.5f), 1.f); C.Layer += 1;
	if (UTexture2D* Tex = ItemPicture(Spec))
	{
		const FBox2f Fit = R::FitRect(FBox2f(Pic.Min + FVector2f(8.f, 8.f), Pic.Max - FVector2f(8.f, 18.f)), 1.f);
		AshfallDraw::Texture(C, Tex, Fit.Min, Fit.GetSize(), FLinearColor::White);
	}
	static const TCHAR* Rarities[] = { TEXT("COMMON"), TEXT("UNCOMMON"), TEXT("RARE") };
	const FString Rar = FString::Printf(TEXT("RARITY %s"), Rarities[FMath::Clamp(static_cast<int32>(Spec->Rarity), 0, 2)]);
	const FSlateFontInfo Tiny = FontPx(EFace::CapsMedium, 11.f, 0.3f, false);
	AshfallDraw::Text(C, Rar, Tiny, FVector2f(Pic.Max.X - AshfallDraw::Measure(Rar, Tiny).X - 6.f, Pic.Max.Y - 15.f), RarityColour(Spec->Rarity));
	// Facts.
	const int32 Qty = Pack.Quantity(Item);
	const FSlateFontInfo Lab = FontPx(EFace::TextRegular, 13.f, 0.f, false);
	const FSlateFontInfo Val = FontPx(EFace::TextMedium, 13.f, 0.f, false);
	TArray<TPair<FString, FString>> Facts;
	Facts.Emplace(TEXT("Carried"), FString::FromInt(Qty));
	Facts.Emplace(TEXT("Weight"), FString::Printf(TEXT("%.2f kg each"), Ch ? Ch->Data().Weight(Item) : Spec->WeightKg));
	Facts.Emplace(TEXT("Stack"), Spec->MaxStack > 0 ? FString::Printf(TEXT("%d / %d"), Qty, Spec->MaxStack) : FString(TEXT("no limit")));
	Facts.Emplace(TEXT("Sells for"), FString::Printf(TEXT("%d cr"), Spec->SellPrice));
	if (Ch && FAshfallCarryMounts::NeedsMount(&Ch->Data(), Item))
	{
		Facts.Emplace(TEXT("Carried in"), FAshfallCarryMounts::Needs(Ch->Data(), Item));
	}
	// Facts two to a row (label left, value right in its half), the description under them (a UTextBlock).
	const float FX = CardArea.Min.X + 150.f, FR = CardArea.Max.X - 14.f;
	const float ColW = (FR - FX - 16.f) * 0.5f;
	for (int32 I = 0; I < Facts.Num() && I < 6; ++I)
	{
		const float X0 = FX + (I % 2) * (ColW + 16.f);
		const float Y0 = CardArea.Min.Y + 52.f + (I / 2) * 17.f;
		AshfallDraw::Text(C, Facts[I].Key, Lab, FVector2f(X0, Y0), WhiteDim());
		const FVector2f VS = AshfallDraw::Measure(Facts[I].Value, Val);
		AshfallDraw::Text(C, Facts[I].Value, Val, FVector2f(X0 + ColW - VS.X, Y0), White());
	}
}

void UAshfallAnchorInventoryApp::PaintCell(AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& S, const FBox2f& R) const
{
	const FAshfallSessionCore* Core = this->Core();
	if (!Core)
	{
		return;
	}
	const FAshfallShopModel& Pack = Core->Shop();
	if (Cell.Id.StartsWith(TEXT("inv-empty")))
	{
		AshfallDraw::CutFrame(C, R.Min, R.GetSize(), FVector4f(5.f, 0.f, 5.f, 0.f), WithAlpha(Backing(), 0.35f), WithAlpha(CyanDim(), 0.25f), 1.f); C.Layer += 1;
		return;
	}
	const FName Item = ItemOf(Cell.Id);
	const FAshfallItemSpec* Spec = Pack.Spec(Item);
	if (Cell.Id.StartsWith(AshfallInventory::InvPrefix))
	{
		const int32 OnBar = Core->Quickbar() ? Core->Quickbar()->SlotOf(Item) : 0;
		ItemBox(C, R, Spec, TEXT("misc"), Pack.Quantity(Item), S.bSelected, S.bFocused, S.bHovered, S.bDropOk, S.bDropRefused, Core->Locks().IsLocked(Item),
			OnBar ? FAshfallHotbarModel::Key(OnBar) : FString());
		if (S.bDragSource)
		{
			AshfallDraw::Rect(C, R.Min, R.GetSize(), WithAlpha(Backing(), 0.5f));
		}
		return;
	}
	if (const int32 SlotNo = StripSlotOf(Cell.Id))
	{
		const bool bWeapon = FAshfallHotbarModel::IsWeaponSlot(SlotNo);
		const bool bReady = bWeapon ? true : !Core->Quickbar()->Occupied(SlotNo) || const_cast<FAshfallSessionCore*>(Core)->Carry().HotbarReady(SlotNo);
		ItemBox(C, R, Spec, bWeapon ? (SlotNo == 1 ? TEXT("primary") : TEXT("secondary")) : FString(), bWeapon ? 0 : Pack.Quantity(Item),
			S.bSelected, S.bFocused, S.bHovered, S.bDropOk, S.bDropRefused);
		const FSlateFontInfo K = FontPx(EFace::NumSemiBold, 11.f, 0.f, false);
		AshfallDraw::Text(C, FAshfallHotbarModel::Key(SlotNo), K, R.Min + FVector2f(5.f, 2.f), !bReady ? Amber() : (Spec ? WhiteDim() : Grey()));
		return;
	}
	const FString Worn = WornSlotOf(Cell.Id);
	ItemBox(C, R, Spec, AshfallInventory::SlotGlyph(Worn), 0, S.bSelected, S.bFocused, S.bHovered, S.bDropOk, S.bDropRefused);
	// Sockets as pips under a worn piece: installed / sockets.
	if (const FAshfallCharacterModel* Ch = Core->Character(); Ch && Spec)
	{
		const TArray<FAshfallCharacterModificationSocket> Sockets = Ch->ModificationSockets(Worn);
		for (int32 I = 0; I < Sockets.Num(); ++I)
		{
			const bool bFilled = !Ch->InstalledModification(Worn, I).IsNone();
			AshfallDraw::Rect(C, FVector2f(R.Min.X + 4.f + I * 9.f, R.Max.Y - 6.f), FVector2f(7.f, 3.f), bFilled ? Amber() : WithAlpha(AmberDim(), 0.6f));
		}
	}
}

// ---------------------------------------------------------------- hints and QA

void UAshfallAnchorInventoryApp::AppendHints(TArray<FAshfallAnchorHint>& Out) const
{
	const FString Focus = Cells && Cells->GetSlate().IsValid() ? Cells->GetSlate()->GetFocusedCell() : FString();
	if (Focus.StartsWith(AshfallInventory::StripPrefix))
	{
		Out.Add(Hint({ TEXT("3"), TEXT("0") }, TEXT("Move to")));
		Out.Last().Joins = { TEXT("–") };
		Out.Add(Hint({ TEXT("Del") }, TEXT("Clear")));
		Out.Add(Hint({ TEXT("mouse-left") }, TEXT("Drag")));
		return;
	}
	const FName Item = ItemOf(SelectedCell);
	const FAshfallSessionCore* C = Core();
	if (C && !Item.IsNone() && SelectedCell.StartsWith(AshfallInventory::InvPrefix))
	{
		if (!EquipSlotFor(Item).IsEmpty())
		{
			Out.Add(Hint({ TEXT("mouse-left") }, TEXT("Double-click wear")));
		}
		if (C->Quickbar() && C->Quickbar()->CanHold(Item))
		{
			Out.Add(Hint({ TEXT("3"), TEXT("0") }, TEXT("Hotbar")));
			Out.Last().Joins = { TEXT("–") };
		}
		Out.Add(Hint({ TEXT("L") }, C->Locks().IsLocked(Item) ? TEXT("Unlock") : TEXT("Lock")));
	}
	Out.Add(Hint({ TEXT("↑"), TEXT("↓") }, TEXT("Move")));
}

void UAshfallAnchorInventoryApp::AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const
{
	if (Cells)
	{
		Cells->AppendQa(const_cast<UAshfallAnchorInventoryApp*>(this), FString(), Out);
	}
}

void UAshfallAnchorInventoryApp::AppendStateQa(const TSharedRef<FJsonObject>& Out) const
{
	const FAshfallSessionCore* C = Core();
	Out->SetStringField(TEXT("selected"), SelectedCell);
	Out->SetStringField(TEXT("selectedItem"), ItemOf(SelectedCell).ToString());
	Out->SetStringField(TEXT("focusedCell"), Cells && Cells->GetSlate().IsValid() ? Cells->GetSlate()->GetFocusedCell() : FString());
	Out->SetStringField(TEXT("filter"), Filter);
	Out->SetStringField(TEXT("sort"), R::SortLabel(Sort));
	Out->SetNumberField(TEXT("gridItems"), GridItems.Num());
	Out->SetNumberField(TEXT("capacity"), Capacity);
	Out->SetNumberField(TEXT("drops"), Drops);
	Out->SetNumberField(TEXT("refusedDrops"), RefusedDrops);
	Out->SetBoolField(TEXT("dragging"), Cells && Cells->GetSlate().IsValid() && Cells->GetSlate()->IsDragging());
	Out->SetNumberField(TEXT("scroll"), Cells && Cells->GetSlate().IsValid() ? Cells->GetSlate()->ScrollY : 0.f);
	if (C && C->Quickbar())
	{
		TSharedRef<FJsonObject> Bar = MakeShared<FJsonObject>();
		for (int32 S = 1; S <= 10; ++S)
		{
			Bar->SetStringField(FAshfallHotbarModel::Key(S), ItemOf(FString(AshfallInventory::StripPrefix) + FString::FromInt(S)).ToString());
		}
		Out->SetObjectField(TEXT("hotbar"), Bar);
	}
	if (C && C->Character())
	{
		TSharedRef<FJsonObject> Worn = MakeShared<FJsonObject>();
		for (const FAshfallBodyBox& B : WornBoxes)
		{
			Worn->SetStringField(B.Slot, C->Character()->Equipped(B.Slot).ToString());
		}
		Out->SetObjectField(TEXT("worn"), Worn);
	}
}

bool UAshfallAnchorInventoryApp::HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError)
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
		if (Cells)
		{
			Cells->Get().ScrollToShow(Id);
		}
		return true;
	}
	return false;
}
