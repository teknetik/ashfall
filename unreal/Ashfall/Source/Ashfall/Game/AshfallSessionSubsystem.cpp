#include "Game/AshfallSessionSubsystem.h"

#include "Assembly/AshfallBenchHooks.h"
#include "Audio/AshfallAudioSubsystem.h"
#include "Camera/AshfallCinematicSubsystem.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Components/AudioComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Interact/AshfallInteractHooks.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"
#include "Dom/JsonValue.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallFieldOrders.h"
#include "Game/AshfallGameLog.h"
#include "Game/AshfallMerchantStock.h"
#include "Game/AshfallNpc.h"
#include "Core/AshfallCommandLine.h"
#include "World/AshfallTimeSubsystem.h"
#include "Game/AshfallHotbarModel.h"
#include "Game/AshfallItemLocks.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformProcess.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Paths.h"
#include "Npc/AshfallBarkDirector.h"
#include "Player/AshfallCharacter.h"
#include "Vehicles/AshfallVehicle.h"
#include "Vehicles/AshfallVehicleRules.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallSessionSubsystem)

namespace AshfallSession
{
	static const TCHAR* Times = TEXT("×");

	/** C# DevBridgeCommands.ItemId: ^[a-z][a-z0-9_]{1,63}$ */
	static bool IsValidItemId(const FString& Id)
	{
		if (Id.Len() < 2 || Id.Len() > 64 || !(Id[0] >= TEXT('a') && Id[0] <= TEXT('z')))
		{
			return false;
		}
		for (const TCHAR Char : Id)
		{
			if (!((Char >= TEXT('a') && Char <= TEXT('z')) || (Char >= TEXT('0') && Char <= TEXT('9')) || Char == TEXT('_')))
			{
				return false;
			}
		}
		return true;
	}

	/** C# DevBridgeCommands.Integer: a JSON integer in [Min, Max]. */
	static bool ReadInteger(const TSharedPtr<FJsonObject>& Args, const TCHAR* Key, int32 Min, int32 Max, int32& OutValue)
	{
		OutValue = 0;
		const TSharedPtr<FJsonValue> Value = Args.IsValid() ? Args->TryGetField(Key) : nullptr;
		if (!Value.IsValid() || Value->Type != EJson::Number)
		{
			return false;
		}
		const double Number = Value->AsNumber();
		if (Number != FMath::RoundToDouble(Number) || Number < Min || Number > Max)
		{
			return false;
		}
		OutValue = int32(Number);
		return true;
	}
}

UAshfallSessionSubsystem* UAshfallSessionSubsystem::Get(const UObject* WorldContext)
{
	if (!WorldContext)
	{
		return nullptr;
	}
	if (const UGameInstance* GameInstance = Cast<UGameInstance>(WorldContext))
	{
		return GameInstance->GetSubsystem<UAshfallSessionSubsystem>();
	}
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	const UGameInstance* GameInstance = World ? World->GetGameInstance() : nullptr;
	return GameInstance ? GameInstance->GetSubsystem<UAshfallSessionSubsystem>() : nullptr;
}

FString UAshfallSessionSubsystem::ResolvePersistentSaveDirectory()
{
#if PLATFORM_LINUX
	const FString XdgData = FPlatformMisc::GetEnvironmentVariable(TEXT("XDG_DATA_HOME")).TrimStartAndEnd();
	if (!XdgData.IsEmpty())
	{
		return FPaths::Combine(FPaths::ConvertRelativePathToFull(XdgData), TEXT("Ashfall"), TEXT("SaveGames"));
	}
	const FString Home = FPlatformMisc::GetEnvironmentVariable(TEXT("HOME")).TrimStartAndEnd();
	if (!Home.IsEmpty())
	{
		return FPaths::Combine(FPaths::ConvertRelativePathToFull(Home), TEXT(".local"), TEXT("share"), TEXT("Ashfall"), TEXT("SaveGames"));
	}
#endif
	return FPaths::Combine(FPlatformProcess::UserSettingsDir(), TEXT("Ashfall"), TEXT("SaveGames"));
}

bool UAshfallSessionSubsystem::MigrateLegacySaveIfNeeded(const FString& LegacyDir, const FString& TargetDir, const FString& SaveFileName)
{
	if (LegacyDir.IsEmpty() || TargetDir.IsEmpty() || SaveFileName.IsEmpty())
	{
		return false;
	}
	FString NormLegacy = FPaths::ConvertRelativePathToFull(LegacyDir);
	FString NormTarget = FPaths::ConvertRelativePathToFull(TargetDir);
	FPaths::NormalizeDirectoryName(NormLegacy);
	FPaths::NormalizeDirectoryName(NormTarget);
	if (NormLegacy.Equals(NormTarget, ESearchCase::CaseSensitive))
	{
		return false;
	}

	IFileManager& Files = IFileManager::Get();
	const FString TargetFile = FPaths::Combine(NormTarget, SaveFileName);
	const FString LegacyFile = FPaths::Combine(NormLegacy, SaveFileName);
	if (Files.FileExists(*TargetFile) || !Files.FileExists(*LegacyFile))
	{
		return false;
	}

	Files.MakeDirectory(*NormTarget, true);
	if (Files.Copy(*TargetFile, *LegacyFile, false, true) != COPY_OK)
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("Failed to migrate legacy save from %s to %s"), *LegacyFile, *TargetFile);
		return false;
	}

	const FString PrevName = FPaths::GetBaseFilename(SaveFileName) + TEXT(".previous.json");
	const FString LegacyPrev = FPaths::Combine(NormLegacy, PrevName);
	const FString TargetPrev = FPaths::Combine(NormTarget, PrevName);
	if (Files.FileExists(*LegacyPrev) && !Files.FileExists(*TargetPrev))
	{
		Files.Copy(*TargetPrev, *LegacyPrev, false, true);
	}
	UE_LOG(LogAshfallGame, Log, TEXT("Migrated legacy save from %s to persistent save path %s"), *LegacyFile, *TargetFile);
	return true;
}

void UAshfallSessionSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	QuestState.Owner = this;
	LoadData();
	// Save folder: --athen-save-dir, else (development) <qa dir>/save under --athen-qa, else per-user persistent folder (or ProjectSavedDir in automation tests).
	FString Dir;
	if (FAshfallCommandLine::GetValue(TEXT("athen-save-dir"), Dir)) Core.SaveDirectory = FPaths::ConvertRelativePathToFull(Dir);
