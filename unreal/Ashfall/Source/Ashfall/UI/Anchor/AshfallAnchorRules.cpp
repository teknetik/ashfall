#include "UI/Anchor/AshfallAnchorRules.h"

#include "Game/AshfallGameTypes.h"

namespace AshfallAnchorRules
{
	// ================================================================ bar
	const TArray<EAshfallAnchorApp>& Bar()
	{
		static const TArray<EAshfallAnchorApp> Apps = {
			EAshfallAnchorApp::Inventory, EAshfallAnchorApp::Equipment, EAshfallAnchorApp::Implants, EAshfallAnchorApp::Stats, EAshfallAnchorApp::Craft,
			EAshfallAnchorApp::Map, EAshfallAnchorApp::Journal, EAshfallAnchorApp::Diagnostics, EAshfallAnchorApp::Assistant };
		return Apps;
	}

	FString Id(EAshfallAnchorApp App)
	{
		switch (App)
		{
		case EAshfallAnchorApp::Inventory: return TEXT("inventory");
		case EAshfallAnchorApp::Equipment: return TEXT("equipment");
		case EAshfallAnchorApp::Implants: return TEXT("implants");
		case EAshfallAnchorApp::Stats: return TEXT("stats");
		case EAshfallAnchorApp::Craft: return TEXT("craft");
		case EAshfallAnchorApp::Map: return TEXT("map");
		case EAshfallAnchorApp::Journal: return TEXT("journal");
		case EAshfallAnchorApp::Diagnostics: return TEXT("lattice");
		default: return TEXT("slate");
		}
	}

	FString ElementName(EAshfallAnchorApp App) { return TEXT("lattice-app-") + Id(App); }

	bool TryParse(const FString& ElementOrId, EAshfallAnchorApp& OutApp)
	{
		for (EAshfallAnchorApp App : Bar())
		{
			if (ElementOrId == ElementName(App) || ElementOrId == Id(App) || ElementOrId.Equals(Label(App), ESearchCase::IgnoreCase))
			{
				OutApp = App;
				return true;
			}
		}
		OutApp = EAshfallAnchorApp::Inventory;
		return false;
	}

	FString Label(EAshfallAnchorApp App)
	{
		static const TCHAR* Names[] = { TEXT("Inventory"), TEXT("Equipment"), TEXT("Implants"), TEXT("Stats"), TEXT("Craft"), TEXT("Map"),
			TEXT("Journal"), TEXT("Diagnostics"), TEXT("Assistant") };
		const int32 I = static_cast<int32>(App);
		return I >= 0 && I < 9 ? Names[I] : TEXT("");
	}

	FString Icon(EAshfallAnchorApp App)
	{
		static const TCHAR* Names[] = { TEXT("inventory"), TEXT("equipment"), TEXT("implants"), TEXT("stats"), TEXT("craft"), TEXT("map"),
			TEXT("journal"), TEXT("diagnostics"), TEXT("assistant") };
		const int32 I = static_cast<int32>(App);
		return I >= 0 && I < 9 ? Names[I] : TEXT("misc");
	}

	FString Key(EAshfallAnchorApp App)
	{
		switch (App)
		{
		case EAshfallAnchorApp::Inventory: return TEXT("Tab");
		case EAshfallAnchorApp::Map: return TEXT("M");
		case EAshfallAnchorApp::Journal: return TEXT("J");
		case EAshfallAnchorApp::Diagnostics: return TEXT("F1");
		case EAshfallAnchorApp::Assistant: return TEXT("L");
		default: return FString();
		}
	}

	bool IsPackPage(EAshfallAnchorApp App) { return static_cast<int32>(App) <= static_cast<int32>(EAshfallAnchorApp::Craft); }

	FString CloseKey(EAshfallAnchorApp App) { return IsPackPage(App) ? FString(TEXT("Tab")) : Key(App); }

	EAshfallAnchorApp Step(EAshfallAnchorApp From, int32 InStep)
	{
		const TArray<EAshfallAnchorApp>& B = Bar();
		int32 I = B.IndexOfByKey(From);
		if (I == INDEX_NONE)
		{
			I = 0;
		}
		const int32 N = B.Num();
		return B[((I + InStep) % N + N) % N];
	}

	EAshfallAnchorApp Step(EAshfallAnchorApp From, int32 InStep, TFunctionRef<bool(EAshfallAnchorApp)> Usable)
	{
		const int32 Dir = InStep < 0 ? -1 : 1;
		EAshfallAnchorApp Next = From;
		for (int32 I = 0; I < Bar().Num(); ++I)
		{
			Next = Step(Next, Dir);
			if (Usable(Next))
			{
				return Next;
			}
		}
		return From;
	}

	// ---------------------------------------------------------------- hints
	namespace
	{
		void AddKey(FAshfallAnchorHint& H, const FString& Key, const FString& Join)
		{
			if (H.Keys.Num() > 0)
			{
				H.Joins.Add(Join);
			}
			H.Keys.Add(Key);
		}

