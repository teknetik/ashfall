#include "UI/Anchor/AshfallSlateArchive.h"

#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	FString Collapse(const FString& S)
	{
		FString Out;
		bool bSpace = false;
		for (TCHAR C : S)
		{
			if (FChar::IsWhitespace(C))
			{
				bSpace = true;
				continue;
			}
			if (bSpace && Out.Len() > 0)
			{
				Out.AppendChar(TEXT(' '));
			}
			bSpace = false;
			Out.AppendChar(C);
		}
		return Out;
	}

	FString Entities(FString S)
	{
		S.ReplaceInline(TEXT("&amp;"), TEXT("&"));
		S.ReplaceInline(TEXT("&lt;"), TEXT("<"));
		S.ReplaceInline(TEXT("&gt;"), TEXT(">"));
		S.ReplaceInline(TEXT("&quot;"), TEXT("\""));
		S.ReplaceInline(TEXT("&#39;"), TEXT("'"));
		S.ReplaceInline(TEXT("&nbsp;"), TEXT(" "));
		return S;
	}

	FString Stem(const FString& W)
	{
		if (W.Len() > 4 && W.EndsWith(TEXT("ies"))) return W.LeftChop(3) + TEXT("y");
		if (W.Len() > 4 && W.EndsWith(TEXT("ing"))) return W.LeftChop(3);
		if (W.Len() > 3 && W.EndsWith(TEXT("s")) && !W.EndsWith(TEXT("ss"))) return W.LeftChop(1);
		return W;
	}
}

bool FAshfallSlateArchive::Load(const FString& InDir)
{
	Dir = InDir;
	FString Json;
	return FFileHelper::LoadFileToString(Json, *FPaths::Combine(Dir, TEXT("index.json"))) && LoadIndex(Json);
}

bool FAshfallSlateArchive::LoadIndex(const FString& Json)
{
	TSharedPtr<FJsonObject> Root;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root.IsValid())
	{
		return false;
	}
	PageList.Reset();
	HomePath = Root->GetStringField(TEXT("home"));
	const TArray<TSharedPtr<FJsonValue>>* Pages = nullptr;
	if (Root->TryGetArrayField(TEXT("pages"), Pages))
	{
		for (const TSharedPtr<FJsonValue>& V : *Pages)
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			if (!O.IsValid()) continue;
			FAshfallSlatePage P;
			P.Path = O->GetStringField(TEXT("path"));
			P.Title = O->GetStringField(TEXT("title"));
			P.Kind = O->GetStringField(TEXT("kind"));
			O->TryGetStringField(TEXT("gate"), P.Gate);
			O->TryGetStringField(TEXT("lockedHint"), P.LockedHint);
			O->TryGetStringField(TEXT("resource"), P.Resource);
			O->TryGetStringField(TEXT("summary"), P.Summary);
			O->TryGetStringArrayField(TEXT("keywords"), P.Keywords);
			PageList.Add(P);
		}
	}
	return PageList.Num() > 0;
}

FString FAshfallSlateArchive::Normalise(const FString& Address)
{
	FString A = Address.TrimStartAndEnd();
	A.RemoveFromStart(TEXT("archive://ward/"));
	A.RemoveFromStart(TEXT("/"));
	A.RemoveFromEnd(TEXT(".html"));
	int32 Hash = INDEX_NONE;
	if (A.FindChar(TEXT('#'), Hash)) A = A.Left(Hash);
	return A.IsEmpty() ? FString(TEXT("index")) : A;
}

const FAshfallSlatePage* FAshfallSlateArchive::Find(const FString& Address) const
{
	const FString P = Normalise(Address);
	return PageList.FindByPredicate([&P](const FAshfallSlatePage& X) { return X.Path == P; });
}

FString FAshfallSlateArchive::Raw(const FAshfallSlatePage& Page) const
{
	if (const FString* Hit = TextCache.Find(Page.Path)) return *Hit;
	FString Text;
	if (PageText) Text = PageText(Page);
	else
	{
		FString Name = FPaths::GetCleanFilename(Page.Resource);
		FFileHelper::LoadFileToString(Text, *FPaths::Combine(Dir, TEXT("pages"), Name + TEXT(".html")));
	}
	TextCache.Add(Page.Path, Text);
	return Text;
}

FString FAshfallSlateArchive::Plain(const FAshfallSlatePage& Page) const
{
	FString Out;
	for (const FAshfallSlateBlock& B : ParseHtml(Raw(Page)).Blocks) Out += B.Text + TEXT(" ");
	return Out;
}

