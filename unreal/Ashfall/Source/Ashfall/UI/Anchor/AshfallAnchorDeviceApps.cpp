#include "UI/Anchor/AshfallAnchorDeviceApps.h"

#include "Blueprint/WidgetTree.h"
#include "Combat/AshfallCombatRules.h"
#include "Combat/AshfallDroid.h"
#include "Components/CanvasPanel.h"
#include "EngineUtils.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/EditableText.h"
#include "Components/ScrollBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Texture2D.h"
#include "Framework/Application/SlateApplication.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallHotbarModel.h"
#include "Game/AshfallLatticeModel.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallShopModel.h"
#include "Game/AshfallCraftingCatalog.h"
#include "Interact/AshfallInteractHooks.h"
#include "Styling/SlateTypes.h"
#include "ImageUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Player/AshfallCharacter.h"
#include "Player/AshfallPlayerController.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UI/Anchor/AshfallAnchorCells.h"
#include "UI/AshfallHudWidget.h"
#include "UI/AshfallUiSubsystem.h"
#include "UObject/StrongObjectPtr.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallAnchorDeviceApps)

using namespace AshfallStyle;
namespace R = AshfallAnchorRules;

namespace AshfallDevice
{
	constexpr float MapW = 462.f;   // the survey pane (Unity check-map: 455 of 838); the info column takes the rest

	FString UiData(const TCHAR* Sub) { return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/UI"), Sub); }

	FString StationLabel(const FString& StationId)
	{
		if (StationId == TEXT("station_field_fabricator")) return TEXT("Brann's workbench (Salvage)");
		if (StationId == TEXT("station_armour_bench")) return TEXT("Torr's armour bench (Repairs)");
		if (StationId == TEXT("station_fabrication_bench")) return TEXT("the fabrication bench");
		return StationId;
	}

	const TCHAR* GroupLabel(EAshfallRecipeGroup G)
	{
		switch (G)
		{
		case EAshfallRecipeGroup::Component: return TEXT("COMPONENTS");
		case EAshfallRecipeGroup::MarkI: return TEXT("MARK I");
		case EAshfallRecipeGroup::MarkII: return TEXT("MARK II");
		case EAshfallRecipeGroup::Weapon: return TEXT("WEAPONS");
		case EAshfallRecipeGroup::WeaponMod: return TEXT("WEAPON MODS");
		case EAshfallRecipeGroup::Armour: return TEXT("ARMOUR");
		case EAshfallRecipeGroup::Gear: return TEXT("GEAR");
		default: return TEXT("ARMOUR UPGRADES");
		}
	}

	UAshfallAnchorCells* MakeCells(UWidgetTree* Tree, UCanvasPanel* Canvas, float W, float H)
	{
		UAshfallAnchorCells* Cells = Tree->ConstructWidget<UAshfallAnchorCells>(UAshfallAnchorCells::StaticClass());
		UCanvasPanelSlot* S = Canvas->AddChildToCanvas(Cells);
		S->SetAutoSize(false);
		S->SetSize(FVector2D(W, H));
		Cells->Get().Desired = FVector2D(W, H);
		return Cells;
	}

	/** Word-wrapped drawn text; returns the height used (21 per line at 15 px). */
	float Wrap(AshfallDraw::FCtx& C, const FString& Text, const FSlateFontInfo& Font, FVector2f Pos, float Width, const FLinearColor& Col, float LineH = 21.f)
	{
		TArray<FString> Words;
		Text.ParseIntoArray(Words, TEXT(" "));
		FString Line;
		float Y = 0.f;
		for (const FString& Wd : Words)
		{
			const FString Try = Line.IsEmpty() ? Wd : Line + TEXT(" ") + Wd;
			if (!Line.IsEmpty() && AshfallDraw::Measure(Try, Font).X > Width)
			{
				AshfallDraw::Text(C, Line, Font, Pos + FVector2f(0.f, Y), Col);
				Y += LineH;
				Line = Wd;
			}
			else Line = Try;
		}
		if (!Line.IsEmpty()) { AshfallDraw::Text(C, Line, Font, Pos + FVector2f(0.f, Y), Col); Y += LineH; }
		return Y;
	}

	void RowFrame(AshfallDraw::FCtx& C, const FBox2f& R, const FAshfallCellState& S)
	{
		AshfallDraw::CutFrame(C, R.Min, R.GetSize(), FVector4f(4.f, 0.f, 4.f, 0.f), S.bSelected ? WithAlpha(CyanFaint(), 0.55f) : BgCell(),
			S.bFocused ? White() : (S.bSelected ? Cyan() : WithAlpha(CyanDim(), S.bHovered ? 0.9f : 0.4f)), S.bFocused ? 2.5f : (S.bSelected ? 1.5f : 1.f)); C.Layer += 1;
	}
}

// ================================================================ world map data

FAshfallWorldMap& FAshfallWorldMap::Get()
{
	static FAshfallWorldMap Map;
	if (!Map.bLoaded)
	{
		Map.Load(AshfallDevice::UiData(TEXT("Map/world_map.json")));
	}
	return Map;
}

bool FAshfallWorldMap::Load(const FString& JsonPath)
{
	FString Json;
	return FFileHelper::LoadFileToString(Json, *JsonPath) && LoadJson(Json);
}

bool FAshfallWorldMap::LoadJson(const FString& Json)
{
	TSharedPtr<FJsonObject> Root;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root.IsValid())
	{
		return false;
	}
	Places.Reset();
	Layers.Reset();
	Root->TryGetNumberField(TEXT("siteRadius"), SiteRadius);
	const TSharedPtr<FJsonObject>* HomeObj = nullptr;
	if (Root->TryGetObjectField(TEXT("home"), HomeObj)) Home = FVector2f(float((*HomeObj)->GetNumberField(TEXT("x"))), float((*HomeObj)->GetNumberField(TEXT("z"))));
	const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
	if (Root->TryGetArrayField(TEXT("places"), Arr))
	{
		for (const TSharedPtr<FJsonValue>& V : *Arr)
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			FPlace P;
			P.Id = O->GetStringField(TEXT("id"));
			P.Name = O->GetStringField(TEXT("name"));
			P.Kind = O->GetStringField(TEXT("kind"));
			P.X = (float)O->GetNumberField(TEXT("x"));
			P.Z = (float)O->GetNumberField(TEXT("z"));
			P.Radius = (float)O->GetNumberField(TEXT("radius"));
			Places.Add(P);
		}
	}
	if (Root->TryGetArrayField(TEXT("layers"), Arr))
	{
		for (const TSharedPtr<FJsonValue>& V : *Arr)
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			FLayer L;
			L.Id = O->GetStringField(TEXT("id"));
			L.File = O->GetStringField(TEXT("file"));
			L.XMin = (float)O->GetNumberField(TEXT("xMin"));
			L.ZMin = (float)O->GetNumberField(TEXT("zMin"));
			L.Width = (float)O->GetNumberField(TEXT("width"));
			L.Height = (float)O->GetNumberField(TEXT("height"));
			Layers.Add(L);
		}
	}
	bLoaded = Places.Num() > 0;
	return bLoaded;
}

TArray<FString> FAshfallWorldMap::Visit(FVector2f Player, bool bDepotAllowed)
{
	TArray<FString> Now;
	for (const FPlace& P : Places)
	{
		// The waystation is found by checking in (its story flag), not by walking past it.
		if (P.Radius <= 0.f || P.Kind == TEXT("Waystation") || Found.Contains(P.Id)) continue;
		if (P.Id == TEXT("site:machine_depot") && !bDepotAllowed) continue;
		if (FVector2f::Distance(Player, FVector2f(P.X, P.Z)) <= P.Radius)
		{
			Found.Add(P.Id);
			Now.Add(P.Id);
		}
	}
	return Now;
}

FVector2f FAshfallWorldMap::WaystationAt() const
{
	const FPlace* W = Places.FindByPredicate([this](const FPlace& P) { return P.Id == WaystationId; });
	return W ? FVector2f(W->X, W->Z) : Gate;
}

TSharedPtr<FJsonValue> FAshfallWorldMap::Capture() const
{
	TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	TArray<TSharedPtr<FJsonValue>> Ids;
	for (const FString& Id : Found) Ids.Add(MakeShared<FJsonValueString>(Id));
	O->SetArrayField(TEXT("discovered"), Ids);
	O->SetBoolField(TEXT("downed"), bDowned);
	O->SetNumberField(TEXT("downedX"), DownedAt.X);
	O->SetNumberField(TEXT("downedZ"), DownedAt.Y);
	return MakeShared<FJsonValueObject>(O);
}

void FAshfallWorldMap::Apply(const TSharedPtr<FJsonValue>& Value)
{
	Found.Reset();
	bDowned = false;
	const TSharedPtr<FJsonObject> O = Value.IsValid() ? Value->AsObject() : nullptr;
	if (!O.IsValid()) return;
	TArray<FString> Ids;
	O->TryGetStringArrayField(TEXT("discovered"), Ids);
	Found.Append(Ids);
	O->TryGetBoolField(TEXT("downed"), bDowned);
	double X = 0.0, Z = 0.0;
	O->TryGetNumberField(TEXT("downedX"), X);
	O->TryGetNumberField(TEXT("downedZ"), Z);
	DownedAt = FVector2f(float(X), float(Z));
}

UTexture2D* FAshfallWorldMap::LayerTexture(const FString& LayerId) const
{
	static TMap<FString, TStrongObjectPtr<UTexture2D>> Cache;
	if (const TStrongObjectPtr<UTexture2D>* Hit = Cache.Find(LayerId)) return Hit->Get();
	const FLayer* L = Layers.FindByPredicate([&LayerId](const FLayer& X) { return X.Id == LayerId; });
	UTexture2D* Tex = L ? FImageUtils::ImportFileAsTexture2D(AshfallDevice::UiData(*(TEXT("Map/") + L->File))) : nullptr;
	Cache.Add(LayerId, TStrongObjectPtr<UTexture2D>(Tex));
	return Tex;
}

// ================================================================ Craft