#if !UE_BUILD_SHIPPING
	else if (FAshfallCommandLine::GetValue(TEXT("athen-qa"), Dir)) Core.SaveDirectory = FPaths::Combine(FPaths::ConvertRelativePathToFull(Dir), TEXT("save"));
#endif
	else if (GIsAutomationTesting) Core.SaveDirectory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("SaveGames"));
	else
	{
		const FString LegacyDir = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("SaveGames"));
		Core.SaveDirectory = ResolvePersistentSaveDirectory();
		MigrateLegacySaveIfNeeded(LegacyDir, Core.SaveDirectory, Core.SaveFileName);
	}
	Core.Hooks.NpcName = [this](const FString& NpcId)
	{
		const FAshfallNpcDefinition* D = Npcs.Find(FName(*NpcId));
		return D ? D->DisplayName : FString();
	};
	auto Clock = [this]() -> UAshfallTimeSubsystem*
	{
		const UGameInstance* GameInstance = GetGameInstance();
		UWorld* World = GameInstance ? GameInstance->GetWorld() : nullptr;
		return World ? World->GetSubsystem<UAshfallTimeSubsystem>() : nullptr;
	};
	Core.Hooks.GetHour = [Clock]() { const UAshfallTimeSubsystem* T = Clock(); return T ? T->GetHour() : 12.f; };
	Core.Hooks.SetHour = [Clock](float Hour) { if (UAshfallTimeSubsystem* T = Clock()) T->SetHour(Hour); };
	Core.RadioLine().VoiceDuration = [](const FString& Clip) -> float
	{
		if (Clip.IsEmpty()) return 0.f;
		const FSoftObjectPath Path = FAshfallDataLoader::AudioAssetPath(Clip);
		if (Path.IsNull()) return 0.f;
		if (USoundBase* Sound = Cast<USoundBase>(Path.TryLoad()))
		{
			const float Dur = Sound->GetDuration();
			return FMath::IsFinite(Dur) && Dur > 0.f ? Dur : 0.f;
		}
		return 0.f;
	};
	TWeakObjectPtr<UAshfallSessionSubsystem> WeakSelf(this);
	Core.Hooks.PlayOrderVoice = [WeakSelf](const FString& Clip, float Delay)
	{
		UAshfallSessionSubsystem* Self = WeakSelf.Get();
		if (!Self || Clip.IsEmpty()) return;
		const FSoftObjectPath Path = FAshfallDataLoader::AudioAssetPath(Clip);
		if (Path.IsNull()) return;
		const UGameInstance* GI = Self->GetGameInstance();
		UWorld* World = GI ? GI->GetWorld() : nullptr;
		auto PlayNow = [WeakSelf, Path]()
		{
			UAshfallSessionSubsystem* S = WeakSelf.Get();
			if (!S) return;
			const UGameInstance* GameInst = S->GetGameInstance();
			UWorld* W = GameInst ? GameInst->GetWorld() : nullptr;
			if (!W || (W->WorldType != EWorldType::Game && W->WorldType != EWorldType::PIE)) return;
			if (S->Modal == EAshfallModal::Dialogue) return;
			if (USoundBase* Sound = Cast<USoundBase>(Path.TryLoad()))
			{
				S->StopRadioVoice();
				if (UAshfallBarkDirector* Barks = UAshfallBarkDirector::Get(W)) Barks->CancelActiveBark();
				if (UAshfallAudioSubsystem* Audio = UAshfallAudioSubsystem::Get(W)) S->RadioVoiceComponent = Audio->PlayOneShot2D(Sound, EAshfallAudioGroup::Voice, 1.f);
				else S->RadioVoiceComponent = UGameplayStatics::SpawnSound2D(W, Sound, 1.f);
			}
		};
		if (Delay > 0.01f && World)
		{
			FTimerHandle Handle;
			World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateLambda(MoveTemp(PlayNow)), Delay, false);
		}
		else
		{
			PlayNow();
		}
	};
	Core.NoticeRaised.AddWeakLambda(this, [this](const FString& Text, const FString& Speaker) { OnNotice.Broadcast(Text, Speaker); });
	Core.Changed.AddWeakLambda(this, [this]() { OnChanged.Broadcast(); });
	TickHandle = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UAshfallSessionSubsystem::Tick));
	// No start menu yet: a game with a save continues it (--athen-new-game starts fresh, keeping the old save as .previous).
	if (bDataLoaded)
	{
		if (Core.HasSave() && !FAshfallCommandLine::HasSwitch(TEXT("athen-new-game"))) ContinueGame();
		else StartNewGame();
	}
}

bool UAshfallSessionSubsystem::Tick(float DeltaSeconds)
{
	if (!bDataLoaded) return true;
	const bool bPlaying = Modal == EAshfallModal::None;
	if (bPlaying && !Core.bVisitedHill)
	{
		CheckHillVisit();
	}
	TOptional<FVector> PlayerUnity;
	UWorld* ActiveWorld = nullptr;
	if (const UGameInstance* GI = GetGameInstance())
	{
		if (UWorld* World = GI->GetWorld(); World && (World->WorldType == EWorldType::Game || World->WorldType == EWorldType::PIE))
		{
			ActiveWorld = World;
			const APlayerController* PC = World->GetFirstPlayerController();
			const AAshfallCharacter* Char = PC ? Cast<AAshfallCharacter>(PC->GetPawn()) : nullptr;
			if (Char)
			{
				PlayerUnity = FAshfallUnitySpace::PositionToUnity(Char->GetFeetLocation());
				if (!UGameplayStatics::IsGamePaused(World) && Char->HasActorBegunPlay() && Char->GetAttachParentActor() == nullptr)
				{
					const UAshfallPlayerCombat* Combat = UAshfallPlayerCombat::Find(World);
					const UAshfallCinematicSubsystem* Cine = UAshfallCinematicSubsystem::Get(World);
					if ((!Combat || Combat->IsAlive()) && (!Cine || !Cine->IsActive()))
					{
						Core.UpdateLivePlayerPose(PlayerUnity.GetValue(), Char->GetViewYaw(), Char->GetViewPitch());
					}
				}
			}
		}
	}
	Core.Tick(DeltaSeconds, bPlaying, bPlayerRunning, bPlayerOutside, PlayerUnity);
	UpdateRadioVoice(ActiveWorld);
	// Timed fabrication and field repair (C# CraftingSession.Update): at the bench while the Fabricator is open; a repair runs in play or the pack.
	Core.DriveCraftTimer(Modal == EAshfallModal::Fabricator, Modal == EAshfallModal::None || Modal == EAshfallModal::Inventory);
	// Coalesce every change in a frame into one write (C# WardSaveGame.LateUpdate).
	Core.AutosaveIfDirty();
	return true;
}

