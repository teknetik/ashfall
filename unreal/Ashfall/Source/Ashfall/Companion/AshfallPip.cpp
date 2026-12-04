#include "Companion/AshfallPip.h"

#include "Companion/AshfallPipBrainClient.h"

#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/World.h"
#include "Game/AshfallLatticeModel.h"
#include "Game/AshfallQuestJournal.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallStashModel.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Player/AshfallCharacter.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundBase.h"
#include "Vehicles/AshfallCargoProgress.h"
#include "Vehicles/AshfallVehicleDirector.h"

using namespace AshfallPipRecovery;

TMulticastDelegate<void(const FString&, const FString&, float)> AAshfallPip::OnCaption;

namespace
{
	const TCHAR* OwnerKey = TEXT("pip");
	const TCHAR* BrushItem = TEXT("pip_contact_brush");
	const TCHAR* SpindleItem = TEXT("pip_knee_spindle");
	TArray<TSharedPtr<FJsonValue>> Vec(const FVector& V)
	{
		return { MakeShared<FJsonValueNumber>(V.X), MakeShared<FJsonValueNumber>(V.Y), MakeShared<FJsonValueNumber>(V.Z) };
	}

	/** IAshfallPipWorld over real traces (Unity metres in, Unreal queries inside). */
	struct FTraceWorld : public IAshfallPipWorld
	{
		const UWorld* World = nullptr;
		FCollisionQueryParams Params;
		virtual bool Floor(const FVector& P, FVector& OutGround) const override
		{
			const FVector From = FAshfallUnitySpace::PositionToUnreal(P + FVector(0, .65, 0));
			FHitResult Hit;
			if (!World->LineTraceSingleByChannel(Hit, From, From - FVector(0, 0, 155), ECC_Visibility, Params) || Hit.ImpactNormal.Z <= .6f) return false;
			OutGround = FAshfallUnitySpace::PositionToUnity(Hit.ImpactPoint);
			return true;
		}
		virtual bool Occupied(const FVector& Feet) const override
		{
			// Capsule from .41 to 1.36 m sphere centres, radius .22 m.
			const FVector Centre = FAshfallUnitySpace::PositionToUnreal(Feet + FVector(0, (.41 + 1.36) * .5, 0));
			return World->OverlapBlockingTestByChannel(Centre, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeCapsule(22.f, (1.36f - .41f) * 50.f + 22.f), Params);
		}
		virtual bool CapsuleCast(const FVector& A, const FVector& Dir, float Distance) const override
		{
			const FVector From = FAshfallUnitySpace::PositionToUnreal(A + FVector(0, (.41 + 1.36) * .5, 0));
			const FVector To = From + FAshfallUnitySpace::DirectionToUnreal(Dir) * Distance * 100.f;
			FHitResult Hit;
			return World->SweepSingleByChannel(Hit, From, To, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeCapsule(22.f, (1.36f - .41f) * 50.f + 22.f), Params);
		}
	};
}

// ------------------------------------------------------------------ posts

AAshfallPipPost::AAshfallPipPost() { RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); }
FText AAshfallPipPost::GetInteractionPrompt() const { return Pip ? FText::FromString(Pip->PostPrompt(Kind)) : FText::GetEmpty(); }
FVector AAshfallPipPost::GetInteractionLocation() const { return Pip && Kind == EAshfallPipPostKind::Tray ? Pip->PostLocation(Kind) : GetActorLocation(); }
float AAshfallPipPost::GetInteractionRadius() const { return Pip && Pip->PostEnabled(Kind) ? Range : 0.f; }
void AAshfallPipPost::Interact(AAshfallCharacter*) { if (Pip) Pip->UsePost(Kind); }

// ------------------------------------------------------------------ actor

AAshfallPip::AAshfallPip()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

FAshfallSessionCore* AAshfallPip::Core() const
{
	UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	return S ? &S->GetCore() : nullptr;
}

AAshfallCharacter* AAshfallPip::Player() const
{
	const APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	return PC ? Cast<AAshfallCharacter>(PC->GetPawn()) : nullptr;
}

bool AAshfallPip::Has(const TCHAR* Flag) const { const FAshfallSessionCore* C = Core(); return C && C->HasFlag(Flag); }

void AAshfallPip::Record(const TCHAR* Receipt)
{
	if (FAshfallSessionCore* C = Core()) TryRecord(C->GetFlags(), Receipt, [C](const FString& R) { C->SetFlag(R); });
}

void AAshfallPip::Tell(const FString& Text) { if (FAshfallSessionCore* C = Core()) C->Notify(Text, TEXT("Pip · robot recovery")); }

bool AAshfallPip::Available() const
{
	const FAshfallSessionCore* C = Core();
	return C && C->bStarted && Player() && C->HasFlag(Trusted) && C->Device() && C->Device()->Online(Link);
}

bool AAshfallPip::Working() const
{
	const UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	return Available() && S && !S->IsModalOpen();
}

TArray<FString> AAshfallPip::RadialNames() { return { TEXT("Assist"), TEXT("Stay"), TEXT("Guard"), TEXT("Attack"), TEXT("Recall"), TEXT("Any ideas?") }; }

void AAshfallPip::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BuildModel();
}