void UAshfallAnchorCraftApp::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
	WidgetTree->RootWidget = Canvas;
	TWeakObjectPtr<UAshfallAnchorCraftApp> Weak(this);
	Cells = AshfallDevice::MakeCells(WidgetTree, Canvas, BodyW, BodyH);
	SAshfallAnchorCells& S = Cells->Get();
	S.ScrollRect = FBox2f(FVector2f(0.f, 4.f), FVector2f(296.f, BodyH - 4.f));
	S.RowStep = 32.f;
	S.PaintBack = [Weak](AshfallDraw::FCtx& C, FVector2f Sz) { if (Weak.IsValid()) Weak->Paint(C, Sz); };
	S.PaintCell = [Weak](AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& St, const FBox2f& Rc) { if (Weak.IsValid()) Weak->PaintRow(C, Cell, St, Rc); };
	S.OnSelect = [Weak](const FString& Id) { if (Weak.IsValid()) { Weak->Selected = Id.Mid(7); Weak->Cells->Get().Selected = Id; Weak->Cue(EAshfallCue::AnchorInspect); Weak->UpdatePinButton(); } };
	S.OnFocusCell = [Weak](const FString& Id) { if (Weak.IsValid()) { Weak->Selected = Id.Mid(7); Weak->Cells->Get().Selected = Id; Weak->UpdatePinButton(); } };
	S.OnKey = [Weak](const FString&, const FKeyEvent& K) { if (K.GetKey() == EKeys::P && Weak.IsValid()) { Weak->TogglePin(); return true; } return false; };
	PinButton = Chip(TEXT("PIN"), [Weak]() { if (Weak.IsValid()) Weak->TogglePin(); }, TEXT("craft-pin"), 70.f);
	UCanvasPanelSlot* PS = Canvas->AddChildToCanvas(PinButton);
	PS->SetAutoSize(true);
	PS->SetAlignment(FVector2D(1.0, 0.0));
	PS->SetPosition(FVector2D(BodyW - 10.0, 8.0));
	NameForQa(Cells, TEXT("craft-list"));
}

void UAshfallAnchorCraftApp::UpdatePinButton()
{
	const FAshfallSessionCore* C = Core();
	const FAshfallCraftingModel* M = C ? C->Crafting() : nullptr;
	if (!PinButton || !M) return;
	const bool bPinned = M->PinnedRecipeId() == Selected && !Selected.IsEmpty();
	PinButton->SetLook(LookFor(EAshfallLook::StationChip, bPinned ? TEXT("UNPIN") : TEXT("PIN"), FontPx(EFace::CapsSemiBold, 13.f, 0.3f, false), FString(), FString()));
}

void UAshfallAnchorCraftApp::Refresh()
{
	const FAshfallSessionCore* C = Core();
	const FAshfallCraftingModel* M = C ? C->Crafting() : nullptr;
	if (!M || !Cells) return;
	SAshfallAnchorCells& S = Cells->Get();
	S.Cells.Reset();
	Order.Reset();
	float Y = 0.f;
	// Known schematics first in each group, then the sealed ones (Unity: the Schematics tab lists every recipe).
	for (int32 G = 0; G <= int32(EAshfallRecipeGroup::ArmourMod); ++G)
	{
		bool bHead = false;
		for (int32 Pass = 0; Pass < 2; ++Pass)
		{
			for (const FAshfallCraftRecipe& Rc : M->Data().Recipes)
			{
				if (int32(Rc.Group) != G || M->Knows(Rc.Id) != (Pass == 0)) continue;
				if (!bHead) { Y += 20.f; bHead = true; }
				FAshfallCell Cell;
				Cell.Id = TEXT("recipe-") + Rc.Id;
				Cell.Rect = FBox2f(FVector2f(0.f, Y), FVector2f(286.f, Y + 28.f));
				Cell.bScrolls = true;
				S.Cells.Add(Cell);
				Order.Add(Rc.Id);
				Y += 32.f;
			}
		}
	}
	S.ScrollContent = Y;
	S.ScrollY = R::ClampScroll(S.ScrollY, Y, S.ScrollRect.GetSize().Y);
	if (Selected.IsEmpty() || !Order.Contains(Selected)) Selected = !M->PinnedRecipeId().IsEmpty() ? M->PinnedRecipeId() : (Order.Num() ? Order[0] : FString());
	S.Selected = TEXT("recipe-") + Selected;
	UpdatePinButton();
}

void UAshfallAnchorCraftApp::TogglePin()
{
	FAshfallSessionCore* C = Core();
	FAshfallCraftingModel* M = C ? C->Crafting() : nullptr;
	if (!M || Selected.IsEmpty()) return;
	const bool bUnpin = M->PinnedRecipeId() == Selected;
	if (M->SetPinnedRecipe(bUnpin ? FString() : Selected))
	{
		C->MarkDirty();
		Cue(EAshfallCue::AnchorSelect);
		Say(bUnpin ? FString(TEXT("Pin cleared.")) : FString::Printf(TEXT("Pinned: %s. Its parts show on the HUD's mission line."), *M->Recipe(Selected)->Name));
		UpdatePinButton();
	}
	else
	{
		Cue(EAshfallCue::AnchorError);
		Say(TEXT("Only a known schematic can be pinned."), true);
	}
}

void UAshfallAnchorCraftApp::Paint(AshfallDraw::FCtx& C, FVector2f Size) const
{
	const FAshfallSessionCore* Ses = Core();
	const FAshfallCraftingModel* M = Ses ? Ses->Crafting() : nullptr;
	if (!M) return;
	Section(C, FVector2f(-4.f, -4.f), FVector2f(304.f, BodyH + 4.f));
	// Group headings in the list (scrolled with it).
	const SAshfallAnchorCells* S = Cells ? Cells->GetSlate().Get() : nullptr;
	const FSlateFontInfo Small = FontPx(EFace::CapsSemiBold, 13.f, 0.4f, false);
	if (S)
	{
		int32 Last = -1;
		for (int32 I = 0; I < Order.Num() && I < S->Cells.Num(); ++I)
		{
			const FAshfallCraftRecipe* Rc = M->Recipe(Order[I]);
			if (!Rc || int32(Rc->Group) == Last) continue;
			Last = int32(Rc->Group);
			const float Yh = S->ScrollRect.Min.Y + S->Cells[I].Rect.Min.Y - S->ScrollY - 18.f;
			if (Yh >= 0.f && Yh < BodyH - 14.f) AshfallDraw::Text(C, AshfallDevice::GroupLabel(Rc->Group), Small, FVector2f(6.f, Yh), Mint());
		}
	}
	// Detail.
	Section(C, FVector2f(308.f, -4.f), FVector2f(BodyW - 308.f, BodyH + 4.f));
	const FAshfallCraftRecipe* Rc = M->Recipe(Selected);
	if (!Rc) return;
	const FVector2f P(320.f, 6.f);
	const bool bKnown = M->Knows(Rc->Id);
	AshfallDraw::Text(C, Rc->Name, FontPx(EFace::TextSemiBold, 21.f, 0.f, false), P, bKnown ? White() : WhiteDim());
	const FString Where = Rc->Assembly.IsEmpty() ? FString::Printf(TEXT("Made at %s · %.0f s"), *AshfallDevice::StationLabel(Rc->StationId), Rc->CraftSeconds)
		: FString::Printf(TEXT("Built by hand at %s"), *AshfallDevice::StationLabel(Rc->StationId));
	const FSlateFontInfo Body = FontPx(EFace::TextRegular, 15.f, 0.f, false);
	const FSlateFontInfo Val = FontPx(EFace::NumSemiBold, 15.f, 0.f, false);
	AshfallDraw::Text(C, FString(AshfallDevice::GroupLabel(Rc->Group)) + TEXT("  ·  ") + Where.ToUpper(), FontPx(EFace::CapsMedium, 13.f, 0.3f, false), P + FVector2f(0.f, 28.f), Cyan());
	if (M->PinnedRecipeId() == Rc->Id)
	{
		AshfallDraw::Text(C, TEXT("PINNED"), Small, FVector2f(BodyW - 160.f, 12.f), AmberText());
	}
	float Y = P.Y + 56.f;
	if (!bKnown)
	{
		AshfallDraw::Icon(C, TEXT("lock"), FVector2f(P.X, Y), FVector2f(16.f, 16.f), AmberText());
		AshfallDraw::Text(C, TEXT("No schematic on file."), Body, FVector2f(P.X + 22.f, Y), AmberText());
		AshfallDevice::Wrap(C, Rc->LockedHint.IsEmpty() ? FString(TEXT("Someone in Ward knows this one.")) : Rc->LockedHint, Body, FVector2f(P.X, Y + 22.f), BodyW - P.X - 16.f, WhiteDim());
		return;
	}
	AshfallDraw::Text(C, TEXT("PARTS  (PACK FIRST, THEN THE LOCKER)"), Small, FVector2f(P.X, Y), Cyan());
	Y += 20.f;
	for (const FAshfallCraftIngredient& In : Rc->Inputs)
	{
		if (Y > BodyH - 86.f) break;
		const int32 Have = M->Available(In), FromLocker = M->FromReserve(In);
		const FAshfallItemSpec* Spec = In.Kind == TEXT("item") ? Ses->Shop().Spec(FName(*In.Id)) : nullptr;
		const FString Name = Spec ? Spec->Name : FString::Printf(TEXT("Any %s"), *In.Id.Replace(TEXT("_"), TEXT(" ")));
		if (UTexture2D* Tex = ItemPicture(Spec)) AshfallDraw::Texture(C, Tex, FVector2f(P.X, Y - 2.f), FVector2f(22.f, 22.f), FLinearColor::White);
		AshfallDraw::Text(C, AshfallDraw::Ellipsize(Name, Body, 250.f), Body, FVector2f(P.X + 28.f, Y), White());
		const FString HN = FString::Printf(TEXT("%d / %d%s"), Have, In.Quantity, FromLocker > 0 ? *FString::Printf(TEXT("  (%d in locker)"), FromLocker) : TEXT(""));
		AshfallDraw::Text(C, HN, Val, FVector2f(BodyW - 20.f - AshfallDraw::Measure(HN, Val).X, Y), Have >= In.Quantity ? Mint() : AmberText());
		Y += 24.f;
	}
	if (Rc->RequiredTools.Num() > 0 && Y < BodyH - 76.f)
	{
		Y += 4.f;
		AshfallDraw::Text(C, TEXT("TOOLS"), Small, FVector2f(P.X, Y), Cyan());
		Y += 20.f;
		for (const FString& Tool : Rc->RequiredTools)
		{
			if (Y > BodyH - 60.f) break;
			const FString State = M->ToolState(Tool, Rc->StationId);
			AshfallDraw::Text(C, Tool.Replace(TEXT("_"), TEXT(" ")), Body, FVector2f(P.X, Y), White());
			const FString St = State == TEXT("missing") ? FString(TEXT("missing")) : State == TEXT("bench") ? FString(TEXT("at the bench")) : FString(TEXT("carried"));
			AshfallDraw::Text(C, St, Body, FVector2f(BodyW - 20.f - AshfallDraw::Measure(St, Body).X, Y), State == TEXT("missing") ? AmberText() : Mint());
			Y += 22.f;
		}
	}
	FString Why;
	const bool bCan = M->CanCraft(Rc->Id, Rc->StationId, Why);
	const FString Unmet = M->UnmetRequirement(Rc);
	Y = FMath::Max(Y + 8.f, BodyH - 56.f);
	if (!Unmet.IsEmpty()) Y += AshfallDevice::Wrap(C, Unmet, Body, FVector2f(P.X, Y), BodyW - P.X - 16.f, AmberText());
	AshfallDevice::Wrap(C, bCan ? FString::Printf(TEXT("Ready to make at %s."), *AshfallDevice::StationLabel(Rc->StationId)) : Why, Body, FVector2f(P.X, Y), BodyW - P.X - 16.f, bCan ? Mint() : AmberText());
}