void UAshfallSessionSubsystem::CheckHillVisit()
{
	const UGameInstance* GI = GetGameInstance();
	const UWorld* World = GI ? GI->GetWorld() : nullptr;
	if (!World || (World->WorldType != EWorldType::Game && World->WorldType != EWorldType::PIE))
	{
		return;
	}
	const APlayerController* PC = World->GetFirstPlayerController();
	const AAshfallCharacter* Char = PC ? Cast<AAshfallCharacter>(PC->GetPawn()) : nullptr;
	if (Char && FAshfallSessionCore::IsAtHillTree(Char->GetFeetLocation()))
	{
		Core.MarkHillVisited();
	}
}

void UAshfallSessionSubsystem::Deinitialize()
{
	FTSTicker::GetCoreTicker().RemoveTicker(TickHandle);
	// C# OnApplicationQuit: a last save.
	if (Core.bStarted && Core.IsReady()) Core.SaveNow(TEXT("quit"));
	StopActiveVoice();
	StopRadioVoice();
	ActiveNpc.Reset();
	QuestState.Owner = nullptr;
	Super::Deinitialize();
}

bool UAshfallSessionSubsystem::LoadData(const FString& Directory)
{
	const FString Dir = Directory.IsEmpty() ? FAshfallDataLoader::JsonDirectory() : Directory;
	FString Error;
	bDataLoaded = false;
	Catalog = FAshfallCityCatalog();
	if (!FAshfallDataLoader::LoadCatalogFile(FPaths::Combine(Dir, TEXT("city_catalog.json")), Catalog, Error))
	{
		UE_LOG(LogAshfallGame, Error, TEXT("Catalog not loaded: %s"), *Error);
	}
	TArray<FString> NpcErrors;
	Npcs = FAshfallDataLoader::LoadAllNpcDefinitions(Dir, NpcErrors);
	for (const FString& NpcError : NpcErrors)
	{
		UE_LOG(LogAshfallGame, Error, TEXT("NPC definition not loaded: %s"), *NpcError);
	}
	if (!Core.LoadData(Dir, Error))
	{
		UE_LOG(LogAshfallGame, Error, TEXT("Session core not loaded: %s"), *Error);
		return false;
	}
	bDataLoaded = Catalog.Items.Num() > 0 && Core.IsReady();
	UE_LOG(LogAshfallGame, Log, TEXT("Session data: %d items, %d NPCs, %d credits from %s"), Catalog.Items.Num(), Npcs.Num(), Core.Shop().GetCredits(), *Dir);
	OnChanged.Broadcast();
	return bDataLoaded;
}

FString UAshfallSessionSubsystem::GetStateName() const
{
	switch (Modal)
	{
	case EAshfallModal::Dialogue: return TEXT("Dialogue");
	case EAshfallModal::Shop: return TEXT("Shop");
	case EAshfallModal::Paused: return TEXT("Paused");
	case EAshfallModal::None: return TEXT("Play");
	default: return StaticEnum<EAshfallModal>()->GetNameStringByValue(int64(Modal));
	}
}

bool UAshfallSessionSubsystem::HasFlag(const FString& FlagId) const
{
	return Core.HasFlag(FlagId);
}

bool UAshfallSessionSubsystem::HasItem(const FString& ItemId) const
{
	return !ItemId.IsEmpty() && Core.Shop().Quantity(FName(*ItemId)) > 0;
}

void UAshfallSessionSubsystem::SetFlag(const FString& FlagId)
{
	Core.SetFlag(FlagId);
}

void UAshfallSessionSubsystem::Notify(const FString& Text, const FString& Speaker)
{
	// The core raises NoticeRaised and Changed, which this subsystem forwards as OnNotice and OnChanged.
	Core.Notify(Text, Speaker);
}

void UAshfallSessionSubsystem::SetModal(EAshfallModal NewModal)
{
	const EAshfallModal Previous = Modal;
	if (Previous == NewModal)
	{
		OnChanged.Broadcast();
		return;
	}
	// Unity SetState: leaving the dialogue stops the voice (the counter keeps the colonist, silent).
	if (Previous == EAshfallModal::Dialogue)
	{
		StopActiveVoice();
	}
	Modal = NewModal;
	if (UGameInstance* GameInstance = GetGameInstance())
	{
		if (UWorld* World = GameInstance->GetWorld())
		{
			// Unity: Time.timeScale 0 and AudioListener.pause while paused.
			UGameplayStatics::SetGamePaused(World, NewModal == EAshfallModal::Paused);
		}
	}
	OnModalChanged.Broadcast(Previous, NewModal);
	OnChanged.Broadcast();
}

const FAshfallNpcDefinition* UAshfallSessionSubsystem::GetActiveDefinition() const
{
	return ActiveNpcId.IsNone() ? nullptr : Npcs.Find(ActiveNpcId);
}

const FAshfallDialogueNode* UAshfallSessionSubsystem::GetDialogueNode() const
{
	const FAshfallNpcDefinition* Definition = GetActiveDefinition();
	return Definition ? Definition->FindNode(DialogueNodeId) : nullptr;
}

TArray<FAshfallDialogueChoice> UAshfallSessionSubsystem::GetDialogueChoices() const
{
	TArray<FAshfallDialogueChoice> Result;
	for (const FAshfallDialogueChoice* Choice : FAshfallDialogueFlow::Choices(GetDialogueNode(), &QuestState, MaxChoices))
	{
		Result.Add(*Choice);
	}
	return Result;
}