void AAshfallPip::BuildModel()
{
	for (UStaticMeshComponent* C : PartComponents) if (C) C->DestroyComponent();
	for (UStaticMeshComponent* C : Struts) if (C) C->DestroyComponent();
	for (TPair<FName, TObjectPtr<USceneComponent>>& J : JointComponents) if (J.Value) J.Value->DestroyComponent();
	PartComponents.Reset(); Struts.Reset(); JointComponents.Reset();
	for (const FAshfallPipJoint& J : Joints)
	{
		USceneComponent* S = NewObject<USceneComponent>(this, NAME_None, RF_Transient);
		TObjectPtr<USceneComponent>* Parent = J.Parent.IsNone() ? nullptr : JointComponents.Find(J.Parent);
		S->SetupAttachment(Parent ? Parent->Get() : RootComponent.Get());
		S->SetRelativeTransform(J.Rest);
		S->RegisterComponent();
		JointComponents.Add(J.Name, S);
	}
	for (const FAshfallVehiclePart& P : Parts)
	{
		if (!P.Mesh) continue;
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		C->SetStaticMesh(P.Mesh);
		for (int32 I = 0; I < P.Materials.Num(); ++I) if (P.Materials[I]) C->SetMaterial(I, P.Materials[I]);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetMobility(EComponentMobility::Movable);
		TObjectPtr<USceneComponent>* J = P.Pivot.IsNone() ? nullptr : JointComponents.Find(P.Pivot);
		C->SetupAttachment(J ? J->Get() : RootComponent.Get());
		C->SetRelativeTransform(P.Relative);
		C->RegisterComponent();
		PartComponents.Add(C);
	}
	// Leg geometry in Unity space (the gait maths is Unity's).
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const TCHAR* S = Side == 0 ? TEXT("L") : TEXT("R");
		auto Rest = [this](const FString& Name) -> FVector
		{
			const FAshfallPipJoint* J = Joints.FindByPredicate([&](const FAshfallPipJoint& X) { return X.Name == FName(*Name); });
			return J ? FAshfallUnitySpace::PositionToUnity(J->Rest.GetLocation()) : FVector::ZeroVector;
		};
		Legs[Side].Thigh = Rest(FString(TEXT("Knee")) + S);
		Legs[Side].Shin = Rest(FString(TEXT("Ankle")) + S);
		Legs[Side].Pad = Rest(FString(TEXT("Sole")) + S);
		if (StrutMesh)
			for (const TCHAR* Hinge : { TEXT("Hip"), TEXT("Knee") })
			{
				TObjectPtr<USceneComponent>* J = JointComponents.Find(FName(FString(Hinge) + S));
				if (!J) continue;
				UStaticMeshComponent* Rod = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
				Rod->SetStaticMesh(StrutMesh);
				Rod->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Rod->SetupAttachment(J->Get());
				Rod->RegisterComponent();
				Struts.Add(Rod);
			}
	}
	Pose(true, 0, true);
}

void AAshfallPip::BeginPlay()
{
	Super::BeginPlay();
	FString Json;
	if (FFileHelper::LoadFileToString(Json, *FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/pip_companion.json"))))
	{
		TSharedPtr<FJsonObject> O;
		if (FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), O) && O.IsValid())
		{
			auto Num = [&O](const TCHAR* K, float& V) { double D; if (O->TryGetNumberField(K, D)) V = float(D); };
			Num(TEXT("sightRange"), SightRange); Num(TEXT("guardRadius"), GuardRadius); Num(TEXT("attackLeash"), AttackLeash);
			Num(TEXT("commandRange"), CommandRange); Num(TEXT("inspectSeconds"), InspectSeconds); Num(TEXT("pulseRange"), PulseRange);
			Num(TEXT("pulseCooldown"), PulseCooldown); Num(TEXT("pulseDamage"), PulseDamage); Num(TEXT("stunSeconds"), StunSeconds);
			Num(TEXT("observationInterval"), ObservationInterval); Num(TEXT("lingerSeconds"), LingerSeconds);
			Num(TEXT("onlineRetrySeconds"), OnlineRetrySeconds); Num(TEXT("speechVolume"), SpeechVolume);
		}
	}
	if (FFileHelper::LoadFileToString(Json, *FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/Pip/lines.json")))) Lines.LoadJson(Json);
	Speaker = NewObject<UAudioComponent>(this, NAME_None, RF_Transient);
	Speaker->SetupAttachment(RootComponent);
	Speaker->bAutoActivate = false;
	Speaker->RegisterComponent();
	CompanionValue.Restore(nullptr, FAshfallUnitySpace::PositionToUnity(GetActorLocation()));
	if (FAshfallSessionCore* C = Core())
	{
		C->RegisterSaveSection(OwnerKey, {
			[this]() -> TSharedPtr<FJsonValue> { return MakeShared<FJsonValueObject>(CompanionValue.Capture().ToJson()); },
			[this](const TSharedPtr<FJsonValue>& V)
			{
				const TSharedPtr<FJsonObject>* O = nullptr;
				if (V.IsValid() && V->TryGetObject(O) && O) { const FAshfallPipState S = FAshfallPipState::FromJson(*O); CompanionValue.Restore(&S, FAshfallUnitySpace::PositionToUnity(GetActorLocation())); }
				else CompanionValue.Restore(nullptr, FAshfallUnitySpace::PositionToUnity(GetActorLocation()));
				Enemy.Reset();
			} });
		C->RegisterMissionSource(OwnerKey, [this](TArray<FAshfallMission>& M) { AddMissions(M); });
		C->SnapshotContributors.Add(OwnerKey, [this](const TSharedRef<FJsonObject>& S) { S->SetObjectField(TEXT("pip"), NativeSnapshot()); });
		C->CommandHandlers.Add(OwnerKey, [this](const FString& Name, const TSharedPtr<FJsonObject>& Args, FString& OutError)
		{
			if (!Name.StartsWith(TEXT("dev.pip."))) return false;
			if (Name == TEXT("dev.pip.command"))
			{
				double Sel = -1;
				if (!Args.IsValid() || !Args->TryGetNumberField(TEXT("selection"), Sel)) { OutError = TEXT("bad_args: selection 0-5"); return true; }
				if (!CanCommand()) { OutError = TEXT("refused: not commandable"); return true; }
				CommitCommand(int32(Sel));
				return true;
			}
			if (Name == TEXT("dev.pip.trust"))
			{
				// QA setup: the paid freight receipt and every rescue receipt in order, then the Lattice link online.
				FAshfallSessionCore* Co = Core();
				Co->SetFlag(FAshfallCargoProgress::AcceptedFlag);
				Co->SetFlag(FAshfallCargoProgress::PaidFlag);
				for (const TCHAR* R : { Heard, Met, Brush, Stable, Loaded, Delivered, Spindle, Repaired, Trusted }) Record(R);
				FString Why;
				if (FAshfallLatticeModel* Device = Co->Device())
				{
					Device->Discover(Trusted);
					if (!Device->Installed(Link)) Device->TryInstall(Link, Why);
					if (!Device->TrySetEnabled(Link, true, Why)) OutError = TEXT("link_offline: ") + Why;
				}
				return true;
			}
			OutError = TEXT("unknown_command: ") + Name;
			return true;
		});
	}
	if (Director)
	{
		Director->RescueBedMass = [this]() { return BedMass(); };
		Director->RescueInHands = []() { return false; };
	}
}

void AAshfallPip::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Brain.IsValid()) { Brain->Cancel(); Brain.Reset(); }
	if (FAshfallSessionCore* C = Core())
	{
		C->UnregisterSaveSection(OwnerKey);
		C->UnregisterMissionSource(OwnerKey);
		C->SnapshotContributors.Remove(OwnerKey);
		C->CommandHandlers.Remove(OwnerKey);
	}
	Super::EndPlay(Reason);
}