void UAshfallAnchorCraftApp::PaintRow(AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& S, const FBox2f& Rc) const
{
	const FAshfallSessionCore* Ses = Core();
	const FAshfallCraftingModel* M = Ses ? Ses->Crafting() : nullptr;
	const FAshfallCraftRecipe* Recipe = M ? M->Recipe(Cell.Id.Mid(7)) : nullptr;
	if (!Recipe) return;
	AshfallDevice::RowFrame(C, Rc, S);
	const bool bKnown = M->Knows(Recipe->Id);
	if (!bKnown) AshfallDraw::Icon(C, TEXT("lock"), Rc.Min + FVector2f(6.f, 6.f), FVector2f(15.f, 15.f), WithAlpha(AmberText(), 0.8f));
	const float LeftX = bKnown ? 8.f : 26.f;
	const float RightPad = M->PinnedRecipeId() == Recipe->Id ? 28.f : 8.f;
	const FSlateFontInfo RF = FontPx(EFace::TextMedium, 15.f, 0.f, false);
	AshfallDraw::Text(C, AshfallDraw::Ellipsize(Recipe->Name, RF, Rc.GetSize().X - LeftX - RightPad), RF, Rc.Min + FVector2f(LeftX, 5.f), bKnown ? White() : Grey());
	if (M->PinnedRecipeId() == Recipe->Id) AshfallDraw::Icon(C, TEXT("pin"), FVector2f(Rc.Max.X - 22.f, Rc.Min.Y + 6.f), FVector2f(15.f, 15.f), AmberText());
}

void UAshfallAnchorCraftApp::FocusContent() { if (Cells) { Cells->Focus(GetOwningPlayer()); Cells->Get().FocusCell(TEXT("recipe-") + Selected); } }

void UAshfallAnchorCraftApp::AppendHints(TArray<FAshfallAnchorHint>& Out) const
{
	Out.Add(Hint({ TEXT("↑"), TEXT("↓") }, TEXT("Move")));
	Out.Add(Hint({ TEXT("P") }, TEXT("Pin")));
}

void UAshfallAnchorCraftApp::AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const { if (Cells) Cells->AppendQa(const_cast<UAshfallAnchorCraftApp*>(this), FString(), Out); }

void UAshfallAnchorCraftApp::AppendStateQa(const TSharedRef<FJsonObject>& Out) const
{
	const FAshfallSessionCore* C = Core();
	const FAshfallCraftingModel* M = C ? C->Crafting() : nullptr;
	Out->SetStringField(TEXT("selected"), Selected);
	Out->SetStringField(TEXT("pinned"), M ? M->PinnedRecipeId() : FString());
	Out->SetNumberField(TEXT("recipes"), Order.Num());
	Out->SetNumberField(TEXT("known"), M ? M->KnownRecipes().Num() : 0);
	Out->SetBoolField(TEXT("selectedKnown"), M && M->Knows(Selected));
}

bool UAshfallAnchorCraftApp::HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError)
{
	if (Verb == TEXT("select"))
	{
		FString Id;
		if (Args.IsValid() && Args->TryGetStringField(TEXT("recipe"), Id)) { Selected = Id; Refresh(); return true; }
		OutError = TEXT("bad_args: {recipe}");
		return true;
	}
	return false;
}

// ================================================================ Map

void UAshfallAnchorMapApp::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
	WidgetTree->RootWidget = Canvas;
	TWeakObjectPtr<UAshfallAnchorMapApp> Weak(this);
	View = MakePaint(FVector2D(AshfallDevice::MapW, BodyH), [Weak](AshfallDraw::FCtx& C, FVector2f Sz) { if (Weak.IsValid()) Weak->Paint(C, Sz); });
	View->SetClipping(EWidgetClipping::ClipToBounds);
	UCanvasPanelSlot* S = Canvas->AddChildToCanvas(View);
	S->SetAutoSize(false);
	S->SetSize(FVector2D(AshfallDevice::MapW, BodyH));
	Side = MakePaint(FVector2D(BodyW - AshfallDevice::MapW - 10.f, BodyH), [Weak](AshfallDraw::FCtx& C, FVector2f Sz) { if (Weak.IsValid()) Weak->PaintSide(C, Sz); });
	Place(Canvas, Side, FVector2D(AshfallDevice::MapW + 10.f, 0.0), FVector2D(BodyW - AshfallDevice::MapW - 10.f, BodyH));
	NameForQa(View, TEXT("map-view"));
}

FVector2f UAshfallAnchorMapApp::ToView(FVector2f W) const
{
	return FVector2f(AshfallDevice::MapW * 0.5f + (W.X - Centre.X) * Scale, BodyH * 0.5f - (W.Y - Centre.Y) * Scale);
}

void UAshfallAnchorMapApp::Recentre() { Centre = Player; }

void UAshfallAnchorMapApp::TickApp(float Dt)
{
	if (const AAshfallPlayerController* PC = Cast<AAshfallPlayerController>(GetOwningPlayer()))
	{
		if (const AAshfallCharacter* Ch = PC->GetAshfallCharacter())
		{
			const FVector U = FAshfallUnitySpace::PositionToUnity(Ch->GetFeetLocation());
			Player = FVector2f(U.X, U.Z);
			PlayerYaw = FAshfallUnitySpace::YawToUnity(Ch->GetViewYaw());
		}
	}
	bHasTarget = false;
	if (const UAshfallUiSubsystem* Ui = UAshfallUiSubsystem::Get(this))
	{
		if (const UAshfallHudWidget* Hud = Ui->GetHud(); Hud && Hud->Model.bHasTarget)
		{
			const FVector U = FAshfallUnitySpace::PositionToUnity(Hud->Model.TargetUnreal);
			Target = FVector2f(U.X, U.Z);
			TargetLabel = Hud->Model.TargetLabel;
			bHasTarget = true;
		}
	}
}

void UAshfallAnchorMapApp::Refresh()
{
	TickApp(0.f);
	Recentre();
}