		void ExpandPiece(const FString& InPiece, FAshfallAnchorHint& H, const FString& Join)
		{
			const FString P = InPiece.TrimStartAndEnd();
			if (P.IsEmpty())
			{
				return;
			}
			if (P.Equals(TEXT("Drag"), ESearchCase::IgnoreCase)) { AddKey(H, TEXT("mouse-left"), Join); return; }
			if (P.Equals(TEXT("Wheel"), ESearchCase::IgnoreCase)) { AddKey(H, TEXT("mouse-wheel"), Join); return; }
			if (P.Equals(TEXT("arrows"), ESearchCase::IgnoreCase) || P == TEXT("←→") || P == TEXT("← →"))
			{
				AddKey(H, TEXT("←"), Join);
				AddKey(H, TEXT("→"), FString());
				return;
			}
			if (P == TEXT("↑↓") || P == TEXT("↑ ↓")) { AddKey(H, TEXT("↑"), Join); AddKey(H, TEXT("↓"), FString()); return; }
			if (P == TEXT("+−") || P == TEXT("+ −") || P == TEXT("+-") || P == TEXT("+ -")) { AddKey(H, TEXT("+"), Join); AddKey(H, TEXT("−"), FString()); return; }
			int32 Dash = INDEX_NONE;
			if (P.FindChar(TEXT('–'), Dash) && Dash > 0 && Dash < P.Len() - 1)
			{
				AddKey(H, P.Left(Dash).TrimStartAndEnd(), Join);
				AddKey(H, P.Mid(Dash + 1).TrimStartAndEnd(), TEXT("–"));
				return;
			}
			for (const TCHAR* Mod : { TEXT("Alt "), TEXT("Ctrl "), TEXT("Shift ") })
			{
				if (P.StartsWith(Mod, ESearchCase::CaseSensitive) && P.Len() > FCString::Strlen(Mod))
				{
					AddKey(H, FString(Mod).TrimEnd(), Join);
					ExpandPiece(P.Mid(FCString::Strlen(Mod)), H, TEXT("+"));
					return;
				}
			}
			AddKey(H, P, Join);
		}

		/** Splits at runs of three or more spaces or a newline. */
		TArray<FString> SplitItems(const FString& Text)
		{
			TArray<FString> Out;
			FString Cur;
			int32 Spaces = 0;
			auto Flush = [&]() { if (!Cur.TrimStartAndEnd().IsEmpty()) { Out.Add(Cur.TrimStartAndEnd()); } Cur.Reset(); };
			for (int32 I = 0; I < Text.Len(); ++I)
			{
				const TCHAR C = Text[I];
				if (C == TEXT('\n'))
				{
					Flush();
					Spaces = 0;
					continue;
				}
				if (C == TEXT(' '))
				{
					++Spaces;
					continue;
				}
				if (Spaces >= 3)
				{
					Flush();
				}
				else
				{
					for (int32 S = 0; S < Spaces; ++S)
					{
						Cur.AppendChar(TEXT(' '));
					}
				}
				Spaces = 0;
				Cur.AppendChar(C);
			}
			Flush();
			return Out;
		}
	}

	EAshfallHintClass ClassifyHint(const FString& InLabel)
	{
		const FString L = InLabel.TrimStartAndEnd();
		if (L.Contains(TEXT("close"), ESearchCase::IgnoreCase))
		{
			return EAshfallHintClass::Close;
		}
		auto Any = [&L](std::initializer_list<const TCHAR*> Words)
		{
			for (const TCHAR* W : Words)
			{
				if (L.Equals(W, ESearchCase::IgnoreCase))
				{
					return true;
				}
			}
			return false;
		};
		if (Any({ TEXT("Mission"), TEXT("Move"), TEXT("Browse"), TEXT("Tools"), TEXT("Slot"), TEXT("Pack"), TEXT("Actions"), TEXT("Back"), TEXT("Into"),
			TEXT("Leave"), TEXT("Application"), TEXT("Switch app"), TEXT("Back / forward"), TEXT("Next field") }))
		{
			return EAshfallHintClass::Nav;
		}
		if (Any({ TEXT("Select"), TEXT("Open"), TEXT("You"), TEXT("Tracked"), TEXT("To the pack") }) || L.StartsWith(TEXT("Made at "), ESearchCase::IgnoreCase))
		{
			return EAshfallHintClass::Confirm;
		}
		if (Any({ TEXT("Track"), TEXT("Pin"), TEXT("Take all"), TEXT("Scroll"), TEXT("Hotbar"), TEXT("Move to"), TEXT("Lock"), TEXT("Unlock") }))
		{
			return EAshfallHintClass::ScreenKey;
		}
		return EAshfallHintClass::Action;
	}

