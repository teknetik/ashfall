#include "UI/Anchor/AshfallAnchorInventoryApp.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/EditableText.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Components/TextBlock.h"
#include "Combat/AshfallCombatRules.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Texture2D.h"
#include "Framework/Application/SlateApplication.h"
#include "Game/AshfallCarryMounts.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallHotbarModel.h"
#include "Game/AshfallItemLocks.h"
#include "Game/AshfallLatticeModel.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallWeaponLoadout.h"
#include "ImageUtils.h"
#include "Misc/Paths.h"
#include "Styling/SlateTypes.h"
#include "UI/Anchor/AshfallAnchorCells.h"
#include "UI/Anchor/AshfallAnchorPreview.h"
#include "UI/Stations/AshfallStationModels.h"
#include "UObject/StrongObjectPtr.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallAnchorInventoryApp)

using namespace AshfallStyle;
namespace R = AshfallAnchorRules;

namespace AshfallInventory
{
	// 3-pane layout inside BodyW (1048) x BodyH (459)
	constexpr float LeftW = 316.f;
	constexpr float TabH = 24.f, StageTop = 28.f, StageBottom = 354.f;
	constexpr float StripTop = 376.f, StripCellH = 39.f, StripGap = 5.f;

	constexpr float MidX = 326.f, MidW = 404.f;
	constexpr float GridTop = 86.f, GridBottom = 453.f, CellH = 52.f, CellGap = 6.f, ListRowH = 28.f;

	constexpr float RightX = 740.f, RightW = 308.f;
	constexpr float StatsTop = 136.f, SocketsTop = 286.f, DescTop = 349.f, ActionsTop = 416.f;

	const TCHAR* InvPrefix = TEXT("inv-");
	const TCHAR* StripPrefix = TEXT("packbar-slot");
	const TCHAR* WornPrefix = TEXT("pack-worn-");
	const TCHAR* ImplantPrefix = TEXT("slot-");
	const TCHAR* SocketPrefix = TEXT("socket-");
	const TCHAR* ModPrefix = TEXT("mod-");

	FLinearColor HueBlueXray() { return FLinearColor(0.36f, 0.78f, 1.0f, 1.f); }
	FLinearColor HueBlueGlow() { return FLinearColor(0.14f, 0.56f, 0.98f, 1.f); }

	FString SlotGlyph(const FString& SlotNo)
	{
		if (SlotNo == TEXT("primary")) return TEXT("primary");
		if (SlotNo == TEXT("secondary")) return TEXT("secondary");
		if (SlotNo == TEXT("storage")) return TEXT("back-pack");
		if (SlotNo == TEXT("belt")) return TEXT("waist");
		if (SlotNo == TEXT("sling")) return TEXT("sling");
		FString P = SlotNo;
		P.RemoveFromStart(TEXT("armour_"));
		P.RemoveFromStart(TEXT("implant_"));
		return P;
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

	FString Signed(float V, const FString& Unit = FString())
	{
		const bool bWhole = FMath::IsNearlyEqual(V, FMath::RoundToFloat(V), 0.01f);
		return bWhole ? FString::Printf(TEXT("%+.0f%s"), V, *Unit) : FString::Printf(TEXT("%+.1f%s"), V, *Unit);
	}

	FString ModifierValueText(const FAshfallCharacterModifier& M)
	{
		FString Out;
		if (M.Flat != 0.f)
		{
			Out = Signed(M.Flat);
		}
		if (M.Percent != 0.f)
		{
			const float Pct = FMath::Abs(M.Percent) <= 1.f ? M.Percent * 100.f : M.Percent;
			const FString PStr = Signed(Pct, TEXT("%"));
			Out = Out.IsEmpty() ? PStr : (Out + TEXT(" ") + PStr);
		}
		return Out.IsEmpty() ? FString(TEXT("+0")) : Out;
	}
}

void UAshfallAnchorInventoryApp::SizeActionChip(UAshfallButton* Button, const FString& Label)
{
	if (!Button) return;
	const FSlateFontInfo F = FontPx(EFace::CapsSemiBold, 11.5f, 0.25f, false);
	Button->SetLook(LookFor(EAshfallLook::StationChip, Label, F, FString(), FString()));
	Button->MinSize = FVector2D(FMath::Max(48.f, AshfallDraw::Measure(Label, F).X + 18.f), 24.0);
	Button->InvalidateLayoutAndVolatility();
}

void UAshfallAnchorInventoryApp::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	using namespace AshfallInventory;
	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
	WidgetTree->RootWidget = Canvas;
	TWeakObjectPtr<UAshfallAnchorInventoryApp> Weak(this);

