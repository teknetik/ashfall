// The Ward Archive the Field Slate reads (Unity Scripts/Slate: SlateArchive, SlateHtml, SlateAssistant offline): the
// generated pages (Content/Ashfall/Data/Json/UI/Slate: index.json and pages/*.html, copied by the `ui` importer step),
// gates (sealed schematics and records), a light HTML reader (headings, paragraphs, list items, rules, links), the
// ranked search and the offline Archivist's answer. Engine-free (FString only) so it is tested on its own.
#pragma once

#include "CoreMinimal.h"

struct FAshfallSlatePage
{
	FString Path, Title, Kind, Gate, LockedHint, Resource, Summary;
	TArray<FString> Keywords;
};

/** One block of a rendered page: kind h1, h2, p, li, hr, lede, foot, notice. Links are listed in reading order. */
struct FAshfallSlateBlock
{
	FString Kind;
	FString Text;
};

struct FAshfallSlateDoc
{
	FString Title;
	TArray<FAshfallSlateBlock> Blocks;
	/** (href path, link text) */
	TArray<TPair<FString, FString>> Links;
	bool bSealed = false;
};

struct FAshfallSlateHit
{
	const FAshfallSlatePage* Page = nullptr;
	float Score = 0.f;
};

class ASHFALL_API FAshfallSlateArchive
{
public:
	/** Reads index.json from Dir and keeps Dir for the pages. False when the index is missing or unreadable. */
	bool Load(const FString& Dir);
	/** Index json text (tests); page text comes from PageText when set, else Dir/pages/<resource name>.html. */
	bool LoadIndex(const FString& Json);
	TFunction<FString(const FAshfallSlatePage&)> PageText;
	/** Unset = every page open. */
	TFunction<bool(const FString& Gate)> Gate;

	const TArray<FAshfallSlatePage>& Pages() const { return PageList; }
	const FString& Home() const { return HomePath; }
	/** "archive://ward/x", "/x", "x" -> "x". */
	static FString Normalise(const FString& Address);
	const FAshfallSlatePage* Find(const FString& Address) const;
	bool IsOpen(const FAshfallSlatePage& Page) const { return Page.Gate.IsEmpty() || !Gate || Gate(Page.Gate); }
	/** The page as blocks and links; a sealed page says so (with its hint), a missing one says it is not found. */
	FAshfallSlateDoc Open(const FString& Address) const;
	static FAshfallSlateDoc ParseHtml(const FString& Html);
	static TArray<FString> Tokens(const FString& Text);
	/** Title words count most, then keywords (open pages), then the body; sealed pages rank lower. */
	TArray<FAshfallSlateHit> Search(const FString& Query, int32 Max = 8) const;
	/** The offline Archivist: the best page's summary (or its seal and hint), then "See:" up to four page titles. */
	FString AskOffline(const FString& Question, TArray<const FAshfallSlatePage*>& OutSources) const;

private:
	FString Raw(const FAshfallSlatePage& Page) const;
	FString Plain(const FAshfallSlatePage& Page) const;
	TArray<FAshfallSlatePage> PageList;
	FString HomePath;
	FString Dir;
	mutable TMap<FString, FString> TextCache;
};