	TArray<FAshfallAnchorHint> ParseHints(const FString& Footer)
	{
		TArray<FAshfallAnchorHint> List;
		if (Footer.TrimStartAndEnd().IsEmpty())
		{
			return List;
		}
		for (const FString& Part : SplitItems(Footer.TrimStartAndEnd()))
		{
			FAshfallAnchorHint H;
			int32 Dot = Part.Find(TEXT(" · "), ESearchCase::CaseSensitive);
			if (Dot < 0)
			{
				H.Label = Part;
				H.Class = EAshfallHintClass::Confirm;
				List.Add(H);
				continue;
			}
			const FString KeySpec = Part.Left(Dot);
			H.Label = Part.Mid(Dot + 3).TrimStartAndEnd();
			TArray<FString> Alts;
			KeySpec.ParseIntoArray(Alts, TEXT(" / "), true);
			for (int32 A = 0; A < Alts.Num(); ++A)
			{
				TArray<FString> Chords;
				Alts[A].ParseIntoArray(Chords, TEXT(" + "), true);
				for (int32 C = 0; C < Chords.Num(); ++C)
				{
					ExpandPiece(Chords[C], H, C > 0 ? FString(TEXT("+")) : (A > 0 ? FString(TEXT("/")) : FString()));
				}
			}
			H.Class = ClassifyHint(H.Label);
			List.Add(H);
		}
		return List;
	}

	bool IsCloseHint(const FAshfallAnchorHint& Hint)
	{
		return Hint.Class == EAshfallHintClass::Close || Hint.Label.Contains(TEXT("close"), ESearchCase::IgnoreCase);
	}

	// ================================================================ inventory layout
	int32 CellCount(int32 Entries, int32 Capacity, bool bFiltered)
	{
		return bFiltered || Capacity <= 0 ? FMath::Max(0, Entries) : FMath::Max(Entries, Capacity);
	}

	float BoxFor(FVector2f Stage, int32 Column)
	{
		const int32 N = FMath::Max(1, Column);
		const float Fit = (Stage.Y - (N - 1) * MinBoxGap) / N;
		return FMath::Clamp(FMath::Min(Fit, Stage.X * 0.2f), MinBoxSize, BoxSize);
	}

	namespace
	{
		void Column(TArray<FBox2f>& Into, int32 Start, int32 Count, float X, float Height, float Box)
		{
			if (Count <= 0)
			{
				return;
			}
			const float Free = FMath::Max(0.f, Height - Box);
			const float Pitch = Count > 1 ? FMath::Min(Free / (Count - 1), Box * MaxBoxPitch) : 0.f;
			const float Top = (Height - Box - Pitch * (Count - 1)) * 0.5f;
			for (int32 I = 0; I < Count; ++I)
			{
				const float Y = FMath::Max(0.f, Top + Pitch * I);
				Into[Start + I] = FBox2f(FVector2f(X, Y), FVector2f(X + Box, Y + Box));
			}
		}
	}

	TArray<FBox2f> FigureBoxes(FVector2f Stage, float Box, int32 Left, int32 Right)
	{
		TArray<FBox2f> Rects;
		Rects.SetNum(FMath::Max(0, Left) + FMath::Max(0, Right));
		Column(Rects, 0, Left, 0.f, Stage.Y, Box);
		Column(Rects, FMath::Max(0, Left), Right, FMath::Max(0.f, Stage.X - Box), Stage.Y, Box);
		return Rects;
	}

	FBox2f FigureArea(FVector2f Stage, float Box, float Gap)
	{
		const float X = Box + Gap;
		return FBox2f(FVector2f(X, 0.f), FVector2f(X + FMath::Max(1.f, Stage.X - 2.f * (Box + Gap)), FMath::Max(1.f, Stage.Y)));
	}

	bool BarNeedsIcons(float WidestLabel, float BarWidth, int32 Entries, float Chrome)
	{
		return WidestLabel > BarWidth / FMath::Max(1, Entries) - Chrome + 0.5f;
	}

	int32 FitCount(const TArray<float>& Widths, float Available, float Gap)
	{
		float Used = 0.f;
		for (int32 I = 0; I < Widths.Num(); ++I)
		{
			Used += Widths[I] + (I > 0 ? Gap : 0.f);
			if (Used > Available)
			{
				return I;
			}
		}
		return Widths.Num();
	}

	int32 FitByClass(const TArray<float>& Widths, const TArray<int32>& Priorities, float Available, float Gap, TArray<bool>& OutKept)
	{
		const int32 N = Widths.Num();
		OutKept.Init(true, N);
		if (N == 0)
		{
			return 0;
		}
		int32 Active = N;
		float Total = 0.f;
		for (float W : Widths)
		{
			Total += W;
		}
		while (Active > 0 && Total + (Active - 1) * Gap > Available + 0.5f)
		{
			int32 Drop = -1, Worst = -1;
			for (int32 I = 0; I < N; ++I)
			{
				if (!OutKept[I])
				{
					continue;
				}
				const int32 P = Priorities.IsValidIndex(I) ? Priorities[I] : 1;
				if (P <= 0)
				{
					continue;
				}
				if (P >= Worst)
				{
					Worst = P;
					Drop = I;
				}
			}
			if (Drop < 0)
			{
				break;
			}
			OutKept[Drop] = false;
			--Active;
			Total -= Widths[Drop];
		}
		return Active;
	}