	Stage = FBox2f(FVector2f(0.f, StageTop), FVector2f(LeftW, StageBottom));
	StripArea = FBox2f(FVector2f(0.f, StripTop), FVector2f(LeftW, BodyH));
	GridArea = FBox2f(FVector2f(MidX + 8.f, GridTop), FVector2f(MidX + MidW - 14.f, GridBottom));
	CardArea = FBox2f(FVector2f(RightX, -4.f), FVector2f(RightX + RightW, BodyH));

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
			Self->Core()->Quickbar()->Clear(SlotNo);
		}
	};
	S.OnCanDrop = [Weak](const FString& From, const FString& To) { return Weak.IsValid() && Weak->CanDrop(From, To); };
	S.OnDrop = [Weak](const FString& From, const FString& To) { if (Weak.IsValid()) Weak->Drop(From, To); };
	S.OnDragStart = [Weak](const FString&) { if (Weak.IsValid()) Weak->Cue(EAshfallCue::AnchorDragStart); };
	S.OnKey = [Weak](const FString& Id, const FKeyEvent& K) { return Weak.IsValid() && Weak->KeyOnCell(Id, K); };
	S.OnOrbitDrag = [Weak](float DeltaX)
	{
		UAshfallAnchorInventoryApp* Self = Weak.Get();
		if (!Self || Self->StageTab != EAshfallInventoryStageTab::Equipment) return;
		if (AAshfallAnchorPreviewActor* Preview = Self->EnsurePreview())
		{
			Preview->AddYaw(-DeltaX * 0.72f);
		}
	};
	S.OnOrbitReset = [Weak]()
	{
		UAshfallAnchorInventoryApp* Self = Weak.Get();
		if (!Self || Self->StageTab != EAshfallInventoryStageTab::Equipment) return;
		if (AAshfallAnchorPreviewActor* Preview = Self->EnsurePreview())
		{
			Preview->ResetYaw();
			Self->Cue(EAshfallCue::AnchorSelect);
		}
	};

	// Left stage tabs: EQUIPMENT (3D hologram) and IMPLANTS (blue X-ray).
	auto MakeStageTab = [&](const FString& Label, EAshfallInventoryStageTab Tab, const FString& QaId, float PosX)
	{
		UAshfallButton* B = Chip(Label, [Weak, Tab]()
		{
			if (UAshfallAnchorInventoryApp* Self = Weak.Get())
			{
				Self->Cue(EAshfallCue::AnchorSelect);
				Self->SetStageTab(Tab);
			}
		}, QaId);
		B->Look = [Weak, Tab, Label](AshfallDraw::FCtx& C, FVector2f Sz, const FAshfallButtonState& St)
		{
			const bool bOn = Weak.IsValid() && Weak->StageTab == Tab;
			AshfallDraw::CutFrame(C, FVector2f::ZeroVector, Sz, FVector4f(5.f, 0.f, 5.f, 0.f), bOn ? WithAlpha(CyanFaint(), 0.72f) : BgCell(),
				St.FocusAlpha > 0.01f ? White() : (bOn ? Cyan() : WithAlpha(CyanDim(), St.bHovered ? 0.9f : 0.5f)), St.FocusAlpha > 0.01f ? 2.f : 1.f);
			C.Layer += 1;
			if (bOn)
			{
				AshfallDraw::Rect(C, FVector2f(8.f, Sz.Y - 2.f), FVector2f(Sz.X - 16.f, 2.f), CyanBright());
			}
			const FSlateFontInfo F = FontPx(EFace::CapsSemiBold, 12.f, 0.35f, false);
			AshfallDraw::Text(C, Label, F, (Sz - AshfallDraw::Measure(Label, F)) * 0.5f, bOn ? White() : WhiteDim());
		};
		B->MinSize = FVector2D(155.0, TabH);
		Place(Canvas, B, FVector2D(PosX, 0.0), B->MinSize);
		return B;
	};
	EquipTabButton = MakeStageTab(TEXT("EQUIPMENT"), EAshfallInventoryStageTab::Equipment, TEXT("stage-tab-equipment"), 0.f);
	ImplantsTabButton = MakeStageTab(TEXT("IMPLANTS"), EAshfallInventoryStageTab::Implants, TEXT("stage-tab-implants"), 161.f);

	// 3D turntable rotation chips (visible on Equipment tab; collapsed on Implants tab).
	RotateLeftButton = Chip(TEXT("<"), [Weak]()
	{
		if (UAshfallAnchorInventoryApp* Self = Weak.Get())
		{
			if (AAshfallAnchorPreviewActor* Preview = Self->EnsurePreview()) Preview->AddYaw(-45.f);
		}
	}, TEXT("equip-rotate-left"), 28.f);
	RotateResetButton = Chip(TEXT("0°"), [Weak]()
	{
		if (UAshfallAnchorInventoryApp* Self = Weak.Get())
		{
			if (AAshfallAnchorPreviewActor* Preview = Self->EnsurePreview())
			{
				Preview->ResetYaw();
				Self->Cue(EAshfallCue::AnchorSelect);
			}
		}
	}, TEXT("equip-rotate-reset"), 42.f);
	RotateRightButton = Chip(TEXT(">"), [Weak]()
	{
		if (UAshfallAnchorInventoryApp* Self = Weak.Get())
		{
			if (AAshfallAnchorPreviewActor* Preview = Self->EnsurePreview()) Preview->AddYaw(45.f);
		}
	}, TEXT("equip-rotate-right"), 28.f);
	const float TurnX = LeftW * 0.5f;
	Place(Canvas, RotateLeftButton, FVector2D(TurnX - 54.0, 330.0), FVector2D(28.0, 21.0));
	Place(Canvas, RotateResetButton, FVector2D(TurnX - 22.0, 330.0), FVector2D(44.0, 21.0));
	Place(Canvas, RotateRightButton, FVector2D(TurnX + 26.0, 330.0), FVector2D(28.0, 21.0));

	// Middle pane: filter chips + search + view toggle + sort order.
	float X = MidX + 10.f;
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
				St.FocusAlpha > 0.01f ? White() : (bOn ? Cyan() : WithAlpha(CyanDim(), St.bHovered ? 0.9f : 0.5f)), St.FocusAlpha > 0.01f ? 2.f : 1.f);
			C.Layer += 1;
			const FSlateFontInfo F = FontPx(EFace::CapsSemiBold, 11.5f, 0.f, false);
			AshfallDraw::Text(C, Label, F, (Sz - AshfallDraw::Measure(Label, F)) * 0.5f, bOn ? White() : WhiteDim());
		};
		B->MinSize = FVector2D(FMath::Max(48.f, AshfallDraw::Measure(R::FilterLabel(Id).ToUpper(), FontPx(EFace::CapsSemiBold, 11.5f, 0.f, false)).X + 16.f), 22.0);
		Place(Canvas, B, FVector2D(X, 30.0), B->MinSize);
		X += B->MinSize.X + 6.f;
		FilterButtons.Add(B);
	}

	const float ToolsY = 57.f;
	const float SearchW = MidW - 166.f;
	UOverlay* SearchFrame = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	SearchFrame->AddChildToOverlay(MakePaint(FVector2D(SearchW, 22.0), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		const UAshfallAnchorInventoryApp* Self = Weak.Get();
		const bool bFocus = Self && Self->SearchBox && Self->SearchBox->HasKeyboardFocus();
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(4.f, 0.f, 4.f, 0.f), BgCell(), bFocus ? Cyan() : WithAlpha(CyanDim(), 0.5f), 1.f);
		C.Layer += 1;
		AshfallDraw::Icon(C, TEXT("search"), FVector2f(7.f, (S.Y - 12.f) * 0.5f), FVector2f(12.f, 12.f), Grey());
		if (Self && Self->SearchQuery.IsEmpty() && !bFocus)
		{
			const FSlateFontInfo F = FontPx(EFace::TextRegular, 11.f, 0.f, false);
			AshfallDraw::Text(C, TEXT("Search pack..."), F, FVector2f(24.f, (S.Y - AshfallDraw::Measure(TEXT("Search pack..."), F).Y) * 0.5f), Grey());
		}
	}))->SetHorizontalAlignment(HAlign_Fill);
	SearchBox = WidgetTree->ConstructWidget<UEditableText>(UEditableText::StaticClass());
	SearchBox->SetFont(FontPx(EFace::TextRegular, 11.f, 0.f, false));
	{
		FEditableTextStyle Style = SearchBox->WidgetStyle;
		Style.SetColorAndOpacity(FSlateColor(White()));
		SearchBox->SetWidgetStyle(Style);
	}
	SearchBox->OnTextChanged.AddDynamic(this, &UAshfallAnchorInventoryApp::HandleSearchChanged);
	UOverlaySlot* SearchSlot = SearchFrame->AddChildToOverlay(SearchBox);
	SearchSlot->SetPadding(FMargin(24.f, 0.f, 6.f, 0.f));
	SearchSlot->SetVerticalAlignment(VAlign_Center);
	SearchSlot->SetHorizontalAlignment(HAlign_Fill);
	Place(Canvas, SearchFrame, FVector2D(MidX + 10.f, ToolsY), FVector2D(SearchW, 22.0));
	NameForQa(SearchFrame, TEXT("pack-search"));

	ViewButton = Chip(TEXT("GRID"), [Weak]()
	{
		if (UAshfallAnchorInventoryApp* Self = Weak.Get())
		{
			Self->bListView = !Self->bListView;
			Self->Cue(EAshfallCue::AnchorSelect);
			Self->Say(Self->bListView ? TEXT("View: List") : TEXT("View: Grid"));
			Self->Refresh();
		}
	}, TEXT("pack-view-toggle"));
	ViewButton->Look = [Weak](AshfallDraw::FCtx& C, FVector2f Sz, const FAshfallButtonState& St)
	{
		const bool bList = Weak.IsValid() && Weak->bListView;
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, Sz, FVector4f(4.f, 0.f, 4.f, 0.f), bList ? WithAlpha(CyanFaint(), 0.7f) : BgCell(),
			St.FocusAlpha > 0.01f ? White() : WithAlpha(CyanDim(), St.bHovered ? 0.9f : 0.5f), St.FocusAlpha > 0.01f ? 2.f : 1.f);
		C.Layer += 1;
		const FString L = bList ? TEXT("LIST") : TEXT("GRID");
		const FSlateFontInfo F = FontPx(EFace::CapsSemiBold, 11.f, 0.f, false);
		AshfallDraw::Text(C, L, F, (Sz - AshfallDraw::Measure(L, F)) * 0.5f, bList ? White() : WhiteDim());
	};
	Place(Canvas, ViewButton, FVector2D(MidX + MidW - 150.f, ToolsY), FVector2D(56.0, 22.0));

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
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, Sz, FVector4f(4.f, 0.f, 4.f, 0.f), BgCell(), St.FocusAlpha > 0.01f ? White() : WithAlpha(CyanDim(), St.bHovered ? 0.9f : 0.5f), St.FocusAlpha > 0.01f ? 2.f : 1.f);
		C.Layer += 1;
		AshfallDraw::Icon(C, TEXT("sort"), FVector2f(6.f, (Sz.Y - 14.f) * 0.5f), FVector2f(14.f, 14.f), Cyan());
		const FString L = Weak.IsValid() ? R::SortLabel(Weak->Sort).ToUpper() : FString();
		const FSlateFontInfo F = FontPx(EFace::CapsSemiBold, 11.f, 0.f, false);
		AshfallDraw::Text(C, L, F, FVector2f(24.f, (Sz.Y - AshfallDraw::Measure(L, F).Y) * 0.5f), WhiteDim());
	};
	Place(Canvas, SortButton, FVector2D(MidX + MidW - 88.f, ToolsY), FVector2D(78.0, 22.0));

	// Right pane: Description & action buttons anchored at bottom of the Inspector.
	Description = MakeText(FString(), FontPx(EFace::TextRegular, 12.f, 0.f, false), WhiteDim(), true);
	Description->SetAutoWrapText(true);
	Description->SetWrapTextAt(RightW - 24.f);
	Place(Canvas, Description, FVector2D(RightX + 12.f, DescTop), FVector2D(RightW - 24.f, 62.0));
	NameForQa(Description, TEXT("details-description"));

	Actions = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UCanvasPanelSlot* ActionSlot = Canvas->AddChildToCanvas(Actions);
	ActionSlot->SetAutoSize(true);
	ActionSlot->SetAlignment(FVector2D(1.0, 0.0));
	ActionSlot->SetPosition(FVector2D(RightX + RightW - 10.f, ActionsTop));
	auto AddAction = [&](const FString& Label, const FString& Qa, TFunction<void()> Fn)
	{
		UAshfallButton* B = Chip(Label, MoveTemp(Fn), Qa, 50.f);
		SizeActionChip(B, Label);
		Actions->AddChildToHorizontalBox(B)->SetPadding(FMargin(5.f, 0.f, 0.f, 0.f));
		return B;
	};
	EquipButton = AddAction(TEXT("EQUIP"), TEXT("details-action-equip"), [Weak]()
	{
		if (UAshfallAnchorInventoryApp* Self = Weak.Get())
		{
			Self->Wear(Self->ItemOf(Self->SelectedCell));
		}
	});
	UnequipButton = AddAction(TEXT("TAKE OFF"), TEXT("details-action-unequip"), [Weak]()
	{
		UAshfallAnchorInventoryApp* Self = Weak.Get();
		FAshfallSessionCore* Core = Self ? Self->Core() : nullptr;
		FAshfallCharacterModel* Ch = Core ? Core->Character() : nullptr;
		if (!Core || !Ch)
		{
			return;
		}
		FString Reason;
		bool bOk = false;
		FString SlotId = Self->StageSlotOf(Self->SelectedCell);
		if (SlotId.IsEmpty() && FAshfallHotbarModel::IsWeaponSlot(Self->StripSlotOf(Self->SelectedCell)))
		{
			SlotId = FAshfallHotbarModel::WeaponSlot(Self->StripSlotOf(Self->SelectedCell));
		}
		if (const FString ModSlot = Self->ModSlotOf(Self->SelectedCell); !ModSlot.IsEmpty() && !Self->ActiveSlot.IsEmpty())
		{
			const FAshfallCraftWeapon* W = Core->Crafting() ? Core->Crafting()->FindWeapon(Ch->Equipped(Self->ActiveSlot)) : nullptr;
			bOk = W && Core->Crafting()->TryRemove(W->Id, ModSlot, Reason);
		}
		else if (const int32 Sock = Self->SocketIndexOf(Self->SelectedCell); Sock >= 0 && !Self->ActiveSlot.IsEmpty())
		{
			bOk = Ch->TryRemoveModification(Self->ActiveSlot, Sock, Reason);
		}
		else if (!SlotId.IsEmpty())
		{
			bOk = Ch->TryUnequip(SlotId, Reason);
		}
		Self->Cue(bOk ? EAshfallCue::AnchorUnequip : EAshfallCue::AnchorError);
		if (!bOk)
		{
			Self->Say(Reason, true);
		}
		else
		{
			Self->Say(TEXT("Removed to your pack."));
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

	NameForQa(Cells, TEXT("inventory-panel"));
}

void UAshfallAnchorInventoryApp::SetStageTab(EAshfallInventoryStageTab InTab)
{
	if (StageTab == InTab)
	{
		return;
	}
	StageTab = InTab;
	ActiveSocket = -1;
	ActiveModSlot.Reset();
	if (StageTab == EAshfallInventoryStageTab::Implants)
	{
		if (AAshfallAnchorPreviewActor* Preview = PreviewStudio.Get())
		{
			Preview->SetActive(false);
		}
		if (!IsImplantSlot(ActiveSlot))
		{
			ActiveSlot = TEXT("implant_head");
		}
	}
	else if (IsImplantSlot(ActiveSlot))
	{
		ActiveSlot.Reset();
	}
	Refresh();
}

void UAshfallAnchorInventoryApp::HandleSearchChanged(const FText& Text)
{
	const FString Next = Text.ToString().TrimStartAndEnd();
	if (Next != SearchQuery)
	{
		SearchQuery = Next;
		Refresh();
	}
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
	if (const FString StageSlot = StageSlotOf(CellId); !StageSlot.IsEmpty())
	{
		return C->Character() ? C->Character()->Equipped(StageSlot) : NAME_None;
	}
	if (const int32 Sock = SocketIndexOf(CellId); Sock >= 0 && !ActiveSlot.IsEmpty() && C->Character())
	{
		return C->Character()->InstalledModification(ActiveSlot, Sock);
	}
	if (const FString ModSlot = ModSlotOf(CellId); !ModSlot.IsEmpty() && !ActiveSlot.IsEmpty() && C->Character() && C->Crafting())
	{
		if (const FAshfallCraftWeapon* Def = C->Crafting()->FindWeapon(C->Character()->Equipped(ActiveSlot)))
		{
			if (const FAshfallWeaponLoadout* L = C->Crafting()->GetLoadout(Def->Id))
			{
				return L->Fitted(ModSlot);
			}
		}
	}
	return NAME_None;
}

int32 UAshfallAnchorInventoryApp::StripSlotOf(const FString& CellId) const
{
	return CellId.StartsWith(AshfallInventory::StripPrefix) ? FCString::Atoi(*CellId.Mid(FCString::Strlen(AshfallInventory::StripPrefix))) : 0;
}

FString UAshfallAnchorInventoryApp::StageSlotOf(const FString& CellId) const
{
	if (CellId.StartsWith(AshfallInventory::WornPrefix))
	{
		return CellId.Mid(FCString::Strlen(AshfallInventory::WornPrefix));
	}
	if (CellId.StartsWith(AshfallInventory::ImplantPrefix))
	{
		return CellId.Mid(FCString::Strlen(AshfallInventory::ImplantPrefix));
	}
	return FString();
}

int32 UAshfallAnchorInventoryApp::SocketIndexOf(const FString& CellId) const
{
	return CellId.StartsWith(AshfallInventory::SocketPrefix) ? FCString::Atoi(*CellId.Mid(FCString::Strlen(AshfallInventory::SocketPrefix))) : -1;
}

FString UAshfallAnchorInventoryApp::ModSlotOf(const FString& CellId) const
{
	return CellId.StartsWith(AshfallInventory::ModPrefix) ? CellId.Mid(FCString::Strlen(AshfallInventory::ModPrefix)) : FString();
}

bool UAshfallAnchorInventoryApp::IsImplantSlot(const FString& SlotId) const
{
	if (SlotId.IsEmpty())
	{
		return false;
	}
	const FAshfallSessionCore* C = Core();
	const FAshfallCharacterModel* Ch = C ? C->Character() : nullptr;
	if (!Ch)
	{
		return SlotId.StartsWith(TEXT("implant_"));
	}
	const FAshfallCharacterSlot* Def = Ch->Data().Slots.FindByPredicate([&SlotId](const FAshfallCharacterSlot& X) { return X.Id == SlotId; });
	return Def && Def->Section == TEXT("IMPLANTS");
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

void UAshfallAnchorInventoryApp::RefreshCompatibleSet()
{
	CompatibleItems.Reset();
	const FAshfallSessionCore* C = Core();
	const FAshfallCharacterModel* Ch = C ? C->Character() : nullptr;
	if (!C || !Ch || ActiveSlot.IsEmpty())
	{
		return;
	}
	const FAshfallShopModel& Pack = C->Shop();
	if (!ActiveModSlot.IsEmpty() && C->Crafting())
	{
		const FAshfallCraftWeapon* Def = C->Crafting()->FindWeapon(Ch->Equipped(ActiveSlot));
		const FAshfallWeaponLoadout* L = Def ? C->Crafting()->GetLoadout(Def->Id) : nullptr;
		if (!L) return;
		for (const TPair<FName, int32>& P : Pack.Carried())
		{
			if (P.Value <= 0) continue;
			const FAshfallCraftModifier* Mod = C->Crafting()->Data().FindModifierByItem(P.Key);
			if (Mod && L->Accepts(Mod) && Mod->Slot == ActiveModSlot)
			{
				CompatibleItems.Add(P.Key);
			}
		}
		return;
	}
	if (ActiveSocket >= 0)
	{
		const FName HostId = Ch->Equipped(ActiveSlot);
		for (const TPair<FName, int32>& P : Pack.Carried())
		{
			if (P.Value > 0 && Ch->AcceptsModification(HostId, ActiveSlot, ActiveSocket, P.Key))
			{
				CompatibleItems.Add(P.Key);
			}
		}
		return;
	}
	for (const TPair<FName, int32>& P : Pack.Carried())
	{
		if (P.Value > 0 && Ch->Accepts(P.Key, ActiveSlot))
		{
			CompatibleItems.Add(P.Key);
		}
	}
}

bool UAshfallAnchorInventoryApp::Wear(FName ItemId, const FString& PreferSlot, int32 PreferSocket, const FString& PreferModSlot)
{
	FAshfallSessionCore* C = Core();
	FAshfallCharacterModel* Ch = C ? C->Character() : nullptr;
	if (!Ch || ItemId.IsNone())
	{
		return false;
	}
	const FAshfallItemSpec* Spec = C->Shop().Spec(ItemId);
	const FString Name = Spec ? Spec->Name : ItemId.ToString();
	FString Reason;

	// 1. Fit weapon mod if a mod slot is targeted or active.
	const FString TargetModSlot = !PreferModSlot.IsEmpty() ? PreferModSlot : (PreferSlot.IsEmpty() ? ActiveModSlot : FString());
	if (!TargetModSlot.IsEmpty() && !ActiveSlot.IsEmpty() && C->Crafting())
	{
		if (const FAshfallCraftWeapon* Def = C->Crafting()->FindWeapon(Ch->Equipped(ActiveSlot)))
		{
			if (const FAshfallCraftModifier* Mod = C->Crafting()->Data().FindModifierByItem(ItemId))
			{
				if (C->Crafting()->TryFit(Def->Id, ItemId, Reason))
				{
					++Equips;
					Cue(EAshfallCue::AnchorEquip);
					Say(FString::Printf(TEXT("%s fitted."), *Name));
					SelectedCell = AshfallInventory::ModPrefix + Mod->Slot;
					ActiveModSlot = Mod->Slot;
					Refresh();
					return true;
				}
				Cue(EAshfallCue::AnchorError);
				Say(Reason, true);
				return false;
			}
		}
	}

	// 2. Install armour/implant modification if a socket is targeted, active, or matches any socket on the active slot.
	if (!ActiveSlot.IsEmpty() && Ch->Modification(ItemId) != nullptr)
	{
		const FName HostId = Ch->Equipped(ActiveSlot);
		int32 TargetSocket = PreferSocket >= 0 ? PreferSocket : (PreferSlot.IsEmpty() ? ActiveSocket : -1);
		if (TargetSocket < 0 || (!HostId.IsNone() && !Ch->AcceptsModification(HostId, ActiveSlot, TargetSocket, ItemId)))
		{
			const int32 SocketCount = Ch->ModificationSockets(ActiveSlot).Num();
			for (int32 Idx = 0; Idx < SocketCount; ++Idx)
			{
				if (Ch->AcceptsModification(HostId, ActiveSlot, Idx, ItemId))
				{
					TargetSocket = Idx;
					break;
				}
			}
		}
		if (TargetSocket >= 0)
		{
			if (Ch->TryInstallModification(ActiveSlot, TargetSocket, ItemId, Reason))
			{
				++Equips;
				Cue(EAshfallCue::AnchorEquip);
				Say(FString::Printf(TEXT("%s installed."), *Name));
				SelectedCell = AshfallInventory::SocketPrefix + FString::FromInt(TargetSocket);
				ActiveSocket = TargetSocket;
				Refresh();
				return true;
			}
			Cue(EAshfallCue::AnchorError);
			Say(Reason, true);
			return false;
		}
	}

	// 3. Equip gear, weapon, or implant into a body slot.
	FString SlotNo = PreferSlot;
	if (SlotNo.IsEmpty())
	{
		if (!ActiveSlot.IsEmpty() && Ch->Accepts(ItemId, ActiveSlot))
		{
			SlotNo = ActiveSlot;
		}
		else
		{
			SlotNo = EquipSlotFor(ItemId);
		}
	}
	if (SlotNo.IsEmpty())
	{
		Reason = FString::Printf(TEXT("%s is not something you wear."), *Name);
	}
	else if (Ch->TryEquip(ItemId, SlotNo, Reason))
	{
		++Equips;
		Cue(EAshfallCue::AnchorEquip);
		Say(FString::Printf(TEXT("%s worn: %s."), *Name, *SlotLabel(Ch->Data(), SlotNo)));
		const bool bImp = IsImplantSlot(SlotNo);
		if (bImp && StageTab != EAshfallInventoryStageTab::Implants)
		{
			StageTab = EAshfallInventoryStageTab::Implants;
		}
		else if (!bImp && StageTab != EAshfallInventoryStageTab::Equipment)
		{
			StageTab = EAshfallInventoryStageTab::Equipment;
		}
		ActiveSlot = SlotNo;
		ActiveSocket = -1;
		ActiveModSlot.Reset();
		SelectedCell = (bImp ? FString(AshfallInventory::ImplantPrefix) : FString(AshfallInventory::WornPrefix)) + SlotNo;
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
	if (!From.StartsWith(AshfallInventory::InvPrefix) || !C->Character())
	{
		return false;
	}
	if (const FString StageSlot = StageSlotOf(To); !StageSlot.IsEmpty())
	{
		return C->Character()->Accepts(Item, StageSlot);
	}
	if (const int32 Sock = SocketIndexOf(To); Sock >= 0 && !ActiveSlot.IsEmpty())
	{
		return C->Character()->AcceptsModification(C->Character()->Equipped(ActiveSlot), ActiveSlot, Sock, Item);
	}
	if (const FString ModSlot = ModSlotOf(To); !ModSlot.IsEmpty() && !ActiveSlot.IsEmpty() && C->Crafting())
	{
		const FAshfallCraftWeapon* Def = C->Crafting()->FindWeapon(C->Character()->Equipped(ActiveSlot));
		const FAshfallWeaponLoadout* L = Def ? C->Crafting()->GetLoadout(Def->Id) : nullptr;
		const FAshfallCraftModifier* Mod = C->Crafting()->Data().FindModifierByItem(Item);
		return L && Mod && L->Accepts(Mod) && Mod->Slot == ModSlot;
	}
	return false;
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
	else if (const FString StageSlot = StageSlotOf(To); !StageSlot.IsEmpty())
	{
		bOk = Wear(ItemOf(From), StageSlot);
	}
	else if (const int32 Sock = SocketIndexOf(To); Sock >= 0)
	{
		bOk = Wear(ItemOf(From), FString(), Sock);
	}
	else if (const FString ModSlot = ModSlotOf(To); !ModSlot.IsEmpty())
	{
		bOk = Wear(ItemOf(From), FString(), -1, ModSlot);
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
	if (StageTab == EAshfallInventoryStageTab::Equipment && (Key == EKeys::Q || Key == EKeys::E))
	{
		if (AAshfallAnchorPreviewActor* Preview = EnsurePreview())
		{
			Preview->AddYaw(Key == EKeys::Q ? -30.f : 30.f);
			return true;
		}
	}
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
	bool bNeedRebuild = false;
	if (const FString StageSlot = StageSlotOf(CellId); !StageSlot.IsEmpty())
	{
		if (ActiveSlot != StageSlot || ActiveSocket != -1 || !ActiveModSlot.IsEmpty())
		{
			ActiveSlot = StageSlot;
			ActiveSocket = -1;
			ActiveModSlot.Reset();
			bNeedRebuild = true;
		}
	}
	else if (const int32 StripSlot = StripSlotOf(CellId); FAshfallHotbarModel::IsWeaponSlot(StripSlot))
	{
		const FString WSlot = FAshfallHotbarModel::WeaponSlot(StripSlot);
		if (ActiveSlot != WSlot || ActiveSocket != -1 || !ActiveModSlot.IsEmpty())
		{
			ActiveSlot = WSlot;
			ActiveSocket = -1;
			ActiveModSlot.Reset();
			bNeedRebuild = true;
		}
	}
	else if (const int32 Sock = SocketIndexOf(CellId); Sock >= 0)
	{
		ActiveSocket = Sock;
		ActiveModSlot.Reset();
		bNeedRebuild = true;
	}
	else if (const FString ModSlot = ModSlotOf(CellId); !ModSlot.IsEmpty())
	{
		ActiveModSlot = ModSlot;
		ActiveSocket = -1;
		bNeedRebuild = true;
	}
	if (bNeedRebuild)
	{
		Rebuild();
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

void UAshfallAnchorInventoryApp::NativeDestruct()
{
	OnAppHidden();
	Super::NativeDestruct();
}

void UAshfallAnchorInventoryApp::OnAppHidden()
{
	if (AAshfallAnchorPreviewActor* Preview = PreviewStudio.Get())
	{
		Preview->SetActive(false);
	}
}

AAshfallAnchorPreviewActor* UAshfallAnchorInventoryApp::EnsurePreview() const
{
	if (PreviewStudio.IsValid())
	{
		return PreviewStudio.Get();
	}
	UWorld* W = GetWorld();
	if (!W)
	{
		return nullptr;
	}
	AAshfallAnchorPreviewActor* Actor = AAshfallAnchorPreviewActor::Acquire(W);
	if (Actor)
	{
		TWeakObjectPtr<const UAshfallAnchorInventoryApp> Weak(this);
		Actor->OnRotateTickCue = [Weak]()
		{
			if (const UAshfallAnchorInventoryApp* Self = Weak.Get())
			{
				Self->Cue(EAshfallCue::AnchorRotateTick);
			}
		};
		PreviewStudio = Actor;
	}
	return Actor;
}

UTexture2D* UAshfallAnchorInventoryApp::XrayTexture() const
{
	static TStrongObjectPtr<UTexture2D> Cached;
	if (Cached.IsValid())
	{
		return Cached.Get();
	}
	const FString PngPath = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/UI/Anchor/ImplantXray.png"));
	if (FPaths::FileExists(PngPath))
	{
		if (UTexture2D* Imported = FImageUtils::ImportFileAsTexture2D(PngPath))
		{
			Cached = TStrongObjectPtr<UTexture2D>(Imported);
			return Cached.Get();
		}
	}
	if (UTexture2D* Asset = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Ashfall/UI/Textures/T_ImplantXray.T_ImplantXray"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		Cached = TStrongObjectPtr<UTexture2D>(Asset);
	}
	return Cached.Get();
}

void UAshfallAnchorInventoryApp::Refresh()
{
	Rebuild();
	UpdateCard();
	if (StageTab == EAshfallInventoryStageTab::Equipment)
	{
		if (AAshfallAnchorPreviewActor* Preview = EnsurePreview())
		{
			const FAshfallSessionCore* C = Core();
			Preview->SetMode(EAshfallAnchorPreviewMode::CharacterHologram);
			Preview->SyncEquipment(C ? C->Character() : nullptr, C ? C->Crafting() : nullptr);
			Preview->SetActive(true);
		}
	}
	else if (AAshfallAnchorPreviewActor* Preview = PreviewStudio.Get())
	{
		Preview->SetActive(false);
	}
}

void UAshfallAnchorInventoryApp::TickApp(float Dt)
{
	if (StageTab == EAshfallInventoryStageTab::Equipment)
	{
		if (AAshfallAnchorPreviewActor* Preview = EnsurePreview())
		{
			const FAshfallSessionCore* C = Core();
			Preview->SetMode(EAshfallAnchorPreviewMode::CharacterHologram);
			Preview->SyncEquipment(C ? C->Character() : nullptr, C ? C->Crafting() : nullptr);
			Preview->SetActive(true);
			Preview->TickStudio(Dt);
			if (RotateResetButton)
			{
				const int32 Deg = (FMath::RoundToInt(Preview->GetCurrentYawDeg()) % 360 + 360) % 360;
				if (Deg != LastDisplayedYawDeg)
				{
					LastDisplayedYawDeg = Deg;
					const FString DegLabel = FString::Printf(TEXT("%d°"), Deg);
					RotateResetButton->SetLook(LookFor(EAshfallLook::StationChip, DegLabel, FontPx(EFace::NumSemiBold, 11.f, 0.f, false), FString(), FString()));
				}
			}
		}
	}
	// Pack & worn changes have no event of their own: compare a cheap signature at most four times a second.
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
	Sig += AAshfallAnchorPreviewActor::BuildSignature(C->Character(), C->Crafting());
	if (C->Character())
	{
		for (const FAshfallCharacterModificationEntry& M : C->Character()->InstalledModifications())
		{
			Sig += FString::Printf(TEXT("%s#%d=%s;"), *M.Slot, M.SocketIndex, *M.ItemId.ToString());
		}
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
	Signature += AAshfallAnchorPreviewActor::BuildSignature(Ch, C->Crafting());
	if (Ch)
	{
		for (const FAshfallCharacterModificationEntry& M : Ch->InstalledModifications())
		{
			Signature += FString::Printf(TEXT("%s#%d=%s;"), *M.Slot, M.SocketIndex, *M.ItemId.ToString());
		}
	}

	const bool bEquipment = StageTab == EAshfallInventoryStageTab::Equipment;
	const ESlateVisibility TurnVis = bEquipment ? ESlateVisibility::Visible : ESlateVisibility::Collapsed;
	if (RotateLeftButton) RotateLeftButton->SetVisibility(TurnVis);
	if (RotateResetButton) RotateResetButton->SetVisibility(TurnVis);
	if (RotateRightButton) RotateRightButton->SetVisibility(TurnVis);

	// Middle pane grid: carried items matching filter + search, in chosen order, then empty slots to capacity.
	TArray<const FAshfallItemSpec*> Items;
	for (const FName Id : Pack.GetOrder())
	{
		const FAshfallItemSpec* Spec = Pack.Spec(Id);
		if (Spec && Pack.Quantity(Id) > 0 && R::FilterContains(Filter, *Spec)
			&& (SearchQuery.IsEmpty() || AshfallStations::MatchesSearch(*Spec, SearchQuery) || R::KindOf(*Spec).Contains(SearchQuery)))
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
	const bool bFiltered = Filter != TEXT("all") || !SearchQuery.IsEmpty();
	const int32 Count = bListView ? GridItems.Num() : R::CellCount(GridItems.Num(), Capacity, bFiltered);
	SAshfallAnchorCells& S = Cells->Get();
	S.Cells.Reset();
	const float GridW = GridArea.GetSize().X;
	if (bListView)
	{
		const float RowStep = ListRowH + 4.f;
		S.RowStep = RowStep;
		for (int32 I = 0; I < Count; ++I)
		{
			FAshfallCell Cell;
			Cell.Rect = FBox2f(FVector2f(0.f, I * RowStep), FVector2f(GridW, I * RowStep + ListRowH));
			Cell.bScrolls = true;
			Cell.Id = InvPrefix + GridItems[I].ToString();
			Cell.bDraggable = true;
			S.Cells.Add(Cell);
		}
		S.ScrollContent = Count > 0 ? Count * RowStep - 4.f : 0.f;
	}
	else
	{
		S.RowStep = CellH + CellGap;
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
	}
	S.ScrollY = R::ClampScroll(S.ScrollY, S.ScrollContent, GridArea.GetSize().Y);

	// Left stage boxes: 11 worn-kit slots (Equipment) or 9 implant slots (Implants).
	WornBoxes.Reset();
	if (bEquipment)
	{
		const FVector2f LayoutSize(LeftW, 298.f);
		const float Box = R::BoxFor(LayoutSize, FMath::Max(R::WornLeft().Num(), R::WornRight().Num()));
		const TArray<FBox2f> Rects = R::FigureBoxes(LayoutSize, Box, R::WornLeft().Num(), R::WornRight().Num());
		const FBox2f Area = R::FigureArea(LayoutSize, Box, R::FigureGap);
		const float D = FMath::Min(Area.GetSize().Y * 0.96f * 24.f / 18.5f, Area.GetSize().X * 24.f / 13.f);
		const FVector2f IconPos = Stage.Min + Area.GetCenter() - FVector2f(D, D) * 0.5f + FVector2f(0.f, -D * 0.5f * (11.75f / 24.f - 0.5f) * 2.f);
		FigureBox = FBox2f(IconPos + FVector2f(5.5f, 2.5f) / 24.f * D, IconPos + FVector2f(18.5f, 21.f) / 24.f * D);
		S.OrbitRect = FigureBox;
		for (int32 I = 0; I < Rects.Num(); ++I)
		{
			const bool bRight = I >= R::WornLeft().Num();
			const FString SlotNo = bRight ? R::WornRight()[I - R::WornLeft().Num()] : R::WornLeft()[I];
			FAshfallBodyBox B;
			B.Slot = SlotNo;
			B.bRight = bRight;
			B.Box = FBox2f(Rects[I].Min + Stage.Min, Rects[I].Max + Stage.Min);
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
	}
	else
	{
		TArray<FString> ImplantSlots;
		if (Ch)
		{
			for (const FAshfallCharacterSlot& Sl : Ch->Data().Slots)
			{
				if (Sl.Section == TEXT("IMPLANTS"))
				{
					ImplantSlots.Add(Sl.Id);
				}
			}
		}
		const float FigH = 286.f;
		const float FigW = FigH * (1024.f / 1536.f);
		const FVector2f FigMin((LeftW - FigW) * 0.5f, Stage.Min.Y + 10.f);
		FigureBox = FBox2f(FigMin, FigMin + FVector2f(FigW, FigH));
		S.OrbitRect = FBox2f(ForceInit);
		const FBox2f LocalFigure(FigureBox.Min - Stage.Min, FigureBox.Max - Stage.Min);
		const FVector2f ArrangeSize(LeftW, 304.f);
		WornBoxes = R::ArrangeBodyMap(ImplantSlots, true, ArrangeSize, LocalFigure, 56.f, 46.f, 36.f, 5.f);
		for (FAshfallBodyBox& B : WornBoxes)
		{
			B.Box = FBox2f(B.Box.Min + Stage.Min, B.Box.Max + Stage.Min);
			B.Dot += Stage.Min;
			B.LeaderStart += Stage.Min;
			FAshfallCell Cell;
			Cell.Id = ImplantPrefix + B.Slot;
			Cell.Rect = B.Box;
			Cell.bDropTarget = true;
			S.Cells.Add(Cell);
		}
	}

	// Hotbar strip: two rows of five under the character stage.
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

	// Right-pane interactive cells: weapon mod slots or armour/implant sockets when inspecting an equipped slot.
	FString InspectSlot = StageSlotOf(SelectedCell);
	if (InspectSlot.IsEmpty() && FAshfallHotbarModel::IsWeaponSlot(StripSlotOf(SelectedCell)))
	{
		InspectSlot = FAshfallHotbarModel::WeaponSlot(StripSlotOf(SelectedCell));
	}
	if (InspectSlot.IsEmpty() && (SelectedCell.StartsWith(SocketPrefix) || SelectedCell.StartsWith(ModPrefix)))
	{
		InspectSlot = ActiveSlot;
	}
	if (!InspectSlot.IsEmpty() && Ch)
	{
		const FName EqItem = Ch->Equipped(InspectSlot);
		const bool bIsWeaponSlot = InspectSlot == TEXT("primary") || InspectSlot == TEXT("secondary");
		if (bIsWeaponSlot && C->Crafting())
		{
			const FAshfallCraftWeapon* Def = C->Crafting()->FindWeapon(EqItem);
			const FAshfallWeaponLoadout* L = Def ? C->Crafting()->GetLoadout(Def->Id) : nullptr;
			if (L)
			{
				const int32 N = FMath::Min(3, L->Slots().Num());
				const float CardW = 92.f, Gap = 6.f;
				for (int32 I = 0; I < N; ++I)
				{
					FAshfallCell M;
					M.Id = ModPrefix + L->Slots()[I];
					const float X = RightX + 10.f + I * (CardW + Gap);
					M.Rect = FBox2f(FVector2f(X, SocketsTop), FVector2f(X + CardW, SocketsTop + 54.f));
					M.bDropTarget = true;
					S.Cells.Add(M);
				}
			}
		}
		else
		{
			const TArray<FAshfallCharacterModificationSocket> Sockets = Ch->ModificationSockets(InspectSlot);
			const int32 N = FMath::Min(3, Sockets.Num());
			const float CardW = 92.f, Gap = 6.f;
			for (int32 I = 0; I < N; ++I)
			{
				FAshfallCell Sk;
				Sk.Id = SocketPrefix + FString::FromInt(I);
				const float X = RightX + 10.f + I * (CardW + Gap);
				Sk.Rect = FBox2f(FVector2f(X, SocketsTop), FVector2f(X + CardW, SocketsTop + 54.f));
				Sk.bDropTarget = true;
				S.Cells.Add(Sk);
			}
			if (ActiveSocket >= Sockets.Num())
			{
				ActiveSocket = -1;
			}
		}
	}

	if (!SelectedCell.IsEmpty() && !S.Cells.ContainsByPredicate([this](const FAshfallCell& X) { return X.Id == SelectedCell; }))
	{
		SelectedCell.Reset();
	}
	if (SelectedCell.IsEmpty())
	{
		if (GridItems.Num() > 0)
		{
			SelectedCell = InvPrefix + GridItems[0].ToString();
		}
		else if (WornBoxes.Num() > 0)
		{
			SelectedCell = (bEquipment ? FString(WornPrefix) : FString(ImplantPrefix)) + WornBoxes[0].Slot;
			ActiveSlot = WornBoxes[0].Slot;
		}
	}
	S.Selected = SelectedCell;
	RefreshCompatibleSet();
}

void UAshfallAnchorInventoryApp::UpdateCard()
{
	using namespace AshfallInventory;
	const FAshfallSessionCore* C = Core();
	if (!C || !EquipButton)
	{
		return;
	}
	const FAshfallCharacterModel* Ch = C->Character();
	const FName Item = ItemOf(SelectedCell);
	const FAshfallItemSpec* Spec = C->Shop().Spec(Item);
	const bool bPack = SelectedCell.StartsWith(InvPrefix);
	const FString StageSlot = StageSlotOf(SelectedCell);
	const bool bWornWeapon = FAshfallHotbarModel::IsWeaponSlot(StripSlotOf(SelectedCell));
	const int32 SockIdx = SocketIndexOf(SelectedCell);
	const FString ModSlot = ModSlotOf(SelectedCell);

	auto Show = [](UWidget* W, bool bOn) { W->SetVisibility(bOn ? ESlateVisibility::Visible : ESlateVisibility::Collapsed); };

	bool bCanEquip = false;
	FString EquipLabel = TEXT("EQUIP");
	if (bPack && Spec && Ch)
	{
		if (!ActiveModSlot.IsEmpty() && !ActiveSlot.IsEmpty() && C->Crafting())
		{
			const FAshfallCraftWeapon* W = C->Crafting()->FindWeapon(Ch->Equipped(ActiveSlot));
			const FAshfallWeaponLoadout* L = W ? C->Crafting()->GetLoadout(W->Id) : nullptr;
			const FAshfallCraftModifier* Mod = C->Crafting()->Data().FindModifierByItem(Item);
			if (L && Mod && L->Accepts(Mod) && Mod->Slot == ActiveModSlot)
			{
				bCanEquip = true;
				EquipLabel = TEXT("FIT MOD");
			}
		}
		if (!bCanEquip && !ActiveSlot.IsEmpty() && Ch->Modification(Item) != nullptr)
		{
			const FName HostId = Ch->Equipped(ActiveSlot);
			bool bMatchesSocket = ActiveSocket >= 0 && Ch->AcceptsModification(HostId, ActiveSlot, ActiveSocket, Item);
			if (!bMatchesSocket && !HostId.IsNone())
			{
				const int32 SocketCount = Ch->ModificationSockets(ActiveSlot).Num();
				for (int32 Idx = 0; Idx < SocketCount; ++Idx)
				{
					if (Ch->AcceptsModification(HostId, ActiveSlot, Idx, Item))
					{
						bMatchesSocket = true;
						break;
					}
				}
			}
			if (bMatchesSocket)
			{
				bCanEquip = true;
				EquipLabel = IsImplantSlot(ActiveSlot) ? TEXT("INSTALL AUG") : TEXT("INSTALL PART");
			}
		}
		if (!bCanEquip)
		{
			const FString TargetSlot = (!ActiveSlot.IsEmpty() && Ch->Accepts(Item, ActiveSlot)) ? ActiveSlot : EquipSlotFor(Item);
			if (!TargetSlot.IsEmpty())
			{
				bCanEquip = true;
				EquipLabel = IsImplantSlot(TargetSlot) ? TEXT("INSTALL IMPLANT") : TEXT("EQUIP");
			}
		}
	}

	bool bShowUnequip = false;
	bool bEnableUnequip = false;
	FString UnequipLabel = TEXT("TAKE OFF");
	if (!ModSlot.IsEmpty() && !ActiveSlot.IsEmpty() && Ch && C->Crafting())
	{
		const FAshfallCraftWeapon* W = C->Crafting()->FindWeapon(Ch->Equipped(ActiveSlot));
		const FAshfallWeaponLoadout* L = W ? C->Crafting()->GetLoadout(W->Id) : nullptr;
		bShowUnequip = true;
		bEnableUnequip = L && !L->Fitted(ModSlot).IsNone();
		UnequipLabel = TEXT("REMOVE MOD");
	}
	else if (SockIdx >= 0 && !ActiveSlot.IsEmpty() && Ch)
	{
		bShowUnequip = true;
		bEnableUnequip = !Ch->InstalledModification(ActiveSlot, SockIdx).IsNone();
		UnequipLabel = IsImplantSlot(ActiveSlot) ? TEXT("REMOVE AUG") : TEXT("REMOVE PART");
	}
	else if (Spec && (!StageSlot.IsEmpty() || bWornWeapon) && Ch)
	{
		const FString EffSlot = !StageSlot.IsEmpty() ? StageSlot : FAshfallHotbarModel::WeaponSlot(StripSlotOf(SelectedCell));
		bShowUnequip = true;
		bEnableUnequip = true;
		if (IsImplantSlot(EffSlot))
		{
			UnequipLabel = TEXT("REMOVE IMPLANT");
			const FAshfallCharacterSlot* Def = Ch->Data().Slots.FindByPredicate([&EffSlot](const FAshfallCharacterSlot& X) { return X.Id == EffSlot; });
			bEnableUnequip = !(Def && !Def->CoreEquipment.IsNone() && Def->CoreEquipment == Ch->Equipped(EffSlot));
		}
		else if (EffSlot == TEXT("primary") || EffSlot == TEXT("secondary"))
		{
			UnequipLabel = TEXT("UNEQUIP");
		}
	}

	Show(EquipButton, bCanEquip);
	if (bCanEquip)
	{
		SizeActionChip(EquipButton, EquipLabel);
	}
	Show(UnequipButton, bShowUnequip);
	if (bShowUnequip)
	{
		SizeActionChip(UnequipButton, UnequipLabel);
		UnequipButton->SetIsEnabled(bEnableUnequip);
	}
	Show(UseButton, bPack && Spec && C->Catalog().Consumable(Item) != nullptr);
	Show(LockButton, bPack && Spec);
	Show(DropButton, bPack && Spec);
	if (LockButton && Spec)
	{
		SizeActionChip(LockButton, C->Locks().IsLocked(Item) ? TEXT("UNLOCK") : TEXT("LOCK"));
	}

	if (!Spec)
	{
		const int32 StripSlot = StripSlotOf(SelectedCell);
		if (StripSlot > 0 && C->Quickbar() && !C->Quickbar()->Program(StripSlot).IsEmpty())
		{
			const FAshfallLatticeModule* Mod = C->Device() ? C->Device()->Definition(C->Quickbar()->Program(StripSlot)) : nullptr;
			Description->SetText(FText::FromString(Mod ? Mod->Description : FString()));
		}
		else if (!StageSlot.IsEmpty() && Ch)
		{
			Description->SetText(FText::FromString(FString::Printf(TEXT("Click or drag a compatible item from the backpack onto %s."), *SlotLabel(Ch->Data(), StageSlot))));
		}
		else if (SockIdx >= 0 && !ActiveSlot.IsEmpty() && Ch)
		{
			Description->SetText(FText::FromString(TEXT("Select a compatible modification in the backpack to install into this socket.")));
		}
		else if (!ModSlot.IsEmpty())
		{
			Description->SetText(FText::FromString(TEXT("Select a compatible weapon mod in the backpack to fit into this slot.")));
		}
		else
		{
			Description->SetText(FText::GetEmpty());
		}
		return;
	}
	const FString Uses = AshfallStations::KnownUsesLine(Item, C->Crafting(), C->Orders(), Spec, C->Jobs());
	FString ReqLine;
	if (Ch)
	{
		if (const FAshfallCharacterEquipment* Eq = Ch->Equipment(Item); Eq && !Eq->InstallationFacility.IsEmpty())
		{
			ReqLine = FString::Printf(TEXT("Requires: %s (%s)"), *Eq->InstallationFacility, C->IsInfirmaryClinicActive() ? TEXT("Active") : TEXT("Visit clinic"));
		}
		else if (const FAshfallCharacterModification* Mod = Ch->Modification(Item); Mod && !Mod->Slots.IsEmpty())
		{
			TArray<FString> SlotNames;
			for (const FString& Sl : Mod->Slots) SlotNames.Add(SlotLabel(Ch->Data(), Sl));
			TArray<FString> Tiers;
			for (const FString& ST : Mod->SocketTypes)
			{
				if (ST == TEXT("implant_core")) Tiers.Add(TEXT("Core (Shining)"));
				else if (ST == TEXT("implant_boost")) Tiers.Add(TEXT("Boost (Bright)"));
				else if (ST == TEXT("implant_tune")) Tiers.Add(TEXT("Tune (Faded)"));
				else if (ST != TEXT("implant")) Tiers.Add(ST.Replace(TEXT("_"), TEXT(" ")));
			}
			ReqLine = Tiers.Num() > 0
				? FString::Printf(TEXT("Fits: %s · %s"), *FString::Join(SlotNames, TEXT(", ")), *FString::Join(Tiers, TEXT(", ")))
				: FString::Printf(TEXT("Fits: %s"), *FString::Join(SlotNames, TEXT(", ")));
		}
	}
	const FString Desc = Spec->Description.IsEmpty() ? FString(TEXT("No description recorded.")) : Spec->Description;
	FString Body = Uses.IsEmpty() ? Desc : (Uses + TEXT("\n") + Desc);
	if (!ReqLine.IsEmpty())
	{
		Body = ReqLine + TEXT("\n") + Body;
	}
	Description->SetText(FText::FromString(Body));
}

// ---------------------------------------------------------------- painting

void UAshfallAnchorInventoryApp::Paint(AshfallDraw::FCtx& C, FVector2f Size) const
{
	PaintStage(C);
	PaintBackpackHeader(C);
	PaintInspector(C);
}

void UAshfallAnchorInventoryApp::PaintStage(AshfallDraw::FCtx& C) const
{
	using namespace AshfallInventory;
	const FAshfallSessionCore* Core = this->Core();
	if (!Core)
	{
		return;
	}
	const FAshfallCharacterModel* Ch = Core->Character();
	const bool bEquipment = StageTab == EAshfallInventoryStageTab::Equipment;
	const FBox2f Area = FigureBox;
	const FVector2f FigMin = Area.Min;
	const FVector2f FigSize = Area.GetSize();

	// Stage frame (below the two tabs).
	Section(C, FVector2f(-4.f, StageTop - 2.f), FVector2f(LeftW + 8.f, StageBottom - StageTop + 6.f));

	if (bEquipment)
	{
		// Twin cyan floor rings + live rotatable blue-hologram MetaHuman (no weapons).
		const FVector2f Feet(Area.GetCenter().X, Area.Max.Y + 2.f);
		for (int32 Ring = 0; Ring < 2; ++Ring)
		{
			const float Rx = FigSize.X * (0.45f + 0.18f * Ring), Ry = Rx * 0.22f;
			TArray<FVector2f> Pts;
			for (int32 I = 0; I <= 40; ++I)
			{
				const float A = 2.f * PI * I / 40.f;
				Pts.Add(Feet + FVector2f(FMath::Cos(A) * Rx, FMath::Sin(A) * Ry));
			}
			AshfallDraw::Lines(C, Pts, WithAlpha(Cyan(), Ring == 0 ? 0.55f : 0.3f), 1.f);
		}
		if (AAshfallAnchorPreviewActor* Preview = EnsurePreview(); Preview && Preview->IsReady())
		{
			const FBox2f HoloBox = R::FitRect(Area.ExpandBy(FVector2f(16.f, 6.f)), 512.f / 768.f);
			AshfallDraw::Brush(C, Preview->GetBrush(), HoloBox.Min, HoloBox.GetSize(), FLinearColor::White);
			C.Layer += 1;
		}
		else
		{
			const float D = FigSize.X * 24.f / 13.f;
			AshfallDraw::Icon(C, TEXT("vitals-figure"), Area.Min - FVector2f(5.5f, 2.5f) / 24.f * D, FVector2f(D, D), WithAlpha(CyanBright(), 0.85f), false, 1.2f);
		}
	}
	else
	{
		// Deep cobalt medical bio-scan chamber + millimeter ticks + hue-blue anatomical X-ray.
		const FBox2f Chamber(FigMin + FVector2f(8.f, -2.f), FigMin + FigSize + FVector2f(-8.f, 4.f));
		AshfallDraw::HGradient(C, Chamber.Min, Chamber.GetSize(),
			{ { 0.f, FLinearColor(0.02f, 0.09f, 0.22f, 0.55f) }, { 0.5f, FLinearColor(0.03f, 0.16f, 0.36f, 0.72f) }, { 1.f, FLinearColor(0.02f, 0.08f, 0.20f, 0.55f) } });
		for (int32 Tick = 0; Tick < 16; ++Tick)
		{
			const float TY = Chamber.Min.Y + 8.f + float(Tick) * ((Chamber.GetSize().Y - 16.f) / 15.f);
			const float Len = (Tick % 5 == 0) ? 7.f : 3.5f;
			AshfallDraw::Line(C, FVector2f(Chamber.Min.X, TY), FVector2f(Chamber.Min.X + Len, TY), WithAlpha(HueBlueXray(), 0.45f), 1.f);
			AshfallDraw::Line(C, FVector2f(Chamber.Max.X - Len, TY), FVector2f(Chamber.Max.X, TY), WithAlpha(HueBlueXray(), 0.45f), 1.f);
		}
		const FSlateFontInfo ScanCapFont = FontPx(EFace::CapsMedium, 9.5f, 0.3f, false);
		const FString ScanCap = TEXT("BIO-SCAN // X-RAY");
		AshfallDraw::Text(C, ScanCap, ScanCapFont, FVector2f(Chamber.Min.X + (Chamber.GetSize().X - AshfallDraw::Measure(ScanCap, ScanCapFont).X) * 0.5f, Chamber.Min.Y + 1.f), WithAlpha(HueBlueXray(), 0.85f));

		if (UTexture2D* Xray = XrayTexture())
		{
			AshfallDraw::Texture(C, Xray, FigMin - FVector2f(2.f, 1.f), FigSize + FVector2f(4.f, 2.f), WithAlpha(HueBlueGlow(), 0.40f));
			AshfallDraw::Texture(C, Xray, FigMin, FigSize, FLinearColor(0.92f, 0.98f, 1.0f, 0.96f));
		}
		else
		{
			const float D = FigSize.X * 24.f / 13.f;
			AshfallDraw::Icon(C, TEXT("vitals-figure"), FigMin - FVector2f(5.5f, 2.5f) / 24.f * D, FVector2f(D, D), HueBlueXray(), false, 1.6f);
		}

		if (!ReducedMotion())
		{
			const float NowSec = float(FSlateApplication::Get().GetCurrentTime());
			const float SweepT = 0.5f - 0.5f * FMath::Cos(NowSec * 1.15f);
			const float SweepY = FMath::Lerp(FigMin.Y + 12.f, Area.Max.Y - 12.f, SweepT);
			AshfallDraw::HGradient(C, FVector2f(Chamber.Min.X + 6.f, SweepY - 9.f), FVector2f(Chamber.GetSize().X - 12.f, 18.f),
				{ { 0.f, WithAlpha(HueBlueXray(), 0.f) }, { 0.5f, WithAlpha(HueBlueXray(), 0.24f) }, { 1.f, WithAlpha(HueBlueXray(), 0.f) } });
			AshfallDraw::Line(C, FVector2f(Chamber.Min.X + 6.f, SweepY), FVector2f(Chamber.Max.X - 6.f, SweepY), WithAlpha(CyanBright(), 0.72f), 1.3f);
		}

		auto FindBox = [this](const TCHAR* SlotName) -> const FAshfallBodyBox*
		{
			return WornBoxes.FindByPredicate([SlotName](const FAshfallBodyBox& X) { return X.Slot == SlotName; });
		};
		static const TPair<const TCHAR*, const TCHAR*> Links[] = {
			{ TEXT("implant_head"), TEXT("implant_eye") },
			{ TEXT("implant_head"), TEXT("implant_chest") },
			{ TEXT("implant_chest"), TEXT("implant_arms") },
			{ TEXT("implant_arms"), TEXT("implant_wrist") },
			{ TEXT("implant_wrist"), TEXT("implant_hand") },
			{ TEXT("implant_chest"), TEXT("implant_waist") },
			{ TEXT("implant_waist"), TEXT("implant_legs") },
			{ TEXT("implant_legs"), TEXT("implant_feet") },
		};
		for (const auto& Edge : Links)
		{
			const FAshfallBodyBox* A = FindBox(Edge.Key);
			const FAshfallBodyBox* B = FindBox(Edge.Value);
			if (A && B)
			{
				AshfallDraw::Line(C, A->Dot, B->Dot, WithAlpha(HueBlueXray(), 0.36f), 1.1f);
			}
		}
		TArray<FVector2f> CoreLine;
		for (const TCHAR* Part : { TEXT("implant_eye"), TEXT("implant_head"), TEXT("implant_chest"), TEXT("implant_arms"), TEXT("implant_wrist") })
		{
			if (const FAshfallBodyBox* B = FindBox(Part))
			{
				CoreLine.Add(B->Dot);
				AshfallDraw::Diamond(C, B->Dot, 9.f, WithAlpha(Amber(), 0.55f), false, 1.3f);
			}
		}
		AshfallDraw::Lines(C, CoreLine, WithAlpha(Amber(), 0.80f), 1.8f);

		if (Ch)
		{
			int32 Fitted = 0, Total = 0;
			for (const FAshfallBodyBox& B : WornBoxes)
			{
				const TArray<FAshfallCharacterModificationSocket> Sk = Ch->ModificationSockets(B.Slot);
				Total += Sk.Num();
				for (int32 I = 0; I < Sk.Num(); ++I) Fitted += Ch->InstalledModification(B.Slot, I).IsNone() ? 0 : 1;
			}
			const FSlateFontInfo Small = FontPx(EFace::CapsMedium, 11.f, 0.3f, false);
			const bool bClinic = Core->IsInfirmaryClinicActive();
			AshfallDraw::Text(C,
				bClinic ? TEXT("CLINIC · +20 MED · MK II/III OK") : TEXT("FIELD · MK I · CLINIC FOR MK II/III"),
				FontPx(EFace::CapsMedium, 9.5f, 0.25f, false),
				FVector2f(6.f, 320.f),
				bClinic ? Mint() : WithAlpha(AmberText(), 0.85f));
			AshfallDraw::Text(C, FString::Printf(TEXT("AUGMENTATIONS  %d / %d"), Fitted, Total), Small, FVector2f(6.f, 336.f), WhiteDim());
		}
	}

	// Leaders and dots for every slot on the active stage tab.
	for (const FAshfallBodyBox& B : WornBoxes)
	{
		const bool bSel = ActiveSlot == B.Slot || StageSlotOf(SelectedCell) == B.Slot;
		const FName Item = Ch ? Ch->Equipped(B.Slot) : NAME_None;
		const FLinearColor LeaderCol = bEquipment ? (bSel ? CyanBright() : Cyan()) : (bSel ? CyanBright() : HueBlueXray());
		const TArray<FVector2f> Route = R::Route(B.LeaderStart, B.Dot, false, 8.f);
		AshfallDraw::Lines(C, Route, WithAlpha(LeaderCol, bSel ? 0.96f : (Item.IsNone() ? 0.32f : 0.65f)), bSel ? 1.5f : 1.f);
		AshfallDraw::Diamond(C, B.Dot, bSel ? 6.f : 4.f, WithAlpha(LeaderCol, bSel ? 1.f : 0.78f), true);
	}

	if (bEquipment && Ch)
	{
		const FSlateFontInfo Small = FontPx(EFace::CapsMedium, 11.f, 0.3f, false);
		AshfallDraw::Text(C, FString::Printf(TEXT("ARMOUR %.0f"), Ch->Stat(TEXT("armour"))), Small, FVector2f(6.f, 336.f), WhiteDim());
	}

	AshfallDraw::Text(C, TEXT("HOTBAR"), FontPx(EFace::CapsSemiBold, 12.f, 0.4f, false), FVector2f(0.f, StripTop - 16.f), Cyan());
}

void UAshfallAnchorInventoryApp::PaintBackpackHeader(AshfallDraw::FCtx& C) const
{
	using namespace AshfallInventory;
	const FAshfallSessionCore* Core = this->Core();
	if (!Core)
	{
		return;
	}
	const FAshfallShopModel& Pack = Core->Shop();
	const FAshfallCharacterModel* Ch = Core->Character();

	Section(C, FVector2f(MidX, -4.f), FVector2f(MidW, BodyH + 4.f));
	const FSlateFontInfo Head = FontPx(EFace::CapsSemiBold, 15.f, 0.4f, false);
	const FSlateFontInfo Small = FontPx(EFace::CapsMedium, 11.f, 0.25f, false);
	float X = MidX + 12.f;
	AshfallDraw::Text(C, TEXT("BACKPACK"), Head, FVector2f(X, 4.f), White());
	X += AshfallDraw::Measure(TEXT("BACKPACK"), Head).X + 10.f;
	if (Ch)
	{
		const int32 Used = Ch->PackSlotsUsed(), Cap = Ch->PackSlotCapacity();
		const FString Slots = FString::Printf(TEXT("%d / %d"), Used, Cap);
		AshfallDraw::Text(C, Slots, Head, FVector2f(X, 4.f), Used > Cap ? AmberText() : Cyan());
		X += AshfallDraw::Measure(Slots, Head).X + 10.f;
	}
	int32 Units = 0;
	for (const TPair<FName, int32>& P : Pack.Carried())
	{
		Units += P.Value;
	}
	const FString Kinds = FString::Printf(TEXT("%d KINDS · %d"), Pack.Carried().Num(), Units);
	float KindsRoom = MidX + MidW - 12.f - X;
	FString Kg;
	bool bOverWeight = false;
	float WeightRatio = 0.f;
	if (Ch)
	{
		const float W = Ch->PackWeightKg(), Cap = FMath::Max(0.1f, Ch->StorageCapacity());
		bOverWeight = W > Cap + 0.05f;
		WeightRatio = W / Cap;
		Kg = FString::Printf(TEXT("%s%.1f / %.0f kg"), bOverWeight ? TEXT("OVER ") : TEXT(""), W, Cap);
		KindsRoom -= 56.f + AshfallDraw::Measure(Kg, Small).X + 28.f;
	}
	if (AshfallDraw::Measure(Kinds, Small).X <= KindsRoom)
	{
		AshfallDraw::Text(C, Kinds, Small, FVector2f(X, 7.f), WhiteDim());
	}
	if (Ch)
	{
		const FVector2f TS = AshfallDraw::Measure(Kg, Small);
		const float Right = MidX + MidW - 12.f;
		Meter(C, FVector2f(Right - 50.f, 11.f), FVector2f(50.f, 4.f), WeightRatio, 0.9f);
		AshfallDraw::Icon(C, TEXT("carry"), FVector2f(Right - 56.f - TS.X - 18.f, 4.f), FVector2f(15.f, 15.f), bOverWeight ? AmberText() : Cyan());
		AshfallDraw::Text(C, Kg, Small, FVector2f(Right - 56.f - TS.X, 6.f), bOverWeight ? AmberText() : White());
	}
	if (GridItems.Num() == 0)
	{
		const FString Empty = !SearchQuery.IsEmpty() ? FString::Printf(TEXT("No items matching \"%s\"."), *SearchQuery)
			: (Filter == TEXT("all") ? FString(TEXT("Your pack is empty.")) : FString::Printf(TEXT("Nothing under %s."), *R::FilterLabel(Filter)));
		AshfallDraw::Text(C, Empty, FontPx(EFace::TextRegular, 14.f, 0.f, false), GridArea.Min + FVector2f(4.f, -2.f), WhiteDim());
	}
}

void UAshfallAnchorInventoryApp::PaintInspector(AshfallDraw::FCtx& C) const
{
	using namespace AshfallInventory;
	const FAshfallSessionCore* Core = this->Core();
	if (!Core)
	{
		return;
	}
	const FAshfallShopModel& Pack = Core->Shop();
	const FAshfallCharacterModel* Ch = Core->Character();

	Section(C, CardArea.Min, FVector2f(RightW, BodyH + 4.f));

	const FName Item = ItemOf(SelectedCell);
	const FAshfallItemSpec* Spec = Pack.Spec(Item);
	const FString StageSlot = StageSlotOf(SelectedCell);
	const int32 StripSlot = StripSlotOf(SelectedCell);
	const int32 SockIdx = SocketIndexOf(SelectedCell);
	const FString ModSlot = ModSlotOf(SelectedCell);
	const FString EffSlot = !StageSlot.IsEmpty() ? StageSlot
		: (FAshfallHotbarModel::IsWeaponSlot(StripSlot) ? FAshfallHotbarModel::WeaponSlot(StripSlot)
		: ((SockIdx >= 0 || !ModSlot.IsEmpty()) ? ActiveSlot : FString()));

	const FSlateFontInfo Small = FontPx(EFace::CapsMedium, 11.f, 0.25f, false);
	const FSlateFontInfo Tiny = FontPx(EFace::CapsMedium, 10.f, 0.25f, false);
	const FSlateFontInfo Lab = FontPx(EFace::TextRegular, 12.f, 0.f, false);
	const FSlateFontInfo Val = FontPx(EFace::TextMedium, 12.f, 0.f, false);
	const FSlateFontInfo NameFont = FontPx(EFace::TextSemiBold, 17.f, 0.f, false);

	if (!Spec)
	{
		if (StripSlot > 0 && Core->Quickbar() && !Core->Quickbar()->Program(StripSlot).IsEmpty())
		{
			const FString ProgramId = Core->Quickbar()->Program(StripSlot);
			const FAshfallLatticeModel* Dev = Core->Device();
			const FAshfallLatticeModule* Mod = Dev ? Dev->Definition(ProgramId) : nullptr;
			const bool bOnline = Dev && Dev->Online(ProgramId);
			const FVector2f P = FVector2f(RightX + 12.f, 8.f);
			const FString IconName = (ProgramId == TEXT("nano_aegis") ? TEXT("shield") : ProgramId == TEXT("nano_mend") ? TEXT("regen") : (ProgramId == TEXT("nano_snare") || ProgramId == TEXT("nano_hijack")) ? TEXT("threat") : ProgramId == TEXT("recon_drone") ? TEXT("scan") : TEXT("diagnostics"));
			AshfallDraw::CutFrame(C, P, FVector2f(26.f, 26.f), FVector4f(4.f, 0.f, 4.f, 0.f), WithAlpha(CyanFaint(), 0.6f), bOnline ? Mint() : Amber(), 1.f);
			C.Layer += 1;
			AshfallDraw::Icon(C, IconName, P + FVector2f(4.f, 4.f), FVector2f(18.f, 18.f), bOnline ? Mint() : Amber());
			AshfallDraw::Text(C, AshfallDraw::Ellipsize(Mod ? Mod->Label : ProgramId, NameFont, RightW - 56.f), NameFont, P + FVector2f(34.f, 0.f), CyanBright());
			AshfallDraw::Text(C, FString::Printf(TEXT("LATTICE PROGRAM  ·  HOTBAR %s"), *FAshfallHotbarModel::Key(StripSlot)), Tiny, P + FVector2f(34.f, 23.f), bOnline ? Mint() : AmberText());
			AshfallDraw::Rect(C, FVector2f(RightX + 10.f, 52.f), FVector2f(RightW - 20.f, 1.f), WithAlpha(CyanDim(), 0.45f));
			if (Mod)
			{
				AshfallDraw::Text(C, FString::Printf(TEXT("TIER %d  ·  %d NCU  ·  %s"), Mod->Tier, Mod->CapacityCost, bOnline ? TEXT("ONLINE") : TEXT("OFFLINE")), Small, FVector2f(RightX + 12.f, 62.f), bOnline ? Mint() : AmberText());
				AshfallDraw::Text(C, TEXT("Press N to manage or rebind in Diagnostics."), Tiny, FVector2f(RightX + 12.f, 88.f), Cyan());
			}
			return;
		}
		if (!EffSlot.IsEmpty() && Ch)
		{
			const FVector2f P = FVector2f(RightX + 12.f, 10.f);
			const FString SlotTitle = !ModSlot.IsEmpty() ? (ModSlot.ToUpper() + TEXT(" MOD SLOT"))
				: (SockIdx >= 0 ? FString::Printf(TEXT("SOCKET %d"), SockIdx + 1) : SlotLabel(Ch->Data(), EffSlot).ToUpper());
			AshfallDraw::Text(C, SlotTitle, FontPx(EFace::CapsSemiBold, 15.f, 0.35f, false), P, Cyan());
			AshfallDraw::Text(C, TEXT("Empty Slot"), NameFont, P + FVector2f(0.f, 22.f), Grey());
			AshfallDraw::Rect(C, FVector2f(RightX + 10.f, StatsTop - 4.f), FVector2f(RightW - 20.f, 1.f), WithAlpha(CyanDim(), 0.45f));
			AshfallDraw::Text(C, TEXT("COMPATIBLE IN PACK"), Small, FVector2f(RightX + 12.f, StatsTop + 4.f), Cyan());
			AshfallDraw::Text(C, FString::Printf(TEXT("%d item%s in backpack fit here."), CompatibleItems.Num(), CompatibleItems.Num() == 1 ? TEXT("") : TEXT("s")),
				Lab, FVector2f(RightX + 12.f, StatsTop + 24.f), CompatibleItems.Num() > 0 ? Mint() : WhiteDim());
		}
		else
		{
			AshfallDraw::Text(C, TEXT("Select an item or slot to inspect its statistics."), Lab, FVector2f(RightX + 12.f, 16.f), WhiteDim());
		}
		return;
	}

	// ---- Top Header: icon + item title + location tag ----
	const FVector2f P(RightX + 12.f, 8.f);
	AshfallDraw::CutFrame(C, P, FVector2f(26.f, 26.f), FVector4f(4.f, 0.f, 4.f, 0.f), WithAlpha(CyanFaint(), 0.6f), Cyan(), 1.f);
	C.Layer += 1;
	AshfallDraw::Icon(C, R::KindIcon(*Spec), P + FVector2f(4.f, 4.f), FVector2f(18.f, 18.f), CyanBright());
	const FString Title = AshfallDraw::Ellipsize(Spec->Name, NameFont, RightW - 56.f);
	AshfallDraw::Text(C, Title, NameFont, P + FVector2f(34.f, 0.f), RarityColour(Spec->Rarity));

	FString Tag = R::KindOf(*Spec).ToUpper();
	if (!ModSlot.IsEmpty())
	{
		Tag += TEXT("  ·  ") + ModSlot.ToUpper();
	}
	else if (SockIdx >= 0)
	{
		Tag += FString::Printf(TEXT("  ·  SOCKET %d"), SockIdx + 1);
	}
	else if (!StageSlot.IsEmpty() && Ch)
	{
		Tag += (IsImplantSlot(StageSlot) ? TEXT("  ·  IMPLANT · ") : TEXT("  ·  WORN · ")) + SlotLabel(Ch->Data(), StageSlot).ToUpper();
	}
	else if (StripSlot > 0)
	{
		Tag += FString::Printf(TEXT("  ·  HOTBAR %s"), *FAshfallHotbarModel::Key(StripSlot));
	}
	else
	{
		Tag += TEXT("  ·  IN PACK");
		if (const int32 OnBar = Core->Quickbar() ? Core->Quickbar()->SlotOf(Item) : 0)
		{
			Tag += FString::Printf(TEXT(" · %s"), *FAshfallHotbarModel::Key(OnBar));
		}
	}
	AshfallDraw::Text(C, AshfallDraw::Ellipsize(Tag, Tiny, RightW - 56.f), Tiny, P + FVector2f(34.f, 23.f), Mint());

	// ---- Picture + Compact Metadata ----
	const FBox2f Pic(FVector2f(RightX + 12.f, 52.f), FVector2f(RightX + 86.f, 126.f));
	AshfallDraw::CutFrame(C, Pic.Min, Pic.GetSize(), FVector4f(5.f, 0.f, 5.f, 0.f), BgCell(), WithAlpha(CyanDim(), 0.5f), 1.f);
	C.Layer += 1;
	if (UTexture2D* Tex = ItemPicture(Spec))
	{
		const FBox2f Fit = R::FitRect(FBox2f(Pic.Min + FVector2f(6.f, 6.f), Pic.Max - FVector2f(6.f, 16.f)), 1.f);
		AshfallDraw::Texture(C, Tex, Fit.Min, Fit.GetSize(), FLinearColor::White);
	}
	static const TCHAR* Rarities[] = { TEXT("COMMON"), TEXT("UNCOMMON"), TEXT("RARE") };
	const FString Rar = Rarities[FMath::Clamp(static_cast<int32>(Spec->Rarity), 0, 2)];
	AshfallDraw::Text(C, Rar, Tiny, FVector2f(Pic.Max.X - AshfallDraw::Measure(Rar, Tiny).X - 5.f, Pic.Max.Y - 14.f), RarityColour(Spec->Rarity));

	const int32 Qty = Pack.Quantity(Item);
	TArray<TPair<FString, FString>> Facts;
	Facts.Emplace(TEXT("Carried"), Qty > 0 ? FString::FromInt(Qty) : FString(TEXT("Equipped")));
	Facts.Emplace(TEXT("Weight"), FString::Printf(TEXT("%.2f kg"), Ch ? Ch->Data().Weight(Item) : Spec->WeightKg));
	const FString FitSlot = EquipSlotFor(Item);
	if (!FitSlot.IsEmpty() && Ch)
	{
		Facts.Emplace(TEXT("Slot"), SlotLabel(Ch->Data(), FitSlot));
	}
	else
	{
		Facts.Emplace(TEXT("Stack"), Spec->MaxStack > 0 ? FString::Printf(TEXT("%d / %d"), Qty, Spec->MaxStack) : FString(TEXT("no limit")));
	}
	Facts.Emplace(TEXT("Value"), FString::Printf(TEXT("%d cr"), Spec->SellPrice));

	const float FactX = RightX + 96.f, FactRight = RightX + RightW - 12.f;
	for (int32 I = 0; I < Facts.Num(); ++I)
	{
		const float Y0 = 54.f + I * 17.5f;
		AshfallDraw::Text(C, Facts[I].Key, Lab, FVector2f(FactX, Y0), WhiteDim());
		const FVector2f VS = AshfallDraw::Measure(Facts[I].Value, Val);
		AshfallDraw::Text(C, Facts[I].Value, Val, FVector2f(FactRight - VS.X, Y0), White());
	}

	// ---- Dedicated Item Statistics Section (y = 136..342) ----
	AshfallDraw::Rect(C, FVector2f(RightX + 10.f, StatsTop - 3.f), FVector2f(RightW - 20.f, 1.f), WithAlpha(CyanDim(), 0.45f));
	float Y = StatsTop + 4.f;
	const float StatX = RightX + 12.f, StatRight = RightX + RightW - 12.f;

	const FAshfallCraftWeapon* WeaponDef = Core->Crafting() ? Core->Crafting()->FindWeapon(Item) : nullptr;
	const FAshfallCharacterEquipment* Eq = Ch ? Ch->Equipment(Item) : nullptr;
	const FAshfallCharacterModification* CharMod = Ch ? Ch->Modification(Item) : nullptr;
	const FAshfallCraftModifier* WeaponMod = Core->Crafting() ? Core->Crafting()->Data().FindModifierByItem(Item) : nullptr;
	const FAshfallConsumableSpec* Consumable = Core->Catalog().Consumable(Item);

	if (WeaponDef && Ch)
	{
		const bool bEquippedWeapon = !EffSlot.IsEmpty() && Ch->Equipped(EffSlot) == Item;
		const FAshfallWeaponLoadout* L = Core->Crafting()->GetLoadout(WeaponDef->Id);
		const FAshfallWeaponStats St = L ? L->WithCharacter(Ch) : FAshfallWeaponStatPipeline::ApplyCharacter(WeaponDef->Stats, Ch, WeaponDef->Id);

		// Compare against currently equipped weapon if inspecting an unequipped pack weapon.
		bool bHasCompare = false;
		FAshfallWeaponStats CmpSt = St;
		if (!bEquippedWeapon)
		{
			const FString TargetWSlot = EquipSlotFor(Item);
			const FName EquippedW = !TargetWSlot.IsEmpty() ? Ch->Equipped(TargetWSlot) : NAME_None;
			if (!EquippedW.IsNone() && EquippedW != Item)
			{
				if (const FAshfallCraftWeapon* CmpDef = Core->Crafting()->FindWeapon(EquippedW))
				{
					const FAshfallWeaponLoadout* CmpL = Core->Crafting()->GetLoadout(CmpDef->Id);
					CmpSt = CmpL ? CmpL->WithCharacter(Ch) : FAshfallWeaponStatPipeline::ApplyCharacter(CmpDef->Stats, Ch, CmpDef->Id);
					bHasCompare = true;
				}
			}
		}

		AshfallDraw::Text(C, bEquippedWeapon ? TEXT("WEAPON STATISTICS") : (bHasCompare ? TEXT("WEAPON STATS  ·  VS EQUIPPED") : TEXT("WEAPON STATISTICS")),
			Small, FVector2f(StatX, Y), Cyan());
		Y += 16.f;

		const FSlateFontInfo Big = FontPx(EFace::NumSemiBold, 19.f, 0.f, false);
		struct FWStat { const TCHAR* Label; FString Value; float Delta; };
		const float Rpm = St.FireInterval > 0.f ? 60.f / St.FireInterval : 0.f;
		const float CmpRpm = CmpSt.FireInterval > 0.f ? 60.f / CmpSt.FireInterval : 0.f;
		const FWStat Nums[] = {
			{ TEXT("DMG"), FString::Printf(TEXT("%.0f"), St.Damage), St.Damage - CmpSt.Damage },
			{ TEXT("RPM"), FString::Printf(TEXT("%.0f"), Rpm), Rpm - CmpRpm },
			{ TEXT("RNG"), FString::Printf(TEXT("%.0f m"), St.Range), St.Range - CmpSt.Range },
			{ TEXT("ACC"), FString::Printf(TEXT("%.0f"), St.Accuracy), St.Accuracy - CmpSt.Accuracy },
			{ TEXT("WT"), FString::Printf(TEXT("%.1f kg"), Ch->Data().Weight(Item)), 0.f },
		};
		for (int32 I = 0; I < 5; ++I)
		{
			const FVector2f At(StatX + (I % 3) * 94.f, Y + (I / 3) * 38.f);
			AshfallDraw::Text(C, Nums[I].Label, Tiny, At, WhiteDim());
			AshfallDraw::Text(C, Nums[I].Value, Big, At + FVector2f(0.f, 12.f), White());
			if (bHasCompare && I < 4 && !FMath::IsNearlyZero(Nums[I].Delta, 0.4f))
			{
				const float VX = At.X + AshfallDraw::Measure(Nums[I].Value, Big).X + 4.f;
				AshfallDraw::Text(C, Signed(Nums[I].Delta), Tiny, FVector2f(VX, At.Y + 17.f), Nums[I].Delta > 0.f ? Mint() : AmberText());
			}
		}
		Y += 80.f;

		const FAshfallWeaponStats MaxS = FAshfallWeaponStats::DefaultMax();
		AshfallDraw::Text(C, TEXT("RECOIL"), Tiny, FVector2f(StatX, Y), WhiteDim());
		Meter(C, FVector2f(StatX + 76.f, Y + 5.f), FVector2f(RightW - 102.f, 5.f), MaxS.Recoil > 0.f ? St.Recoil / MaxS.Recoil : 0.f, 0.75f);
		Y += 16.f;

		if (L)
		{
			const float Cond = L->HasCondition() ? L->Durability() / FMath::Max(1.f, L->MaxDurability()) : 1.f;
			AshfallDraw::Text(C, TEXT("COND"), Tiny, FVector2f(StatX, Y), WhiteDim());
			AshfallDraw::Rect(C, FVector2f(StatX + 76.f, Y + 5.f), FVector2f(RightW - 150.f, 5.f), WithAlpha(CyanFaint(), 0.7f));
			AshfallDraw::Rect(C, FVector2f(StatX + 76.f, Y + 5.f), FVector2f((RightW - 150.f) * Cond, 5.f), Cond < 0.4f ? Amber() : Mint());
			const FString CondStr = L->Jammed() ? FString(TEXT("JAMMED")) : FString::Printf(TEXT("%.0f%%"), Cond * 100.f);
			AshfallDraw::Text(C, CondStr, Tiny, FVector2f(StatRight - AshfallDraw::Measure(CondStr, Tiny).X, Y), Cond < 0.4f ? AmberText() : White());
			Y += 16.f;

			if (FAshfallBermsBallistics::UsesBallisticAmmo(L->WeaponId()))
			{
				const UAshfallPlayerCombat* Combat = UAshfallPlayerCombat::Find(GetWorld());
				EAshfallRifleAmmo AmmoKind = Combat ? Combat->ActiveAmmo() : EAshfallRifleAmmo::Standard;
				bool bStock = false;
				AmmoKind = FAshfallBermsBallistics::ResolveActiveAmmo(AmmoKind, [Core](FName Id) { return Core->Shop().Quantity(Id); }, bStock);
				const int32 Rounds = Combat && Combat->ActiveWeaponUsesAmmo() ? Combat->ActiveAmmoCount() : Core->Shop().Quantity(FAshfallBermsBallistics::ItemIdFor(AmmoKind));
				AshfallDraw::Text(C, TEXT("AMMO"), Tiny, FVector2f(StatX, Y), WhiteDim());
				AshfallDraw::Text(C, FString::Printf(TEXT("%s · %d RDS"), *FAshfallBermsBallistics::ShortLabel(AmmoKind).ToUpper(), FMath::Max(0, Rounds)),
					Tiny, FVector2f(StatX + 76.f, Y), Rounds > 0 ? Cyan() : AmberText());
			}
		}

		if (bEquippedWeapon && L && L->Slots().Num() > 0)
		{
			AshfallDraw::Text(C, FString::Printf(TEXT("MOD SLOTS (%d)"), L->Slots().Num()), Tiny, FVector2f(StatX, SocketsTop - 14.f), Cyan());
		}
	}
	else if (Eq && Ch)
	{
		const bool bEquippedHere = !EffSlot.IsEmpty() && Ch->Equipped(EffSlot) == Item;
		FString CmpSlot;
		FName OldItem = NAME_None;
		if (!bEquippedHere)
		{
			CmpSlot = (!ActiveSlot.IsEmpty() && Ch->Accepts(Item, ActiveSlot)) ? ActiveSlot : EquipSlotFor(Item);
			if (!CmpSlot.IsEmpty())
			{
				OldItem = Ch->Equipped(CmpSlot);
			}
		}
		const FAshfallCharacterEquipment* OldEq = !OldItem.IsNone() && OldItem != Item ? Ch->Equipment(OldItem) : nullptr;

		if (!bEquippedHere && !CmpSlot.IsEmpty())
		{
			const FAshfallItemSpec* OldSpec = Pack.Spec(OldItem);
			const FString CmpTitle = OldSpec ? FString::Printf(TEXT("VS %s: %s"), *SlotLabel(Ch->Data(), CmpSlot).ToUpper(), *OldSpec->Name)
				: FString::Printf(TEXT("SLOT %s  ·  CURRENTLY EMPTY"), *SlotLabel(Ch->Data(), CmpSlot).ToUpper());
			AshfallDraw::Text(C, AshfallDraw::Ellipsize(CmpTitle, Tiny, RightW - 24.f), Tiny, FVector2f(StatX, Y), Cyan());
			Y += 16.f;
		}
		else
		{
			AshfallDraw::Text(C, TEXT("STATISTICS"), Small, FVector2f(StatX, Y), Cyan());
			Y += 16.f;
		}

		// Stat modifiers with live delta vs equipped piece.
		for (int32 I = 0; I < Eq->Modifiers.Num() && Y < SocketsTop - 36.f; ++I)
		{
			const FAshfallCharacterModifier& M = Eq->Modifiers[I];
			const FString StatName = Ch->Data().Label(M.Stat);
			const FString ValText = ModifierValueText(M);
			FString DeltaText;
			FLinearColor DeltaCol = Mint();
			if (!bEquippedHere && !CmpSlot.IsEmpty())
			{
				float OldFlat = 0.f;
				if (OldEq)
				{
					for (const FAshfallCharacterModifier& OM : OldEq->Modifiers)
					{
						if (OM.Stat == M.Stat) OldFlat += OM.Flat;
					}
				}
				const float Diff = M.Flat - OldFlat;
				if (!FMath::IsNearlyZero(Diff, 0.01f))
				{
					DeltaText = FString::Printf(TEXT(" (%s)"), *Signed(Diff));
					DeltaCol = Diff > 0.f ? Mint() : AmberText();
				}
			}
			AshfallDraw::Text(C, AshfallDraw::Ellipsize(StatName, Lab, 150.f), Lab, FVector2f(StatX, Y), WhiteDim());
			const FString Combined = ValText + DeltaText;
			const float CW = AshfallDraw::Measure(Combined, Val).X;
			AshfallDraw::Text(C, ValText, Val, FVector2f(StatRight - CW, Y), Mint());
			if (!DeltaText.IsEmpty())
			{
				AshfallDraw::Text(C, DeltaText, Val, FVector2f(StatRight - AshfallDraw::Measure(DeltaText, Val).X, Y), DeltaCol);
			}
			Y += 17.f;
		}

		if (Eq->Modifiers.Num() == 0)
		{
			AshfallDraw::Text(C, TEXT("No direct stat modifiers."), Lab, FVector2f(StatX, Y), WhiteDim());
			Y += 17.f;
		}

		for (const FAshfallCharacterCarryMount& M : Eq->CarryMounts)
		{
			if (Y >= SocketsTop - 20.f) break;
			AshfallDraw::Text(C, FString::Printf(TEXT("Carries %d × %s"), M.Count, *FAshfallCarryMounts::Name(M.Type)), Lab, FVector2f(StatX, Y), White());
			Y += 17.f;
		}

		if (Eq->MovementPenalty > 0.f && Y < SocketsTop - 20.f)
		{
			AshfallDraw::Text(C, FString::Printf(TEXT("Move penalty  -%.0f%%"), Eq->MovementPenalty * 100.f), Lab, FVector2f(StatX, Y), AmberText());
			Y += 17.f;
		}

		// Requirements (met in Mint, unmet in Amber).
		for (const FAshfallCharacterRequirement& Req : Eq->Requirements)
		{
			if (Y >= SocketsTop - 16.f) break;
			const float Cur = Ch->Stat(Req.Stat);
			const bool bMet = Cur + 0.001f >= Req.Minimum;
			const FString RStr = bMet
				? FString::Printf(TEXT("Req %s %.0f  ·  MET"), *Ch->Data().Label(Req.Stat), Req.Minimum)
				: FString::Printf(TEXT("Req %s %.0f  (You %.0f)"), *Ch->Data().Label(Req.Stat), Req.Minimum, Cur);
			AshfallDraw::Text(C, AshfallDraw::Ellipsize(RStr, Tiny, RightW - 24.f), Tiny, FVector2f(StatX, Y + 1.f), bMet ? Mint() : AmberText());
			Y += 15.f;
		}

		if (bEquippedHere)
		{
			FString Why;
			if (!Ch->IsOperating(EffSlot, Why) && !Why.IsEmpty() && Y < SocketsTop - 16.f)
			{
				AshfallDraw::Icon(C, TEXT("lock"), FVector2f(StatX, Y), FVector2f(13.f, 13.f), AmberText());
				AshfallDraw::Text(C, AshfallDraw::Ellipsize(Why, Tiny, RightW - 42.f), Tiny, FVector2f(StatX + 17.f, Y), AmberText());
			}
			const TArray<FAshfallCharacterModificationSocket> Sockets = Ch->ModificationSockets(EffSlot);
			if (Sockets.Num() > 0)
			{
				const FString SocCap = IsImplantSlot(EffSlot) ? FString::Printf(TEXT("AUGMENTATIONS (%d)"), Sockets.Num()) : FString::Printf(TEXT("SOCKETS (%d)"), Sockets.Num());
				AshfallDraw::Text(C, SocCap, Tiny, FVector2f(StatX, SocketsTop - 14.f), Cyan());
			}
		}
	}
	else if (CharMod && Ch)
	{
		AshfallDraw::Text(C, TEXT("MODIFICATION / AUGMENTATION"), Small, FVector2f(StatX, Y), Cyan());
		Y += 17.f;
		if (CharMod->Slots.Num() > 0)
		{
			TArray<FString> Labels;
			for (const FString& Sl : CharMod->Slots) Labels.Add(SlotLabel(Ch->Data(), Sl));
			AshfallDraw::Text(C, AshfallDraw::Ellipsize(TEXT("Fits: ") + FString::Join(Labels, TEXT(", ")), Lab, RightW - 24.f), Lab, FVector2f(StatX, Y), White());
			Y += 17.f;
		}
		for (int32 I = 0; I < CharMod->Modifiers.Num() && Y < DescTop - 22.f; ++I)
		{
			const FAshfallCharacterModifier& M = CharMod->Modifiers[I];
			AshfallDraw::Text(C, Ch->Data().Label(M.Stat), Lab, FVector2f(StatX, Y), WhiteDim());
			const FString MV = ModifierValueText(M);
			AshfallDraw::Text(C, MV, Val, FVector2f(StatRight - AshfallDraw::Measure(MV, Val).X, Y), Mint());
			Y += 17.f;
		}
		for (const FAshfallCharacterCarryMount& M : CharMod->CarryMounts)
		{
			if (Y >= DescTop - 22.f) break;
			AshfallDraw::Text(C, FString::Printf(TEXT("Adds %d × %s"), M.Count, *FAshfallCarryMounts::Name(M.Type)), Lab, FVector2f(StatX, Y), White());
			Y += 17.f;
		}
		for (const FAshfallCharacterRequirement& Req : CharMod->Requirements)
		{
			if (Y >= DescTop - 18.f) break;
			const bool bMet = Ch->Stat(Req.Stat) + 0.001f >= Req.Minimum;
			AshfallDraw::Text(C, FString::Printf(TEXT("Req %s %.0f"), *Ch->Data().Label(Req.Stat), Req.Minimum), Tiny, FVector2f(StatX, Y), bMet ? Mint() : AmberText());
			Y += 15.f;
		}
	}
	else if (WeaponMod)
	{
		AshfallDraw::Text(C, FString::Printf(TEXT("WEAPON MOD  ·  %s"), *WeaponMod->Slot.ToUpper()), Small, FVector2f(StatX, Y), Cyan());
		Y += 17.f;
		for (int32 I = 0; I < WeaponMod->Effects.Num() && Y < DescTop - 22.f; ++I)
		{
			const FAshfallCraftEffect& Ef = WeaponMod->Effects[I];
			const bool bPct = Ef.Op.Equals(TEXT("percent"), ESearchCase::IgnoreCase);
			const FString EV = Signed(Ef.Value, bPct ? TEXT("%") : FString());
			AshfallDraw::Text(C, Ef.Stat, Lab, FVector2f(StatX, Y), WhiteDim());
			AshfallDraw::Text(C, EV, Val, FVector2f(StatRight - AshfallDraw::Measure(EV, Val).X, Y), Mint());
			Y += 17.f;
		}
		if (Ch)
		{
			for (const FAshfallCraftRequirement& Req : WeaponMod->Requirements)
			{
				if (Y >= DescTop - 18.f) break;
				const bool bMet = Ch->Stat(Req.Stat) + 0.001f >= Req.Minimum;
				AshfallDraw::Text(C, FString::Printf(TEXT("Req %s %.0f"), *Ch->Data().Label(Req.Stat), Req.Minimum), Tiny, FVector2f(StatX, Y), bMet ? Mint() : AmberText());
				Y += 15.f;
			}
		}
	}
	else if (Consumable)
	{
		AshfallDraw::Text(C, TEXT("CONSUMABLE EFFECTS"), Small, FVector2f(StatX, Y), Cyan());
		Y += 17.f;
		auto AddRestore = [&](const TCHAR* Name, float Amount, const TCHAR* Unit = TEXT(""))
		{
			if (Amount <= 0.f || Y >= DescTop - 18.f) return;
			const FString V = FString::Printf(TEXT("+%.0f%s"), Amount, Unit);
			AshfallDraw::Text(C, Name, Lab, FVector2f(StatX, Y), WhiteDim());
			AshfallDraw::Text(C, V, Val, FVector2f(StatRight - AshfallDraw::Measure(V, Val).X, Y), Mint());
			Y += 17.f;
		};
		AddRestore(TEXT("Vitality"), Consumable->RestoreHealth);
		AddRestore(TEXT("Hydration"), Consumable->RestoreWater, TEXT("%"));
		AddRestore(TEXT("Nutrition"), Consumable->RestoreFood, TEXT("%"));
		AddRestore(TEXT("Nano"), Consumable->RestoreNano);
		if (Consumable->OverclockSeconds > 0.f && Y < DescTop - 18.f)
		{
			const FString V = FString::Printf(TEXT("+%.0f%% / %.0fs"), Consumable->OverclockRegen * 100.f, Consumable->OverclockSeconds);
			AshfallDraw::Text(C, TEXT("Overclock"), Lab, FVector2f(StatX, Y), WhiteDim());
			AshfallDraw::Text(C, V, Val, FVector2f(StatRight - AshfallDraw::Measure(V, Val).X, Y), CyanBright());
		}
	}
	else
	{
		AshfallDraw::Text(C, TEXT("ITEM DETAILS"), Small, FVector2f(StatX, Y), Cyan());
		Y += 17.f;
		if (Ch && FAshfallCarryMounts::NeedsMount(&Ch->Data(), Item))
		{
			AshfallDraw::Text(C, TEXT("Carried in"), Lab, FVector2f(StatX, Y), WhiteDim());
			const FString Mnt = FAshfallCarryMounts::Needs(Ch->Data(), Item);
			AshfallDraw::Text(C, Mnt, Val, FVector2f(StatRight - AshfallDraw::Measure(Mnt, Val).X, Y), White());
			Y += 17.f;
		}
		AshfallDraw::Text(C, TEXT("Salvage / crafting resource."), Lab, FVector2f(StatX, Y), WhiteDim());
	}

	AshfallDraw::Rect(C, FVector2f(RightX + 10.f, DescTop - 4.f), FVector2f(RightW - 20.f, 1.f), WithAlpha(CyanDim(), 0.35f));
}

void UAshfallAnchorInventoryApp::PaintCell(AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& S, const FBox2f& R) const
{
	using namespace AshfallInventory;
	const FAshfallSessionCore* Core = this->Core();
	if (!Core)
	{
		return;
	}
	const FAshfallShopModel& Pack = Core->Shop();
	const FAshfallCharacterModel* Ch = Core->Character();
	if (Cell.Id.StartsWith(TEXT("inv-empty")))
	{
		AshfallDraw::CutFrame(C, R.Min, R.GetSize(), FVector4f(5.f, 0.f, 5.f, 0.f), WithAlpha(Backing(), 0.35f), WithAlpha(CyanDim(), 0.25f), 1.f);
		C.Layer += 1;
		return;
	}
	const FName Item = ItemOf(Cell.Id);
	const FAshfallItemSpec* Spec = Pack.Spec(Item);
	if (Cell.Id.StartsWith(InvPrefix))
	{
		const int32 OnBar = Core->Quickbar() ? Core->Quickbar()->SlotOf(Item) : 0;
		const bool bLocked = Core->Locks().IsLocked(Item);
		const bool bCompat = CompatibleItems.Contains(Item);
		if (bListView)
		{
			AshfallDraw::CutFrame(C, R.Min, R.GetSize(), FVector4f(4.f, 0.f, 4.f, 0.f), S.bSelected ? WithAlpha(CyanFaint(), 0.55f) : BgCell(),
				S.bFocused ? White() : (S.bSelected ? Cyan() : (bCompat ? Mint() : WithAlpha(CyanDim(), S.bHovered ? 0.9f : 0.4f))), S.bFocused ? 2.f : 1.f);
			C.Layer += 1;
			if (Spec)
			{
				const float MidY = (R.Min.Y + R.Max.Y) * 0.5f;
				if (UTexture2D* Pic = ItemPicture(Spec))
				{
					AshfallDraw::Texture(C, Pic, FVector2f(R.Min.X + 6.f, MidY - 10.f), FVector2f(20.f, 20.f), FLinearColor::White);
				}
				else
				{
					AshfallDraw::Icon(C, R::KindIcon(*Spec), FVector2f(R.Min.X + 8.f, MidY - 8.f), FVector2f(16.f, 16.f), Cyan());
				}
				AshfallDraw::Text(C, Spec->Name, FontPx(EFace::TextMedium, 12.f, 0.f, false), FVector2f(R.Min.X + 32.f, MidY - 8.f), RarityColour(Spec->Rarity));
				if (OnBar)
				{
					AshfallDraw::KeyCap(C, FAshfallHotbarModel::Key(OnBar), FVector2f(R.Max.X - 140.f, MidY - 8.f), 16.f, CyanDim(), White(), 10.f);
				}
				if (bLocked)
				{
					AshfallDraw::Icon(C, TEXT("lock"), FVector2f(R.Max.X - 114.f, MidY - 6.f), FVector2f(12.f, 12.f), AmberText());
				}
				const FString Meta = FString::Printf(TEXT("%.1f kg  ×%d"), Spec->WeightKg * Pack.Quantity(Item), Pack.Quantity(Item));
				const FSlateFontInfo NF = FontPx(EFace::NumSemiBold, 12.f, 0.f, false);
				AshfallDraw::Text(C, Meta, NF, FVector2f(R.Max.X - 10.f - AshfallDraw::Measure(Meta, NF).X, MidY - 8.f), WhiteDim());
			}
		}
		else
		{
			ItemBox(C, R, Spec, TEXT("misc"), Pack.Quantity(Item), S.bSelected, S.bFocused, S.bHovered, S.bDropOk, S.bDropRefused, bLocked,
				OnBar ? FAshfallHotbarModel::Key(OnBar) : FString());
			if (bCompat && !S.bSelected && !S.bFocused)
			{
				AshfallDraw::Diamond(C, FVector2f(R.Min.X + 8.f, R.Max.Y - 8.f), 4.f, Mint(), true);
			}
		}
		if (S.bDragSource)
		{
			AshfallDraw::Rect(C, R.Min, R.GetSize(), WithAlpha(Backing(), 0.5f));
		}
		return;
	}
	if (const int32 SlotNo = StripSlotOf(Cell.Id))
	{
		const bool bWeapon = FAshfallHotbarModel::IsWeaponSlot(SlotNo);
		const FString ProgId = (!bWeapon && Core->Quickbar()) ? Core->Quickbar()->Program(SlotNo) : FString();
		if (!Spec && !ProgId.IsEmpty())
		{
			const FAshfallLatticeModel* Dev = Core->Device();
			const bool bOnline = Dev && Dev->Online(ProgId);
			const FString IconName = (ProgId == TEXT("nano_aegis") ? TEXT("shield") : ProgId == TEXT("nano_mend") ? TEXT("regen") : (ProgId == TEXT("nano_snare") || ProgId == TEXT("nano_hijack")) ? TEXT("threat") : ProgId == TEXT("emp_pulse") ? TEXT("energy") : ProgId == TEXT("recon_drone") ? TEXT("scan") : TEXT("diagnostics"));
			FLinearColor Outline = S.bSelected ? CyanBright() : (bOnline ? WithAlpha(Mint(), 0.75f) : AmberDim());
			float LineW = S.bSelected ? 1.5f : 1.f;
			if (S.bDropOk) { Outline = Mint(); LineW = 2.f; }
			if (S.bDropRefused) { Outline = Red(); LineW = 2.f; }
			if (S.bFocused) { Outline = White(); LineW = 2.f; }
			AshfallDraw::CutFrame(C, R.Min, R.GetSize(), FVector4f(4.f, 0.f, 4.f, 0.f), S.bHovered ? WithAlpha(CyanFaint(), 0.45f) : BgCell(), Outline, LineW);
			C.Layer += 1;
			const FVector2f Sz = R.GetSize();
			AshfallDraw::Icon(C, IconName, R.Min + (Sz - FVector2f(18.f, 18.f)) * 0.5f, FVector2f(18.f, 18.f), bOnline ? CyanBright() : Amber());
			const FSlateFontInfo K = FontPx(EFace::NumSemiBold, 11.f, 0.f, false);
			AshfallDraw::Text(C, FAshfallHotbarModel::Key(SlotNo), K, R.Min + FVector2f(5.f, 2.f), bOnline ? Mint() : Amber());
			return;
		}
		const bool bReady = bWeapon ? true : !Core->Quickbar()->Occupied(SlotNo) || const_cast<FAshfallSessionCore*>(Core)->Carry().HotbarReady(SlotNo);
		ItemBox(C, R, Spec, bWeapon ? (SlotNo == 1 ? TEXT("primary") : TEXT("secondary")) : FString(), bWeapon ? 0 : Pack.Quantity(Item),
			S.bSelected, S.bFocused, S.bHovered, S.bDropOk, S.bDropRefused);
		const FSlateFontInfo K = FontPx(EFace::NumSemiBold, 11.f, 0.f, false);
		AshfallDraw::Text(C, FAshfallHotbarModel::Key(SlotNo), K, R.Min + FVector2f(5.f, 2.f), !bReady ? Amber() : (Spec ? WhiteDim() : Grey()));
		return;
	}
	if (const int32 SockIdx = SocketIndexOf(Cell.Id); SockIdx >= 0 && Ch)
	{
		const FSlateFontInfo Tiny = FontPx(EFace::CapsMedium, 10.f, 0.2f, false);
		const FVector2f Sz = R.GetSize();
		FLinearColor Outline = S.bSelected ? Cyan() : WithAlpha(CyanDim(), 0.6f);
		float Width = S.bSelected ? 1.5f : 1.f;
		if (S.bDropOk) { Outline = Mint(); Width = 2.f; }
		if (S.bFocused) { Outline = White(); Width = 2.5f; }
		AshfallDraw::CutFrame(C, R.Min, Sz, FVector4f(4.f, 0.f, 4.f, 0.f), S.bSelected ? WithAlpha(CyanFaint(), 0.55f) : BgCell(), Outline, Width);
		C.Layer += 1;
		const TArray<FAshfallCharacterModificationSocket> Sk = Ch->ModificationSockets(ActiveSlot);
		const FString Cap = (Sk.IsValidIndex(SockIdx) && !Sk[SockIdx].Label.IsEmpty())
			? Sk[SockIdx].Label.ToUpper()
			: (IsImplantSlot(ActiveSlot) ? FString::Printf(TEXT("AUG %d"), SockIdx + 1) : FString::Printf(TEXT("SOCKET %d"), SockIdx + 1));
		AshfallDraw::Text(C, AshfallDraw::Ellipsize(Cap, Tiny, Sz.X - 8.f), Tiny, R.Min + FVector2f(4.f, 2.f), Cyan());
		const FBox2f IconBox(R.Min + FVector2f((Sz.X - 22.f) * 0.5f, 15.f), R.Min + FVector2f((Sz.X + 22.f) * 0.5f, 37.f));
		if (UTexture2D* Tex = ItemPicture(Spec))
		{
			AshfallDraw::Texture(C, Tex, IconBox.Min, IconBox.GetSize(), FLinearColor::White);
		}
		else
		{
			AshfallDraw::Icon(C, TEXT("module"), IconBox.Min + FVector2f(2.f, 2.f), FVector2f(18.f, 18.f), Spec ? CyanBright() : WithAlpha(CyanDim(), 0.65f));
		}
		const FString Val = AshfallDraw::Ellipsize(Spec ? Spec->Name : FString(TEXT("Empty")), Tiny, Sz.X - 8.f);
		AshfallDraw::Text(C, Val, Tiny, FVector2f(R.Min.X + 4.f, R.Max.Y - 13.f), Spec ? White() : Grey());
		return;
	}
	if (const FString ModSlot = ModSlotOf(Cell.Id); !ModSlot.IsEmpty())
	{
		const FSlateFontInfo Tiny = FontPx(EFace::CapsMedium, 10.f, 0.2f, false);
		const FVector2f Sz = R.GetSize();
		FLinearColor Outline = S.bSelected ? Cyan() : WithAlpha(CyanDim(), 0.6f);
		float Width = S.bSelected ? 1.5f : 1.f;
		if (S.bDropOk) { Outline = Mint(); Width = 2.f; }
		if (S.bFocused) { Outline = White(); Width = 2.5f; }
		AshfallDraw::CutFrame(C, R.Min, Sz, FVector4f(4.f, 0.f, 4.f, 0.f), S.bSelected ? WithAlpha(CyanFaint(), 0.55f) : BgCell(), Outline, Width);
		C.Layer += 1;
		AshfallDraw::Text(C, AshfallDraw::Ellipsize(ModSlot.ToUpper(), Tiny, Sz.X - 8.f), Tiny, R.Min + FVector2f(4.f, 2.f), Cyan());
		const FBox2f IconBox(R.Min + FVector2f((Sz.X - 22.f) * 0.5f, 15.f), R.Min + FVector2f((Sz.X + 22.f) * 0.5f, 37.f));
		if (UTexture2D* Tex = ItemPicture(Spec))
		{
			AshfallDraw::Texture(C, Tex, IconBox.Min, IconBox.GetSize(), FLinearColor::White);
		}
		else
		{
			AshfallDraw::Icon(C, TEXT("module"), IconBox.Min + FVector2f(2.f, 2.f), FVector2f(18.f, 18.f), Spec ? CyanBright() : WithAlpha(CyanDim(), 0.65f));
		}
		const FString Val = AshfallDraw::Ellipsize(Spec ? Spec->Name : FString(TEXT("Empty")), Tiny, Sz.X - 8.f);
		AshfallDraw::Text(C, Val, Tiny, FVector2f(R.Min.X + 4.f, R.Max.Y - 13.f), Spec ? White() : Grey());
		return;
	}

	const FString StageSlot = StageSlotOf(Cell.Id);
	ItemBox(C, R, Spec, SlotGlyph(StageSlot), 0, S.bSelected || ActiveSlot == StageSlot, S.bFocused, S.bHovered, S.bDropOk, S.bDropRefused);
	if (Ch && Spec)
	{
		const TArray<FAshfallCharacterModificationSocket> Sockets = Ch->ModificationSockets(StageSlot);
		for (int32 I = 0; I < Sockets.Num(); ++I)
		{
			const bool bFilled = !Ch->InstalledModification(StageSlot, I).IsNone();
			AshfallDraw::Rect(C, FVector2f(R.Min.X + 4.f + I * 9.f, R.Max.Y - 6.f), FVector2f(7.f, 3.f), bFilled ? Amber() : WithAlpha(AmberDim(), 0.6f));
		}
		const FAshfallCharacterSlot* Def = Ch->Data().Slots.FindByPredicate([&StageSlot](const FAshfallCharacterSlot& X) { return X.Id == StageSlot; });
		if (Def && !Def->CoreEquipment.IsNone() && Def->CoreEquipment == Item)
		{
			const FSlateFontInfo Tiny = FontPx(EFace::CapsMedium, 9.f, 0.2f, false);
			AshfallDraw::Text(C, TEXT("CORE"), Tiny, FVector2f(R.Min.X + 4.f, R.Min.Y + 2.f), AmberText());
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
	if (StageTab == EAshfallInventoryStageTab::Equipment)
	{
		Out.Add(Hint({ TEXT("Q"), TEXT("E") }, TEXT("Rotate")));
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
	Out->SetStringField(TEXT("stageTab"), StageTab == EAshfallInventoryStageTab::Implants ? TEXT("implants") : TEXT("equipment"));
	Out->SetStringField(TEXT("selected"), SelectedCell);
	Out->SetStringField(TEXT("selectedItem"), ItemOf(SelectedCell).ToString());
	Out->SetStringField(TEXT("slot"), ActiveSlot);
	Out->SetNumberField(TEXT("socket"), ActiveSocket);
	Out->SetNumberField(TEXT("equips"), Equips);
	Out->SetStringField(TEXT("focusedCell"), Cells && Cells->GetSlate().IsValid() ? Cells->GetSlate()->GetFocusedCell() : FString());
	Out->SetStringField(TEXT("filter"), Filter);
	Out->SetStringField(TEXT("sort"), R::SortLabel(Sort));
	Out->SetNumberField(TEXT("gridItems"), GridItems.Num());
	Out->SetNumberField(TEXT("capacity"), Capacity);
	Out->SetNumberField(TEXT("drops"), Drops);
	Out->SetNumberField(TEXT("refusedDrops"), RefusedDrops);
	Out->SetBoolField(TEXT("dragging"), Cells && Cells->GetSlate().IsValid() && Cells->GetSlate()->IsDragging());
	Out->SetNumberField(TEXT("scroll"), Cells && Cells->GetSlate().IsValid() ? Cells->GetSlate()->ScrollY : 0.f);

	const AAshfallAnchorPreviewActor* Preview = PreviewStudio.Get();
	const bool bEquipTab = StageTab == EAshfallInventoryStageTab::Equipment;
	Out->SetBoolField(TEXT("preview3dActive"), bEquipTab && Preview != nullptr && Preview->IsPreviewActive());
	Out->SetBoolField(TEXT("preview3dReady"), bEquipTab && Preview != nullptr && Preview->IsReady());
	Out->SetNumberField(TEXT("previewYawDeg"), Preview ? Preview->GetYawDeg() : 0.f);
	Out->SetStringField(TEXT("previewEquipmentSig"), Preview ? Preview->GetEquipmentSignature() : FString());
	Out->SetNumberField(TEXT("previewEquippedMeshes"), Preview ? Preview->GetEquippedVisualCount() : 0);
	Out->SetBoolField(TEXT("xrayLoaded"), XrayTexture() != nullptr);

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
		TSharedRef<FJsonObject> Implants = MakeShared<FJsonObject>();
		for (const FAshfallCharacterSlot& Sl : C->Character()->Data().Slots)
		{
			if (Sl.Section == TEXT("IMPLANTS"))
			{
				Implants->SetStringField(Sl.Id, C->Character()->Equipped(Sl.Id).ToString());
			}
			else
			{
				Worn->SetStringField(Sl.Id, C->Character()->Equipped(Sl.Id).ToString());
			}
		}
		Out->SetObjectField(TEXT("worn"), Worn);
		Out->SetObjectField(TEXT("implants"), Implants);

		TArray<TSharedPtr<FJsonValue>> MapArr;
		for (const FAshfallBodyBox& B : WornBoxes)
		{
			TSharedRef<FJsonObject> L = MakeShared<FJsonObject>();
			L->SetArrayField(TEXT("box"), { MakeShared<FJsonValueNumber>(B.Box.Min.X), MakeShared<FJsonValueNumber>(B.Box.Min.Y), MakeShared<FJsonValueNumber>(B.Box.Max.X), MakeShared<FJsonValueNumber>(B.Box.Max.Y) });
			L->SetArrayField(TEXT("dot"), { MakeShared<FJsonValueNumber>(B.Dot.X), MakeShared<FJsonValueNumber>(B.Dot.Y) });
			L->SetBoolField(TEXT("right"), B.bRight);
			MapArr.Add(MakeShared<FJsonValueObject>(L));
		}
		Out->SetArrayField(TEXT("map"), MapArr);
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
	if (Verb == TEXT("tab"))
	{
		FString Tab;
		if (!Args.IsValid() || !Args->TryGetStringField(TEXT("tab"), Tab))
		{
			OutError = TEXT("bad_args: {tab}");
			return true;
		}
		if (Tab.Equals(TEXT("implants"), ESearchCase::IgnoreCase))
		{
			SetStageTab(EAshfallInventoryStageTab::Implants);
			return true;
		}
		if (Tab.Equals(TEXT("equipment"), ESearchCase::IgnoreCase))
		{
			SetStageTab(EAshfallInventoryStageTab::Equipment);
			return true;
		}
		OutError = TEXT("bad_tab: equipment|implants");
		return true;
	}
	if (Verb == TEXT("rotate") && StageTab == EAshfallInventoryStageTab::Equipment)
	{
		if (AAshfallAnchorPreviewActor* Preview = EnsurePreview())
		{
			double Val = 0.0;
			if (Args.IsValid() && Args->TryGetNumberField(TEXT("yaw"), Val))
			{
				Preview->SetYaw(float(Val));
				return true;
			}
			if (Args.IsValid() && Args->TryGetNumberField(TEXT("delta"), Val))
			{
				Preview->AddYaw(float(Val));
				return true;
			}
		}
		OutError = TEXT("bad_args: {yaw|delta}");
		return true;
	}
	return false;
}