// ------------------------------------------------------------------ speech

void AAshfallPip::Say(const FString& Group, bool bInterrupt)
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (!Working() || (!bInterrupt && (Now < SpeakingUntil || Now - LastLocalAt < 10))) return;
	const FAshfallPipLine* L = Lines.Pick(Group, [](int32 N) { return FMath::RandRange(0, N - 1); });
	if (!L) return;
	LastLocalAt = Now;
	++LocalCount;
	// Audio path rule (contract section 5): Resources/PipVoice/<id> -> /Game/Ashfall/Ported/Audio/_Other/Resources/PipVoice/<id>.
	const FString Asset = TEXT("/Game/Ashfall/Ported/Audio/_Other/Resources/PipVoice/") + L->Id + TEXT(".") + L->Id;
	SayText(L->Text, LoadObject<USoundBase>(nullptr, *Asset, nullptr, LOAD_Quiet | LOAD_NoWarn));
}

void AAshfallPip::SayText(const FString& Text, USoundBase* Sound)
{
	LastText = Text;
	const float Seconds = Sound ? Sound->GetDuration() + .3f : FAshfallPipLines::TextSeconds(Text);
	SpeakingUntil = GetWorld()->GetTimeSeconds() + Seconds;
	OnCaption.Broadcast(TEXT("Pip"), Text, Seconds);
	if (Speaker)
	{
		Speaker->Stop();
		if (Sound) { Speaker->SetSound(Sound); Speaker->SetVolumeMultiplier(SpeechVolume); Speaker->Play(); }
	}
}

// ------------------------------------------------------------------ commands

namespace
{
	const TCHAR* OrderName(EAshfallPipOrder O)
	{
		switch (O) { case EAshfallPipOrder::Stay: return TEXT("Stay"); case EAshfallPipOrder::Guard: return TEXT("Guard"); case EAshfallPipOrder::Attack: return TEXT("Attack"); default: return TEXT("Assist"); }
	}
}

void AAshfallPip::CommitCommand(int32 Selection, const TOptional<FVector>& GuardPoint, const FString& EnemyName)
{
	const FVector Here = FAshfallUnitySpace::PositionToUnity(GetActorLocation());
	FString Group;
	switch (Selection)
	{
	case 0: Group = CompanionValue.Command(CanCommand(), EAshfallPipOrder::Assist, Here); break;
	case 1: Group = CompanionValue.Command(CanCommand(), EAshfallPipOrder::Stay, Here); break;
	case 2: Group = CompanionValue.Command(CanCommand(), EAshfallPipOrder::Guard, GuardPoint.Get(Here)); break;
	case 3: Group = CompanionValue.Command(CanCommand(), EAshfallPipOrder::Attack, Here, EnemyName, !EnemyName.IsEmpty()); break;
	case 4: Group = CompanionValue.Recall(CanCommand()); break;
	case 5:
		if (CanCommand())
		{
			CompanionValue.Bump();
			const FAshfallSessionCore* C = Core();
			const FAshfallMission* T = C && C->Journal() ? C->Journal()->Tracked() : nullptr;
			const bool bLead = T && T->IsActive() && !T->Objective.IsEmpty() && !T->Id.StartsWith(TEXT("robot:pip:"));
			if (!bLead) Group = TEXT("nothing");
			else
			{
				// C# Think: the live helper chooses among real observations only; any failure falls back to LocalHint.
				if (!Brain.IsValid() && FAshfallPipBrainClient::Enabled()) Brain = MakeShared<FAshfallPipBrainClient>();
				TArray<FAshfallPipObservation> Choices;
				FAshfallPipObservation& O = Choices.AddDefaulted_GetRef();
				O.Id = T->Id; O.Action = TEXT("inspect"); O.Mission = T->Id; O.Objective = T->Objective;
				O.Facts = FString::Printf(TEXT("Tracked mission %s. Current objective: %s"), *T->Title, *T->Objective);
				const int32 Asked = CompanionValue.Revision();
				TWeakObjectPtr<AAshfallPip> Self(this);
				const bool bStarted = Brain.IsValid() && Brain->Decide(OrderName(CompanionValue.Order()), true, Choices,
					[Self, Choices, Asked](TOptional<FAshfallPipBrainAnswer> Answer)
					{
						AAshfallPip* P = Self.Get();
						if (!P || P->CompanionValue.Revision() != Asked) return;
						int32 Index = INDEX_NONE;
						if (Answer.IsSet() && AshfallPipPolicy::ValidAnswer(&Answer.GetValue(), Choices, Index)) P->SayText(Answer->Text, nullptr);
						else P->LocalHint();
					});
				if (!bStarted) LocalHint();
			}
		}
		break;
	default: break;
	}
	if (!Group.IsEmpty()) Say(Group, true);
	if (FAshfallSessionCore* C = Core()) C->SaveNow(TEXT("Pip command"));
}

