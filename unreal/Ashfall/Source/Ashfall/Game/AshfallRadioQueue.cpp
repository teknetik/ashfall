#include "Game/AshfallRadioQueue.h"

float FAshfallRadioQueue::FTiming::For(const FString& Text) const
{
	return FMath::Min(MaxSeconds, FMath::Max(MinSeconds, BaseSeconds + SecondsPerWord * Words(Text)));
}

TArray<FString> FAshfallRadioQueue::PendingTags() const
{
	TArray<FString> Tags;
	for (const FLine& Line : PendingLines) Tags.Add(Line.Tag);
	return Tags;
}

int32 FAshfallRadioQueue::Words(const FString& Text)
{
	int32 N = 0;
	bool bWord = false;
	for (const TCHAR C : Text)
	{
		const bool bW = !FChar::IsWhitespace(C);
		if (bW && !bWord) ++N;
		bWord = bW;
	}
	return N;
}

static bool IsBlank(const FString& Text)
{
	return FAshfallRadioQueue::Words(Text) == 0;
}

bool FAshfallRadioQueue::Say(const FString& InText, const FString& InSpeaker, float GapBefore, const FString& InTag, bool bUrgent, const FString& InVoiceClip)
{
	if (IsBlank(InText)) return false;
	auto Same = [](const FString& A, const FString& B) { return A.Equals(B, ESearchCase::CaseSensitive); };
	if (Current.bSet && Same(Current.Text, InText) && Same(Current.Speaker, InSpeaker)) return false;
	for (const FLine& L : PendingLines)
	{
		if (Same(L.Text, InText) && Same(L.Speaker, InSpeaker)) return false;
	}
	FLine Line;
	Line.Text = InText;
	Line.Speaker = InSpeaker;
	Line.Tag = InTag;
	Line.VoiceClip = InVoiceClip;
	Line.bUrgent = bUrgent;
	Line.Seconds = Timing.For(InText);
	Line.GapBefore = bUrgent ? 0.f : FMath::Max(0.f, GapBefore);
	Line.bSet = true;
	if (!Current.bSet)
	{
		Begin(Line);
		return Gap <= 0.f;
	}
	if (bUrgent)
	{
		if (Current.bUrgent)
		{
			int32 I = 0;
			while (I < PendingLines.Num() && PendingLines[I].bUrgent) ++I;
			PendingLines.Insert(Line, I);
			return false;
		}
		if (Showing() && RemainingSeconds > 1.5f)
		{
			FLine Resume = Current;
			Resume.Seconds = FMath::Max(RemainingSeconds, Timing.MinSeconds * .6f);
			Resume.GapBefore = 0.f;
			PendingLines.Insert(Resume, 0);
		}
		else if (!Showing())
		{
			PendingLines.Insert(Current, 0);
		}
		Begin(Line);
		return true;
	}
	PendingLines.Add(Line);
	return false;
}

void FAshfallRadioQueue::Begin(const FLine& Line)
{
	Current = Line;
	float Dur = Line.Seconds;
	if (!Line.VoiceClip.IsEmpty() && VoiceDuration)
	{
		const float ClipDur = VoiceDuration(Line.VoiceClip);
		if (FMath::IsFinite(ClipDur) && ClipDur > 0.f)
		{
			Dur = FMath::Max(Dur, ClipDur + 0.6f);
		}
	}
	RemainingSeconds = Dur;
	Gap = Line.GapBefore;
	if (Gap <= 0.f)
	{
		++ShowingSequence;
	}
}

bool FAshfallRadioQueue::Next()
{
	while (PendingLines.Num() > 0)
	{
		const FLine Line = PendingLines[0];
		PendingLines.RemoveAt(0);
		// C# tests tag != null; an empty tag here means "no tag".
		if (!Line.Tag.IsEmpty() && IsStale && IsStale(Line.Tag)) continue;
		Begin(Line);
		return true;
	}
	Current = FLine();
	return true;
}

int32 FAshfallRadioQueue::Drop(TFunction<bool(const FString&)> Stale)
{
	if (!Stale) Stale = IsStale;
	if (!Stale) return 0;
	int32 N = PendingLines.RemoveAll([&Stale](const FLine& L) { return !L.Tag.IsEmpty() && Stale(L.Tag); });
	if (Current.bSet && Gap > 0.f && !Current.Tag.IsEmpty() && Stale(Current.Tag))
	{
		++N;
		Next();
	}
	return N;
}

bool FAshfallRadioQueue::Tick(float Dt, bool bPlaying)
{
	if (!bPlaying || !Current.bSet || Dt <= 0.f) return false;
	if (Gap > 0.f)
	{
		Gap -= Dt;
		if (Gap <= 0.f)
		{
			++ShowingSequence;
			return true;
		}
		return false;
	}
	RemainingSeconds -= Dt;
	if (RemainingSeconds > 0.f) return false;
	return Next();
}

void FAshfallRadioQueue::Clear()
{
	PendingLines.Reset();
	Current = FLine();
	RemainingSeconds = Gap = 0.f;
}

FString FAshfallRadioQueue::RadioTag(int32 Index, const FString& Kind)
{
	return FString::Printf(TEXT("order:%d:%s"), Index, *Kind);
}

bool FAshfallRadioQueue::IsOrderTagStale(const FString& Tag, int32 CurrentIndex)
{
	if (Tag.IsEmpty() || !Tag.StartsWith(TEXT("order:"), ESearchCase::CaseSensitive)) return false;
	TArray<FString> Parts;
	Tag.ParseIntoArray(Parts, TEXT(":"), false);
	if (Parts.Num() != 3 || Parts[1].IsEmpty() || !Parts[1].IsNumeric()) return false;
	const int32 I = FCString::Atoi(*Parts[1]);
	return Parts[2].Equals(TEXT("done"), ESearchCase::CaseSensitive) ? I < CurrentIndex - 1 : I < CurrentIndex;
}