	FBox2f FitRect(const FBox2f& Area, float Aspect)
	{
		const FVector2f S = Area.GetSize();
		if (Aspect <= 0.f || FMath::IsNaN(Aspect) || S.X <= 0.f || S.Y <= 0.f)
		{
			return Area;
		}
		float W = S.X, H = W / Aspect;
		if (H > S.Y)
		{
			H = S.Y;
			W = H * Aspect;
		}
		const FVector2f Min(Area.Min.X + (S.X - W) * 0.5f, Area.Min.Y + (S.Y - H) * 0.5f);
		return FBox2f(Min, Min + FVector2f(W, H));
	}

	FVector2f LeaderStart(const FBox2f& Box, bool bRightColumn)
	{
		return FVector2f(bRightColumn ? Box.Min.X : Box.Max.X, Box.GetCenter().Y);
	}

	TArray<FVector2f> Route(FVector2f A, FVector2f B, bool bVertical, float Stub)
	{
		TArray<FVector2f> Out;
		const FVector2f D = B - A;
		const float Along = FMath::Abs(bVertical ? D.Y : D.X), Across = FMath::Abs(bVertical ? D.X : D.Y);
		const float SAlong = FMath::Sign(bVertical ? D.Y : D.X), SAcross = FMath::Sign(bVertical ? D.X : D.Y);
		auto At = [&](float Al, float Ac) { return bVertical ? FVector2f(A.X + SAcross * Ac, A.Y + SAlong * Al) : FVector2f(A.X + SAlong * Al, A.Y + SAcross * Ac); };
		Out.Add(A);
		if (Along >= Across)
		{
			if (Along - Across > 0.01f)
			{
				Out.Add(At(Along - Across, 0.f));
			}
		}
		else
		{
			const float S = FMath::Clamp(Stub, 0.f, Along);
			if (S > 0.01f)
			{
				Out.Add(At(S, 0.f));
			}
			if (Along - S > 0.01f)
			{
				Out.Add(At(Along, Along - S));
			}
		}
		if ((Out.Last() - B).SizeSquared() > 0.0001f)
		{
			Out.Add(B);
		}
		return Out;
	}

	FVector2f ClampInto(FVector2f P, const FBox2f& R, float Inset)
	{
		const FVector2f S = R.GetSize();
		const float Ix = FMath::Min(Inset, S.X * 0.5f), Iy = FMath::Min(Inset, S.Y * 0.5f);
		return FVector2f(FMath::Clamp(P.X, R.Min.X + Ix, R.Max.X - Ix), FMath::Clamp(P.Y, R.Min.Y + Iy, R.Max.Y - Iy));
	}

	float WholeRows(float Available, float RowHeight, float Padding)
	{
		if (RowHeight <= 0.f || FMath::IsNaN(Available))
		{
			return FMath::Max(0.f, Available - Padding);
		}
		return FMath::Max(0.f, FMath::FloorToFloat(FMath::Max(0.f, Available - Padding) / RowHeight)) * RowHeight;
	}

	float ClampScroll(float Offset, float Content, float Viewport)
	{
		return FMath::Clamp(Offset, 0.f, FMath::Max(0.f, Content - Viewport));
	}

	FVector2f ScrollThumb(float Offset, float Content, float Viewport, float TrackHeight, float MinThumb)
	{
		if (Content <= Viewport + 0.5f || Content <= 0.f || TrackHeight <= 0.f)
		{
			return FVector2f::ZeroVector;
		}
		const float H = FMath::Clamp(TrackHeight * Viewport / Content, FMath::Min(MinThumb, TrackHeight), TrackHeight);
		const float Range = FMath::Max(1.f, Content - Viewport);
		const float Top = (TrackHeight - H) * FMath::Clamp(ClampScroll(Offset, Content, Viewport) / Range, 0.f, 1.f);
		return FVector2f(Top, H);
	}