void AAshfallPip::LocalHint()
{
	// Offline hint: the tracked mission's actual objective, no inferred mechanics (C# LocalHint).
	const FAshfallSessionCore* C = Core();
	const FAshfallMission* T = C && C->Journal() ? C->Journal()->Tracked() : nullptr;
	if (T && T->IsActive() && !T->Objective.IsEmpty() && !T->Id.StartsWith(TEXT("robot:pip:"))) SayText(TEXT("Our next lead: ") + T->Objective, nullptr);
	else Say(TEXT("nothing"), true);
}

void AAshfallPip::SenseThreats()
{
	AAshfallCharacter* P = Player();
	if (!P || !Threats) return;
	const FVector PlayerAt = FAshfallUnitySpace::PositionToUnity(P->GetFeetLocation());
	if (Enemy)
	{
		const bool bGone = !Enemy->Actor.IsValid() || !Enemy->bAlive;
		const float Leash = CompanionValue.Order() == EAshfallPipOrder::Guard ? GuardRadius : AttackLeash;
		if (bGone || !AshfallPipPolicy::CanPursue(PlayerAt, CompanionValue.Anchor(), Enemy->Position, Leash, CompanionValue.Order()))
		{
			Enemy.Reset();
			CompanionValue.DropEnemy();
			if (bGone && CompanionValue.Chatter() > 0) Say(TEXT("clear"), false);
		}
	}
	if (CompanionValue.Order() == EAshfallPipOrder::Stay || CompanionValue.Order() == EAshfallPipOrder::Attack || Enemy) return;
	const FVector Centre = CompanionValue.Order() == EAshfallPipOrder::Guard ? CompanionValue.Anchor() : PlayerAt;
	const float Radius = CompanionValue.Order() == EAshfallPipOrder::Guard ? GuardRadius : 6.f;
	TOptional<FAshfallPipThreat> Best;
	for (const FAshfallPipThreat& T : Threats())
		if (T.bAlive && !T.bOrganic && T.bEngaged && FVector::Dist(Centre, T.Position) <= Radius && (!Best || FVector::DistSquared(Centre, T.Position) < FVector::DistSquared(Centre, Best->Position)))
			Best = T;
	if (!Best) return;
	Enemy = Best;
	CompanionValue.SetEnemy(Best->Name);
	CompanionValue.Bump();
	const float Now = GetWorld()->GetTimeSeconds();
	if (CompanionValue.Chatter() > 0 && Best->Name != LastThreat && Now >= NextThreatVoice) { Say(TEXT("threat"), true); LastThreat = Best->Name; NextThreatVoice = Now + 18; }
}

// ------------------------------------------------------------------ tick: dock, walk, pose

void AAshfallPip::Tick(float Dt)
{
	Super::Tick(Dt);
	FAshfallSessionCore* C = Core();
	AAshfallCharacter* P = Player();
	if (!C || !C->bStarted || !P) return;
	const UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	if (S && S->IsModalOpen()) return;
	const float Now = GetWorld()->GetTimeSeconds();
	// The two-note call near the reel (C# Update): heard once, then met by E on the tray.
	const bool bPipAvailable = Has(Dispatched) || Has(Heard);
	if (bPipAvailable && !Has(Met) && Now >= NextCall && FVector::Dist(P->GetFeetLocation(), FieldSeat.GetLocation()) <= HearingRange * 100.f)
	{
		NextCall = Now + 18;
		if (Speaker && Call) { Speaker->SetSound(Call); Speaker->Play(); }
		if (!Has(Heard)) { Record(Heard); C->RadioSay(DistressCall, TEXT("Weak machine signal")); }
	}
	const bool bLinked = Available();
	AAshfallVehicle* Driven = AAshfallVehicle::Driven();
	const bool bRide = bLinked && Driven && CompanionValue.RidesWithPlayer();
	if (bRide != bWasRiding)
	{
		CompanionValue.Bump();
		Enemy.Reset();
		if (bRide) Say(TEXT("dock"), true);
		bWasRiding = bRide;
	}
	if (!bLinked || bRide)
	{
		// Seated: on the shop stand, the field seat, the Mule bed (the third cargo socket) or riding.
		FTransform Seat = DurableSeat();
		if (bRide && Driven && Director && Driven->IsPrimary() && Director->CargoSocketsLocal.IsValidIndex(2)) Seat = Director->CargoSocketsLocal[2] * Driven->OriginTransform();
		else if (OnBed() && Director && Director->Mule && Director->CargoSocketsLocal.IsValidIndex(2)) Seat = Director->CargoSocketsLocal[2] * Director->Mule->OriginTransform();
		SetActorTransform(Seat);
		GaitSpeed = 0; Phase = 0; Path.Reset();
		Pose(bRide || !Has(Repaired), Dt, bRide);
		return;
	}
	if (!bWasAvailable) { bWasAvailable = true; }
	if (Now >= NextSense) { NextSense = Now + .2f; SenseThreats(); }
	if (Enemy && Pulse && Now >= NextPulse && FVector::Dist(FAshfallUnitySpace::PositionToUnity(GetActorLocation()), Enemy->Position) <= PulseRange)
	{
		NextPulse = Now + PulseCooldown;
		++Pulses;
		Pulse(*Enemy, PulseDamage, StunSeconds);
	}
	Walk(Dt);
	Pose(false, Dt, false);
}

