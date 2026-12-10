#include "Npc/AshfallBarkDirector.h"

#include "Ashfall.h"
#include "Core/AshfallMath.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallNpc.h"
#include "Game/AshfallQuestConditions.h"
#include "Game/AshfallSessionSubsystem.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Npc/AshfallPerson.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundBase.h"
#include "World/AshfallTimeSubsystem.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallBarkDirector)

// ---- data -------------------------------------------------------------------------------------------------------------

bool FAshfallBarkSet::Has(EAshfallBarkTrigger Trigger) const
{
	for (const FAshfallBarkLine& L : Lines) { if (L.Trigger == Trigger && !L.Text.TrimStartAndEnd().IsEmpty()) { return true; } }
	return false;
}

bool FAshfallBarkSet::Load(const FString& Path, FAshfallBarkSet& Out, FString& OutError)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path)) { OutError = TEXT("cannot read ") + Path; return false; }
	TSharedPtr<FJsonObject> Root;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root) { OutError = TEXT("bad JSON"); return false; }
	Root->TryGetStringField(TEXT("speakerId"), Out.SpeakerId);
	Root->TryGetStringField(TEXT("displayName"), Out.DisplayName);
	const TArray<TSharedPtr<FJsonValue>>* Lines;
	if (!Root->TryGetArrayField(TEXT("lines"), Lines)) { return true; }
	for (const TSharedPtr<FJsonValue>& V : *Lines)
	{
		const TSharedPtr<FJsonObject> O = V->AsObject();
		if (!O) { continue; }
		FAshfallBarkLine& L = Out.Lines.AddDefaulted_GetRef();
		O->TryGetStringField(TEXT("id"), L.Id);
		FString Trigger; O->TryGetStringField(TEXT("trigger"), Trigger);
		static const TCHAR* Names[] = { TEXT("Greeting"), TEXT("Idle"), TEXT("Weapon"), TEXT("Acknowledge"), TEXT("OrderDone"), TEXT("Passing"), TEXT("Bump") };
		for (int32 I = 0; I < 7; ++I) { if (Trigger == Names[I]) { L.Trigger = EAshfallBarkTrigger(I); } }
		O->TryGetStringField(TEXT("text"), L.Text);
		FString Voice;
		if (O->TryGetStringField(TEXT("voice"), Voice) && !Voice.IsEmpty()) { L.Voice = FAshfallDataLoader::AudioAssetPath(Voice); }
		O->TryGetStringField(TEXT("requires"), L.Requires);
		const TArray<TSharedPtr<FJsonValue>>* Hours;
		if (O->TryGetArrayField(TEXT("hours"), Hours) && Hours->Num() == 2) { L.Hours = FVector2D((*Hours)[0]->AsNumber(), (*Hours)[1]->AsNumber()); }
		O->TryGetBoolField(TEXT("once"), L.bOnce);
		double W; if (O->TryGetNumberField(TEXT("weight"), W)) { L.Weight = float(W); }
	}
	return true;
}

// ---- rules (Unity BarkRules) ------------------------------------------------------------------------------------------

namespace
{
	using AshfallMath::Repeat;
	int32 Words(const FString& Text)
	{
		TArray<FString> Parts; Text.ParseIntoArrayWS(Parts); return Parts.Num();
	}
}

const TCHAR* FAshfallBarkRules::TriggerName(EAshfallBarkTrigger T)
{
	static const TCHAR* Names[] = { TEXT("Greeting"), TEXT("Idle"), TEXT("Weapon"), TEXT("Acknowledge"), TEXT("OrderDone"), TEXT("Passing"), TEXT("Bump") };
	return Names[FMath::Clamp(int32(T), 0, 6)];
}