void UAshfallAnchorMapApp::Paint(AshfallDraw::FCtx& C, FVector2f Size) const
{
	const FAshfallWorldMap& Map = FAshfallWorldMap::Get();
	AshfallDraw::Rect(C, FVector2f::ZeroVector, Size, WithAlpha(Backing(), 0.9f));
	C.Layer += 1;
	// Survey layers (berms under city), north up; the PNG's top row is the north edge.
	for (const FAshfallWorldMap::FLayer& L : Map.Layers)
	{
		if (UTexture2D* Tex = Map.LayerTexture(L.Id))
		{
			const FVector2f A = ToView(FVector2f(L.XMin, L.ZMin + L.Height)), B = ToView(FVector2f(L.XMin + L.Width, L.ZMin));
			AshfallDraw::Texture(C, Tex, A, B - A, FLinearColor(0.85f, 0.95f, 1.f, 0.9f));
			C.Layer += 1;
		}
	}
	// Subtle holographic survey coordinate grid across the map viewport.
	for (int32 Gx = 1; Gx <= 5; ++Gx)
	{
		const float X = Size.X * float(Gx) / 6.f;
		AshfallDraw::Line(C, FVector2f(X, 0.f), FVector2f(X, Size.Y), WithAlpha(Cyan(), 0.06f), 1.f);
	}
	for (int32 Gy = 1; Gy <= 4; ++Gy)
	{
		const float Y = Size.Y * float(Gy) / 5.f;
		AshfallDraw::Line(C, FVector2f(0.f, Y), FVector2f(Size.X, Y), WithAlpha(Cyan(), 0.06f), 1.f);
	}
	const FAshfallSessionCore* Ses = Core();
	const FSlateFontInfo Lab = FontPx(EFace::CapsSemiBold, 12.f, 0.3f);
	int32 Count = 0;
	for (const FAshfallWorldMap::FPlace& P : Map.Places)
	{
		const bool bSite = P.Radius > 0.f;
		if (bSite && !Map.Found.Contains(P.Id)) continue;
		const FVector2f V = ToView(FVector2f(P.X, P.Z));
		if (V.X < -40.f || V.Y < -20.f || V.X > Size.X + 40.f || V.Y > Size.Y + 20.f) continue;
		++Count;
		if (bSite) AshfallDraw::Diamond(C, V, 10.f, P.Kind == TEXT("Waystation") ? Mint() : AmberText(), true);
		else AshfallDraw::Diamond(C, V, 7.f, CyanBright(), true);
		// Names only where they have room: found sites always, other places from 3 units a metre (Unity: zoom in).
		if (bSite || Scale >= 3.f) AshfallDraw::Text(C, P.Name.ToUpper(), Lab, V + FVector2f(8.f, -7.f), bSite ? AmberText() : White());
	}
	if (Ses && Ses->IsLeased())
	{
		const FVector2f V = ToView(Map.Home);
		AshfallDraw::Icon(C, TEXT("home"), V - FVector2f(9.f, 9.f), FVector2f(18.f, 18.f), Mint(), true);
		AshfallDraw::Text(C, TEXT("HOME"), Lab, V + FVector2f(11.f, -7.f), Mint());
	}
	// Respawn ring and the knock-down cross.
	{
		const FVector2f V = ToView(Map.RespawnAt());
		TArray<FVector2f> Ring;
		for (int32 I = 0; I <= 32; ++I) Ring.Add(V + FVector2f(FMath::Cos(2.f * PI * I / 32.f), FMath::Sin(2.f * PI * I / 32.f)) * 12.f);
		AshfallDraw::Lines(C, Ring, Mint(), 1.5f, false, true);
		AshfallDraw::Text(C, TEXT("RESPAWN"), Lab, V + FVector2f(14.f, 4.f), Mint());
	}
	if (Map.bDowned)
	{
		const FVector2f V = ToView(Map.DownedAt);
		AshfallDraw::Line(C, V - FVector2f(7.f, 7.f), V + FVector2f(7.f, 7.f), Red(), 2.f, true);
		AshfallDraw::Line(C, V + FVector2f(-7.f, 7.f), V + FVector2f(7.f, -7.f), Red(), 2.f, true);
	}
	if (bHasTarget)
	{
		const FVector2f V = ToView(Target);
		AshfallDraw::Diamond(C, V, 16.f, AmberText(), false, 2.f, true);
		AshfallDraw::Diamond(C, V, 6.f, AmberText(), true);
		AshfallDraw::Text(C, TargetLabel, Lab, V + FVector2f(12.f, 6.f), AmberText());
	}
	if (UWorld* W = GetWorld())
	{
		const FSlateFontInfo TagFont = FontPx(EFace::CapsMedium, 10.f, 0.2f);
		for (TActorIterator<AAshfallDroid> It(W); It; ++It)
		{
			const AAshfallDroid* Droid = *It;
			if (!Droid || !Droid->IsAliveDroid() || (!Droid->IsTagged() && !Droid->IsHacked())) continue;
			const FVector& PosU = Droid->GetUnityPos();
			const FVector2f V = ToView(FVector2f(PosU.X, PosU.Z));
			if (V.X < -16.f || V.Y < -16.f || V.X > Size.X + 16.f || V.Y > Size.Y + 16.f) continue;
			const FLinearColor Col = Droid->IsHacked() ? Mint() : (Droid->ThreatLevel >= 3 ? Red() : AmberText());
			AshfallDraw::FillPoly(C, { V + FVector2f(0.f, -6.5f), V + FVector2f(5.5f, 4.5f), V + FVector2f(-5.5f, 4.5f) }, Col);
			if (Scale >= 1.5f)
			{
				const FString TagTxt = Droid->IsHacked() ? FString(TEXT("ALLY")) : FString::Printf(TEXT("LV%d"), Droid->ThreatLevel);
				AshfallDraw::Text(C, TagTxt, TagFont, V + FVector2f(7.f, -5.f), Col);
			}
		}
	}
	FVector PackUnity = FVector::ZeroVector;
	if (FAshfallInteractHooks::PackLocationUnity(GetWorld(), PackUnity))
	{
		const FVector2f V = ToView(FVector2f(PackUnity.X, PackUnity.Z));
		AshfallDraw::Diamond(C, V, 11.f, CyanBright(), false, 2.f, true);
		AshfallDraw::Diamond(C, V, 5.f, CyanBright(), true);
		AshfallDraw::Text(C, TEXT("PACK"), Lab, V + FVector2f(10.f, -7.f), CyanBright());
	}
	// The player: an arrow along the view's heading + subtle radar pulse ring.
	{
		const FVector2f V = ToView(Player);
		const float RadarR = ReducedMotion() ? 14.f : (12.f + 10.f * FMath::Frac(float(FSlateApplication::Get().GetCurrentTime() * 0.55)));
		const float RadarA = ReducedMotion() ? 0.35f : (0.55f * (1.f - (RadarR - 12.f) / 10.f));
		TArray<FVector2f> PRing;
		for (int32 I = 0; I <= 24; ++I) PRing.Add(V + FVector2f(FMath::Cos(2.f * PI * I / 24.f), FMath::Sin(2.f * PI * I / 24.f)) * RadarR);
		AshfallDraw::Lines(C, PRing, WithAlpha(CyanBright(), RadarA), 1.1f);
		const float A = FMath::DegreesToRadians(PlayerYaw);
		const FVector2f F(FMath::Sin(A), -FMath::Cos(A)), Rt(-F.Y, F.X);
		AshfallDraw::FillPoly(C, { V + F * 11.f, V - F * 6.f + Rt * 7.f, V - F * 6.f - Rt * 7.f }, CyanBright());
	}
	// Frame, scale and zoom readout.
	AshfallDraw::CutFrame(C, FVector2f::ZeroVector, Size, FVector4f(8.f, 0.f, 8.f, 0.f), FLinearColor::Transparent, WithAlpha(CyanDim(), 0.7f), 1.f); C.Layer += 1;
	const FSlateFontInfo ChipFont = FontPx(EFace::CapsMedium, 12.f, 0.3f, false);
	const FString Survey = FString::Printf(TEXT("SURVEY · 2026-11-19  ·  %.1f×"), Scale);
	const FVector2f SS = AshfallDraw::Measure(Survey, ChipFont);
	AshfallDraw::Rect(C, FVector2f(10.f, 10.f), SS + FVector2f(14.f, 8.f), WithAlpha(Backing(), 0.75f)); C.Layer += 1;
	AshfallDraw::Text(C, Survey, ChipFont, FVector2f(17.f, 14.f), White());
	const FVector2f NC(Size.X - 24.f, 24.f);
	TArray<FVector2f> NRing;
	for (int32 I = 0; I <= 24; ++I) NRing.Add(NC + FVector2f(FMath::Cos(2.f * PI * I / 24.f), FMath::Sin(2.f * PI * I / 24.f)) * 12.f);
	AshfallDraw::Lines(C, NRing, White(), 1.2f);
	AshfallDraw::Text(C, TEXT("N"), FontPx(EFace::CapsSemiBold, 12.f, 0.f, false), NC - FVector2f(4.f, 8.f), White());
	// Scale bar: the largest round length that fits 120 units.
	float Metres = 5.f;
	for (const float M : { 10.f, 20.f, 50.f, 100.f, 200.f, 500.f }) if (M * Scale <= 120.f) Metres = M;
	const FVector2f B0(14.f, Size.Y - 18.f);
	AshfallDraw::Line(C, B0, B0 + FVector2f(Metres * Scale, 0.f), White(), 1.5f, true);
	AshfallDraw::Line(C, B0 - FVector2f(0.f, 4.f), B0 + FVector2f(0.f, 2.f), White(), 1.5f);
	AshfallDraw::Line(C, B0 + FVector2f(Metres * Scale, -4.f), B0 + FVector2f(Metres * Scale, 2.f), White(), 1.5f);
	AshfallDraw::Text(C, FString::Printf(TEXT("%.0f m"), Metres), FontPx(EFace::NumSemiBold, 14.f, 0.f), B0 + FVector2f(Metres * Scale + 8.f, -10.f), White());
	const_cast<UAshfallAnchorMapApp*>(this)->Drawn = Count;
}