bool UAshfallSessionSubsystem::StartConversation(AAshfallNpc* Npc)
{
	if (Modal != EAshfallModal::None || !Npc)
	{
		return false;
	}
	const FAshfallNpcDefinition* Definition = Npcs.Find(Npc->NpcId);
	if (!Definition)
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("%s has no NPC definition for '%s'."), *Npc->GetName(), *Npc->NpcId.ToString());
		Notify(TEXT("Move closer to a colonist or terminal."));
		return false;
	}
	const FString StartNode = FAshfallDialogueFlow::StartNode(*Definition, &QuestState);
	if (!Definition->FindNode(StartNode))
	{
		UE_LOG(LogAshfallGame, Error, TEXT("%s has no '%s' dialogue node."), *Definition->Id.ToString(), *StartNode);
		return false;
	}
	ActiveNpc = Npc;
	ActiveNpcId = Definition->Id;
	DialogueNodeId = StartNode;
	Npc->SetTalking(true);
	const FString NpcKey = Definition->Id.ToString();
	const bool bFirstVisit = Npc->bCountsForCityVisit && !Core.Spoken.Contains(NpcKey);
	if (bFirstVisit)
	{
		Core.Spoken.Add(NpcKey);
		FirstVisitGift(*Definition);
	}
	SetModal(EAshfallModal::Dialogue);
	SpeakCurrentNode();
	// C# Talked: orders count report visits, the Lattice discovers the colonist.
	Core.Talked(NpcKey, false);
	return true;
}

bool UAshfallSessionSubsystem::StartRemoteConversation(FName NpcId, const FString& OptionalStartNode)
{
	if (Modal != EAshfallModal::None || NpcId.IsNone())
	{
		return false;
	}
	const FAshfallNpcDefinition* Definition = Npcs.Find(NpcId);
	if (!Definition)
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("Remote Lattice comms: no NPC definition for '%s'."), *NpcId.ToString());
		return false;
	}
	FString StartNode = (!OptionalStartNode.IsEmpty() && Definition->FindNode(OptionalStartNode))
		? OptionalStartNode
		: FAshfallDialogueFlow::StartNode(*Definition, &QuestState);
	if (!Definition->FindNode(StartNode))
	{
		UE_LOG(LogAshfallGame, Error, TEXT("%s has no '%s' dialogue node."), *Definition->Id.ToString(), *StartNode);
		return false;
	}
	ActiveNpc.Reset();
	ActiveNpcId = Definition->Id;
	DialogueNodeId = StartNode;
	SetModal(EAshfallModal::Dialogue);
	SpeakCurrentNode();
	Core.Talked(Definition->Id.ToString(), false);
	return true;
}

void UAshfallSessionSubsystem::FirstVisitGift(const FAshfallNpcDefinition& Who)
{
	if (Who.FirstVisitGift.IsEmpty())
	{
		return;
	}
	const FName GiftId(*Who.FirstVisitGift);
	FAshfallShopModel& Shop = Core.Shop();
	const FAshfallItemSpec* Spec = Shop.Spec(GiftId);
	if (!Spec)
	{
		return;
	}
	const int32 Count = FMath::Max(1, Who.FirstVisitGiftCount);
	const FString What = Count > 1 ? FString::Printf(TEXT("%d %s %s"), Count, AshfallSession::Times, *Spec->Name) : Spec->Name;
	FString Why;
	if (Shop.Grant(GiftId, Count, 0, Why))
	{
		Notify(FString::Printf(TEXT("%s gives you %s."), *Who.DisplayName, *What), Who.DisplayName);
	}
	else
	{
		Notify(FString::Printf(TEXT("%s has %s for you, but your pack is full."), *Who.DisplayName, *What), Who.DisplayName);
	}
}

void UAshfallSessionSubsystem::SpeakCurrentNode()
{
	StopActiveVoice();
	AAshfallNpc* Npc = ActiveNpc.Get();
	const FAshfallDialogueNode* Node = GetDialogueNode();
	// C# SpeakDialogue: schematics this node identifies and its one-time gift come first.
	if (const FAshfallNpcDefinition* Definition = GetActiveDefinition())
	{
		Core.DialogueNodeShown(Definition->Id.ToString(), DialogueNodeId, Definition->DisplayName);
	}
	if (Npc && Node)
	{
		Npc->Speak(*Node);
		return;
	}
	if (Node && (!Node->VoiceAsset.IsNull() || !Node->Voice.IsEmpty()))
	{
		const FSoftObjectPath Path = !Node->VoiceAsset.IsNull() ? Node->VoiceAsset : FAshfallDataLoader::AudioAssetPath(Node->Voice);
		if (USoundBase* Sound = !Path.IsNull() ? Cast<USoundBase>(Path.TryLoad()) : nullptr)
		{
			if (UAshfallAudioSubsystem* Audio = UAshfallAudioSubsystem::Get(GetWorld()))
			{
				RemoteVoiceComponent = Audio->PlayOneShot2D(Sound, EAshfallAudioGroup::Voice, 1.f);
			}
			else if (GetWorld())
			{
				RemoteVoiceComponent = UGameplayStatics::SpawnSound2D(GetWorld(), Sound, 1.f);
			}
		}
	}
}

void UAshfallSessionSubsystem::StopActiveVoice()
{
	if (AAshfallNpc* Npc = ActiveNpc.Get())
	{
		Npc->StopSpeaking();
	}
	if (RemoteVoiceComponent)
	{
		RemoteVoiceComponent->Stop();
		RemoteVoiceComponent = nullptr;
	}
}

void UAshfallSessionSubsystem::StopRadioVoice()
{
	if (RadioVoiceComponent)
	{
		RadioVoiceComponent->Stop();
		RadioVoiceComponent = nullptr;
	}
	bRadioVoicePaused = false;
}

bool UAshfallSessionSubsystem::IsRadioVoiceActive() const
{
	return Core.RadioLine().Showing()
		|| Core.RadioLine().Pending() > 0
		|| (RadioVoiceComponent && RadioVoiceComponent->IsPlaying() && !bRadioVoicePaused);
}