bool FAshfallBarkRules::InHours(const FVector2D& Hours, float Hour)
{
	float From = float(Hours.X), To = float(Hours.Y);
	if (To - From >= 24.f || FMath::IsNearlyEqual(From, To)) { return true; }
	Hour = Repeat(Hour, 24.f); From = Repeat(From, 24.f); To = Repeat(To, 24.f);
	return From < To ? Hour >= From && Hour < To : Hour >= From || Hour < To;
}

bool FAshfallBarkRules::TimeSpecific(const FVector2D& H) { return !(H.Y - H.X >= 24.0 || FMath::IsNearlyEqual(float(H.X), float(H.Y))); }

const FAshfallBarkLine* FAshfallBarkRules::Pick(const TArray<FAshfallBarkLine>& Lines, EAshfallBarkTrigger Trigger, float Hour,
	TFunctionRef<bool(const FString&)> Holds, TFunctionRef<bool(const FAshfallBarkLine&)> SpentOnce, const TArray<FString>& Recent, double Roll)
{
	TArray<const FAshfallBarkLine*> Fresh;
	const FAshfallBarkLine* Stalest = nullptr; int32 StalestAt = MAX_int32;
	for (const FAshfallBarkLine& L : Lines)
	{
		const bool bEligible = L.Trigger == Trigger && !L.Text.TrimStartAndEnd().IsEmpty() && L.Weight > 0.f && InHours(L.Hours, Hour)
			&& (L.Requires.TrimStartAndEnd().IsEmpty() || Holds(L.Requires)) && !(L.bOnce && SpentOnce(L));
		if (!bEligible) { continue; }
		const int32 At = Recent.IndexOfByKey(L.Id);
		if (At == INDEX_NONE) { Fresh.Add(&L); }
		else if (At < StalestAt) { StalestAt = At; Stalest = &L; }
	}
	if (Fresh.Num() == 0) { return Stalest; }
	if (Fresh.ContainsByPredicate([](const FAshfallBarkLine* L) { return TimeSpecific(L->Hours); }))
	{
		Fresh.RemoveAll([](const FAshfallBarkLine* L) { return !TimeSpecific(L->Hours); });
	}
	float Total = 0.f; for (const FAshfallBarkLine* L : Fresh) { Total += L->Weight; }
	float PickAt = float(FMath::Clamp(Roll, 0.0, .999999)) * Total;
	for (const FAshfallBarkLine* L : Fresh) { if (PickAt < L->Weight) { return L; } PickAt -= L->Weight; }
	return Fresh.Last();
}

float FAshfallBarkRules::CaptionSeconds(const FString& Text, float ClipSeconds, float MinSeconds, float MaxSeconds, float SecondsPerWord)
{
	const float Read = 1.f + SecondsPerWord * Words(Text);
	return FMath::Clamp(FMath::Max(Read, ClipSeconds > 0.f ? ClipSeconds + .5f : 0.f), MinSeconds, FMath::Max(MinSeconds, MaxSeconds));
}

// ---- director ---------------------------------------------------------------------------------------------------------

UAshfallBarkDirector* UAshfallBarkDirector::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UAshfallBarkDirector>() : nullptr;
}

bool UAshfallBarkDirector::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UAshfallBarkDirector::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAshfallBarkDirector, STATGROUP_Tickables);
}

void UAshfallBarkDirector::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	Rng.Initialize(int32(FPlatformTime::Cycles()));
}

bool UAshfallBarkDirector::FSpeaker::Enter(float Distance, float Radius, float Margin)
{
	if (!bInside && Distance <= Radius) { bInside = true; return true; }
	if (bInside && Distance > Radius + FMath::Max(0.f, Margin)) { bInside = false; }
	return false;
}

