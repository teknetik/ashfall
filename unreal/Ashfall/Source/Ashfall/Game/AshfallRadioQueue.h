// Radio lines (Warden briefings) on their own channel (C# RadioQueue.cs): one line at a time, on screen for a time that
// scales with its word count; later lines wait; the clock runs only in play. Plain C++.
#pragma once

#include "CoreMinimal.h"

class ASHFALL_API FAshfallRadioQueue
{
public:
	struct FLine
	{
		FString Text;
		FString Speaker;
		FString Tag;
		FString VoiceClip;
		float Seconds = 0.f;
		float GapBefore = 0.f;
		bool bUrgent = false;
		bool bSet = false;
	};

	/** C# RadioQueue.Timing. */
	struct FTiming
	{
		float BaseSeconds = 2.5f;
		float SecondsPerWord = .3f;
		float MinSeconds = 5.f;
		float MaxSeconds = 24.f;
		float For(const FString& Text) const;
	};

	FTiming Timing;
	/** Lines whose tag this returns true for are dropped instead of shown. */
	TFunction<bool(const FString&)> IsStale;
	/** Optional lookup returning the audio duration (seconds) of a queued voice clip so lines never cut off early. */
	TFunction<float(const FString&)> VoiceDuration;

	bool Showing() const { return Current.bSet && Gap <= 0.f; }
	FString Text() const { return Showing() ? Current.Text : FString(); }
	FString Speaker() const { return Showing() ? Current.Speaker : FString(); }
	FString VoiceClip() const { return Showing() ? Current.VoiceClip : FString(); }
	uint64 Sequence() const { return ShowingSequence; }
	FString Tag() const { return Current.bSet ? Current.Tag : FString(); }
	float Remaining() const { return Showing() ? RemainingSeconds : 0.f; }
	int32 Pending() const { return PendingLines.Num(); }
	TArray<FString> PendingTags() const;

	/** C# FieldOrders.RadioTag: "order:INDEX:KIND". */
	static FString RadioTag(int32 Index, const FString& Kind);
	/** C# FieldOrders.IsStale: a briefing is stale once its order is complete; a "done" line once a later one is too. */
	static bool IsOrderTagStale(const FString& Tag, int32 CurrentIndex);

	/** Whitespace-separated word count (C# char.IsWhiteSpace). */
	static int32 Words(const FString& Text);

	/** Queues a line; true when it shows immediately. Duplicates of the current or a queued line are ignored. */
	bool Say(const FString& Text, const FString& Speaker, float GapBefore = 0.f, const FString& Tag = FString(), bool bUrgent = false, const FString& InVoiceClip = FString());
	/** Drops stale queued lines (and the current one while it waits out its gap). Returns how many. */
	int32 Drop(TFunction<bool(const FString&)> Stale = nullptr);
	/** Advances while playing; true when the visible line changed. */
	bool Tick(float Dt, bool bPlaying);
	void Clear();

private:
	void Begin(const FLine& Line);
	bool Next();

	TArray<FLine> PendingLines;
	FLine Current;
	float RemainingSeconds = 0.f;
	float Gap = 0.f;
	uint64 ShowingSequence = 0;
};