void AAshfallPip::Walk(float Dt)
{
	AAshfallCharacter* P = Player();
	FTraceWorld World;
	World.World = GetWorld();
	World.Params = FCollisionQueryParams(SCENE_QUERY_STAT(AshfallPip), false, this);
	World.Params.AddIgnoredActor(P);
	const FVector Here = FAshfallUnitySpace::PositionToUnity(GetActorLocation());
	// Formation slot: .86 m right and .78 m behind the player (Unity heading = the visual's facing).
	const FRotator Yaw(0, P->GetActorRotation().Yaw, 0);
	const FVector Slot = P->GetFeetLocation() + Yaw.RotateVector(FVector(-78, 86, 0));
	const FVector EnemyAt = Enemy ? Enemy->Position : FVector::ZeroVector;
	FVector Target = CompanionValue.MovementTarget(FAshfallUnitySpace::PositionToUnity(Slot), Here, Enemy ? &EnemyAt : nullptr, nullptr, PulseRange);
	FVector Delta = Target - Here; Delta.Y = 0;
	float Walked = 0;
	FVector Look = FAshfallUnitySpace::PositionToUnity(P->GetFeetLocation()) - Here;
	// Far behind and out of view while assisting: catch up to the slot (C# catchUp).
	bool bOutOfView = true;
	if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		FVector2D Screen;
		bOutOfView = !PC->ProjectWorldLocationToScreen(GetActorLocation() + FVector(0, 0, 60), Screen, false);
		int32 W = 0, H = 0; PC->GetViewportSize(W, H);
		bOutOfView |= Screen.X < -.1f * W || Screen.X > 1.1f * W || Screen.Y < -.1f * H || Screen.Y > 1.1f * H;
	}
	FVector Arrival;
	if (Delta.SizeSquared() > 225.f && CompanionValue.Order() == EAshfallPipOrder::Assist && bOutOfView && World.Floor(Target, Arrival) && !World.Occupied(Arrival))
	{
		SetActorLocation(FAshfallUnitySpace::PositionToUnreal(Arrival));
		Path.Reset(); GaitSpeed = 0;
		return;
	}
	const float Now = GetWorld()->GetTimeSeconds();
	if (Delta.SizeSquared() > .000225f)
	{
		if (Path.Num() && (Target - PathTarget).SizeSquared() > 4) Path.Reset();
		if (Path.Num() && (Path[0] - Here).SizeSquared() < .12f) Path.RemoveAt(0);
		const FVector Toward1 = Here + (Target - Here).GetSafeNormal() * FMath::Min(1.f, float((Target - Here).Size()));
		if (!Path.Num() && Now >= NextPath && !AshfallPipNavigation::Segment(World, Here, Toward1))
		{
			AshfallPipNavigation::FindPath(World, Here, Target, Path);
			PathTarget = Target;
			NextPath = Now + 1.5f;
		}
		const FVector Destination = Path.Num() ? Path[0] : Target;
		FVector Toward = Destination - Here; Toward.Y = 0;
		const float Pace = FMath::Min(6.f * 1.15f, Delta.Size() * 6.f);
		const FVector Dir = Toward.GetSafeNormal();
		Look = Dir;
		const FVector Fwd = FAshfallUnitySpace::DirectionToUnity(GetActorRotation().Vector());
		const float Alignment = FMath::Clamp(float(FVector::DotProduct(Fwd, Dir)), 0.f, 1.f);
		const float Step = FMath::Min(float(Toward.Size()), Dt * Pace * FMath::Max(Alignment, .25f));
		FVector Next = Here + Dir * Step, Ground;
		if (Step > 0 && AshfallPipNavigation::Segment(World, Here, Next) && World.Floor(Next, Ground))
		{
			SetActorLocation(FAshfallUnitySpace::PositionToUnreal(Ground));
			Walked = FVector::Dist2D(FVector(Ground.X, Ground.Z, 0), FVector(Here.X, Here.Z, 0));
		}
		else if (Step > 0 && Path.Num()) { Path.Reset(); NextPath = Now + .25f; }
		Stuck = Walked < .0001f ? Stuck + Dt : 0;
		if (Stuck > 4 && Now >= BlockedCallAt)
		{
			Enemy.Reset();
			CompanionValue.DropEnemy();
			CompanionValue.InspectPoint.Reset();
			if (CompanionValue.Chatter() > 0) Say(TEXT("blocked"), true);
			BlockedCallAt = Now + 25;
		}
	}
	Look.Y = 0;
	if (Look.SizeSquared() > .001f)
	{
		const float TurnRate = FMath::Lerp(195.f, 560.f, FMath::Clamp(Walked / FMath::Max(.001f, Dt * 4), 0.f, 1.f));
		// Unity faces +Z; the Pip actor follows the Unity forward (Unreal local +Y) as the vehicle does.
		const FQuat Want = FAshfallUnitySpace::RotationToUnreal(FQuat::FindBetweenNormals(FVector(0, 0, 1), Look.GetSafeNormal()));
		SetActorRotation(FMath::QInterpConstantTo(GetActorQuat(), Want, Dt, FMath::DegreesToRadians(TurnRate)));
	}
	if (Dt > 0)
	{
		GaitSpeed = FMath::FInterpConstantTo(GaitSpeed, Walked / Dt, Dt, 28.f);
		Phase = FMath::Fmod(Phase + Walked / FMath::Max(.025f, AshfallPipGait::CycleLength(GaitSpeed)), 1.f);
	}
}