void UAshfallBarkDirector::Gather()
{
	bGathered = true;
	Speakers.Reset();
	for (TActorIterator<AAshfallPerson> It(GetWorld()); It; ++It)
	{
		AAshfallPerson* P = *It;
		if (P->BarkSetId.IsNone() || P->IsHidden()) { continue; }
		TSharedPtr<FAshfallBarkSet> Found = Sets.FindRef(P->BarkSetId);
		if (!Found)
		{
			TSharedPtr<FAshfallBarkSet> Loaded = MakeShared<FAshfallBarkSet>(); FString Error;
			if (!FAshfallBarkSet::Load(FAshfallDataLoader::JsonDirectory() / (P->BarkSetId.ToString() + TEXT(".json")), *Loaded, Error))
			{
				UE_LOG(LogAshfall, Warning, TEXT("Bark set %s: %s"), *P->BarkSetId.ToString(), *Error);
				continue;
			}
			Found = Sets.Add(P->BarkSetId, Loaded);
		}
		const FAshfallBarkSet* Set = Found.Get();
		if (!P->IsTalkingColonist() && P->DisplayNameFromBarks.IsEmpty()) { P->DisplayNameFromBarks = Set->DisplayName; }
		FSpeaker& S = Speakers.AddDefaulted_GetRef();
		S.Person = P; S.Set = Set;
	}
	UE_LOG(LogAshfall, Log, TEXT("Bark director: %d speakers, %d sets."), Speakers.Num(), Sets.Num());
}

FString UAshfallBarkDirector::SpeakerIdOf(const FSpeaker& S) const
{
	const AAshfallPerson* P = S.Person.Get();
	if (const AAshfallNpc* Npc = Cast<AAshfallNpc>(P)) { return Npc->NpcId.ToString(); }
	return S.Set && !S.Set->SpeakerId.IsEmpty() ? S.Set->SpeakerId : (P ? P->PersonId : FString());
}

bool UAshfallBarkDirector::Ready(const FString& Speaker, EAshfallBarkTrigger Trigger, float Now) const
{
	const float* R = ReadyAt.Find(Speaker + TEXT("|") + FAshfallBarkRules::TriggerName(Trigger));
	return Now >= GlobalReadyAt && (!R || Now >= *R);
}

void UAshfallBarkDirector::Hold(const FString& Speaker, EAshfallBarkTrigger Trigger, float Until)
{
	float& R = ReadyAt.FindOrAdd(Speaker + TEXT("|") + FAshfallBarkRules::TriggerName(Trigger));
	R = FMath::Max(R, Until);
}

bool UAshfallBarkDirector::Available(const FSpeaker& S) const
{
	const AAshfallPerson* P = S.Person.Get();
	return P && S.Set && !P->IsHidden() && !P->IsInConversation();
}

bool UAshfallBarkDirector::InSight(const FSpeaker& S, const FVector& Player) const
{
	const AAshfallPerson* P = S.Person.Get();
	if (!P) { return false; }
	const FVector From = Player + FVector(0, 0, 160);
	const FVector To = P->GetActorLocation() + FVector(0, 0, P->VoiceHeight * 100.f);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallBarkSight), false);
	Params.AddIgnoredActor(P);
	if (const APawn* Pawn = UGameplayStatics::GetPlayerPawn(GetWorld(), 0)) { Params.AddIgnoredActor(Pawn); }
	FHitResult Hit;
	return !GetWorld()->LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, Params);
}

int32 UAshfallBarkDirector::SpeakerSide(const FSpeaker& S) const
{
	const AAshfallPerson* P = S.Person.Get();
	APlayerController* PC = UGameplayStatics::GetPlayerController(GetWorld(), 0);
	if (!P || !PC) { return 0; }
	const FVector Mouth = P->GetActorLocation() + FVector(0, 0, P->VoiceHeight * 100.f);
	FVector2D Screen; int32 W = 0, H = 0;
	PC->GetViewportSize(W, H);
	if (W > 0 && H > 0 && PC->ProjectWorldLocationToScreen(Mouth, Screen))
	{
		const float X = float(Screen.X) / W, Y = float(Screen.Y) / H;
		if (X >= .08f && X <= .92f && Y >= .05f && Y <= .95f) { return 0; }
	}
	FVector CamLoc; FRotator CamRot; PC->GetPlayerViewPoint(CamLoc, CamRot);
	return FVector::DotProduct(FRotationMatrix(CamRot).GetUnitAxis(EAxis::Y), Mouth - CamLoc) < 0.0 ? -1 : 1;
}