	// ================================================================ items
	FString KindOf(const FAshfallItemSpec& Item)
	{
		auto T = [&Item](const TCHAR* Tag) { return Item.HasTag(Tag); };
		if (T(TEXT("weapon:primary"))) return TEXT("Primary weapon");
		if (T(TEXT("weapon:secondary"))) return TEXT("Sidearm");
		if (T(TEXT("weapon"))) return TEXT("Weapon");
		if (T(TEXT("weapon_mod"))) return TEXT("Weapon mod");
		if (T(TEXT("augmentation")) || T(TEXT("implant_mod"))) return TEXT("Augmentation");
		if (T(TEXT("implant"))) return TEXT("Implant");
		if (T(TEXT("armour_mod"))) return TEXT("Armour component");
		if (T(TEXT("pack_mod"))) return TEXT("Pack component");
		if (T(TEXT("armour"))) return TEXT("Armour");
		if (T(TEXT("storage")) || T(TEXT("backpack"))) return TEXT("Pack");
		if (T(TEXT("consumable"))) return TEXT("Consumable");
		if (T(TEXT("ammo"))) return TEXT("Ammunition");
		if (T(TEXT("magazine"))) return TEXT("Magazine");
		if (T(TEXT("quest"))) return TEXT("Mission item");
		if (T(TEXT("key"))) return TEXT("Key");
		if (T(TEXT("tool"))) return TEXT("Tool");
		if (T(TEXT("refined"))) return TEXT("Refined material");
		if (T(TEXT("component"))) return TEXT("Component");
		if (T(TEXT("salvage"))) return TEXT("Salvage");
		if (T(TEXT("material"))) return TEXT("Material");
		return TEXT("Item");
	}

	FString KindIcon(const FAshfallItemSpec& Item)
	{
		const FString K = KindOf(Item);
		if (K == TEXT("Primary weapon") || K == TEXT("Weapon")) return TEXT("primary");
		if (K == TEXT("Sidearm")) return TEXT("secondary");
		if (K == TEXT("Weapon mod")) return TEXT("module");
		if (K == TEXT("Augmentation") || K == TEXT("Implant")) return TEXT("implant");
		if (K == TEXT("Armour component") || K == TEXT("Armour")) return TEXT("armour");
		if (K == TEXT("Pack component")) return TEXT("pouch");
		if (K == TEXT("Pack")) return TEXT("back-pack");
		if (K == TEXT("Consumable")) return TEXT("consumables");
		if (K == TEXT("Mission item") || K == TEXT("Key")) return TEXT("mission");
		if (K == TEXT("Tool")) return TEXT("craft");
		if (K == TEXT("Refined material") || K == TEXT("Component") || K == TEXT("Salvage") || K == TEXT("Material")) return TEXT("materials");
		return TEXT("misc");
	}

	ESort NextSort(ESort Sort) { return static_cast<ESort>((static_cast<int32>(Sort) + 1) % static_cast<int32>(ESort::Num)); }

	FString SortLabel(ESort Sort)
	{
		switch (Sort)
		{
		case ESort::Name: return TEXT("Name");
		case ESort::Weight: return TEXT("Weight");
		case ESort::Count: return TEXT("Count");
		default: return TEXT("Catalog");
		}
	}

	TArray<const FAshfallItemSpec*> Sorted(const TArray<const FAshfallItemSpec*>& Items, ESort Sort, TFunctionRef<int32(FName)> Quantity)
	{
		TArray<TPair<const FAshfallItemSpec*, int32>> List;
		for (const FAshfallItemSpec* Item : Items)
		{
			if (Item)
			{
				List.Emplace(Item, List.Num());
			}
		}
		TArray<int32> Counts;
		Counts.SetNum(List.Num());
		for (int32 I = 0; I < List.Num(); ++I)
		{
			Counts[I] = Sort == ESort::Count ? Quantity(List[I].Key->Id) : 0;
		}
		auto NameOf = [](const FAshfallItemSpec* S) { return S->Name.IsEmpty() ? S->Id.ToString() : S->Name; };
		List.StableSort([&](const TPair<const FAshfallItemSpec*, int32>& A, const TPair<const FAshfallItemSpec*, int32>& B)
		{
			switch (Sort)
			{
			case ESort::Name:
			{
				const int32 C = NameOf(A.Key).Compare(NameOf(B.Key), ESearchCase::IgnoreCase);
				return C != 0 ? C < 0 : A.Value < B.Value;
			}
			case ESort::Weight:
				return A.Key->WeightKg != B.Key->WeightKg ? A.Key->WeightKg > B.Key->WeightKg : A.Value < B.Value;
			case ESort::Count:
				return Counts[A.Value] != Counts[B.Value] ? Counts[A.Value] > Counts[B.Value] : A.Value < B.Value;
			default:
				return A.Value < B.Value;
			}
		});
		TArray<const FAshfallItemSpec*> Out;
		for (const auto& P : List)
		{
			Out.Add(P.Key);
		}
		return Out;
	}

	const TArray<FString>& FilterIds()
	{
		static const TArray<FString> Ids = { TEXT("all"), TEXT("supplies"), TEXT("salvage"), TEXT("refined"), TEXT("mods") };
		return Ids;
	}

	FString FilterLabel(const FString& FilterId)
	{
		if (FilterId == TEXT("supplies")) return TEXT("Supplies");
		if (FilterId == TEXT("salvage")) return TEXT("Salvage");
		if (FilterId == TEXT("refined")) return TEXT("Refined");
		if (FilterId == TEXT("mods")) return TEXT("Mods");
		return TEXT("All");
	}