void AAshfallPip::Pose(bool bFolded, float Dt, bool bImmediate)
{
	const float Target = bFolded ? 1.f : 0.f;
	Kneel = bImmediate ? Target : FMath::FInterpConstantTo(Kneel, Target, Dt, .76f);
	const float Tuck = FMath::SmoothStep(0.f, 1.f, Kneel);
	const float Run = FMath::SmoothStep(0.f, 1.f, FMath::Clamp((GaitSpeed - 2.4f) / 3.f, 0.f, 1.f));
	const float Moving = FMath::Clamp(GaitSpeed / 1.4f, 0.f, 1.f);
	const float Stance = FMath::Lerp(.59f, .35f, Run);
	const float Lean = Run * 8 * (1 - Tuck);
	const float Cycle = AshfallPipGait::CycleLength(GaitSpeed);
	// Unity Euler(x, 0, 0) about the joint's local X is Unreal rotation about local -X by the same angle.
	auto SetX = [this](const FString& Name, float Degrees)
	{
		TObjectPtr<USceneComponent>* C = JointComponents.Find(FName(*Name));
		const FAshfallPipJoint* J = Joints.FindByPredicate([&](const FAshfallPipJoint& X) { return X.Name == FName(*Name); });
		if (!C || !*C || !J) return;
		FTransform T = J->Rest;
		T.SetRotation(FQuat(FVector(-1, 0, 0), FMath::DegreesToRadians(Degrees)));
		(*C)->SetRelativeTransform(T);
	};
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const FString S = Side == 0 ? TEXT("L") : TEXT("R");
		const float Beat = FMath::Fmod(Phase + Side * .5f, 1.f);
		const FAshfallPipLegPose L = AshfallPipGait::Pose(Legs[Side], Beat, Stance, Cycle, Moving, Run, Tuck, Lean, StrutTravel);
		SetX(TEXT("Hip") + S, L.Hip);
		SetX(TEXT("Knee") + S, L.Knee);
		SetX(TEXT("Ankle") + S, L.Ankle);
		SetX(TEXT("Shoulder") + S, L.Shoulder);
		SetX(TEXT("Elbow") + S, L.Elbow);
		(Side == 0 ? LeftKnee : RightKnee) = L.Knee;
	}
	SetX(TEXT("Head"), Tuck * 20.f - Lean * .75f);
}

// ------------------------------------------------------------------ rescue (C# FirstRobotEncounter)

bool AAshfallPip::OnBed() const { return Has(Loaded) && !Has(Delivered); }

FTransform AAshfallPip::DurableSeat() const
{
	const bool bLegacy = bHasLegacySeats && (Has(Legacy) || (Has(Heard) && !Has(Dispatched)));
	return Has(Delivered) ? ShopSeat : bLegacy ? LegacyFieldSeat : FieldSeat;
}

bool AAshfallPip::MuleParked() const
{
	const AAshfallVehicle* Mule = Director ? Director->Mule.Get() : nullptr;
	return Mule && !Mule->IsOccupied() && Mule->Parked() && !AAshfallVehicle::Driven();
}

bool AAshfallPip::MuleAt(const FTransform& Bay) const
{
	const AAshfallVehicle* Mule = Director ? Director->Mule.Get() : nullptr;
	return Mule && FVector::Dist2D(Mule->OriginTransform().GetLocation(), Bay.GetLocation()) <= ParkingRange * 100.f;
}

bool AAshfallPip::NeedsFieldRecovery() const
{
	const AAshfallVehicle* Mule = Director ? Director->Mule.Get() : nullptr;
	return OnBed() && Mule && !AshfallVehicleRules::BoundsContain(WestRoadCentre, WestRoadSize, Mule->UnityPosition());
}

bool AAshfallPip::PlayerNear(const FVector& At, float RangeCm) const
{
	const AAshfallCharacter* P = Player();
	return P && FVector::Dist(P->GetFeetLocation(), At) <= RangeCm;
}

bool AAshfallPip::StageMule(bool bField)
{
	AAshfallVehicle* Mule = Director ? Director->Mule.Get() : nullptr;
	if (!Mule || !Has(*FAshfallCargoProgress::PaidFlag) || AAshfallVehicle::Driven() || !Mule->Parked()) return false;
	const FTransform Bay = bField ? FieldBay : ShopBay;
	if (PlayerNear(Bay.GetLocation(), 220.f)) return false;
	const FVector P = FAshfallUnitySpace::PositionToUnity(Bay.GetLocation());
	const FVector F = FAshfallUnitySpace::DirectionToUnity(Bay.GetRotation().GetAxisY());
	Mule->SetUnityPose(P, FMath::RadiansToDegrees(FMath::Atan2(F.X, F.Z)));
	Mule->Model().Changed.Broadcast();
	return true;
}

FVector AAshfallPip::PostLocation(EAshfallPipPostKind Kind) const { return Kind == EAshfallPipPostKind::Tray ? GetActorLocation() : FVector::ZeroVector; }

bool AAshfallPip::PostEnabled(EAshfallPipPostKind Kind) const
{
	const bool bAvailable = Has(Dispatched) || Has(Heard);
	switch (Kind)
	{
	case EAshfallPipPostKind::Tray: return bAvailable && !Has(Delivered) && (!OnBed() || (MuleAt(ShopBay) && MuleParked()));
	case EAshfallPipPostKind::BrushRack: return Has(Met) && !Has(Stable);
	case EAshfallPipPostKind::SpindleRack: return Has(Delivered) && !Has(Repaired);
	case EAshfallPipPostKind::Shop: return true;
	}
	return false;
}

FString AAshfallPip::PostPrompt(EAshfallPipPostKind Kind) const
{
	switch (Kind)
	{
	case EAshfallPipPostKind::Tray:
		return OnBed() ? TEXT("E · Lift Pip from the Mule") : !Has(Met) ? TEXT("E · Answer the maintenance walker") : !Has(Brush) ? TEXT("E · Inspect the burnt contact")
			: !Has(Stable) ? TEXT("E · Fit the contact brush") : TEXT("E · Lift Pip's recovery tray");
	case EAshfallPipPostKind::BrushRack: return TEXT("E · Take the contact brush");
	case EAshfallPipPostKind::SpindleRack: return TEXT("E · Take the twin-marked spindle");
	case EAshfallPipPostKind::Shop:
		if (NeedsFieldRecovery()) return TEXT("E · Recover the laden Mule to the far feeder reel");
		if (Has(Delivered)) return Has(Trusted) ? TEXT("E · Check Pip's link") : Has(Repaired) ? TEXT("E · Answer Pip’s link request") : Has(Spindle) ? TEXT("E · Fit the knee spindle") : TEXT("E · Read the repair ticket");
		return OnBed() ? TEXT("E · Lower Pip onto the shop stand") : Has(*FAshfallCargoProgress::PaidFlag) && !OnBed() ? TEXT("E · Call the empty Mule to West Gate") : TEXT("E · Read the robot repair board");
	}
	return FString();
}