void UAshfallSessionSubsystem::UpdateRadioVoice(UWorld* World)
{
	if (Modal == EAshfallModal::Dialogue)
	{
		StopRadioVoice();
		return;
	}
	if (Modal != EAshfallModal::None)
	{
		if (RadioVoiceComponent && RadioVoiceComponent->IsPlaying() && !bRadioVoicePaused)
		{
			RadioVoiceComponent->SetPaused(true);
			bRadioVoicePaused = true;
		}
		return;
	}
	if (bRadioVoicePaused)
	{
		if (RadioVoiceComponent)
		{
			RadioVoiceComponent->SetPaused(false);
		}
		bRadioVoicePaused = false;
	}
	if (RadioVoiceComponent && !RadioVoiceComponent->IsPlaying())
	{
		RadioVoiceComponent = nullptr;
	}
	if (!World)
	{
		return;
	}
	const FAshfallRadioQueue& Radio = Core.RadioLine();
	if (!Radio.Showing())
	{
		return;
	}
	const uint64 Seq = Radio.Sequence();
	if (Seq == LastRadioVoiceSequence)
	{
		return;
	}
	LastRadioVoiceSequence = Seq;
	const FString Clip = Radio.VoiceClip();
	if (Clip.IsEmpty())
	{
		return;
	}
	const FSoftObjectPath Path = FAshfallDataLoader::AudioAssetPath(Clip);
	if (Path.IsNull())
	{
		return;
	}
	if (USoundBase* Sound = Cast<USoundBase>(Path.TryLoad()))
	{
		StopRadioVoice();
		if (UAshfallBarkDirector* Barks = UAshfallBarkDirector::Get(World))
		{
			Barks->CancelActiveBark();
		}
		if (UAshfallAudioSubsystem* Audio = UAshfallAudioSubsystem::Get(World))
		{
			RadioVoiceComponent = Audio->PlayOneShot2D(Sound, EAshfallAudioGroup::Voice, 1.f);
		}
		else
		{
			RadioVoiceComponent = UGameplayStatics::SpawnSound2D(World, Sound, 1.f);
		}
	}
}

void UAshfallSessionSubsystem::ChooseDialogue(int32 Index)
{
	if (Modal != EAshfallModal::Dialogue)
	{
		return;
	}
	const TArray<FAshfallDialogueChoice> Choices = GetDialogueChoices();
	if (!Choices.IsValidIndex(Index))
	{
		return;
	}
	const FAshfallDialogueChoice Choice = Choices[Index];
	SetFlag(Choice.SetFlag);
	if (Choice.Action == TEXT("shop"))
	{
		SetModal(EAshfallModal::Shop);
		return;
	}
	if (Choice.Action == TEXT("close"))
	{
		CloseModal();
		return;
	}
	if (Choice.Action == TEXT("lease_home"))
	{
		// Linn's housing roll: the lease is paid before the conversation moves on; a refusal stays on this node.
		if (!Core.LeaseHome(GetVendorName()))
		{
			OnChanged.Broadcast();
			return;
		}
	}
	else if (Choice.Action == TEXT("buy_starter_mule"))
	{
		AAshfallVehicle* Personal = AAshfallVehicle::FindById(GetWorld(), TEXT("personal_mule"));
		if (Personal && Personal->Model().IsOwned())
		{
			Core.Notify(TEXT("You already hold the Bay 1 Mule title."), TEXT("Kess"));
		}
		else if (Core.Shop().GetCredits() < FAshfallMuleModularState::StarterMulePrice)
		{
			Core.Notify(TEXT("You need 2,725 credits to claim the Bay 1 starter Mule."), TEXT("Kess"));
			OnChanged.Broadcast();
			return;
		}
		else
		{
			FString Msg;
			if (!Core.Shop().RemoveCredits(FAshfallMuleModularState::StarterMulePrice, Msg))
			{
				Core.Notify(Msg, TEXT("Kess"));
				OnChanged.Broadcast();
				return;
			}
			if (Personal) Personal->Model().SetOwned(true);
			Core.SetFlag(TEXT("garage:mule_owned"));
			if (Core.Journal()) Core.Journal()->Track(TEXT("garage:roadworthy"));
			if (Core.Hooks.Cue) Core.Hooks.Cue(TEXT("trade"));
			Core.MarkDirty();
			Core.Notify(TEXT("Bay 1 starter Mule purchased for 2,725 credits. Inspect the open hood, jack stands, and rear tray."), TEXT("Kess"));
		}
	}
	else if (Choice.Action == TEXT("fabricator"))
	{
		// "Use the bench.": the NPC's assembly bench opens on its job (benches agent); else the old path below
		if (FAshfallBenchHooks::OpenForNpc && FAshfallBenchHooks::OpenForNpc(this, ActiveNpcId))
		{
			return;
		}
		// No hands-on job due: the colonist's workbench opens the fabricator window (interact area, Unity
		// GameSession.Choose "fabricator" -> CityState.Fabricator at ActiveNpc.workbench).
		if (FAshfallInteractHooks::OpenFabricatorForNpc && FAshfallInteractHooks::OpenFabricatorForNpc(this, ActiveNpcId))
		{
			return;
		}
		// The workbench window is the interface agent's; until it exists Unity's no-workbench path follows "next".
		UE_LOG(LogAshfallGame, Warning, TEXT("Dialogue action 'fabricator' has no bench window yet; following 'next'."));
	}
	const FAshfallNpcDefinition* Definition = GetActiveDefinition();
	if (!Definition || !Definition->FindNode(Choice.Next))
	{
		UE_LOG(LogAshfallGame, Error, TEXT("Choice '%s' leads to missing node '%s'; closing the conversation."), *Choice.Id, *Choice.Next);
		CloseModal();
		return;
	}
	DialogueNodeId = Choice.Next;
	SpeakCurrentNode();
	OnChanged.Broadcast();
}

void UAshfallSessionSubsystem::OpenBenchModal()
{
	StopActiveVoice();
	if (AAshfallNpc* Npc = ActiveNpc.Get())
	{
		Npc->SetTalking(false);
	}
	ActiveNpc.Reset();
	ActiveNpcId = NAME_None;
	SetModal(EAshfallModal::Assembly);
}

void UAshfallSessionSubsystem::CloseModal()
{
	switch (Modal)
	{
	case EAshfallModal::Paused:
	case EAshfallModal::Inventory:
	case EAshfallModal::Journal:
	case EAshfallModal::Map:
	case EAshfallModal::Lattice:
	case EAshfallModal::Slate:
	case EAshfallModal::Stash:
	case EAshfallModal::Rest:
	case EAshfallModal::Fabricator:
	case EAshfallModal::Assembly:
	case EAshfallModal::Loot:
		SetModal(EAshfallModal::None);
		return;
	case EAshfallModal::Dialogue:
	case EAshfallModal::Shop:
		StopActiveVoice();
		if (AAshfallNpc* Npc = ActiveNpc.Get())
		{
			Npc->SetTalking(false);
		}
		ActiveNpc.Reset();
		ActiveNpcId = NAME_None;
		SetModal(EAshfallModal::None);
		return;
	default:
		return;
	}
}

void UAshfallSessionSubsystem::OpenPause()
{
	if (Modal == EAshfallModal::None)
	{
		SetModal(EAshfallModal::Paused);
	}
}