void UAshfallBarkDirector::Tick(float DeltaTime)
{
	UWorld* World = GetWorld();
	if (!World || !World->HasBegunPlay()) { return; }
	if (!bGathered && World->GetTimeSeconds() > .5f) { Gather(); }
	const float Now = World->GetTimeSeconds();
	const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	const bool bModal = Session && Session->IsModalOpen();
	const bool bPaused = Session && Session->GetModal() == EAshfallModal::Paused;
	if (bWasModal && !bModal) { GlobalReadyAt = FMath::Max(GlobalReadyAt, Now + AfterWindowGrace); }
	bWasModal = bModal;
	// A conversation with a speaker: no greeting from them straight after (Unity OnTalked).
	AActor* Talking = Session ? Cast<AActor>(Session->GetActiveNpc()) : nullptr;
	if (Talking && Talking != LastConversationNpc.Get())
	{
		for (int32 I = 0; I < Speakers.Num(); ++I)
		{
			if (Speakers[I].Person.Get() != Talking) { continue; }
			if (Active == I) { Cancel(); }
			Hold(SpeakerIdOf(Speakers[I]), EAshfallBarkTrigger::Greeting, Now + AfterTalkHold);
			Speakers[I].bInside = true;
		}
	}
	LastConversationNpc = Talking;
	if (Active != INDEX_NONE || ActiveBumpPerson.IsValid()) { TickActive(!bModal, bPaused); }
	if (bModal || !bGathered) { return; }
	if (Now < NextScan) { return; }
	NextScan = Now + ScanInterval;
	Scan(Now);
}

void UAshfallBarkDirector::TickActive(bool bPlay, bool bPaused)
{
	AAshfallPerson* BumpP = ActiveBumpPerson.Get();
	if (BumpP)
	{
		if (!bPlay || BumpP->IsHidden())
		{
			Cancel();
			return;
		}
		CaptionLeft -= GetWorld()->GetDeltaSeconds();
		const bool bSpeaking = BumpP->IsBarkPlaying();
		if (CaptionLeft <= 0.f && !bSpeaking)
		{
			Finish();
			return;
		}
		if (!bCaptionShown && bCaptionsEnabled)
		{
			FSpeaker Temp;
			Temp.Person = BumpP;
			CaptionText = BumpLineScratch.Text;
			CaptionSpeaker = BumpP->GetDisplayName();
			OnCaption.Broadcast(CaptionSpeaker, CaptionText, SpeakerSide(Temp));
			bCaptionShown = true;
		}
		BumpP->bBarking = bSpeaking || CaptionLeft > 0.f;
		return;
	}
	if (!Speakers.IsValidIndex(Active)) { Finish(); return; }
	FSpeaker& S = Speakers[Active];
	AAshfallPerson* P = S.Person.Get();
	if (!P || P->IsHidden()) { Cancel(); return; }
	if (!bPlay)
	{
		if (!bPaused) { Cancel(); }
		else if (bCaptionShown) { bCaptionShown = false; OnCaption.Broadcast(FString(), FString(), 0); }
		return;
	}
	CaptionLeft -= GetWorld()->GetDeltaSeconds();
	const bool bSpeaking = P->IsBarkPlaying();
	if (CaptionLeft <= 0.f && !bSpeaking) { Finish(); return; }
	if (!bCaptionShown && CaptionLeft > 0.f && bCaptionsEnabled && ActiveLine)
	{
		CaptionText = ActiveLine->Text; CaptionSpeaker = P->GetDisplayName();
		OnCaption.Broadcast(CaptionSpeaker, CaptionText, SpeakerSide(S));
		bCaptionShown = true;
	}
	if (bCaptionShown && (CaptionLeft <= 0.f || !bCaptionsEnabled))
	{
		OnCaption.Broadcast(FString(), FString(), 0);
		bCaptionShown = false;
	}
	P->bBarking = bSpeaking || (!bActiveVoiced && CaptionLeft > 0.f);
}