FAshfallSlateDoc FAshfallSlateArchive::ParseHtml(const FString& Html)
{
	FAshfallSlateDoc Doc;
	FString Kind, Text;
	int32 Depth = 0;   // inside <head>
	FString Href, LinkText;
	bool bInLink = false;
	auto Flush = [&]()
	{
		const FString T = Collapse(Entities(Text));
		if (!Kind.IsEmpty() && !T.IsEmpty()) Doc.Blocks.Add({ Kind, T });
		if (Kind == TEXT("h1") && Doc.Title.IsEmpty()) Doc.Title = T;
		Text.Reset();
	};
	for (int32 I = 0; I < Html.Len(); ++I)
	{
		const TCHAR C = Html[I];
		if (C != TEXT('<'))
		{
			if (Depth == 0) { Text.AppendChar(C); if (bInLink) LinkText.AppendChar(C); }
			continue;
		}
		int32 End = Html.Find(TEXT(">"), ESearchCase::CaseSensitive, ESearchDir::FromStart, I);
		if (End == INDEX_NONE) break;
		const FString Tag = Html.Mid(I + 1, End - I - 1);
		I = End;
		if (Tag.StartsWith(TEXT("!"))) continue;   // comments, doctype
		const bool bClose = Tag.StartsWith(TEXT("/"));
		FString Name = (bClose ? Tag.Mid(1) : Tag);
		int32 Space = INDEX_NONE;
		if (Name.FindChar(TEXT(' '), Space)) Name = Name.Left(Space);
		Name = Name.ToLower();
		if (Name == TEXT("head")) { Depth += bClose ? -1 : 1; continue; }
		if (Depth > 0) continue;
		const bool bBlock = Name == TEXT("h1") || Name == TEXT("h2") || Name == TEXT("h3") || Name == TEXT("p") || Name == TEXT("li");
		if (bBlock && !bClose)
		{
			Flush();
			Kind = Name == TEXT("h3") ? FString(TEXT("h2")) : Name;
			if (Name == TEXT("p"))
			{
				if (Tag.Contains(TEXT("class=\"lede\""))) Kind = TEXT("lede");
				else if (Tag.Contains(TEXT("class=\"foot\""))) Kind = TEXT("foot");
				else if (Tag.Contains(TEXT("class=\"notice\""))) Kind = TEXT("notice");
			}
		}
		else if (bBlock && bClose)
		{
			Flush();
			Kind.Reset();
		}
		else if (Name == TEXT("hr") || Name == TEXT("br"))
		{
			if (Name == TEXT("hr")) { Flush(); Doc.Blocks.Add({ TEXT("hr"), FString() }); }
			else Text.AppendChar(TEXT(' '));
		}
		else if (Name == TEXT("a"))
		{
			if (!bClose)
			{
				int32 H = Tag.Find(TEXT("href=\""));
				if (H != INDEX_NONE)
				{
					const int32 Q = Tag.Find(TEXT("\""), ESearchCase::CaseSensitive, ESearchDir::FromStart, H + 6);
					Href = Tag.Mid(H + 6, Q - H - 6);
				}
				bInLink = true;
				LinkText.Reset();
			}
			else if (bInLink)
			{
				bInLink = false;
				if (!Href.IsEmpty()) Doc.Links.Add({ Normalise(Href), Collapse(Entities(LinkText)) });
				Href.Reset();
			}
		}
	}
	Flush();
	return Doc;
}

FAshfallSlateDoc FAshfallSlateArchive::Open(const FString& Address) const
{
	const FAshfallSlatePage* P = Find(Address);
	FAshfallSlateDoc Doc;
	if (!P)
	{
		Doc.Title = TEXT("Page not found");
		Doc.Blocks.Add({ TEXT("h1"), Doc.Title });
		Doc.Blocks.Add({ TEXT("notice"), FString::Printf(TEXT("Nothing in the archive answers to archive://ward/%s."), *Normalise(Address)) });
		Doc.Links.Add({ TEXT("index"), TEXT("Archive index") });
		return Doc;
	}
	if (!IsOpen(*P))
	{
		Doc.Title = P->Title;
		Doc.bSealed = true;
		Doc.Blocks.Add({ TEXT("h1"), P->Title });
		Doc.Blocks.Add({ TEXT("notice"), TEXT("No schematic on file. ") + (P->LockedHint.IsEmpty() ? FString(TEXT("The archive holds this page sealed until you have the schematic.")) : P->LockedHint) });
		Doc.Links.Add({ TEXT("index"), TEXT("Archive index") });
		return Doc;
	}
	Doc = ParseHtml(Raw(*P));
	if (Doc.Title.IsEmpty()) Doc.Title = P->Title;
	return Doc;
}