void UAshfallSessionSubsystem::HandleCancel()
{
	if (Modal == EAshfallModal::None)
	{
		OpenPause();
	}
	else
	{
		CloseModal();
	}
}

const FAshfallShopProfile& UAshfallSessionSubsystem::GetActiveShopProfile() const
{
	static const FAshfallShopProfile DefaultShop;
	const FAshfallNpcDefinition* Definition = GetActiveDefinition();
	return Definition ? Definition->Shop : DefaultShop;
}

FString UAshfallSessionSubsystem::GetVendorName() const
{
	const FAshfallNpcDefinition* Definition = GetActiveDefinition();
	return Definition ? Definition->DisplayName : FString(TEXT("Mira"));
}

bool UAshfallSessionSubsystem::TradeItem(FName ItemId, bool bSelling)
{
	const FAshfallItemSpec* Item = Core.Shop().Spec(ItemId);
	if (!Item)
	{
		return false;
	}
	if (bSelling)
	{
		return FAshfallShopModel::BuysAsSalvage(Item) ? SellSalvage(ItemId, 1) : Trade(ItemId, false);
	}
	return FAshfallMerchantStock::UsesPartsPrice(*Item, GetActiveShopProfile()) ? BuyPart(ItemId) : Trade(ItemId, true);
}

bool UAshfallSessionSubsystem::SellAllSalvage(FName ItemId)
{
	return SellSalvage(ItemId, Core.Shop().Quantity(ItemId));
}

bool UAshfallSessionSubsystem::SellAllItem(FName ItemId)
{
	if (Modal != EAshfallModal::Shop)
	{
		return false;
	}
	const FAshfallShopProfile& Profile = GetActiveShopProfile();
	const FString Vendor = GetVendorName();
	FAshfallShopModel& Shop = Core.Shop();
	const FAshfallItemSpec* Spec = Shop.Spec(ItemId);
	if (!Spec)
	{
		Notify(TEXT("That item is not available."), Vendor);
		OnTradeFinished.Broadcast(false);
		return false;
	}
	if (Core.Locks().IsLocked(ItemId))
	{
		Notify(FString::Printf(TEXT("%s is locked. Unlock it in your pack (right-click or L) to sell it."), *Spec->Name), Vendor);
		OnTradeFinished.Broadcast(false);
		return false;
	}
	if (!FAshfallMerchantStock::CanSell(*Spec, Profile))
	{
		Notify(FString::Printf(TEXT("%s does not buy %s."), *Vendor, *Spec->Name), Vendor);
		OnTradeFinished.Broadcast(false);
		return false;
	}
	const int32 Owned = Shop.Quantity(ItemId);
	if (Owned <= 0)
	{
		Notify(FString::Printf(TEXT("You have no %s to sell."), *Spec->Name), Vendor);
		OnTradeFinished.Broadcast(false);
		return false;
	}
	if (FAshfallShopModel::BuysAsSalvage(Spec))
	{
		return SellSalvage(ItemId, Owned);
	}
	FString Message;
	const int32 UnitPrice = FAshfallMerchantStock::Price(*Spec, Profile, true);
	const bool bOk = Shop.Sell(ItemId, Owned, Message, UnitPrice);
	if (bOk)
	{
		Message += Core.AfterTrade(ItemId, false);
	}
	Notify(Message, Vendor);
	OnTradeFinished.Broadcast(bOk);
	return bOk;
}

bool UAshfallSessionSubsystem::Trade(FName ItemId, bool bBuy)
{
	if (Modal != EAshfallModal::Shop)
	{
		return false;
	}
	const FAshfallShopProfile& Profile = GetActiveShopProfile();
	const FString Vendor = GetVendorName();
	FAshfallShopModel& Shop = Core.Shop();
	const FAshfallItemSpec* Spec = Shop.Spec(ItemId);
	FString Message;
	// A locked item kind is never sold (unlock it in the pack first).
	if (!bBuy && Spec && Core.Locks().IsLocked(ItemId))
	{
		Notify(FString::Printf(TEXT("%s is locked. Unlock it in your pack (right-click or L) to sell it."), *Spec->Name), Vendor);
		OnTradeFinished.Broadcast(false);
		return false;
	}
	// A counter trades only its own stock.
	const bool bStocked = Spec && (bBuy
		? FAshfallMerchantStock::CanBuy(*Spec, Profile) && !FAshfallMerchantStock::UsesPartsPrice(*Spec, Profile)
		: FAshfallMerchantStock::CanSell(*Spec, Profile));
	const int32 UnitPrice = Spec ? FAshfallMerchantStock::Price(*Spec, Profile, !bBuy) : -1;
	const bool bOk = bStocked && Shop.Trade(ItemId, bBuy, Message, Vendor, UnitPrice);
	if (!bStocked)
	{
		Message = !Spec ? FString(TEXT("That item is not available."))
			: FAshfallMerchantStock::IsMagazine(*Spec) ? FString::Printf(TEXT("%s is on the magazine shelf."), *Spec->Name)
			: bBuy ? FString::Printf(TEXT("%s does not stock %s."), *Vendor, *Spec->Name)
			: FString::Printf(TEXT("%s does not buy %s."), *Vendor, *Spec->Name);
	}
	if (bOk)
	{
		// The flask and scrap checklist, provisions onto the hotbar, the autosave.
		Message += Core.AfterTrade(ItemId, bBuy);
	}
	Notify(Message, Vendor);
	OnTradeFinished.Broadcast(bOk);
	return bOk;
}

bool UAshfallSessionSubsystem::SellSalvage(FName ItemId, int32 Count)
{
	if (Modal != EAshfallModal::Shop)
	{
		return false;
	}
	const FString Vendor = GetVendorName();
	const FAshfallShopProfile& Profile = GetActiveShopProfile();
	FAshfallShopModel& Shop = Core.Shop();
	if (Core.Locks().IsLocked(ItemId))
	{
		const FAshfallItemSpec* Spec = Shop.Spec(ItemId);
		Notify(FString::Printf(TEXT("%s is locked. Unlock it in your pack (right-click or L) to sell it."), Spec ? *Spec->Name : *ItemId.ToString()), Vendor);
		OnTradeFinished.Broadcast(false);
		return false;
	}
	FString Message = FString::Printf(TEXT("%s does not buy that."), *Vendor);
	const FAshfallItemSpec* Spec = Shop.Spec(ItemId);
	const bool bBuys = Spec && (Profile.bSalvage || Profile.BuysExtra(*Spec)) && FAshfallShopModel::BuysAsSalvage(Spec);
	const int32 UnitPrice = Spec ? FAshfallMerchantStock::Price(*Spec, Profile, true) : -1;
	const bool bOk = bBuys && Shop.Sell(ItemId, Count, Message, UnitPrice);
	if (bOk)
	{
		Core.AfterTrade(ItemId, false);
	}
	Notify(Message, Vendor);
	OnTradeFinished.Broadcast(bOk);
	return bOk;
}