void UAshfallBarkDirector::Finish()
{
	if (AAshfallPerson* BumpP = ActiveBumpPerson.Get()) { BumpP->bBarking = false; }
	ActiveBumpPerson.Reset();
	if (Speakers.IsValidIndex(Active)) { if (AAshfallPerson* P = Speakers[Active].Person.Get()) { P->bBarking = false; } }
	if (bCaptionShown) { OnCaption.Broadcast(FString(), FString(), 0); }
	bCaptionShown = false; Active = INDEX_NONE; ActiveLine = nullptr;
}

void UAshfallBarkDirector::Cancel()
{
	if (AAshfallPerson* BumpP = ActiveBumpPerson.Get()) { BumpP->StopBark(); }
	if (Speakers.IsValidIndex(Active)) { if (AAshfallPerson* P = Speakers[Active].Person.Get()) { P->StopBark(); } }
	Finish();
}

bool UAshfallBarkDirector::TriggerBumpBark(AAshfallPerson* Person)
{
	UWorld* World = GetWorld();
	if (!World || !Person || Person->IsHidden() || Person->IsInConversation())
	{
		return false;
	}
	const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	if (Session && (Session->IsModalOpen() || Session->IsRadioVoiceActive()))
	{
		return false;
	}
	const float Now = World->GetTimeSeconds();
	if (Now < BumpGlobalReadyAt)
	{
		return false;
	}
	if (Active != INDEX_NONE || ActiveBumpPerson.IsValid())
	{
		Cancel();
	}

	BumpLineScratch = FAshfallBarkLine();
	const FAshfallBarkLine* CustomBump = nullptr;
	if (!Person->BarkSetId.IsNone())
	{
		TSharedPtr<FAshfallBarkSet> FoundSet = Sets.FindRef(Person->BarkSetId);
		if (!FoundSet)
		{
			TSharedPtr<FAshfallBarkSet> Loaded = MakeShared<FAshfallBarkSet>();
			FString LoadErr;
			if (FAshfallBarkSet::Load(FAshfallDataLoader::JsonDirectory() / (Person->BarkSetId.ToString() + TEXT(".json")), *Loaded, LoadErr))
			{
				FoundSet = Sets.Add(Person->BarkSetId, Loaded);
			}
		}
		if (FoundSet)
		{
			if (!FoundSet->DisplayName.IsEmpty() && Person->DisplayNameFromBarks.IsEmpty())
			{
				Person->DisplayNameFromBarks = FoundSet->DisplayName;
			}
			const UAshfallTimeSubsystem* Time = World->GetSubsystem<UAshfallTimeSubsystem>();
			const float Hour = Time ? Time->GetHour() : 12.f;
			static const TArray<FString> NoRecent;
			CustomBump = FAshfallBarkRules::Pick(
				FoundSet->Lines,
				EAshfallBarkTrigger::Bump,
				Hour,
				[](const FString&) { return false; },
				[](const FAshfallBarkLine&) { return false; },
				NoRecent,
				Rng.GetFraction());
		}
	}

	USoundBase* BumpClip = nullptr;
	if (CustomBump)
	{
		BumpLineScratch = *CustomBump;
		if (!CustomBump->Voice.IsNull())
		{
			BumpClip = Cast<USoundBase>(CustomBump->Voice.TryLoad());
		}
	}
	else
	{
		static const TCHAR* CasualBumpLines[] = {
			TEXT("Hey! Watch where you're going."),
			TEXT("Whoa—easy there!"),
			TEXT("Hey! Plenty of street, friend."),
			TEXT("Careful now!"),
			TEXT("Oof—mind your step."),
			TEXT("Hey! Take it easy.")
		};
		const int32 PickIdx = Rng.RandHelper(UE_ARRAY_COUNT(CasualBumpLines));
		BumpLineScratch.Id = FString::Printf(TEXT("bump_%d"), PickIdx);
		BumpLineScratch.Trigger = EAshfallBarkTrigger::Bump;
		BumpLineScratch.Text = CasualBumpLines[PickIdx];
	}

	Active = INDEX_NONE;
	ActiveBumpPerson = Person;
	ActiveLine = &BumpLineScratch;
	bActiveVoiced = BumpClip != nullptr;
	bCaptionShown = false;
	if (BumpClip)
	{
		Person->PlayBark(BumpClip, 1.f);
	}
	const float ClipSeconds = BumpClip ? BumpClip->GetDuration() : 0.f;
	CaptionLeft = CustomBump
		? FAshfallBarkRules::CaptionSeconds(BumpLineScratch.Text, ClipSeconds, CaptionMinSeconds, CaptionMaxSeconds)
		: 1.9f;
	BumpGlobalReadyAt = Now + 1.5f;
	GlobalReadyAt = FMath::Max(GlobalReadyAt, Now + 2.5f);
	Person->bBarking = true;
	Person->NotifyBarkLine(BumpLineScratch.Id, BumpLineScratch.Text, int32(EAshfallBarkTrigger::Bump));

	const FString SpeakerId = Person->PersonId;
	LastSpeaker = Person->GetDisplayName();
	LastSpeakerId = SpeakerId;
	LastLineId = BumpLineScratch.Id;
	LastText = BumpLineScratch.Text;
	LastTrigger = FAshfallBarkRules::TriggerName(EAshfallBarkTrigger::Bump);
	bLastVoiced = BumpClip != nullptr;
	LastTime = Now;
	++Count;

	if (bCaptionsEnabled)
	{
		FSpeaker Temp;
		Temp.Person = Person;
		CaptionText = BumpLineScratch.Text;
		CaptionSpeaker = LastSpeaker;
		OnCaption.Broadcast(CaptionSpeaker, CaptionText, SpeakerSide(Temp));
		bCaptionShown = true;
	}
	return true;
}