	bool FilterContains(const FString& FilterId, const FAshfallItemSpec& Item)
	{
		if (FilterId == TEXT("supplies")) return Item.HasTag(TEXT("consumable"));
		if (FilterId == TEXT("salvage")) return Item.HasTag(TEXT("salvage"));
		if (FilterId == TEXT("refined")) return Item.HasTag(TEXT("refined"));
		if (FilterId == TEXT("mods")) return Item.HasTag(TEXT("weapon_mod")) || Item.HasTag(TEXT("augmentation")) || Item.HasTag(TEXT("armour_mod"));
		return true;
	}

	const TArray<FString>& WornLeft()
	{
		static const TArray<FString> S = { TEXT("armour_head"), TEXT("armour_chest"), TEXT("sling"), TEXT("armour_legs"), TEXT("primary") };
		return S;
	}

	const TArray<FString>& WornRight()
	{
		static const TArray<FString> S = { TEXT("storage"), TEXT("armour_arms"), TEXT("armour_hands"), TEXT("belt"), TEXT("armour_feet"), TEXT("secondary") };
		return S;
	}

	// ================================================================ body map
	bool BodyAnchor(const FString& SlotId, bool bImplants, FVector2f& OutUv, bool& bOutRight)
	{
		// Parts measured on the kit's vitals-figure (24-unit grid; the figure spans x 5.5-18.5, y 2.5-21): the same parts
		// and sides as Unity's AnatomyLayout anchors on ImplantBody.png.
		FString Part = SlotId;
		Part.RemoveFromStart(TEXT("armour_"));
		Part.RemoveFromStart(TEXT("implant_"));
		struct FPart { const TCHAR* Name; float X, Y; bool bRight; };
		static const FPart Implant[] = {
			{ TEXT("head"), 12.f, 3.2f, false }, { TEXT("eye"), 12.9f, 4.4f, true }, { TEXT("arms"), 16.f, 9.2f, true }, { TEXT("chest"), 12.f, 9.6f, false },
			{ TEXT("wrist"), 17.4f, 13.2f, true }, { TEXT("waist"), 12.f, 13.6f, false }, { TEXT("hand"), 17.8f, 13.9f, true },
			{ TEXT("legs"), 10.2f, 17.4f, false }, { TEXT("feet"), 14.8f, 20.6f, true } };
		static const FPart Armour[] = {
			{ TEXT("head"), 12.f, 3.2f, false }, { TEXT("arms"), 16.f, 9.2f, true }, { TEXT("chest"), 12.f, 9.6f, false }, { TEXT("storage"), 14.6f, 7.6f, true },
			{ TEXT("belt"), 13.4f, 14.2f, true }, { TEXT("sling"), 9.4f, 7.8f, false }, { TEXT("hands"), 17.8f, 13.9f, true },
			{ TEXT("legs"), 10.2f, 17.4f, false }, { TEXT("feet"), 14.8f, 20.6f, true } };
		const TArrayView<const FPart> Parts = bImplants ? MakeArrayView(Implant) : MakeArrayView(Armour);
		for (const FPart& P : Parts)
		{
			if (Part == P.Name)
			{
				OutUv = FVector2f((P.X - 5.5f) / 13.f, (P.Y - 2.5f) / 18.5f);
				bOutRight = P.bRight;
				return true;
			}
		}
		return false;
	}