void UAshfallAnchorMapApp::PaintSide(AshfallDraw::FCtx& C, FVector2f Size) const
{
	Section(C, FVector2f::ZeroVector, Size);
	const FAshfallWorldMap& Map = FAshfallWorldMap::Get();
	const FAshfallSessionCore* Ses = Core();
	const FSlateFontInfo Head = FontPx(EFace::CapsSemiBold, 13.f, 0.3f, false);
	const FSlateFontInfo Body = FontPx(EFace::TextRegular, 14.f, 0.f, false);
	const FSlateFontInfo Strong = FontPx(EFace::CapsSemiBold, 14.f, 0.2f, false);
	const float PadX = 12.f;
	float Y = 10.f;
	auto Heading = [&](const TCHAR* IconName, const TCHAR* Text, const FLinearColor& Col)
	{
		AshfallDraw::Icon(C, IconName, FVector2f(PadX, Y + 1.f), FVector2f(14.f, 14.f), Col);
		AshfallDraw::Text(C, Text, Head, FVector2f(PadX + 20.f, Y), Col);
		AshfallDraw::Line(C, FVector2f(PadX, Y + 19.f), FVector2f(Size.X - PadX, Y + 19.f), WithAlpha(CyanDim(), 0.5f), 1.f);
		Y += 24.f;
	};
	auto Wrapped = [&](const FString& Text, const FSlateFontInfo& Font, const FLinearColor& Col)
	{
		TArray<FString> Words;
		Text.ParseIntoArray(Words, TEXT(" "));
		FString Line;
		for (const FString& Wd : Words)
		{
			if (Y > Size.Y - 20.f) return;
			const FString Try = Line.IsEmpty() ? Wd : Line + TEXT(" ") + Wd;
			if (!Line.IsEmpty() && AshfallDraw::Measure(Try, Font).X > Size.X - PadX * 2.f - 4.f)
			{
				AshfallDraw::Text(C, Line, Font, FVector2f(PadX, Y), Col);
				Y += 19.f;
				Line = Wd;
			}
			else Line = Try;
		}
		if (!Line.IsEmpty() && Y <= Size.Y - 20.f) { AshfallDraw::Text(C, Line, Font, FVector2f(PadX, Y), Col); Y += 19.f; }
	};
	// YOU ARE: the nearest named place.
	Heading(TEXT("waypoint"), TEXT("YOU ARE"), Cyan());
	const FAshfallWorldMap::FPlace* Near = nullptr;
	float Best = TNumericLimits<float>::Max();
	for (const FAshfallWorldMap::FPlace& P : Map.Places)
	{
		if (P.Radius > 0.f && !Map.Found.Contains(P.Id)) continue;
		const float D = FVector2f::Distance(Player, FVector2f(P.X, P.Z));
		if (D < Best) { Best = D; Near = &P; }
	}
	const bool bCity = FMath::Abs(Player.X) < 64.f && FMath::Abs(Player.Y) < 48.f;
	Wrapped(Near ? FString::Printf(TEXT("%s · %.0f m from %s"), bCity ? TEXT("Ward") : TEXT("Outer Berms"), Best, *Near->Name) : FString(TEXT("Ward")), Body, White());
	Y += 8.f;
	Heading(TEXT("objective"), TEXT("TRACKED"), Cyan());
	if (bHasTarget)
	{
		Wrapped(TargetLabel.ToUpper(), Strong, AmberText());
		Wrapped(FString::Printf(TEXT("%.0f m"), FVector2f::Distance(Player, Target)), Body, White());
	}
	else
	{
		Wrapped(TEXT("No mission tracked. Track one in the Journal (J)."), Body, WhiteDim());
	}
	Y += 8.f;
	Heading(TEXT("warning"), TEXT("IF YOU GO DOWN"), Cyan());
	Wrapped(Map.Found.Contains(Map.WaystationId) ? FString(TEXT("The Wardens bring you back to the Warden waystation (green ring)."))
		: FString(TEXT("The Wardens bring you back to the West Gate post (green ring).")), Body, White());
	if (Map.bDowned) Wrapped(TEXT("The red cross marks where you last went down."), Body, White());
	FVector SidePackUnity = FVector::ZeroVector;
	if (FAshfallInteractHooks::PackLocationUnity(GetWorld(), SidePackUnity))
	{
		const float DistM = FVector2f::Distance(Player, FVector2f(SidePackUnity.X, SidePackUnity.Z));
		Wrapped(FString::Printf(TEXT("Pack dropped %.0f m away (cyan diamond)."), DistM), Body, CyanBright());
	}
	Y += 8.f;
	if (Y < Size.Y - 60.f)
	{
		Heading(TEXT("map"), TEXT("PLACES"), Cyan());
		FString List;
		for (const FAshfallWorldMap::FPlace& P : Map.Places)
		{
			if (P.Radius > 0.f && !Map.Found.Contains(P.Id)) continue;
			List += (List.IsEmpty() ? TEXT("") : TEXT(" · ")) + P.Name;
		}
		if (Ses && Ses->IsLeased()) List += TEXT(" · Home");
		Wrapped(List, FontPx(EFace::TextRegular, 13.f, 0.f, false), WhiteDim());
	}
}

FReply UAshfallAnchorMapApp::NativeOnKeyDown(const FGeometry& G, const FKeyEvent& K)
{
	const FKey Key = K.GetKey();
	if (Key == EKeys::Add || Key == EKeys::Equals) { Scale = FMath::Min(16.f, Scale * 1.4f); return FReply::Handled(); }
	if (Key == EKeys::Subtract || Key == EKeys::Hyphen) { Scale = FMath::Max(0.5f, Scale / 1.4f); return FReply::Handled(); }
	if (Key == EKeys::C) { Recentre(); return FReply::Handled(); }
	const float Step = 60.f / Scale;
	if (K.IsControlDown() || K.IsAltDown())
	{
		return FReply::Unhandled();   // Ctrl+arrows walk the bar (the shell)
	}
	{
		if (Key == EKeys::Left) { Centre.X -= Step; return FReply::Handled(); }
		if (Key == EKeys::Right) { Centre.X += Step; return FReply::Handled(); }
		if (Key == EKeys::Up) { Centre.Y += Step; return FReply::Handled(); }
		if (Key == EKeys::Down) { Centre.Y -= Step; return FReply::Handled(); }
	}
	return Super::NativeOnKeyDown(G, K);
}

FReply UAshfallAnchorMapApp::NativeOnMouseWheel(const FGeometry& G, const FPointerEvent& E)
{
	Scale = FMath::Clamp(Scale * (E.GetWheelDelta() > 0.f ? 1.25f : 0.8f), 0.5f, 16.f);
	return FReply::Handled();
}

FReply UAshfallAnchorMapApp::NativeOnMouseButtonDown(const FGeometry& G, const FPointerEvent& E)
{
	const FVector2f Local(G.AbsoluteToLocal(E.GetScreenSpacePosition()));
	if (Local.X > AshfallDevice::MapW)
	{
		return FReply::Handled().SetUserFocus(TakeWidget(), EFocusCause::Mouse);
	}
	bDragging = true;
	DragFrom = Local;
	CentreFrom = Centre;
	return FReply::Handled().CaptureMouse(TakeWidget()).SetUserFocus(TakeWidget(), EFocusCause::Mouse);
}

FReply UAshfallAnchorMapApp::NativeOnMouseButtonUp(const FGeometry& G, const FPointerEvent& E)
{
	bDragging = false;
	return FReply::Handled().ReleaseMouseCapture();
}

FReply UAshfallAnchorMapApp::NativeOnMouseMove(const FGeometry& G, const FPointerEvent& E)
{
	if (bDragging)
	{
		const FVector2f D = FVector2f(G.AbsoluteToLocal(E.GetScreenSpacePosition())) - DragFrom;
		Centre = CentreFrom + FVector2f(-D.X, D.Y) / Scale;
		return FReply::Handled();
	}
	return FReply::Unhandled();
}

void UAshfallAnchorMapApp::FocusContent()
{
	if (APlayerController* PC = GetOwningPlayer()) SetUserFocus(PC);
}

void UAshfallAnchorMapApp::AppendHints(TArray<FAshfallAnchorHint>& Out) const
{
	Out.Add(Hint({ TEXT("mouse-wheel") }, TEXT("Zoom")));
	Out.Add(Hint({ TEXT("mouse-left") }, TEXT("Pan")));
	Out.Add(Hint({ TEXT("C") }, TEXT("You")));
}

void UAshfallAnchorMapApp::AppendStateQa(const TSharedRef<FJsonObject>& Out) const
{
	const FAshfallWorldMap& Map = FAshfallWorldMap::Get();
	const FAshfallSessionCore* C = Core();
	Out->SetBoolField(TEXT("loaded"), Map.bLoaded);
	Out->SetNumberField(TEXT("places"), Map.Places.Num());
	Out->SetNumberField(TEXT("drawn"), Drawn);
	Out->SetNumberField(TEXT("scale"), Scale);
	TArray<TSharedPtr<FJsonValue>> Found;
	for (const FString& Id : Map.Found) Found.Add(MakeShared<FJsonValueString>(Id));
	Out->SetArrayField(TEXT("discovered"), Found);
	Out->SetBoolField(TEXT("target"), bHasTarget);
	Out->SetBoolField(TEXT("home"), C && C->IsLeased());
	Out->SetBoolField(TEXT("downed"), Map.bDowned);
	Out->SetBoolField(TEXT("surveyLoaded"), Map.Layers.Num() > 0 && Map.LayerTexture(Map.Layers[0].Id) != nullptr);
	TArray<TSharedPtr<FJsonValue>> Pos;
	Pos.Add(MakeShared<FJsonValueNumber>(Player.X));
	Pos.Add(MakeShared<FJsonValueNumber>(Player.Y));
	Out->SetArrayField(TEXT("player"), Pos);
}

bool UAshfallAnchorMapApp::HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError)
{
	if (Verb == TEXT("zoom"))
	{
		double S = 2.0;
		if (Args.IsValid()) Args->TryGetNumberField(TEXT("scale"), S);
		Scale = FMath::Clamp(float(S), 0.5f, 16.f);
		return true;
	}
	return false;
}

// ================================================================ Diagnostics

void UAshfallAnchorDiagnosticsApp::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
	WidgetTree->RootWidget = Canvas;
	TWeakObjectPtr<UAshfallAnchorDiagnosticsApp> Weak(this);
	Cells = AshfallDevice::MakeCells(WidgetTree, Canvas, BodyW, BodyH);
	SAshfallAnchorCells& S = Cells->Get();
	S.ScrollRect = FBox2f(FVector2f(0.f, 94.f), FVector2f(458.f, BodyH - 6.f));
	S.RowStep = 38.f;
	S.PaintBack = [Weak](AshfallDraw::FCtx& C, FVector2f Sz) { if (Weak.IsValid()) Weak->Paint(C, Sz); };
	S.PaintCell = [Weak](AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& St, const FBox2f& Rc) { if (Weak.IsValid()) Weak->PaintRow(C, Cell, St, Rc); };
	S.OnSelect = [Weak](const FString& Id) { if (Weak.IsValid()) { Weak->Selected = Id.Mid(7); Weak->Cells->Get().Selected = Id; Weak->UpdateButtons(); } };
	S.OnFocusCell = S.OnSelect;
	S.OnKey = [Weak](const FString&, const FKeyEvent& K)
	{
		if (!Weak.IsValid()) return false;
		const FKey Key = K.GetKey();
		if (Key == EKeys::Enter)
		{
			const FAshfallSessionCore* C = Weak->Core();
			const FAshfallLatticeModel* L = C ? C->Device() : nullptr;
			const bool bInstalled = L && L->Installed(Weak->Selected);
			Weak->Act(!bInstalled);
			return true;
		}
		int32 HotSlot = 0;
		if (Key == EKeys::Three) HotSlot = 3;
		else if (Key == EKeys::Four) HotSlot = 4;
		else if (Key == EKeys::Five) HotSlot = 5;
		else if (Key == EKeys::Six) HotSlot = 6;
		else if (Key == EKeys::Seven) HotSlot = 7;
		else if (Key == EKeys::Eight) HotSlot = 8;
		else if (Key == EKeys::Nine) HotSlot = 9;
		else if (Key == EKeys::Zero) HotSlot = 10;
		if (HotSlot > 0)
		{
			const FAshfallSessionCore* C = Weak->Core();
			const FAshfallLatticeModel* L = C ? C->Device() : nullptr;
			const FAshfallLatticeModule* M = L ? L->Definition(Weak->Selected) : nullptr;
			if (M && M->Kind == EAshfallLatticeModuleKind::Program)
			{
				Weak->AssignSelectedToHotbar(HotSlot);
				return true;
			}
		}
		return false;
	};
	InstallButton = Chip(TEXT("INSTALL"), [Weak]() { if (Weak.IsValid()) Weak->Act(true); }, TEXT("diag-install"), 96.f);
	EnableButton = Chip(TEXT("LOAD / UNLOAD"), [Weak]() { if (Weak.IsValid()) Weak->Act(false); }, TEXT("diag-enable"), 110.f);
	HotbarButton = Chip(TEXT("SET HOTBAR"), [Weak]() { if (Weak.IsValid()) Weak->AssignSelectedToHotbar(0); }, TEXT("diag-hotbar"), 118.f);
	Place(Canvas, InstallButton, FVector2D(484.0, BodyH - 34.0), InstallButton->MinSize);
	Place(Canvas, EnableButton, FVector2D(592.0, BodyH - 34.0), EnableButton->MinSize);
	Place(Canvas, HotbarButton, FVector2D(714.0, BodyH - 34.0), HotbarButton->MinSize);
	NameForQa(Cells, TEXT("diag-list"));
}