bool UAshfallSessionSubsystem::BuyPart(FName ItemId)
{
	if (Modal != EAshfallModal::Shop)
	{
		return false;
	}
	const FString Vendor = GetVendorName();
	const FAshfallShopProfile& Profile = GetActiveShopProfile();
	const FAshfallItemSpec* Spec = Core.Shop().Spec(ItemId);
	const int32 UnitPrice = Spec ? FAshfallMerchantStock::Price(*Spec, Profile, false) : -1;
	FString Message = FString::Printf(TEXT("%s does not sell parts."), *Vendor);
	const bool bOk = Profile.bParts && Core.Shop().BuyPart(ItemId, 1, Message, Vendor, UnitPrice);
	if (bOk)
	{
		Core.AfterTrade(ItemId, true);
	}
	Notify(Message, Vendor);
	OnTradeFinished.Broadcast(bOk);
	return bOk;
}

bool UAshfallSessionSubsystem::DevAdjustable() const
{
	// Unity: Play, Paused, Inventory or Shop (not during a conversation).
	return Modal == EAshfallModal::None || Modal == EAshfallModal::Paused || Modal == EAshfallModal::Shop || Modal == EAshfallModal::Inventory;
}

bool UAshfallSessionSubsystem::HandleQaCommand(const FString& Name, const TSharedPtr<FJsonObject>& Args, FString& OutError)
{
	OutError.Reset();
	// dev.assembly.* belong to the benches (Assembly/AshfallBenchSubsystem), reached through their hook
	if (Name.StartsWith(TEXT("dev.assembly.")) && FAshfallBenchHooks::QaCommand) return FAshfallBenchHooks::QaCommand(this, Name, Args, OutError);
	// dev.credits.set (slice addition) and every model command live in the core, with Unity's names and arguments.
	if (Name == TEXT("dev.state")) return true;
	if (Name == TEXT("dev.save.continue") || Name == TEXT("dev.save.newGame"))
	{
		if (Name == TEXT("dev.save.continue"))
		{
			// Restart from the save (QA): back to the start-menu state, then Continue.
			CloseModal();
			Core.bStarted = false;
			if (!ContinueGame()) OutError = TEXT("unavailable: The save could not be loaded; a new game started.");
		}
		else
		{
			CloseModal();
			Core.bStarted = false;
			StartNewGame();
		}
		return true;
	}
	bool bExtensionHandled = false;
	QaCommandExtensions.Broadcast(Name, Args, bExtensionHandled, OutError);
	if (bExtensionHandled) return true;
	return Core.HandleDevCommand(Name, Args, DevAdjustable(), OutError);
}

bool UAshfallSessionSubsystem::DevGrantCredits(int32 Amount, FString& OutMessage, bool bNotify)
{
	OutMessage.Reset();
	if (!Core.IsReady())
	{
		OutMessage = TEXT("Session is not ready.");
		return false;
	}
	if (Amount == 0 || FMath::Abs(Amount) > 1000000)
	{
		OutMessage = TEXT("Credit delta must be between -1000000 and 1000000 (non-zero).");
		return false;
	}
	const bool bOk = Amount > 0
		? Core.Shop().Grant(NAME_None, 0, Amount, OutMessage)
		: Core.Shop().RemoveCredits(-Amount, OutMessage);
	if (!bOk)
	{
		return false;
	}
	if (Core.Orders())
	{
		Core.Orders()->MarkDirty();
	}
	Core.MarkDirty();
	if (bNotify)
	{
		Core.Notify(OutMessage, TEXT("Dev"));
	}
	Core.Changed.Broadcast();
	return true;
}

bool UAshfallSessionSubsystem::DevSetCredits(int32 Amount, FString& OutMessage, bool bNotify)
{
	OutMessage.Reset();
	if (!Core.IsReady())
	{
		OutMessage = TEXT("Session is not ready.");
		return false;
	}
	if (Amount < 0 || Amount > 1000000)
	{
		OutMessage = TEXT("Credits must be between 0 and 1000000.");
		return false;
	}
	const int32 Delta = Amount - Core.Shop().GetCredits();
	if (!Core.Shop().TryApply({}, Delta, OutMessage))
	{
		return false;
	}
	OutMessage = FString::Printf(TEXT("Credits set to %d cr."), Amount);
	if (Core.Orders())
	{
		Core.Orders()->MarkDirty();
	}
	Core.MarkDirty();
	if (bNotify)
	{
		Core.Notify(OutMessage, TEXT("Dev"));
	}
	Core.Changed.Broadcast();
	return true;
}