void UAshfallBarkDirector::Scan(float Now)
{
	const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	if (Session && Session->IsRadioVoiceActive()) { return; }
	const APawn* Pawn = UGameplayStatics::GetPlayerPawn(GetWorld(), 0);
	if (!Pawn) { return; }
	const FVector Player = Pawn->GetActorLocation() - FVector(0, 0, 90);   // feet
	for (int32 I = 0; I < Speakers.Num(); ++I)
	{
		FSpeaker& S = Speakers[I];
		if (!Available(S)) { continue; }
		const AAshfallPerson* P = S.Person.Get();
		const float D = float(FVector::Dist(P->GetActorLocation(), Player)) / 100.f;
		const bool bWalker = !P->IsTalkingColonist();
		const bool bEntered = S.Enter(D, bWalker ? P->PassRadius : P->GreetRadius, P->RearmMargin);
		// A walker standing at a work stop may also make idle remarks.
		if ((bWalker && !P->IsAtWork()) || Active != INDEX_NONE) { if (bEntered && Active == INDEX_NONE) { Approach(S, Now, Player); } continue; }
		if (bEntered) { Approach(S, Now, Player); continue; }
		if (D <= P->IdleRadius)
		{
			if (S.NextIdle < 0.f) { S.NextIdle = Now + FMath::Lerp(IdleInterval.X, IdleInterval.Y, Rng.GetFraction()); }
			else if (Now >= S.NextIdle)
			{
				S.NextIdle = Now + FMath::Lerp(IdleInterval.X, IdleInterval.Y, Rng.GetFraction());
				TrySpeak(S, EAshfallBarkTrigger::Idle, Now, true, Player);
			}
		}
	}
}