void UAshfallAnchorDiagnosticsApp::UpdateButtons()
{
	const FAshfallSessionCore* C = Core();
	const FAshfallLatticeModel* L = C ? C->Device() : nullptr;
	if (!L || Selected.IsEmpty()) return;
	const FAshfallLatticeModule* M = L->Definition(Selected);
	const bool bIn = L->Installed(Selected);
	const bool bOn = L->Online(Selected);
	const bool bProgram = M && M->Kind == EAshfallLatticeModuleKind::Program;
	const int32 BarSlot = (bProgram && C->Quickbar()) ? C->Quickbar()->SlotOfProgram(Selected) : 0;
	if (InstallButton)
	{
		InstallButton->SetLook(LookFor(EAshfallLook::StationChip, bIn ? TEXT("INSTALLED") : TEXT("INSTALL"), FontPx(EFace::CapsSemiBold, 13.f, 0.3f, false), FString(), FString()));
		InstallButton->SetIsEnabled(!bIn);
	}
	if (EnableButton)
	{
		EnableButton->SetLook(LookFor(EAshfallLook::StationChip, bOn ? TEXT("UNLOAD") : TEXT("LOAD"), FontPx(EFace::CapsSemiBold, 13.f, 0.3f, false), FString(), FString()));
		EnableButton->SetIsEnabled(bIn);
	}
	if (HotbarButton)
	{
		HotbarButton->SetVisibility(bProgram ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
		const FString Label = BarSlot > 0 ? FString::Printf(TEXT("CLEAR BAR %s"), *FAshfallHotbarModel::Key(BarSlot)) : FString(TEXT("SET HOTBAR"));
		HotbarButton->SetLook(LookFor(EAshfallLook::StationChip, Label, FontPx(EFace::CapsSemiBold, 13.f, 0.3f, false), FString(), FString()));
		HotbarButton->SetIsEnabled(bProgram && bIn);
	}
}

void UAshfallAnchorDiagnosticsApp::Refresh()
{
	const FAshfallSessionCore* C = Core();
	const FAshfallLatticeModel* L = C ? C->Device() : nullptr;
	if (!L || !Cells) return;
	SAshfallAnchorCells& S = Cells->Get();
	S.Cells.Reset();
	float Y = 0.f;
	for (const FAshfallLatticeModule& M : L->Modules())
	{
		FAshfallCell Cell;
		Cell.Id = TEXT("module-") + M.Id;
		Cell.Rect = FBox2f(FVector2f(0.f, Y), FVector2f(450.f, Y + 34.f));
		Cell.bScrolls = true;
		S.Cells.Add(Cell);
		Y += 38.f;
	}
	S.ScrollContent = Y;
	S.ScrollY = R::ClampScroll(S.ScrollY, Y, S.ScrollRect.GetSize().Y);
	if (Selected.IsEmpty() && L->Modules().Num()) Selected = L->Modules()[0].Id;
	S.Selected = TEXT("module-") + Selected;
	UpdateButtons();
}

void UAshfallAnchorDiagnosticsApp::Act(bool bInstall)
{
	FAshfallSessionCore* C = Core();
	FAshfallLatticeModel* L = C ? C->Device() : nullptr;
	if (!L || Selected.IsEmpty()) return;
	FString Why;
	const bool bOk = bInstall ? L->TryInstall(Selected, Why) : L->TrySetEnabled(Selected, !L->Enabled(Selected), Why);
	if (bOk) C->MarkDirty();
	Cue(bOk ? EAshfallCue::AnchorInstall : EAshfallCue::AnchorError);
	Say(bOk ? L->Status(Selected) : Why, !bOk);
	Refresh();
}

void UAshfallAnchorDiagnosticsApp::AssignSelectedToHotbar(int32 SlotNo)
{
	FAshfallSessionCore* C = Core();
	FAshfallLatticeModel* L = C ? C->Device() : nullptr;
	FAshfallHotbarModel* Bar = C ? C->Quickbar() : nullptr;
	if (!C || !L || !Bar || Selected.IsEmpty()) return;
	const FAshfallLatticeModule* M = L->Definition(Selected);
	if (!M || M->Kind != EAshfallLatticeModuleKind::Program)
	{
		Cue(EAshfallCue::AnchorError);
		Say(TEXT("Only Lattice programs can be assigned to the hotbar."), true);
		return;
	}
	if (SlotNo <= 0)
	{
		if (const int32 Existing = Bar->SlotOfProgram(Selected); Existing > 0)
		{
			if (Bar->Clear(Existing))
			{
				C->MarkDirty();
				Cue(EAshfallCue::AnchorSelect);
				Say(FString::Printf(TEXT("Removed %s from hotbar %s."), *M->Label, *FAshfallHotbarModel::Key(Existing)), false);
				Refresh();
			}
			return;
		}
		static const int32 Preferred[] = { 8, 9, 10, 7, 6, 5, 4, 3 };
		for (const int32 Cand : Preferred)
		{
			if (!Bar->Occupied(Cand))
			{
				SlotNo = Cand;
				break;
			}
		}
		if (SlotNo <= 0)
		{
			SlotNo = 8;
		}
	}
	const bool bOk = C->AssignHotbarProgram(SlotNo, Selected);
	Cue(bOk ? EAshfallCue::AnchorInstall : EAshfallCue::AnchorError);
	if (bOk)
	{
		Say(FString::Printf(TEXT("%s bound to hotbar %s."), *M->Label, *FAshfallHotbarModel::Key(SlotNo)), false);
	}
	Refresh();
}

void UAshfallAnchorDiagnosticsApp::Paint(AshfallDraw::FCtx& C, FVector2f Size) const
{
	const FAshfallSessionCore* Ses = Core();
	const FAshfallLatticeModel* L = Ses ? Ses->Device() : nullptr;
	if (!L) return;
	const TCHAR* Mode = L->Has(EAshfallLatticeCapability::ThreatAnalysis) ? TEXT("TACTICAL") : L->Has(EAshfallLatticeCapability::Minimap) ? TEXT("SURVEY") : TEXT("DEGRADED");
	Section(C, FVector2f(-4.f, -4.f), FVector2f(468.f, BodyH + 4.f));
	const FSlateFontInfo Big = FontPx(EFace::NumSemiBold, 26.f, 0.f, false);
	const FSlateFontInfo Lab = FontPx(EFace::CapsSemiBold, 13.f, 0.4f, false);
	const FSlateFontInfo Body = FontPx(EFace::TextRegular, 15.f, 0.f, false);
	AshfallDraw::Text(C, TEXT("NCU"), Lab, FVector2f(8.f, 6.f), Cyan());
	AshfallDraw::Text(C, FString::Printf(TEXT("%d / %d"), L->CapacityUsed(), L->CapacityMax()), Big, FVector2f(8.f, 22.f), L->CapacityUsed() > L->CapacityMax() ? AmberText() : White());
	// Segmented NCU bar (8 segments).
	const int32 Segs = 8;
	const float UsedRatio = L->CapacityMax() > 0 ? float(L->CapacityUsed()) / L->CapacityMax() : 0.f;
	for (int32 Seg = 0; Seg < Segs; ++Seg)
	{
		const float SegFrac = float(Seg + 1) / float(Segs);
		const bool bLit = UsedRatio >= SegFrac - 0.05f;
		const FLinearColor SegCol = !bLit ? WithAlpha(CyanFaint(), 0.7f) : (UsedRatio > 1.f ? Amber() : CyanBright());
		AshfallDraw::Rect(C, FVector2f(8.f + Seg * 25.f, 58.f), FVector2f(22.f, 5.f), SegCol);
	}
	AshfallDraw::Text(C, TEXT("SENSORS"), Lab, FVector2f(240.f, 6.f), Cyan());
	AshfallDraw::Text(C, FString::Printf(TEXT("%s  ·  %d m"), Mode, L->SensorRange()), FontPx(EFace::CapsSemiBold, 17.f, 0.3f, false), FVector2f(240.f, 26.f), White());
	// Sensor signal strength bars.
	const int32 BarsLit = L->Has(EAshfallLatticeCapability::ThreatAnalysis) ? 4 : L->Has(EAshfallLatticeCapability::Minimap) ? 3 : 1;
	for (int32 B = 0; B < 4; ++B)
	{
		AshfallDraw::Rect(C, FVector2f(240.f + B * 7.f, 62.f - float(B + 1) * 2.5f), FVector2f(4.f, float(B + 1) * 2.5f), B < BarsLit ? Mint() : WithAlpha(CyanFaint(), 0.7f));
	}
	AshfallDraw::Text(C, TEXT("MODULES AND PROGRAMS"), Lab, FVector2f(8.f, 76.f), Cyan());
	// Detail of the selected module.
	Section(C, FVector2f(472.f, -4.f), FVector2f(BodyW - 472.f, BodyH + 4.f));
	const FAshfallLatticeModule* M = L->Definition(Selected);
	if (!M) return;
	const FVector2f P(484.f, 6.f);
	AshfallDraw::Text(C, M->Label, FontPx(EFace::TextSemiBold, 21.f, 0.f, false), P, White());
	AshfallDraw::Text(C, FString::Printf(TEXT("%s  ·  TIER %d  ·  %d NCU"), M->Kind == EAshfallLatticeModuleKind::Program ? TEXT("PROGRAM") : TEXT("MODULE"), M->Tier, M->CapacityCost), Lab, P + FVector2f(0.f, 28.f), Cyan());
	const float DescH = AshfallDevice::Wrap(C, M->Description, Body, P + FVector2f(0.f, 50.f), BodyW - P.X - 16.f, WhiteDim());
	const FString Status = L->Status(M->Id);
	AshfallDraw::Text(C, Status, Body, P + FVector2f(0.f, 54.f + DescH), L->Online(M->Id) ? Mint() : AmberText());
	if (!M->ChipItemId.IsNone())
	{
		const FAshfallItemSpec* ChipSpec = Ses->Shop().Spec(M->ChipItemId);
		AshfallDraw::Text(C, FString::Printf(TEXT("Chip: %s · %d carried"), ChipSpec ? *ChipSpec->Name : *M->ChipItemId.ToString(), Ses->Shop().Quantity(M->ChipItemId)), Body, P + FVector2f(0.f, 78.f + DescH), White());
	}
	if (M->Kind == EAshfallLatticeModuleKind::Program)
	{
		const int32 OnSlot = Ses->Quickbar() ? Ses->Quickbar()->SlotOfProgram(M->Id) : 0;
		const float BarY = (!M->ChipItemId.IsNone() ? 102.f : 78.f) + DescH;
		const FString BarText = OnSlot > 0
			? FString::Printf(TEXT("Hotbar: slot %s (press 3–0 to reassign)"), *FAshfallHotbarModel::Key(OnSlot))
			: FString(TEXT("Hotbar: unbound (press 3–0 or Set Hotbar)"));
		AshfallDraw::Text(C, BarText, Body, P + FVector2f(0.f, BarY), OnSlot > 0 ? CyanBright() : WhiteDim());
	}
}

void UAshfallAnchorDiagnosticsApp::PaintRow(AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& S, const FBox2f& Rc) const
{
	const FAshfallSessionCore* Ses = Core();
	const FAshfallLatticeModel* L = Ses ? Ses->Device() : nullptr;
	const FAshfallLatticeModule* M = L ? L->Definition(Cell.Id.Mid(7)) : nullptr;
	if (!M) return;
	AshfallDevice::RowFrame(C, Rc, S);
	const bool bOn = L->Online(M->Id), bIn = L->Installed(M->Id);
	AshfallDraw::Icon(C, M->Kind == EAshfallLatticeModuleKind::Program ? TEXT("terminal") : TEXT("module"), Rc.Min + FVector2f(8.f, 8.f), FVector2f(18.f, 18.f), bOn ? CyanBright() : Grey());
	AshfallDraw::Text(C, M->Label, FontPx(EFace::TextMedium, 15.f, 0.f, false), Rc.Min + FVector2f(34.f, 7.f), bIn ? White() : Grey());
	const FString State = bOn ? FString(TEXT("ONLINE")) : bIn ? FString(TEXT("INSTALLED")) : FString(TEXT("NOT INSTALLED"));
	const FSlateFontInfo F = FontPx(EFace::CapsSemiBold, 12.f, 0.3f, false);
	const float StateW = AshfallDraw::Measure(State, F).X;
	if (M->Kind == EAshfallLatticeModuleKind::Program && Ses->Quickbar())
	{
		if (const int32 BarSlot = Ses->Quickbar()->SlotOfProgram(M->Id); BarSlot > 0)
		{
			const FString Badge = FString::Printf(TEXT("[%s]"), *FAshfallHotbarModel::Key(BarSlot));
			const float BadgeW = AshfallDraw::Measure(Badge, F).X;
			AshfallDraw::Text(C, Badge, F, FVector2f(Rc.Max.X - 18.f - StateW - BadgeW, Rc.Min.Y + 10.f), CyanBright());
		}
	}
	AshfallDraw::Text(C, State, F, FVector2f(Rc.Max.X - 10.f - StateW, Rc.Min.Y + 10.f), bOn ? Mint() : bIn ? AmberText() : Grey());
}

void UAshfallAnchorDiagnosticsApp::FocusContent() { if (Cells) Cells->Focus(GetOwningPlayer()); }
void UAshfallAnchorDiagnosticsApp::AppendHints(TArray<FAshfallAnchorHint>& Out) const
{
	Out.Add(Hint({ TEXT("↑"), TEXT("↓") }, TEXT("Move")));
	Out.Add(Hint({ TEXT("Enter") }, TEXT("Install / Load")));
	Out.Add(Hint({ TEXT("3–0") }, TEXT("Hotbar")));
}
void UAshfallAnchorDiagnosticsApp::AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const { if (Cells) Cells->AppendQa(const_cast<UAshfallAnchorDiagnosticsApp*>(this), FString(), Out); }

void UAshfallAnchorDiagnosticsApp::AppendStateQa(const TSharedRef<FJsonObject>& Out) const
{
	const FAshfallSessionCore* C = Core();
	const FAshfallLatticeModel* L = C ? C->Device() : nullptr;
	Out->SetStringField(TEXT("selected"), Selected);
	Out->SetNumberField(TEXT("modules"), L ? L->Modules().Num() : 0);
	Out->SetNumberField(TEXT("ncuUsed"), L ? L->CapacityUsed() : 0);
	Out->SetNumberField(TEXT("ncuMax"), L ? L->CapacityMax() : 0);
}

// ================================================================ Field Slate (Assistant)

void UAshfallAnchorSlateApp::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
	WidgetTree->RootWidget = Canvas;
	TWeakObjectPtr<UAshfallAnchorSlateApp> Weak(this);
	Cells = AshfallDevice::MakeCells(WidgetTree, Canvas, BodyW, BodyH);
	SAshfallAnchorCells& S = Cells->Get();
	S.ScrollRect = FBox2f(FVector2f(0.f, 40.f), FVector2f(250.f, BodyH - 4.f));
	S.RowStep = 30.f;
	S.PaintBack = [Weak](AshfallDraw::FCtx& C, FVector2f Sz) { if (Weak.IsValid()) Weak->Paint(C, Sz); };
	S.PaintCell = [Weak](AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& St, const FBox2f& Rc) { if (Weak.IsValid()) Weak->PaintRow(C, Cell, St, Rc); };
	S.OnSelect = [Weak](const FString& Id)
	{
		UAshfallAnchorSlateApp* Self = Weak.Get();
		if (!Self) return;
		if (Id.StartsWith(TEXT("slate-link-")))
		{
			const int32 Idx = FCString::Atoi(*Id.Mid(11));
			if (Self->Doc.Links.IsValidIndex(Idx)) Self->Navigate(Self->Doc.Links[Idx].Key);
		}
		else if (Id.StartsWith(TEXT("slate-hit-")))
		{
			const int32 Idx = FCString::Atoi(*Id.Mid(10));
			if (Self->Results.IsValidIndex(Idx) && Self->Results[Idx]) Self->Navigate(Self->Results[Idx]->Path);
		}
		else if (Id == TEXT("slate-back") && Self->History.Num() > 1)
		{
			Self->History.Pop();
			const FString A = Self->History.Pop();
			Self->Navigate(A);
		}
	};
	Query = WidgetTree->ConstructWidget<UEditableText>(UEditableText::StaticClass());
	Query->SetHintText(FText::FromString(TEXT("Search archive / Ask...")));
	FEditableTextStyle QueryStyle;
	QueryStyle.SetFont(FontPx(EFace::TextRegular, 14.f, 0.f, false));
	QueryStyle.SetColorAndOpacity(FSlateColor(White()));
	Query->SetWidgetStyle(QueryStyle);
	Query->SetHintColorAndOpacity(FSlateColor(Grey()));
	Query->OnTextCommitted.AddDynamic(this, &UAshfallAnchorSlateApp::OnQueryCommitted);
	Place(Canvas, Query, FVector2D(28.0, 9.0), FVector2D(214.0, 22.0));
	NameForQa(Query, TEXT("slate-search"));

	PageScroll = WidgetTree->ConstructWidget<UScrollBox>(UScrollBox::StaticClass());
	PageScroll->SetScrollBarVisibility(ESlateVisibility::Collapsed);
	Place(Canvas, PageScroll, FVector2D(270.0, 8.0), FVector2D(BodyW - 282.0, BodyH - 30.0));
	PageBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	PageScroll->AddChild(PageBox);
	NameForQa(Cells, TEXT("slate-panel"));
}