void UAshfallSessionSubsystem::AppendQaSnapshot(const TSharedRef<FJsonObject>& Snapshot) const
{
	if (FAshfallBenchHooks::QaSnapshot) FAshfallBenchHooks::QaSnapshot(this, Snapshot);   // the "assembly" block
	auto Strings = [](const TArray<FString>& Values)
	{
		TArray<FString> Sorted = Values;
		Sorted.Sort();
		TArray<TSharedPtr<FJsonValue>> Array;
		for (const FString& Value : Sorted)
		{
			Array.Add(MakeShared<FJsonValueString>(Value));
		}
		return Array;
	};

	// Merge into objects the QA bridge has already written (contract section 5), creating them only when absent.
	auto ObjectIn = [&Snapshot](const TCHAR* Field) -> TSharedRef<FJsonObject>
	{
		const TSharedPtr<FJsonObject>* Existing = nullptr;
		if (Snapshot->TryGetObjectField(Field, Existing) && Existing && Existing->IsValid())
		{
			return Existing->ToSharedRef();
		}
		const TSharedRef<FJsonObject> Created = MakeShared<FJsonObject>();
		Snapshot->SetObjectField(Field, Created);
		return Created;
	};

	const TSharedRef<FJsonObject> Session = ObjectIn(TEXT("session"));
	Session->SetStringField(TEXT("state"), GetStateName());
	Session->SetStringField(TEXT("modal"), StaticEnum<EAshfallModal>()->GetNameStringByValue(int64(Modal)));
	const FAshfallShopModel& Shop = Core.Shop();
	Session->SetNumberField(TEXT("credits"), Shop.GetCredits());
	Session->SetNumberField(TEXT("purchases"), Shop.GetPurchases());
	Session->SetNumberField(TEXT("sales"), Shop.GetSales());
	Session->SetBoolField(TEXT("boughtFlask"), Core.bBoughtFlask);
	Session->SetBoolField(TEXT("soldScrap"), Core.bSoldScrap);
	Session->SetStringField(TEXT("notice"), Core.GetNotice());
	Session->SetArrayField(TEXT("spoken"), Strings(Core.Spoken.Array()));
	Core.AppendSnapshot(Session);
	Session->SetBoolField(TEXT("dataLoaded"), bDataLoaded);
	const TSharedRef<FJsonObject> Quantities = MakeShared<FJsonObject>();
	for (const FName& Id : Shop.GetOrder())
	{
		Quantities->SetNumberField(Id.ToString(), Shop.Quantity(Id));
	}
	Session->SetObjectField(TEXT("quantities"), Quantities);

	// "prompt" and "target" belong to the bridge (from the character); only the conversation fields are added here.
	const TSharedRef<FJsonObject> Interaction = ObjectIn(TEXT("interaction"));
	const FAshfallNpcDefinition* Definition = GetActiveDefinition();
	if (Definition)
	{
		Interaction->SetStringField(TEXT("npc"), Definition->DisplayName);
	}
	else
	{
		Interaction->SetField(TEXT("npc"), MakeShared<FJsonValueNull>());
	}
	// Whether the colonist's voice line is playing right now (its audio component).
	const AAshfallNpc* Speaker = ActiveNpc.Get();
	Interaction->SetBoolField(TEXT("speaking"), Speaker && Speaker->IsSpeaking());
	if (Modal == EAshfallModal::Dialogue)
	{
		Interaction->SetStringField(TEXT("node"), DialogueNodeId);
		TArray<TSharedPtr<FJsonValue>> Labels;
		for (const FAshfallDialogueChoice& Choice : GetDialogueChoices())
		{
			Labels.Add(MakeShared<FJsonValueString>(Choice.Label));
		}
		Interaction->SetArrayField(TEXT("choices"), Labels);
	}
	else
	{
		Interaction->SetField(TEXT("node"), MakeShared<FJsonValueNull>());
		Interaction->SetField(TEXT("choices"), MakeShared<FJsonValueNull>());
	}
	if (Modal == EAshfallModal::Shop)
	{
		Interaction->SetStringField(TEXT("shop"), GetActiveShopProfile().Title);
	}
	else
	{
		Interaction->SetField(TEXT("shop"), MakeShared<FJsonValueNull>());
	}
	Interaction->SetArrayField(TEXT("flags"), Strings(Core.GetFlags().Array()));
	QaSnapshotExtensions.Broadcast(Snapshot);
}

// ------------------------------------------------------------------ play (session core)

void UAshfallSessionSubsystem::UseHotbar(int32 Slot)
{
	if (Modal == EAshfallModal::None) Core.UseHotbar(Slot);
}

bool UAshfallSessionSubsystem::DropItem(FName ItemId, int32 Count)
{
	const bool bOk = Core.DropItem(ItemId, Count);
	OnChanged.Broadcast();
	return bOk;
}

bool UAshfallSessionSubsystem::UseItem(FName ItemId)
{
	return Modal == EAshfallModal::None && Core.UseItem(ItemId);
}

bool UAshfallSessionSubsystem::AssignHotbar(int32 Slot, FName ItemId)
{
	return Core.AssignHotbar(Slot, ItemId);
}

bool UAshfallSessionSubsystem::AssignHotbarProgram(int32 Slot, const FString& ProgramId)
{
	return Core.AssignHotbarProgram(Slot, ProgramId);
}

bool UAshfallSessionSubsystem::ToggleLock(FName ItemId)
{
	return Core.ToggleLock(ItemId);
}

bool UAshfallSessionSubsystem::OpenStash()
{
	if (Modal != EAshfallModal::None) return false;
	if (!Core.IsLeased())
	{
		Notify(TEXT("The locker is chained. Linn on the hill holds the lease."), TEXT("Ward"));
		return false;
	}
	SetModal(EAshfallModal::Stash);
	return true;
}

bool UAshfallSessionSubsystem::MoveStash(FName ItemId, int32 Count, bool bStore)
{
	return Modal == EAshfallModal::Stash && Core.MoveStash(ItemId, Count, bStore);
}

bool UAshfallSessionSubsystem::OpenRest()
{
	if (Modal != EAshfallModal::None || !Core.IsLeased()) return false;
	SetModal(EAshfallModal::Rest);
	return true;
}

void UAshfallSessionSubsystem::Rest(float Hour)
{
	if (Modal != EAshfallModal::Rest) return;
	Core.Rest(Hour);
	CloseModal();
	Core.SaveNow(TEXT("rest"));
}

void UAshfallSessionSubsystem::TogglePersonalWindow(EAshfallModal Window)
{
	auto Personal = [](EAshfallModal M) { return M == EAshfallModal::Inventory || M == EAshfallModal::Journal || M == EAshfallModal::Map || M == EAshfallModal::Lattice || M == EAshfallModal::Slate; };
	if (!Personal(Window)) return;
	if (Modal == Window) CloseModal();
	else if (Modal == EAshfallModal::None || Personal(Modal)) SetModal(Window);
}

bool UAshfallSessionSubsystem::ContinueGame()
{
	StopRadioVoice();
	LastRadioVoiceSequence = 0;
	const bool bOk = Core.Continue();
	OnChanged.Broadcast();
	return bOk;
}

void UAshfallSessionSubsystem::StartNewGame()
{
	StopRadioVoice();
	LastRadioVoiceSequence = 0;
	Core.NewGame();
	if (const UGameInstance* GI = GetGameInstance())
	{
		if (UWorld* World = GI->GetWorld())
		{
			if (UAshfallPlayerCombat* Combat = UAshfallPlayerCombat::Find(World))
			{
				Combat->ResetForNewGame();
			}
		}
	}
	OnChanged.Broadcast();
}