	TArray<FAshfallBodyBox> ArrangeBodyMap(const TArray<FString>& Slots, bool bImplants, FVector2f Map, const FBox2f& Figure,
		float BoxWidth, float BoxHeight, float MinHeight, float Gap)
	{
		TArray<FAshfallBodyBox> Out;
		const FVector2f FS = Figure.GetSize();
		int32 Unplaced = 0;
		for (const FString& Slot : Slots)
		{
			FAshfallBodyBox B;
			B.Slot = Slot;
			FVector2f Uv(0.5f, 0.5f);
			bool bRight = false;
			if (!BodyAnchor(Slot, bImplants, Uv, bRight))
			{
				// a slot the map has no part for: down the middle line, alternating sides
				Uv = FVector2f(0.5f, (Unplaced + 1) / 8.f);
				bRight = (Unplaced++ % 2) == 1;
			}
			B.bRight = bRight;
			B.Dot = Figure.Min + Uv * FS;
			Out.Add(B);
		}
		for (int32 Side = 0; Side < 2; ++Side)
		{
			TArray<int32> Idx;
			for (int32 I = 0; I < Out.Num(); ++I)
			{
				if (Out[I].bRight == (Side == 1))
				{
					Idx.Add(I);
				}
			}
			if (Idx.Num() == 0)
			{
				continue;
			}
			Idx.StableSort([&](int32 A, int32 B) { return Out[A].Dot.Y < Out[B].Dot.Y; });
			const int32 N = Idx.Num();
			const float H = FMath::Clamp((Map.Y - (N - 1) * Gap) / N, FMath::Min(MinHeight, BoxHeight), BoxHeight);
			// Each box centred on its dot, then pushed down so none overlaps the one above, then up from the bottom edge.
			TArray<float> Top;
			Top.SetNum(N);
			for (int32 K = 0; K < N; ++K)
			{
				Top[K] = FMath::Clamp(Out[Idx[K]].Dot.Y - H * 0.5f, 0.f, FMath::Max(0.f, Map.Y - H));
			}
			for (int32 K = 1; K < N; ++K)
			{
				Top[K] = FMath::Max(Top[K], Top[K - 1] + H + Gap);
			}
			const float Bottom = FMath::Max(Map.Y, N * H + (N - 1) * Gap);
			if (Top[N - 1] + H > Bottom)
			{
				Top[N - 1] = Bottom - H;
				for (int32 K = N - 2; K >= 0; --K)
				{
					Top[K] = FMath::Min(Top[K], Top[K + 1] - H - Gap);
				}
			}
			for (int32 K = 0; K < N; ++K)
			{
				FAshfallBodyBox& B = Out[Idx[K]];
				const float X = Side == 1 ? Map.X - BoxWidth : 0.f;
				B.Box = FBox2f(FVector2f(X, Top[K]), FVector2f(X + BoxWidth, Top[K] + H));
				B.LeaderStart = LeaderStart(B.Box, Side == 1);
			}
		}
		return Out;
	}

	// ================================================================ HUD
	float Bearing(float Dx, float Dz)
	{
		if (FMath::Abs(Dx) < 1e-6f && FMath::Abs(Dz) < 1e-6f)
		{
			return 0.f;
		}
		const float B = FMath::RadiansToDegrees(FMath::Atan2(Dx, Dz));
		return B < 0.f ? B + 360.f : B;
	}

	float Delta(float Heading, float InBearing) { return FMath::FindDeltaAngleDegrees(Heading, InBearing); }
	float HalfSpan(float Width) { return Width * 0.5f / PixelsPerDegree; }
	float TapeX(float InDelta, float Width) { return Width * 0.5f + InDelta * PixelsPerDegree; }

	float MarkerX(float InDelta, float Width, bool& bOutOffTape)
	{
		const float Limit = FMath::Max(0.f, HalfSpan(Width) - CompassEdgeInset / PixelsPerDegree);
		bOutOffTape = FMath::Abs(InDelta) > Limit;
		return TapeX(FMath::Clamp(InDelta, -Limit, Limit), Width);
	}

	FString HeadingText(float Heading)
	{
		int32 D = FMath::RoundToInt(FMath::Fmod(FMath::Fmod(Heading, 360.f) + 360.f, 360.f));
		if (D >= 360)
		{
			D -= 360;
		}
		return FString::Printf(TEXT("%03d°"), D);
	}

	FString Cardinal(float InBearing)
	{
		static const TCHAR* Names[] = { TEXT("N"), TEXT("NE"), TEXT("E"), TEXT("SE"), TEXT("S"), TEXT("SW"), TEXT("W"), TEXT("NW") };
		const float B = FMath::Fmod(FMath::Fmod(InBearing, 360.f) + 360.f, 360.f);
		return Names[FMath::RoundToInt(B / 45.f) % 8];
	}

	FString Distance(float Metres)
	{
		if (FMath::IsNaN(Metres) || Metres < 0.f)
		{
			return FString();
		}
		if (Metres >= 1000.f)
		{
			return FString::Printf(TEXT("%.1f km"), FMath::RoundToInt(Metres / 100.f) / 10.f);
		}
		const int32 Whole = FMath::RoundToInt(Metres);
		return Whole < 1 ? FString(TEXT("< 1 m")) : FString::Printf(TEXT("%d m"), Whole);
	}

	int32 DistanceKey(float Metres)
	{
		if (FMath::IsNaN(Metres) || Metres < 0.f)
		{
			return -1;
		}
		if (Metres >= 1000.f)
		{
			return 1000000 + FMath::RoundToInt(Metres / 100.f);
		}
		return FMath::Max(0, FMath::RoundToInt(Metres));
	}

	bool Repeats(const FString& Line, const FString& InShown)
	{
		if (Line.IsEmpty() || InShown.IsEmpty())
		{
			return false;
		}
		const FString Shown = InShown.TrimStartAndEnd();
		return Shown.Len() >= 6 && Line.Contains(Shown, ESearchCase::CaseSensitive);
	}

	FString Counted(const FString& Text, int32 Count) { return Count > 1 ? FString::Printf(TEXT("%s  ×%d"), *Text, Count) : Text; }

	bool Developer(const FString& Line) { return Line.StartsWith(TEXT("Dev:"), ESearchCase::CaseSensitive); }