void AAshfallPip::UsePost(EAshfallPipPostKind Kind)
{
	FAshfallSessionCore* C = Core();
	const UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	if (!C || (S && S->IsModalOpen()) || AAshfallVehicle::Driven()) return;
	FString Why;
	const bool bPaid = Has(*FAshfallCargoProgress::PaidFlag);
	switch (Kind)
	{
	case EAshfallPipPostKind::Tray:
		if (!(Has(Dispatched) || Has(Heard))) return;
		if (!Has(Met)) { Record(Heard); Record(Met); C->RadioSay(FirstAnswer, TEXT("Pip · maintenance walker")); return; }
		if (!Has(Brush)) { Tell(TEXT("The loose copper braid runs into a charred brush holder. There's a match on the old feeder reel.")); return; }
		if (!Has(Stable))
		{
			if (!C->Shop().Remove(BrushItem, 1, Why)) { Tell(TEXT("The part is missing. Pick up another at the marked rack.")); return; }
			Record(Stable);
			C->RadioSay(FieldAnswer, TEXT("Pip"));
			return;
		}
		if (!bPaid) { Tell(TEXT("Karaveen dispatch releases the Yard Mule for private loads after its provision run. Pip can wait here.")); return; }
		if (!MuleParked() || !(OnBed() ? MuleAt(ShopBay) : MuleAt(FieldBay))) { Tell(OnBed() ? TEXT("Park at the West Gate robot shop and step out.") : TEXT("Bring the Mule alongside the reel and step out.")); return; }
		if (!OnBed())
		{
			// Deviation: the tray is seated on the bed directly (Unity: an assisted lift and placement with the cargo clips).
			Record(Loaded);
			Tell(TEXT("Tray latched. Return via Growers' western service opening and the northern lane to Second Shift. Keep reserve nano cells for the journey home."));
		}
		else
		{
			Record(Delivered);
			Tell(TEXT("Pip's left knee binds on a bent spindle. The Tool Exchange has a matching return. Look for two blue marks."));
		}
		return;
	case EAshfallPipPostKind::BrushRack:
		if (!Has(Met) || Has(Stable) || C->Shop().Quantity(BrushItem) > 0 || C->Stash().Quantity(BrushItem) > 0) return;
		if (!C->Shop().Grant(BrushItem, 1, 0, Why)) { Tell(Why); return; }
		Record(Brush);
		Tell(TEXT("The copper braid slides out of its spring clip. Take the contact brush back to Pip."));
		return;
	case EAshfallPipPostKind::SpindleRack:
		if (!Has(Delivered) || Has(Repaired) || C->Shop().Quantity(SpindleItem) > 0 || C->Stash().Quantity(SpindleItem) > 0) return;
		if (!C->Shop().Grant(SpindleItem, 1, 0, Why)) { Tell(Why); return; }
		Record(Spindle);
		Tell(TEXT("The short spindle turns cleanly between your fingers. Its two blue witness marks match Pip's repair ticket."));
		return;
	case EAshfallPipPostKind::Shop:
		if (!Has(Stable))
		{
			if (bPaid && StageMule(false)) Tell(TEXT("The empty Mule is in Second Shift's lay-by. Check its charge and carry nano cells for the western trails."));
			else Tell(bPaid ? TEXT("Park the empty Mule and clear Second Shift's lay-by before calling it here.") : TEXT("WEST GATE ROBOT REPAIR · Finish dispatch's provision run to call the Mule for expedition work."));
			return;
		}
		if (!bPaid) { Tell(TEXT("Dispatch can spare the Mule once its first provision delivery is signed for.")); return; }
		if (!Has(Loaded))
		{
			if (MuleParked() && MuleAt(ShopBay)) { Tell(TEXT("Your Mule is already in the lay-by. Reach Pip via the northern lane, Growers' western service opening and the far feeder trail.")); return; }
			Tell(StageMule(false) ? TEXT("Dispatch brought the empty Mule around. Use Growers' western service opening to reach the far feeder reel. Carry reserve nano cells.") : TEXT("Clear the shop lay-by and park the empty Mule before calling dispatch."));
			return;
		}
		if (!Has(Delivered))
		{
			if (NeedsFieldRecovery()) Tell(StageMule(true) ? TEXT("Dispatch returned the secured tray and Mule to the far feeder reel's lay-by. Drive Pip home via Growers' western service opening.") : TEXT("The pickup lay-by is blocked. Clear it before dispatch can recover the Mule."));
			else Tell(TEXT("Park beside the shop and lift Pip from the rear of the bed."));
			return;
		}
		if (!Has(Spindle)) { Tell(TEXT("Pip's left spindle is bent. Pick a twin-marked spindle from the Tool Exchange returns rack.")); return; }
		if (!Has(Repaired))
		{
			if (!C->Shop().Remove(SpindleItem, 1, Why)) { Tell(TEXT("The part is missing. Pick up another at the marked rack.")); return; }
			Record(Repaired);
			C->RadioSay(LinkRequest, TEXT("Pip"));
			return;
		}
		if (!Has(Trusted))
		{
			FAshfallLatticeModel* Device = C->Device();
			if (!Device) return;
			Device->Discover(Trusted);
			if (!Device->Installed(Link) && !Device->TryInstall(Link, Why)) { Tell(Why); return; }
			Record(Trusted);
			const bool bOnline = Device->TrySetEnabled(Link, true, Why);
			C->RadioSay(bOnline ? LinkedAnswer : WaitingAnswer, TEXT("Pip"));
		}
		else Tell(C->Device() && C->Device()->Online(Link) ? TEXT("Pip answers with two clear notes. The companion link is steady.") : TEXT("Pip is on the stand. Enable Pip's link in the Lattice to call it along."));
		return;
	}
}