void UAshfallAnchorSlateApp::OnQueryCommitted(const FText& Text, ETextCommit::Type How)
{
	if (How == ETextCommit::OnEnter) Ask(Text.ToString());
	// Esc in the field gives the keys back (the next Esc closes the Anchor, as Unity's Slate).
	else if (How == ETextCommit::OnCleared) FocusContent();
}

void UAshfallAnchorSlateApp::Refresh()
{
	if (!bLoaded)
	{
		bLoaded = Archive.Load(AshfallDevice::UiData(TEXT("Slate")));
		TWeakObjectPtr<UAshfallAnchorSlateApp> Weak(this);
		Archive.Gate = [Weak](const FString& G)
		{
			const UAshfallAnchorSlateApp* Self = Weak.Get();
			const FAshfallSessionCore* C = Self ? Self->Core() : nullptr;
			if (!C) return true;
			FString Kind, Id;
			if (!G.Split(TEXT(":"), &Kind, &Id)) return true;
			if (Kind == TEXT("recipe")) return C->Crafting() && C->Crafting()->Knows(Id);
			if (Kind == TEXT("npc")) return C->Spoken.Contains(Id);
			if (Kind == TEXT("terminal")) return C->UnlockedTerminals.Contains(Id);
			return C->Device() && C->Device()->HasDiscovery(Id);   // scan:, signal:
		};
		if (Address.IsEmpty()) Navigate(Archive.Home().IsEmpty() ? FString(TEXT("index")) : Archive.Home());
	}
	Layout();
}