void UAshfallBarkDirector::Approach(FSpeaker& S, float Now, const FVector& Player)
{
	if (!InSight(S, Player)) { return; }
	const bool bWalker = !S.Person->IsTalkingColonist();
	for (const EAshfallBarkTrigger T : { EAshfallBarkTrigger::Acknowledge, EAshfallBarkTrigger::OrderDone, EAshfallBarkTrigger::Greeting, EAshfallBarkTrigger::Passing })
	{
		if (bWalker ? T == EAshfallBarkTrigger::Greeting : T == EAshfallBarkTrigger::Passing) { continue; }
		if (T == EAshfallBarkTrigger::OrderDone) { continue; }   // field orders are not ported
		if (TrySpeak(S, T, Now, false, Player)) { return; }
	}
}

bool UAshfallBarkDirector::TrySpeak(FSpeaker& S, EAshfallBarkTrigger Trigger, float Now, bool bCheckSight, const FVector& Player)
{
	const FString Id = SpeakerIdOf(S);
	if (Active != INDEX_NONE || !Ready(Id, Trigger, Now)) { return false; }
	if (bCheckSight && !InSight(S, Player)) { return false; }
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	const UAshfallTimeSubsystem* Time = GetWorld()->GetSubsystem<UAshfallTimeSubsystem>();
	const float Hour = Time ? Time->GetHour() : 12.f;
	const TArray<FString>* RecentLines = Recent.Find(Id);
	static const TArray<FString> None;
	const FAshfallBarkLine* Line = FAshfallBarkRules::Pick(S.Set->Lines, Trigger, Hour,
		[Session](const FString& Expr) { return Session ? FAshfallQuestConditions::Evaluate(Expr, &Session->GetQuestState()) : false; },
		[Session, &Id](const FAshfallBarkLine& L) { return Session && Session->HasFlag(FAshfallBarkRules::OnceFlag(Id, L.Id)); },
		RecentLines ? *RecentLines : None, Rng.GetFraction());
	if (!Line || (Line->Voice.IsNull() && !bCaptionsEnabled)) { return false; }
	Speak(S, *Line, Trigger, Now);
	return true;
}

void UAshfallBarkDirector::Speak(FSpeaker& S, const FAshfallBarkLine& Line, EAshfallBarkTrigger Trigger, float Now)
{
	const FString Id = SpeakerIdOf(S);
	AAshfallPerson* P = S.Person.Get();
	USoundBase* Clip = Line.Voice.IsNull() ? nullptr : Cast<USoundBase>(Line.Voice.TryLoad());
	if (!Line.Voice.IsNull() && !Clip) { UE_LOG(LogAshfall, Warning, TEXT("Bark voice %s not found."), *Line.Voice.ToString()); }
	Active = Speakers.IndexOfByPredicate([&S](const FSpeaker& X) { return &X == &S; });
	ActiveLine = &Line; bActiveVoiced = Clip != nullptr; bCaptionShown = false;
	if (Clip) { P->PlayBark(Clip, 1.f); }
	const float ClipSeconds = Clip ? Clip->GetDuration() : 0.f;
	CaptionLeft = FAshfallBarkRules::CaptionSeconds(Line.Text, ClipSeconds, CaptionMinSeconds, CaptionMaxSeconds);
	const float Cooldown = Trigger == EAshfallBarkTrigger::Greeting ? GreetingCooldown : Trigger == EAshfallBarkTrigger::Passing ? PassingCooldown
		: Trigger == EAshfallBarkTrigger::Weapon ? WeaponCooldown : 0.f;
	// BarkMemory.Spoke
	Hold(Id, Trigger, Now + Cooldown);
	GlobalReadyAt = FMath::Max(GlobalReadyAt, Now + GlobalGap + FMath::Max(CaptionLeft, ClipSeconds));
	TArray<FString>& List = Recent.FindOrAdd(Id);
	List.Remove(Line.Id); List.Add(Line.Id);
	while (List.Num() > 3) { List.RemoveAt(0); }
	if (Trigger == EAshfallBarkTrigger::Acknowledge || Trigger == EAshfallBarkTrigger::OrderDone) { Hold(Id, EAshfallBarkTrigger::Greeting, Now + GreetingCooldown); }
	if (Line.bOnce) { if (UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this)) { Session->SetFlag(FAshfallBarkRules::OnceFlag(Id, Line.Id)); } }
	P->bBarking = true;
	P->NotifyBarkLine(Line.Id, Line.Text, int32(Trigger));
	LastSpeaker = P->GetDisplayName(); LastSpeakerId = Id; LastLineId = Line.Id; LastText = Line.Text;
	LastTrigger = FAshfallBarkRules::TriggerName(Trigger); bLastVoiced = Clip != nullptr; LastTime = Now; ++Count;
}