TArray<FString> FAshfallSlateArchive::Tokens(const FString& Text)
{
	static const TSet<FString> Stop = { TEXT("the"), TEXT("a"), TEXT("an"), TEXT("of"), TEXT("to"), TEXT("and"), TEXT("or"), TEXT("in"), TEXT("on"), TEXT("for"),
		TEXT("is"), TEXT("it"), TEXT("do"), TEXT("does"), TEXT("how"), TEXT("what"), TEXT("where"), TEXT("which"), TEXT("who"), TEXT("can"), TEXT("i"), TEXT("me"),
		TEXT("my"), TEXT("you"), TEXT("your"), TEXT("with"), TEXT("make"), TEXT("get"), TEXT("need"), TEXT("from"), TEXT("at"), TEXT("be"), TEXT("are"), TEXT("this"),
		TEXT("that"), TEXT("there"), TEXT("find"), TEXT("any") };
	TArray<FString> Out;
	FString W;
	auto Push = [&]() { if (W.Len() > 0) { const FString S = Stem(W); if (S.Len() > 1 && !Stop.Contains(S)) Out.Add(S); W.Reset(); } };
	for (TCHAR C : Text.ToLower())
	{
		if (FChar::IsAlnum(C)) W.AppendChar(C); else Push();
	}
	Push();
	return Out;
}

TArray<FAshfallSlateHit> FAshfallSlateArchive::Search(const FString& Query, int32 Max) const
{
	TArray<FString> Terms;
	for (const FString& T : Tokens(Query)) Terms.AddUnique(T);
	TArray<FAshfallSlateHit> Hits;
	if (Terms.Num() == 0) return Hits;
	const int32 Docs = FMath::Max(1, PageList.Num());
	TMap<FString, int32> Df;
	TArray<TArray<FString>> Bodies;
	Bodies.SetNum(PageList.Num());
	for (int32 I = 0; I < PageList.Num(); ++I)
	{
		Bodies[I] = IsOpen(PageList[I]) ? Tokens(Plain(PageList[I])) : TArray<FString>();
		const TArray<FString> Title = Tokens(PageList[I].Title);
		for (const FString& T : Terms) if (Bodies[I].Contains(T) || Title.Contains(T)) Df.FindOrAdd(T)++;
	}
	for (int32 I = 0; I < PageList.Num(); ++I)
	{
		const FAshfallSlatePage& P = PageList[I];
		if (P.Kind == TEXT("index")) continue;
		const TArray<FString> Title = Tokens(P.Title);
		TArray<FString> Keys;
		for (const FString& K : P.Keywords) Keys.Append(Tokens(K));
		const bool bOpen = IsOpen(P);
		float Score = 0.f;
		int32 Matched = 0;
		for (const FString& T : Terms)
		{
			const float Idf = FMath::Loge(1.f + Docs / (1.f + Df.FindRef(T)));
			float S = 0.f;
			if (Title.Contains(T)) S += 4.f;
			if (bOpen && Keys.Contains(T)) S += 2.5f;
			if (bOpen)
			{
				int32 Tf = 0;
				for (const FString& W : Bodies[I]) Tf += W == T ? 1 : 0;
				if (Tf > 0) S += 1.f + FMath::Loge(float(Tf));
			}
			if (S > 0.f) ++Matched;
			Score += S * Idf;
		}
		if (Score <= 0.f) continue;
		Score *= 0.5f + 0.5f * Matched / Terms.Num();
		if (!bOpen) Score *= 0.4f;
		if (P.Kind == TEXT("recipe") || P.Kind == TEXT("place") || P.Kind == TEXT("guide")) Score *= 1.15f;
		Hits.Add({ &P, Score });
	}
	Hits.Sort([](const FAshfallSlateHit& A, const FAshfallSlateHit& B) { return A.Score != B.Score ? A.Score > B.Score : A.Page->Title < B.Page->Title; });
	if (Hits.Num() > Max) Hits.SetNum(Max);
	return Hits;
}

FString FAshfallSlateArchive::AskOffline(const FString& Question, TArray<const FAshfallSlatePage*>& OutSources) const
{
	OutSources.Reset();
	const TArray<FAshfallSlateHit> Hits = Search(Question, 5);
	if (Hits.Num() == 0)
	{
		return TEXT("The archive has nothing on that. Try the name of a part, a mod or a place, for example bored barrel or sentinel optic.");
	}
	const FAshfallSlatePage* Best = Hits[0].Page;
	// A made part and its schematic share a name: the schematic answers.
	if (const FAshfallSlatePage* Schematic = PageList.FindByPredicate([Best](const FAshfallSlatePage& P) { return P.Kind == TEXT("recipe") && P.Title == Best->Title; }))
	{
		Best = Schematic;
	}
	FString Answer = IsOpen(*Best) ? (Best->Summary.IsEmpty() ? Best->Title : Best->Summary)
		: FString::Printf(TEXT("%s: no schematic on file. %s"), *Best->Title, *Best->LockedHint);
	TArray<FString> Seen;
	FString See;
	for (const FAshfallSlateHit& H : Hits)
	{
		if (Seen.Contains(H.Page->Title) || Seen.Num() >= 4) continue;
		Seen.Add(H.Page->Title);
		OutSources.Add(H.Page);
		See += (See.IsEmpty() ? TEXT("") : TEXT(" · ")) + H.Page->Title;
	}
	return Answer + TEXT("\nSee: ") + See;
}