void AAshfallPip::AddMissions(TArray<FAshfallMission>& Missions) const
{
	if (!Has(Heard)) return;
	auto Step = [](FAshfallMission& M, bool bDone, const FString& Text, const FString& Key, const FString& Label)
	{
		const bool bCurrent = !bDone && M.Objective.IsEmpty();
		M.Step(Text, bDone).bCurrent = bCurrent;
		if (bCurrent) { M.Objective = Text; M.TargetKey = Key; M.TargetLabel = Label; }
	};
	FAshfallMission Field;
	Field.Id = TEXT("robot:pip:field"); Field.Title = TEXT("Two Notes in the Dust"); Field.Giver = TEXT("Weak machine signal");
	Field.Area = TEXT("Outer Berms · western feeder trail");
	Field.Summary = TEXT("A low whistle breaks off beside the far feeder reel, beyond the Warden outpost. Something in the wire is trying to answer you.");
	Field.Reward = TEXT("A way to speak with the stranded machine");
	Step(Field, Has(Met), TEXT("Find the source of the two-note call beside the feeder reel."), TEXT("pip:field_seat"), TEXT("WEAK SIGNAL"));
	Step(Field, Has(Brush), TEXT("Unclip the spare contact brush from the old feeder reel."), TEXT("pip:brush_rack"), TEXT("FEEDER REEL"));
	Step(Field, Has(Stable), TEXT("Return the brush to Pip and listen for an answer."), TEXT("pip:field_seat"), TEXT("PIP"));
	if (Has(Stable)) { Field.Status = EAshfallMissionStatus::Complete; Field.Objective = TEXT("Pip can hold a signal again."); }
	Missions.Add(Field);
	if (!Has(Stable)) return;
	FAshfallMission Haul;
	Haul.Id = TEXT("robot:pip:rescue"); Haul.Title = TEXT("Room on the Bed"); Haul.Giver = TEXT("Pip"); Haul.Area = TEXT("Outer Berms → Ward · West Gate");
	Haul.Summary = TEXT("Pip has asked for a lift home. The left knee needs a spindle and the service stand at Ward's robot repair shop.");
	Haul.Reward = TEXT("Pip's trusted companion link · 1 capacity");
	Step(Haul, Has(*FAshfallCargoProgress::PaidFlag), TEXT("Finish A Load for Freight at Karaveen dispatch to release the Yard Mule."), TEXT("cargo:dispatch"), TEXT("KARAVEEN DISPATCH"));
	Step(Haul, Has(Loaded), MuleAt(FieldBay) ? TEXT("Park, step out and lift Pip by the tray handles.") : TEXT("Reach Pip via Growers' western service opening and the far feeder trail. Carry reserve nano cells."), TEXT("pip:field_seat"), TEXT("PIP"));
	if (NeedsFieldRecovery()) Step(Haul, false, TEXT("Ask the shop to return the recovered Mule to the far feeder reel, then drive Pip home via Growers' western service opening."), TEXT("pip:shop"), TEXT("ROBOT REPAIR"));
	Step(Haul, Has(Delivered), MuleAt(ShopBay) ? TEXT("Park and lift Pip from the back of the Mule.") : TEXT("Drive the loaded Mule home via Growers' western service opening and the northern lane. Park at Second Shift by West Gate; stop and press H to recharge on the way."), TEXT("pip:shop_bay"), TEXT("ROBOT REPAIR"));
	Step(Haul, Has(Spindle), TEXT("Recover the twin-marked spindle from the Tool Exchange returns rack."), TEXT("pip:spindle_rack"), TEXT("TOOL EXCHANGE RETURNS"));
	Step(Haul, Has(Repaired), TEXT("Fit the spindle at the service stand and let Pip take its first step."), TEXT("pip:shop"), TEXT("ROBOT REPAIR"));
	Step(Haul, Has(Trusted), TEXT("Answer Pip's request for a place on your Lattice."), TEXT("pip:shop"), TEXT("PIP"));
	if (Has(Trusted)) { Haul.Status = EAshfallMissionStatus::Complete; Haul.Objective = TEXT("Pip accepted your Lattice as a trusted node."); }
	Missions.Add(Haul);
}

TSharedRef<FJsonObject> AAshfallPip::NativeSnapshot() const
{
	TSharedRef<FJsonObject> J = MakeShared<FJsonObject>();
	for (const TCHAR* F : { Heard, Met, Brush, Stable, Loaded, Delivered, Spindle, Repaired, Trusted })
		J->SetBoolField(FString(F).RightChop(10), Has(F));
	J->SetBoolField(TEXT("available"), Available());
	J->SetStringField(TEXT("order"), AshfallPipOrderName(CompanionValue.Order()));
	J->SetArrayField(TEXT("anchor"), Vec(CompanionValue.Anchor()));
	J->SetArrayField(TEXT("position"), Vec(FAshfallUnitySpace::PositionToUnity(GetActorLocation())));
	J->SetStringField(TEXT("task"), CompanionValue.Task());
	J->SetNumberField(TEXT("chatter"), CompanionValue.Chatter());
	J->SetNumberField(TEXT("pulses"), Pulses);
	J->SetBoolField(TEXT("folded"), Folded());
	J->SetNumberField(TEXT("leftKneeDegrees"), LeftKnee);
	J->SetNumberField(TEXT("rightKneeDegrees"), RightKnee);
	J->SetNumberField(TEXT("gaitSpeed"), GaitSpeed);
	J->SetBoolField(TEXT("riding"), bWasRiding);
	J->SetStringField(TEXT("speech"), LastText);
	J->SetNumberField(TEXT("localVoice"), LocalCount);
	J->SetBoolField(TEXT("liveHelper"), Brain.IsValid());
	J->SetBoolField(TEXT("liveHelperEnabled"), FAshfallPipBrainClient::Enabled());
	if (const AAshfallCharacter* P = Player()) J->SetNumberField(TEXT("playerDistance"), FVector::Dist(P->GetFeetLocation(), GetActorLocation()) / 100.f);
	return J;
}