void UAshfallBarkDirector::QaReset()
{
	Cancel();
	ReadyAt.Reset(); Recent.Reset(); GlobalReadyAt = 0.f;
	if (!bGathered) { Gather(); }
	const APawn* Pawn = UGameplayStatics::GetPlayerPawn(GetWorld(), 0);
	const FVector Player = Pawn ? Pawn->GetActorLocation() - FVector(0, 0, 90) : FVector::ZeroVector;
	for (FSpeaker& S : Speakers)
	{
		S.bInside = false; S.NextIdle = -1.f;
		if (const AAshfallPerson* P = S.Person.Get())
		{
			const float D = float(FVector::Dist(P->GetActorLocation(), Player)) / 100.f;
			if (D <= (P->IsTalkingColonist() ? P->GreetRadius : P->PassRadius)) { S.bInside = true; }
		}
	}
}

void UAshfallBarkDirector::AppendQaSnapshot(const TSharedRef<FJsonObject>& Snapshot) const
{
	TSharedRef<FJsonObject> B = MakeShared<FJsonObject>();
	B->SetBoolField(TEXT("captions"), bCaptionsEnabled);
	B->SetNumberField(TEXT("speakers"), Speakers.Num());
	B->SetNumberField(TEXT("count"), Count);
	B->SetStringField(TEXT("active"), Speakers.IsValidIndex(Active) && Speakers[Active].Person.IsValid() ? Speakers[Active].Person->PersonId : FString());
	B->SetStringField(TEXT("caption"), bCaptionShown ? CaptionText : FString());
	B->SetStringField(TEXT("captionSpeaker"), bCaptionShown ? CaptionSpeaker : FString());
	B->SetBoolField(TEXT("captionShown"), bCaptionShown);
	B->SetNumberField(TEXT("captionListeners"), OnCaption.IsBound() ? 1 : 0);
	TSharedRef<FJsonObject> Last = MakeShared<FJsonObject>();
	Last->SetStringField(TEXT("speaker"), LastSpeaker); Last->SetStringField(TEXT("speakerId"), LastSpeakerId);
	Last->SetStringField(TEXT("line"), LastLineId); Last->SetStringField(TEXT("text"), LastText);
	Last->SetStringField(TEXT("trigger"), LastTrigger); Last->SetBoolField(TEXT("voiced"), bLastVoiced); Last->SetNumberField(TEXT("time"), LastTime);
	B->SetObjectField(TEXT("last"), Last);
	const UWorld* World = GetWorld();
	B->SetNumberField(TEXT("globalReadyIn"), FMath::Max(0.f, GlobalReadyAt - (World ? World->GetTimeSeconds() : 0.f)));
	bool bPlaying = Speakers.IsValidIndex(Active) && Speakers[Active].Person.IsValid() && Speakers[Active].Person->IsBarkPlaying();
	B->SetBoolField(TEXT("voicePlaying"), bPlaying);
	Snapshot->SetObjectField(TEXT("barks"), B);
}