	FString StripTags(const FString& Text)
	{
		FString Out;
		for (int32 I = 0; I < Text.Len(); ++I)
		{
			if (Text[I] == TEXT('<'))
			{
				int32 J = I + 1;
				bool bTag = J < Text.Len() && (FChar::IsAlpha(Text[J]) || Text[J] == TEXT('/'));
				while (bTag && J < Text.Len() && Text[J] != TEXT('>') && Text[J] != TEXT('<'))
				{
					++J;
				}
				if (bTag && J < Text.Len() && Text[J] == TEXT('>'))
				{
					I = J;
					continue;
				}
			}
			Out.AppendChar(Text[I]);
		}
		return Out;
	}

	bool LineDone(const FString& Line, bool& bOutCounted)
	{
		bOutCounted = false;
		int32 Slash = INDEX_NONE;
		if (Line.IsEmpty() || !Line.FindLastChar(TEXT('/'), Slash) || Slash <= 0)
		{
			return false;
		}
		int32 A = Slash - 1;
		while (A >= 0 && Line[A] == TEXT(' ')) --A;
		const int32 AEnd = A;
		while (A >= 0 && FChar::IsDigit(Line[A])) --A;
		int32 B = Slash + 1;
		while (B < Line.Len() && Line[B] == TEXT(' ')) ++B;
		const int32 BStart = B;
		while (B < Line.Len() && FChar::IsDigit(Line[B])) ++B;
		if (AEnd < 0 || A == AEnd || B == BStart)
		{
			return false;
		}
		const int32 Have = FCString::Atoi(*Line.Mid(A + 1, AEnd - A));
		const int32 Need = FCString::Atoi(*Line.Mid(BStart, B - BStart));
		bOutCounted = true;
		return Need > 0 && Have >= Need;
	}

	FString SplitMission(const FString& Objective, TArray<FAshfallMissionLine>& OutLines, int32& OutMore)
	{
		OutLines.Reset();
		OutMore = 0;
		if (Objective.IsEmpty())
		{
			return FString();
		}
		TArray<FString> Parts;
		Objective.ParseIntoArray(Parts, TEXT("\n"), false);
		const FString First = Parts.Num() > 0 ? StripTags(Parts[0]).TrimStartAndEnd() : FString();
		int32 Total = 0;
		for (int32 I = 1; I < Parts.Num(); ++I)
		{
			FString T = StripTags(Parts[I]).TrimStartAndEnd();
			while (T.Len() > 0 && (T[0] == TEXT('•') || T[0] == TEXT('-') || T[0] == TEXT('*') || T[0] == TEXT('·') || T[0] == TEXT(' ') || T[0] == TEXT('\t')))
			{
				T.RemoveAt(0);
			}
			T.TrimStartAndEndInline();
			if (T.IsEmpty())
			{
				continue;
			}
			++Total;
			FAshfallMissionLine L;
			L.Text = T;
			L.bDone = LineDone(T, L.bCounted);
			OutLines.Add(L);
		}
		if (Total > MissionMaxLines)
		{
			OutMore = Total - (MissionMaxLines - 1);
			OutLines.SetNum(MissionMaxLines - 1);
		}
		return First;
	}

	bool IsKeyToken(const FString& S)
	{
		if (S.IsEmpty())
		{
			return false;
		}
		if (S.Len() == 1)
		{
			return FChar::IsDigit(S[0]) || (FChar::IsAlpha(S[0]) && FChar::IsUpper(S[0]));
		}
		static const TCHAR* Named[] = { TEXT("Esc"), TEXT("Tab"), TEXT("RMB"), TEXT("LMB"), TEXT("MMB"), TEXT("Space"), TEXT("Enter"), TEXT("Shift"),
			TEXT("Ctrl"), TEXT("Alt"), TEXT("Backspace") };
		for (const TCHAR* N : Named)
		{
			if (S.Equals(N, ESearchCase::CaseSensitive))
			{
				return true;
			}
		}
		return false;
	}

	void SplitPrompt(const FString& Prompt, FString& OutKey, FString& OutWords)
	{
		OutKey.Reset();
		OutWords = Prompt;
		const int32 Dot = Prompt.Find(TEXT(" · "), ESearchCase::CaseSensitive);
		if (Dot <= 0)
		{
			return;
		}
		const FString Head = Prompt.Left(Dot).TrimStartAndEnd(), Rest = Prompt.Mid(Dot + 3);
		if (IsKeyToken(Head))
		{
			OutKey = Head;
			OutWords = Rest;
			return;
		}
		if (Head.StartsWith(TEXT("Hold "), ESearchCase::CaseSensitive) && IsKeyToken(Head.Mid(5).TrimStartAndEnd()))
		{
			OutKey = Head.Mid(5).TrimStartAndEnd();
			OutWords = TEXT("Hold · ") + Rest;
		}
	}
}