void UAshfallAnchorSlateApp::Navigate(const FString& InAddress)
{
	Address = FAshfallSlateArchive::Normalise(InAddress);
	Doc = Archive.Open(Address);
	History.Add(Address);
	Answer.Reset();
	Cue(EAshfallCue::AnchorSelect);
	Layout();
	if (PageScroll) PageScroll->ScrollToStart();
}

void UAshfallAnchorSlateApp::Ask(const FString& Question)
{
	TArray<const FAshfallSlatePage*> Sources;
	Answer = Archive.AskOffline(Question, Sources);
	Results.Reset();
	for (const FAshfallSlateHit& H : Archive.Search(Question, 8)) Results.Add(H.Page);
	Cue(EAshfallCue::AnchorSelect);
	Layout();
	if (PageScroll) PageScroll->ScrollToStart();
}

void UAshfallAnchorSlateApp::Layout()
{
	if (!Cells || !PageBox) return;
	SAshfallAnchorCells& S = Cells->Get();
	S.Cells.Reset();
	float Y = 0.f;
	auto Row = [&](const FString& Id)
	{
		FAshfallCell Cell;
		Cell.Id = Id;
		Cell.Rect = FBox2f(FVector2f(0.f, Y), FVector2f(244.f, Y + 26.f));
		Cell.bScrolls = true;
		S.Cells.Add(Cell);
		Y += 30.f;
	};
	if (History.Num() > 1) Row(TEXT("slate-back"));
	for (int32 I = 0; I < Results.Num(); ++I) Row(FString::Printf(TEXT("slate-hit-%d"), I));
	if (Results.Num() > 0) Y += 10.f;
	for (int32 I = 0; I < Doc.Links.Num(); ++I) Row(FString::Printf(TEXT("slate-link-%d"), I));
	S.ScrollContent = Y;
	S.ScrollY = R::ClampScroll(S.ScrollY, Y, S.ScrollRect.GetSize().Y);
	// The page: answer, then each block as kit lettering (h1 title step, h2 label step in cyan, lede and foot dimmer).
	PageBox->ClearChildren();
	ForgetQaNames(TEXT("slate-block-"));
	auto Add = [&](const FString& Text, const FSlateFontInfo& Font, const FLinearColor& Colour, float Gap)
	{
		UTextBlock* T = MakeText(Text, Font, Colour, false);
		T->SetWrapTextAt(BodyW - 290.f);
		PageBox->AddChildToVerticalBox(T)->SetPadding(FMargin(0.f, Gap, 0.f, 0.f));
		return T;
	};
	if (!Answer.IsEmpty())
	{
		Add(TEXT("ARCHIVIST  ·  OFFLINE ARCHIVE"), FontPx(EFace::CapsSemiBold, 13.f, 0.4f, false), AmberText(), 0.f);
		NameForQa(Add(Answer, FontPx(EFace::TextRegular, 15.f, 0.f, false), White(), 2.f), TEXT("slate-answer"));
	}
	int32 N = 0;
	for (const FAshfallSlateBlock& B : Doc.Blocks)
	{
		if (B.Kind == TEXT("hr")) continue;
		UTextBlock* T = nullptr;
		if (B.Kind == TEXT("h1")) T = Add(B.Text.ToUpper(), FontPx(EFace::CapsSemiBold, 21.f, 0.3f, false), White(), Answer.IsEmpty() ? 0.f : 12.f);
		else if (B.Kind == TEXT("h2")) T = Add(B.Text.ToUpper(), FontPx(EFace::CapsSemiBold, 14.f, 0.4f, false), Cyan(), 10.f);
		else if (B.Kind == TEXT("li")) T = Add(TEXT("·  ") + B.Text, FontPx(EFace::TextRegular, 15.f, 0.f, false), White(), 2.f);
		else if (B.Kind == TEXT("notice")) T = Add(B.Text, FontPx(EFace::TextMedium, 15.f, 0.f, false), AmberText(), 6.f);
		else if (B.Kind == TEXT("foot")) T = Add(B.Text, FontPx(EFace::TextRegular, 12.f, 0.f, false), Grey(), 10.f);
		else T = Add(B.Text, FontPx(EFace::TextRegular, B.Kind == TEXT("lede") ? 16.f : 15.f, 0.f, false), B.Kind == TEXT("lede") ? WhiteDim() : White(), 6.f);
		NameForQa(T, FString::Printf(TEXT("slate-block-%d"), N++));
	}
}

void UAshfallAnchorSlateApp::Paint(AshfallDraw::FCtx& C, FVector2f Size) const
{
	Section(C, FVector2f(-4.f, -4.f), FVector2f(258.f, BodyH + 4.f));
	const bool bFocus = Query && Query->HasKeyboardFocus();
	AshfallDraw::CutFrame(C, FVector2f(4.f, 6.f), FVector2f(242.f, 28.f), FVector4f(4.f, 0.f, 4.f, 0.f), BgCell(), WithAlpha(bFocus ? CyanBright() : Cyan(), bFocus ? 0.95f : 0.7f), 1.f); C.Layer += 1;
	AshfallDraw::Icon(C, TEXT("search"), FVector2f(11.f, 13.f), FVector2f(13.f, 13.f), bFocus ? CyanBright() : Grey());
	Section(C, FVector2f(258.f, -4.f), FVector2f(BodyW - 258.f, BodyH + 4.f));
	const FSlateFontInfo F = FontPx(EFace::CapsMedium, 11.f, 0.3f, false);
	AshfallDraw::Text(C, AshfallDraw::Ellipsize(TEXT("archive://ward/") + Address, F, BodyW - 280.f), F, FVector2f(BodyW - 12.f - FMath::Min(BodyW - 280.f, AshfallDraw::Measure(TEXT("archive://ward/") + Address, F).X), BodyH - 18.f), Grey());
}

void UAshfallAnchorSlateApp::PaintRow(AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& S, const FBox2f& Rc) const
{
	AshfallDevice::RowFrame(C, Rc, S);
	FString Label;
	FLinearColor Col = White();
	FString Icon = TEXT("link");
	if (Cell.Id == TEXT("slate-back")) { Label = TEXT("Back"); Icon = TEXT("back"); }
	else if (Cell.Id.StartsWith(TEXT("slate-hit-")))
	{
		const int32 Idx = FCString::Atoi(*Cell.Id.Mid(10));
		if (Results.IsValidIndex(Idx) && Results[Idx])
		{
			const FAshfallSlatePage* P = Results[Idx];
			Label = P->Title;
			Icon = TEXT("search");
			Col = Archive.IsOpen(*P) ? White() : Grey();
		}
	}
	else
	{
		const int32 Idx = FCString::Atoi(*Cell.Id.Mid(11));
		if (Doc.Links.IsValidIndex(Idx))
		{
			const TPair<FString, FString>& L = Doc.Links[Idx];
			Label = L.Value.IsEmpty() ? L.Key : L.Value;
			const FAshfallSlatePage* P = Archive.Find(L.Key);
			Col = P && !Archive.IsOpen(*P) ? Grey() : Cyan();
		}
	}
	AshfallDraw::Icon(C, Icon, Rc.Min + FVector2f(6.f, 6.f), FVector2f(14.f, 14.f), Col);
	const FSlateFontInfo RF = FontPx(EFace::TextMedium, 14.f, 0.f, false);
	AshfallDraw::Text(C, AshfallDraw::Ellipsize(Label, RF, Rc.GetSize().X - 32.f), RF, Rc.Min + FVector2f(26.f, 4.f), Col);
}

void UAshfallAnchorSlateApp::FocusContent() { if (Cells) Cells->Focus(GetOwningPlayer()); }

void UAshfallAnchorSlateApp::AppendHints(TArray<FAshfallAnchorHint>& Out) const
{
	Out.Add(Hint({ TEXT("Enter") }, TEXT("Open")));
	Out.Add(Hint({ TEXT("↑"), TEXT("↓") }, TEXT("Move")));
}

void UAshfallAnchorSlateApp::AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const { if (Cells) Cells->AppendQa(const_cast<UAshfallAnchorSlateApp*>(this), FString(), Out); }

void UAshfallAnchorSlateApp::AppendStateQa(const TSharedRef<FJsonObject>& Out) const
{
	Out->SetBoolField(TEXT("loaded"), bLoaded && Archive.Pages().Num() > 0);
	Out->SetNumberField(TEXT("pages"), Archive.Pages().Num());
	Out->SetStringField(TEXT("address"), Address);
	Out->SetStringField(TEXT("title"), Doc.Title);
	Out->SetBoolField(TEXT("sealed"), Doc.bSealed);
	Out->SetNumberField(TEXT("links"), Doc.Links.Num());
	Out->SetNumberField(TEXT("blocks"), Doc.Blocks.Num());
	Out->SetNumberField(TEXT("results"), Results.Num());
	Out->SetStringField(TEXT("answer"), Answer);
}

bool UAshfallAnchorSlateApp::HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError)
{
	FString V;
	if (Verb == TEXT("navigate") && Args.IsValid() && Args->TryGetStringField(TEXT("address"), V)) { Navigate(V); return true; }
	if (Verb == TEXT("ask") && Args.IsValid() && Args->TryGetStringField(TEXT("question"), V)) { Ask(V); return true; }
	return false;
}
