#include "Combat/AshfallBurnSubsystem.h"

#include "Camera/AshfallSequenceDirector.h"
#include "Combat/AshfallChaosCollapseHelper.h"
#include "Combat/AshfallDroidEncounter.h"
#include "Combat/AshfallHealthComponent.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Components/SceneComponent.h"
#include "Components/ShapeComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshfallColliderSet.h"
#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallGameTypes.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallShopModel.h"
#include "Kismet/GameplayStatics.h"
#include "Loot/AshfallLootDrops.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "NavAreas/NavArea_Default.h"
#include "NavAreas/NavArea_Null.h"
#include "NavModifierComponent.h"
#include "Player/AshfallCharacter.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UI/AshfallInterfaceAudio.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallBurnSubsystem)

namespace AshfallBurnLocal
{
	FVector TransformPos(const TSharedPtr<FJsonObject>& O)
	{
		return AshfallJson::GetVector3(AshfallJson::GetObject(O, TEXT("transform")), TEXT("position"));
	}

	float TransformYaw(const TSharedPtr<FJsonObject>& O)
	{
		return AshfallJson::GetFloat(AshfallJson::GetObject(O, TEXT("transform")), TEXT("yaw"), 0.f);
	}

	EAshfallBurnHazardKind ParseHazardKind(int32 Raw)
	{
		switch (Raw)
		{
		case 0: return EAshfallBurnHazardKind::Heat;
		case 1: return EAshfallBurnHazardKind::Fire;
		case 2: return EAshfallBurnHazardKind::Jet;
		case 3: return EAshfallBurnHazardKind::Gas;
		case 4: return EAshfallBurnHazardKind::Nanite;
		case 5: return EAshfallBurnHazardKind::Span;
		default: return EAshfallBurnHazardKind::Overhead;
		}
	}
}

// ==================================================================================================== Data

int32 FAshfallBurnWorldData::TotalHazards() const
{
	int32 N = 0;
	for (const FAshfallBurnZoneDef& Z : Zones) N += Z.Hazards.Num();
	return N;
}

int32 FAshfallBurnWorldData::TotalSalvage() const
{
	int32 N = 0;
	for (const FAshfallBurnZoneDef& Z : Zones) N += Z.Salvage.Num();
	return N;
}

FString FAshfallBurnWorldData::DefaultPath()
{
	return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/Interact/berms_world.json"));
}

bool FAshfallBurnWorldData::LoadFile(const FString& Path)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		Error = FString::Printf(TEXT("cannot read %s"), *Path);
		return false;
	}
	return LoadString(Text);
}

bool FAshfallBurnWorldData::LoadString(const FString& Json)
{
	using namespace AshfallBurnLocal;
	TSharedPtr<FJsonObject> Root;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root.IsValid())
	{
		Error = TEXT("berms_world.json is not valid JSON");
		return false;
	}
	Zones.Reset();
	const TArray<TSharedPtr<FJsonValue>>* ZArr = nullptr;
	if (Root->TryGetArrayField(TEXT("burnZones"), ZArr) && ZArr)
	{
		for (const TSharedPtr<FJsonValue>& V : *ZArr)
		{
			const TSharedPtr<FJsonObject> ZO = V->AsObject();
			if (!ZO.IsValid()) continue;
			FAshfallBurnZoneDef Z;
			Z.Id = AshfallJson::GetString(ZO, TEXT("id"));
			Z.Title = AshfallJson::GetString(ZO, TEXT("title"));
			Z.Warning = AshfallJson::GetString(ZO, TEXT("warning"));
			Z.Path = AshfallJson::GetString(ZO, TEXT("path"));
			Z.Tier = AshfallJson::GetInt(ZO, TEXT("tier"), 1);
			Z.Radius = AshfallJson::GetFloat(ZO, TEXT("radius"), 23.f);
			Z.TickBeyond = AshfallJson::GetFloat(ZO, TEXT("tickBeyond"), 30.f);
			Z.DetailBeyond = AshfallJson::GetFloat(ZO, TEXT("detailBeyond"), 75.f);
			Z.bActive = AshfallJson::GetBool(ZO, TEXT("active"), true);
			Z.Position = TransformPos(ZO);
			ZO->TryGetStringArrayField(TEXT("encounters"), Z.Encounters);

			const TArray<TSharedPtr<FJsonValue>>* HArr = nullptr;
			if (ZO->TryGetArrayField(TEXT("hazards"), HArr) && HArr)
			{
				for (const TSharedPtr<FJsonValue>& HV : *HArr)
				{
					const TSharedPtr<FJsonObject> HO = HV->AsObject();
					if (!HO.IsValid()) continue;
					FAshfallBurnHazardDef H;
					H.Id = AshfallJson::GetString(HO, TEXT("id"));
					H.Title = AshfallJson::GetString(HO, TEXT("title"));
					H.ReadText = AshfallJson::GetString(HO, TEXT("read"));
					H.Path = AshfallJson::GetString(HO, TEXT("path"));
					H.Kind = ParseHazardKind(AshfallJson::GetInt(HO, TEXT("kind"), 0));
					H.Position = TransformPos(HO);
					H.Radius = AshfallJson::GetFloat(HO, TEXT("radius"), 2.f);
					H.Inner = AshfallJson::GetFloat(HO, TEXT("inner"), 1.f);
					H.Height = AshfallJson::GetFloat(HO, TEXT("height"), 2.f);
					H.Intensity = AshfallJson::GetFloat(HO, TEXT("intensity"), 1.f);
					H.bOccluded = AshfallJson::GetBool(HO, TEXT("occluded"), false);
					H.bActive = AshfallJson::GetBool(HO, TEXT("active"), true);
					H.Off = AshfallJson::GetFloat(HO, TEXT("off"), 0.f);
					H.Warn = AshfallJson::GetFloat(HO, TEXT("warn"), 0.f);
					H.On = AshfallJson::GetFloat(HO, TEXT("on"), 0.f);
					H.Phase = AshfallJson::GetFloat(HO, TEXT("phase"), 0.f);
					H.WeakKg = AshfallJson::GetFloat(HO, TEXT("weakKg"), 16.f);
					H.Dwell = AshfallJson::GetFloat(HO, TEXT("dwell"), 2.5f);
					H.FloorY = AshfallJson::GetFloat(HO, TEXT("floorY"), float(H.Position.Y) - 2.f);
					const TArray<TSharedPtr<FJsonValue>>* SzArr = nullptr;
					if (HO->TryGetArrayField(TEXT("size"), SzArr) && SzArr && SzArr->Num() >= 2)
					{
						H.Size = FVector2D((*SzArr)[0]->AsNumber(), (*SzArr)[1]->AsNumber());
					}
					const TArray<TSharedPtr<FJsonValue>>* RArr = nullptr;
					if (HO->TryGetArrayField(TEXT("rings"), RArr) && RArr)
					{
						for (const TSharedPtr<FJsonValue>& RV : *RArr)
						{
							const TSharedPtr<FJsonObject> RO = RV->AsObject();
							if (!RO.IsValid()) continue;
							H.Rings.Add(FAshfallDoseRing{ AshfallJson::GetFloat(RO, TEXT("radius"), 0.f), AshfallJson::GetFloat(RO, TEXT("rate"), 0.f) });
						}
					}
					Z.Hazards.Add(H);
				}
			}

			const TArray<TSharedPtr<FJsonValue>>* SArr = nullptr;
			if (ZO->TryGetArrayField(TEXT("salvage"), SArr) && SArr)
			{
				for (const TSharedPtr<FJsonValue>& SV : *SArr)
				{
					const TSharedPtr<FJsonObject> SO = SV->AsObject();
					if (!SO.IsValid()) continue;
					FAshfallBurnSalvageDef S;
					S.Id = AshfallJson::GetString(SO, TEXT("id"));
					S.Title = AshfallJson::GetString(SO, TEXT("title"), TEXT("Salvage"));
					S.Verb = AshfallJson::GetString(SO, TEXT("verb"), TEXT("Pry"));
					S.PieceItem = AshfallJson::GetString(SO, TEXT("pieceItem"));
					S.LootTable = AshfallJson::GetString(SO, TEXT("lootTable"));
					S.ReadText = AshfallJson::GetString(SO, TEXT("read"));
					S.Path = AshfallJson::GetString(SO, TEXT("path"));
					S.Prompt = AshfallJson::GetString(SO, TEXT("prompt"));
					S.Count = FMath::Max(1, AshfallJson::GetInt(SO, TEXT("count"), 1));
					S.Seconds = AshfallJson::GetFloat(SO, TEXT("seconds"), 2.f);
					S.Noise = AshfallJson::GetFloat(SO, TEXT("noise"), 15.f);
					S.CancelDistance = AshfallJson::GetFloat(SO, TEXT("cancelDistance"), 3.f);
					S.Range = AshfallJson::GetFloat(SO, TEXT("range"), 2.4f);
					S.Yaw = TransformYaw(SO);
					S.bRequiresClear = AshfallJson::GetBool(SO, TEXT("requiresClear"), false);
					S.bActive = AshfallJson::GetBool(SO, TEXT("active"), true);
					S.Position = TransformPos(SO);
					Z.Salvage.Add(S);
				}
			}
			if (!Z.Id.IsEmpty()) Zones.Add(Z);
		}
	}
	Error.Reset();
	bLoaded = Zones.Num() > 0;
	return bLoaded;
}

const FAshfallBurnWorldData& FAshfallBurnWorldData::Get()
{
	static FAshfallBurnWorldData Instance;
	static bool bTried = false;
	if (!bTried)
	{
		bTried = true;
		Instance.LoadFile(DefaultPath());
	}
	return Instance;
}

// ==================================================================================================== AAshfallBurnSalvage

AAshfallBurnSalvage::AAshfallBurnSalvage()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.25f;
	Tags.Add(TEXT("ashfall.interact"));
	Tags.Add(TEXT("combat.burnSalvage"));
}

bool AAshfallBurnSalvage::IsTaken() const
{
	const UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	return S && !SalvageId.IsEmpty() && S->GetCore().HasFlag(TEXT("burn_salvage:") + SalvageId);
}

void AAshfallBurnSalvage::RefreshPrompt()
{
	if (IsTaken())
	{
		Prompt = Title + TEXT(" · stripped");
		return;
	}
	if (!bInspected)
	{
		Prompt = FString::Printf(TEXT("E · Inspect the %s"), *Title.ToLower());
		return;
	}
	const UAshfallBurnSubsystem* B = GetWorld() ? GetWorld()->GetSubsystem<UAshfallBurnSubsystem>() : nullptr;
	if (bRequiresClear && B && !B->IsZoneQuiet(ZoneId))
	{
		Prompt = Title + TEXT(" · quiet the pocket first");
		return;
	}
	Prompt = FString::Printf(TEXT("E · %s the %s"), *Verb, *Title.ToLower());
}

void AAshfallBurnSalvage::BeginPlay()
{
	Super::BeginPlay();
	RefreshPrompt();
}

void AAshfallBurnSalvage::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	RefreshPrompt();
}

float AAshfallBurnSalvage::GetInteractionRadius() const
{
	if (IsTaken()) return -1.f;
	return RangeMetres * 100.f;
}

void AAshfallBurnSalvage::Interact(AAshfallCharacter* Instigator)
{
	UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(this);
	if (!S || S->IsModalOpen() || IsTaken()) return;
	FAshfallSessionCore& Core = S->GetCore();
	UAshfallBurnSubsystem* B = GetWorld() ? GetWorld()->GetSubsystem<UAshfallBurnSubsystem>() : nullptr;

	if (!bInspected)
	{
		bInspected = true;
		const FString Notice = ReadText.IsEmpty() ? (Title + TEXT(" inspected.")) : (Title + TEXT(": ") + ReadText);
		Core.Notify(Notice, TEXT("Outer Berms"));
		AshfallInterfaceAudio::Play(this, EAshfallCue::Trade);
		RefreshPrompt();
		return;
	}
	if (bRequiresClear && B && !B->IsZoneQuiet(ZoneId))
	{
		Core.Notify(FString::Printf(TEXT("%s: too loud to force while %s is awake. Quiet it first."), *Title, *ZoneId), TEXT("Outer Berms"));
		AshfallInterfaceAudio::Play(this, EAshfallCue::Unavailable);
		RefreshPrompt();
		return;
	}

	if (B)
	{
		B->AddZoneNoise(ZoneId, NoiseAmount);
		B->NoteSalvageTaken();
	}
	const FVector AtUnity = FAshfallUnitySpace::PositionToUnity(GetActorLocation());
	if (!PieceItem.IsEmpty())
	{
		FString Reason;
		if (Core.Shop().Grant(FName(*PieceItem), Count, 0, Reason))
		{
			const FAshfallItemSpec* Spec = Core.Shop().Spec(FName(*PieceItem));
			const FString Label = Spec && !Spec->Name.IsEmpty() ? Spec->Name : PieceItem;
			Core.Notify(FString::Printf(TEXT("%s: recovered %s ×%d."), *Title, *Label, Count), TEXT("Outer Berms"));
		}
		else
		{
			FAshfallLootDrops::SpawnCache(GetWorld(), AtUnity, { FAshfallItemStack(FName(*PieceItem), Count) }, Title);
			Core.Notify(FString::Printf(TEXT("%s: pack full, dropped beside node."), *Title), TEXT("Outer Berms"));
		}
	}
	else if (!LootTable.IsEmpty())
	{
		FAshfallLootDrops::SearchHeap(GetWorld(), LootTable, AtUnity, Title);
	}
	if (!SalvageId.IsEmpty()) Core.SetFlag(TEXT("burn_salvage:") + SalvageId);
	AshfallInterfaceAudio::Play(this, EAshfallCue::Trade);
	RefreshPrompt();
}

// ==================================================================================================== AAshfallBurnUnstableHazard

AAshfallBurnUnstableHazard::AAshfallBurnUnstableHazard()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	StandingMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("StandingMesh"));
	StandingMesh->SetupAttachment(Root);
	StandingMesh->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	StandingMesh->SetGenerateOverlapEvents(false);
	StandingMesh->SetCanEverAffectNavigation(false);

	FallenMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FallenMesh"));
	FallenMesh->SetupAttachment(Root);
	FallenMesh->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	FallenMesh->SetGenerateOverlapEvents(false);
	FallenMesh->SetCanEverAffectNavigation(false);
	FallenMesh->SetVisibility(false);
	FallenMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	NavModifier = CreateDefaultSubobject<UNavModifierComponent>(TEXT("NavModifier"));
	NavModifier->AreaClass = UNavArea_Default::StaticClass();
	NavModifier->bIncludeAgentHeight = true;
	NavModifier->FailsafeExtent = FVector(100.0, 200.0, 60.0);
}

void AAshfallBurnUnstableHazard::Configure(const FString& InZoneId, const FAshfallBurnHazardDef& Def, EAshfallBurnCondition InitialCondition)
{
	ZoneId = InZoneId;
	HazardId = Def.Id;
	Title = Def.Title;
	Kind = Def.Kind;
	UnityPosition = Def.Position;
	Size = Def.Size;
	WeakKg = Def.WeakKg;
	Dwell = Def.Dwell;
	FloorY = Def.FloorY;

	SceneVisualActors.Reset();
	SceneColliderActors.Reset();
	UStaticMesh* AuthoredMesh = nullptr;
	FVector AuthoredScale = FVector::OneVector;
	TArray<UMaterialInterface*> AuthoredMats;
	if (UWorld* World = GetWorld(); World && !Def.Path.IsEmpty() && !Def.Id.IsEmpty())
	{
		const FName VisualTag(*(Def.Path + TEXT("/") + Def.Id + TEXT("/Weak")));
		const FName SpanColTag(*(Def.Path + TEXT("/") + Def.Id + TEXT("/COL_Span")));
		const FName SlabColTag(*(Def.Path + TEXT("/") + Def.Id + TEXT("/COL_Slab")));
		for (TActorIterator<AActor> ItActor(World); ItActor; ++ItActor)
		{
			AActor* SceneAct = *ItActor;
			if (!SceneAct) continue;
			if (SceneAct->Tags.Contains(VisualTag))
			{
				SceneVisualActors.Add(SceneAct);
				if (!AuthoredMesh)
				{
					if (UStaticMeshComponent* SrcComp = SceneAct->FindComponentByClass<UStaticMeshComponent>())
					{
						AuthoredMesh = SrcComp->GetStaticMesh();
						AuthoredScale = SrcComp->GetComponentScale();
						for (int32 MI = 0; MI < SrcComp->GetNumMaterials(); ++MI)
						{
							AuthoredMats.Add(SrcComp->GetMaterial(MI));
						}
					}
				}
			}
			else if (SceneAct->Tags.Contains(SpanColTag) || SceneAct->Tags.Contains(SlabColTag))
			{
				SceneColliderActors.Add(SceneAct);
			}
		}
	}

	if (UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")))
	{
		if (StandingMesh) StandingMesh->SetStaticMesh(Cube);
		if (FallenMesh) FallenMesh->SetStaticMesh(AuthoredMesh ? AuthoredMesh : Cube);
	}
	auto Paint = [this](UStaticMeshComponent* Comp, const FLinearColor& Tint)
	{
		if (!Comp) return;
		UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
		if (!Base) return;
		if (UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(Base, this))
		{
			Mid->SetVectorParameterValue(TEXT("Color"), Tint);
			Comp->SetMaterial(0, Mid);
		}
	};
	const float DeckZ = Kind == EAshfallBurnHazardKind::Span ? 0.34f : 0.45f;
	if (StandingMesh)
	{
		StandingMesh->SetRelativeLocation(FVector(0.0, 0.0, Kind == EAshfallBurnHazardKind::Span ? -17.0 : 22.0));
		StandingMesh->SetRelativeRotation(FRotator::ZeroRotator);
		StandingMesh->SetRelativeScale3D(FVector(FMath::Max(0.5, Size.Y), FMath::Max(0.5, Size.X), DeckZ));
		Paint(StandingMesh, Kind == EAshfallBurnHazardKind::Span ? FLinearColor(0.05f, 0.04f, 0.03f) : FLinearColor(0.06f, 0.05f, 0.04f));
	}
	if (FallenMesh)
	{
		const double DropCm = (double(FloorY) - UnityPosition.Y) * 100.0 + 18.0;
		FallenMesh->SetRelativeLocation(FVector(0.0, 0.0, DropCm));
		FallenMesh->SetRelativeRotation(FRotator(12.0, 8.0, -10.0));
		if (AuthoredMesh)
		{
			FallenMesh->SetRelativeScale3D(AuthoredScale);
			for (int32 MI = 0; MI < AuthoredMats.Num(); ++MI)
			{
				if (AuthoredMats[MI]) FallenMesh->SetMaterial(MI, AuthoredMats[MI]);
			}
		}
		else
		{
			FallenMesh->SetRelativeScale3D(FVector(FMath::Max(0.5, Size.Y * 0.92), FMath::Max(0.5, Size.X * 0.92), 0.28));
			Paint(FallenMesh, FLinearColor(0.04f, 0.035f, 0.03f));
		}
	}
	if (NavModifier)
	{
		NavModifier->FailsafeExtent = FVector(FMath::Max(0.5, Size.Y) * 50.0, FMath::Max(0.5, Size.X) * 50.0, 60.0);
		NavModifier->RefreshNavigationModifiers();
	}
	ResetState(InitialCondition);
}

void AAshfallBurnUnstableHazard::SetCondition(EAshfallBurnCondition InCondition)
{
	Condition = InCondition;
}

bool AAshfallBurnUnstableHazard::IsStandingVisible() const
{
	if (bCollapsed) return false;
	if (SceneVisualActors.Num() > 0)
	{
		return SceneVisualActors[0].IsValid() && !SceneVisualActors[0]->IsHidden();
	}
	return StandingMesh && StandingMesh->IsVisible();
}

bool AAshfallBurnUnstableHazard::IsFallenVisible() const
{
	return FallenMesh && FallenMesh->IsVisible();
}

void AAshfallBurnUnstableHazard::Collapse()
{
	if (bCollapsed) return;
	bCollapsed = true;
	if (StandingMesh)
	{
		StandingMesh->SetVisibility(false);
		StandingMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	for (const TWeakObjectPtr<AActor>& WeakAct : SceneVisualActors)
	{
		if (AActor* SceneAct = WeakAct.Get())
		{
			SceneAct->SetActorHiddenInGame(true);
		}
	}
	for (const TWeakObjectPtr<AActor>& WeakCol : SceneColliderActors)
	{
		if (AActor* ColAct = WeakCol.Get())
		{
			ColAct->SetActorEnableCollision(false);
		}
	}
	if (FallenMesh)
	{
		FallenMesh->SetVisibility(true);
		FallenMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	}
	if (UWorld* World = GetWorld())
	{
		FAshfallChaosCollapseHelper::SpawnCollapseDebris(
			World,
			GetActorTransform(),
			FVector(FMath::Max(0.5, Size.Y) * 50.0, FMath::Max(0.5, Size.X) * 50.0, 22.0),
			Kind == EAshfallBurnHazardKind::Overhead,
			FallenMesh ? FallenMesh->GetStaticMesh() : nullptr,
			FallenMesh ? FallenMesh->GetMaterial(0) : nullptr);
		if (UAshfallSequenceDirector* SeqDir = UAshfallSequenceDirector::Get(World))
		{
			SeqDir->PlayBeatOnce(EAshfallStoryBeat::SpanCollapse);
		}
	}
	if (NavModifier)
	{
		NavModifier->SetAreaClass(UNavArea_Null::StaticClass());
	}
	if (UWorld* World = GetWorld())
	{
		const FVector Center = GetActorLocation();
		const double MaxR = FMath::Max(Size.X, Size.Y) * 60.0 + 160.0;
		for (TActorIterator<AAshfallColliderSet> It(World); It; ++It)
		{
			TInlineComponentArray<UShapeComponent*> Shapes;
			It->GetComponents<UShapeComponent>(Shapes);
			for (UShapeComponent* Shape : Shapes)
			{
				if (!Shape || Shape->GetCollisionEnabled() == ECollisionEnabled::NoCollision) continue;
				const FVector Pos = Shape->GetComponentLocation();
				if (FVector::Dist2D(Pos, Center) <= MaxR && FMath::Abs(Pos.Z - Center.Z) <= 260.0)
				{
					Shape->SetCollisionEnabled(ECollisionEnabled::NoCollision);
					DisabledShapes.Add(Shape);
				}
			}
		}
	}
	DisabledColliders = SceneColliderActors.Num() + DisabledShapes.Num();
}

void AAshfallBurnUnstableHazard::ResetState(EAshfallBurnCondition InitialCondition)
{
	Condition = InitialCondition;
	Timer = 0.f;
	WarnLeft = 0.f;
	bWarned = false;
	bCollapsed = false;
	for (const TWeakObjectPtr<AActor>& WeakAct : SceneVisualActors)
	{
		if (AActor* SceneAct = WeakAct.Get())
		{
			SceneAct->SetActorHiddenInGame(false);
		}
	}
	for (const TWeakObjectPtr<AActor>& WeakCol : SceneColliderActors)
	{
		if (AActor* ColAct = WeakCol.Get())
		{
			ColAct->SetActorEnableCollision(true);
		}
	}
	for (const TWeakObjectPtr<UShapeComponent>& WeakShape : DisabledShapes)
	{
		if (UShapeComponent* Shape = WeakShape.Get())
		{
			Shape->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		}
	}
	DisabledShapes.Reset();
	DisabledColliders = 0;
	if (NavModifier)
	{
		NavModifier->SetAreaClass(UNavArea_Default::StaticClass());
	}
	const bool bUseFallback = SceneVisualActors.Num() == 0;
	if (StandingMesh)
	{
		StandingMesh->SetVisibility(bUseFallback);
		StandingMesh->SetCollisionEnabled(bUseFallback ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	}
	if (FallenMesh)
	{
		FallenMesh->SetVisibility(false);
		FallenMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
}

// ==================================================================================================== UAshfallBurnSubsystem

bool UAshfallBurnSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UAshfallBurnSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAshfallBurnSubsystem, STATGROUP_Tickables);
}

void UAshfallBurnSubsystem::Deinitialize()
{
	UnbindQa();
	Super::Deinitialize();
}

UAshfallSessionSubsystem* UAshfallBurnSubsystem::Session() const
{
	return UAshfallSessionSubsystem::Get(GetWorld());
}

void UAshfallBurnSubsystem::EnsureSpawned()
{
	bSpawned = true;
	UWorld* World = GetWorld();
	const FAshfallBurnWorldData& D = Data();
	if (!World || !D.bLoaded) return;

	ZoneStates.SetNum(D.Zones.Num());
	if (TActorIterator<AAshfallBurnSalvage> It(World); It) return;

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	for (const FAshfallBurnZoneDef& Z : D.Zones)
	{
		if (!Z.bActive) continue;
		for (const FAshfallBurnSalvageDef& S : Z.Salvage)
		{
			if (!S.bActive) continue;
			const FRotator Rot(0.0, double(-S.Yaw), 0.0);
			AAshfallBurnSalvage* Actor = World->SpawnActor<AAshfallBurnSalvage>(AAshfallBurnSalvage::StaticClass(),
				FTransform(Rot, FAshfallUnitySpace::PositionToUnreal(S.Position)), Params);
			if (Actor)
			{
				Actor->SalvageId = S.Id;
				Actor->ZoneId = Z.Id;
				Actor->Title = S.Title;
				Actor->Verb = S.Verb;
				Actor->PieceItem = S.PieceItem;
				Actor->LootTable = S.LootTable;
				Actor->Count = S.Count;
				Actor->Seconds = S.Seconds;
				Actor->NoiseAmount = S.Noise;
				Actor->ReadText = S.ReadText;
				Actor->bRequiresClear = S.bRequiresClear;
				Actor->RangeMetres = S.Range;
				Actor->RefreshPrompt();
			}
		}
		for (const FAshfallBurnHazardDef& H : Z.Hazards)
		{
			if (!H.bActive || (H.Kind != EAshfallBurnHazardKind::Span && H.Kind != EAshfallBurnHazardKind::Overhead)) continue;
			AAshfallBurnUnstableHazard* Unstable = World->SpawnActor<AAshfallBurnUnstableHazard>(
				AAshfallBurnUnstableHazard::StaticClass(),
				FTransform(FRotator::ZeroRotator, FAshfallUnitySpace::PositionToUnreal(H.Position)),
				Params);
			if (Unstable)
			{
				Unstable->Configure(Z.Id, H, FAshfallBurnMath::Condition(SortieSeed, H.Id, Rules));
				UnstableActors.Add(Unstable);
			}
		}
	}
}

void UAshfallBurnSubsystem::BindQa()
{
	if (bQaBound) return;
	UAshfallSessionSubsystem* S = Session();
	if (!S) return;
	bQaBound = true;
	SnapshotHandle = S->QaSnapshotExtensions.AddUObject(this, &UAshfallBurnSubsystem::AppendSnapshot);
	CommandHandle = S->QaCommandExtensions.AddUObject(this, &UAshfallBurnSubsystem::HandleQa);
}

void UAshfallBurnSubsystem::UnbindQa()
{
	if (UAshfallSessionSubsystem* S = Session())
	{
		if (SnapshotHandle.IsValid()) S->QaSnapshotExtensions.Remove(SnapshotHandle);
		if (CommandHandle.IsValid()) S->QaCommandExtensions.Remove(CommandHandle);
	}
	SnapshotHandle.Reset();
	CommandHandle.Reset();
	bQaBound = false;
}

bool UAshfallBurnSubsystem::IsZoneQuiet(const FString& ZoneId) const
{
	const FAshfallBurnWorldData& D = Data();
	for (int32 I = 0; I < D.Zones.Num() && I < ZoneStates.Num(); ++I)
	{
		if (D.Zones[I].Id.Equals(ZoneId, ESearchCase::CaseSensitive)) return ZoneStates[I].bQuiet;
	}
	return false;
}

void UAshfallBurnSubsystem::AddZoneNoise(const FString& ZoneId, float Amount)
{
	const FAshfallBurnWorldData& D = Data();
	for (int32 I = 0; I < D.Zones.Num() && I < ZoneStates.Num(); ++I)
	{
		if (D.Zones[I].Id.Equals(ZoneId, ESearchCase::CaseSensitive))
		{
			ZoneStates[I].Noise = FMath::Clamp(ZoneStates[I].Noise + FMath::Max(0.f, Amount), 0.f, 150.f);
		}
	}
}

void UAshfallBurnSubsystem::UpdateZoneQuietStates()
{
	UWorld* World = GetWorld();
	const FAshfallBurnWorldData& D = Data();
	if (!World) return;
	for (int32 I = 0; I < D.Zones.Num() && I < ZoneStates.Num(); ++I)
	{
		FZoneState& St = ZoneStates[I];
		if (St.bForcedQuiet || D.Zones[I].Encounters.Num() == 0) { St.bQuiet = true; continue; }
		bool bAllClear = true;
		for (const FString& EncPath : D.Zones[I].Encounters)
		{
			AAshfallDroidEncounter* Enc = AAshfallDroidEncounter::FindByPath(World, EncPath);
			if (!Enc || !Enc->Cleared()) { bAllClear = false; break; }
		}
		if (bAllClear) St.bQuiet = true;
	}
}

float UAshfallBurnSubsystem::Resistance(const FAshfallSessionCore* C, const FString& StatId) const
{
	const FAshfallCharacterModel* Ch = C ? C->Character() : nullptr;
	return Ch ? FMath::Clamp(Ch->Stat(StatId), 0.f, 0.75f) : 0.f;
}

float UAshfallBurnSubsystem::CarriedCrustDose(const FAshfallSessionCore* C) const
{
	if (!C) return 0.f;
	int32 Count = 0;
	for (const FAshfallShopModel::FChange& P : C->Shop().Carried())
	{
		const FAshfallItemSpec* Spec = C->Shop().Spec(P.Key);
		if (Spec && Spec->Tags.Contains(TEXT("contaminated"))) Count += P.Value;
	}
	return float(Count) * Rules.CarriedCrustDose;
}

void UAshfallBurnSubsystem::OnDepart(FAshfallSessionCore* C, float FeetX, float CityEdgeX)
{
	bOutside = true;
	Treatments.bOutside = true;
	if (FMath::Abs(FeetX - CityEdgeX) <= 14.f) Treatments.Reset();
	if (C && !C->HasFlag(TEXT("berms_risk_explained")))
	{
		C->SetFlag(TEXT("berms_risk_explained"));
		C->RadioSay(FString::Printf(TEXT("Past this wall, what you carry is what you can lose. Go down out there and the pack, the plate and the rifle stay out there. %d treatments a trip. Bank your salvage at home."), Rules.Treatments), TEXT("Warden Ossa"));
	}
}

void UAshfallBurnSubsystem::OnArrive(FAshfallSessionCore* C, float FeetX, float CityEdgeX)
{
	bOutside = false;
	Treatments.bOutside = false;
	const bool bWalked = FMath::Abs(FeetX - CityEdgeX) <= 14.f;
	const int32 Used = Treatments.Used();
	const bool bDirty = Dose >= 1.f || (bWalked && Used > 0);
	Heat = 0.f; Dose = 0.f; BurnLeft = 0.f; HurtPending = 0.f; HurtClock = 0.f;
	ActiveZoneIndex = INDEX_NONE; CurrentBand = 0;
	Treatments.Reset();
	if (!bWalked && C)
	{
		// Re-keep used count if returned by Lattice rather than gate
		for (int32 I = 0; I < Used; ++I) Treatments.Count();
	}
	if (bDirty && C)
	{
		C->Notify(FString(TEXT("Back inside the walls. Contamination purged")) + (bWalked ? TEXT(" and field treatments restocked.") : TEXT(".")), TEXT("Ward"));
	}
}

void UAshfallBurnSubsystem::Tick(float DeltaTime)
{
	UWorld* World = GetWorld();
	if (!World || !World->HasBegunPlay()) return;
	if (!bSpawned) EnsureSpawned();
	if (!bQaBound) BindQa();

	UAshfallSessionSubsystem* S = Session();
	UAshfallPlayerCombat* P = UAshfallPlayerCombat::Find(World);
	if (!S || !P || !P->GetHealthComp()) return;
	FAshfallSessionCore* C = S->GetCore().IsReady() ? &S->GetCore() : nullptr;
	if (!C) return;

	if (S->GetModal() != EAshfallModal::None) return;

	const FVector Feet = P->FeetUnity();
	const bool bNowOutside = P->InBerms();
	if (bNowOutside != bOutside)
	{
		if (bNowOutside) OnDepart(C, float(Feet.X), P->CityEdgeX);
		else OnArrive(C, float(Feet.X), P->CityEdgeX);
	}

	Clock += DeltaTime;
	if (BurnLeft > 0.f) BurnLeft = FMath::Max(0.f, BurnLeft - DeltaTime);
	UpdateZoneQuietStates();

	const FAshfallBurnWorldData& D = Data();
	ActiveZoneIndex = INDEX_NONE;
	CurrentBand = 0;
	float HeatExposure = 0.f;
	float DoseRateSum = 0.f;

	const float Thermal = 1.f - Resistance(C, TEXT("thermalResistance"));
	const float Nano = 1.f - Resistance(C, TEXT("nanoResistance"));
	const float Toxin = 1.f - Resistance(C, TEXT("toxinResistance"));
	const bool bAlive = P->IsAlive();

	for (int32 ZI = 0; ZI < D.Zones.Num(); ++ZI)
	{
		const FAshfallBurnZoneDef& Z = D.Zones[ZI];
		if (!Z.bActive) continue;
		if (ZI < ZoneStates.Num()) ZoneStates[ZI].Noise = FMath::Max(0.f, ZoneStates[ZI].Noise - Rules.NoiseDecay * DeltaTime);
		const float Dist = FAshfallBurnMath::Flat(Feet, Z.Position);
		const float Beyond = Dist - Z.Radius;
		if (bOutside && Beyond <= 2.f) ActiveZoneIndex = ZI;
		if (!bAlive || Beyond > Z.TickBeyond) continue;

		for (const FAshfallBurnHazardDef& H : Z.Hazards)
		{
			if (!H.bActive) continue;
			const float Flat = FAshfallBurnMath::Flat(Feet, H.Position);
			const float Rise = float(Feet.Y - H.Position.Y);
			switch (H.Kind)
			{
			case EAshfallBurnHazardKind::Heat:
				if (FMath::Abs(Rise) <= 6.f)
				{
					const float Val = FAshfallBurnMath::Falloff(Flat, H.Inner, H.Radius) * H.Intensity;
					if (Val > 0.02f) HeatExposure = FMath::Max(HeatExposure, Val * Thermal);
				}
				break;
			case EAshfallBurnHazardKind::Fire:
				if (Flat < H.Radius && Rise < 1.4f && Rise > -1.f)
				{
					HurtPending += Rules.FireDamage * Thermal * DeltaTime;
					HurtFrom = H.Position;
					BurnLeft = Rules.BurnSeconds;
					HeatExposure = FMath::Max(HeatExposure, Thermal);
				}
				break;
			case EAshfallBurnHazardKind::Jet:
				if (FAshfallBurnMath::Cycle(Clock, H.Off, H.Warn, H.On, H.Phase) == EAshfallBurnCycle::On
					&& Rise > -1.5f && Rise < H.Height && FAshfallBurnMath::InBox(Feet, H.Position, H.Size))
				{
					HurtPending += Rules.JetDamage * Thermal * DeltaTime;
					HurtFrom = H.Position;
					BurnLeft = Rules.BurnSeconds;
				}
				break;
			case EAshfallBurnHazardKind::Gas:
				if (FAshfallBurnMath::Cycle(Clock, H.Off, H.Warn, H.On, H.Phase) == EAshfallBurnCycle::On
					&& Flat < H.Radius && Rise > -1.5f && Rise < H.Height)
				{
					ChokedAt = Clock;
					HurtPending += Rules.GasChoke * Toxin * DeltaTime;
					HurtFrom = H.Position;
				}
				break;
			case EAshfallBurnHazardKind::Nanite:
				if (FMath::Abs(Rise) < 5.f)
				{
					DoseRateSum += FAshfallBurnMath::DoseRate(H.Rings, Flat);
					CurrentBand = FMath::Max(CurrentBand, FAshfallBurnMath::Band(H.Rings, Flat));
				}
				break;
			default:
				break;
			}
		}
	}

	const float PackKg = (C && C->Character()) ? C->Character()->CarriedWeightKg() : 0.f;
	for (const TWeakObjectPtr<AAshfallBurnUnstableHazard>& WeakUnstable : UnstableActors)
	{
		AAshfallBurnUnstableHazard* U = WeakUnstable.Get();
		if (!U || U->bCollapsed || !bAlive) continue;
		const bool bInsideBox = FAshfallBurnMath::InBox(Feet, U->UnityPosition, U->Size);
		if (U->Kind == EAshfallBurnHazardKind::Span)
		{
			const bool bOnDeck = bInsideBox && FMath::Abs(float(Feet.Y - U->UnityPosition.Y)) <= 1.8f;
			if (bOnDeck)
			{
				const TOptional<float> FailAt = FAshfallBurnMath::SpanFailsIn(U->Condition, PackKg, U->WeakKg, Rules);
				if (FailAt.IsSet())
				{
					if (!U->bWarned)
					{
						U->bWarned = true;
						if (C) C->Notify(FString::Printf(TEXT("%s groans under your weight — move!"), *U->Title), TEXT("Outpost"));
					}
					U->Timer += DeltaTime;
					if (U->Timer >= *FailAt)
					{
						U->Collapse();
						P->TakeEnvironmentalHit(Rules.SpanDamage, U->UnityPosition);
					}
				}
			}
			else if (U->Timer > 0.f)
			{
				U->Timer = FMath::Max(0.f, U->Timer - DeltaTime * 0.5f);
			}
		}
		else if (U->Kind == EAshfallBurnHazardKind::Overhead)
		{
			const bool bUnder = bInsideBox && Feet.Y >= U->FloorY - 0.5f && Feet.Y <= U->UnityPosition.Y + 0.5f;
			if (bUnder)
			{
				U->Timer += DeltaTime;
				if (FAshfallBurnMath::OverheadStarts(U->Condition, U->Timer, U->Dwell))
				{
					if (!U->bWarned)
					{
						U->bWarned = true;
						U->WarnLeft = Rules.CollapseWarn;
						if (C) C->Notify(FString::Printf(TEXT("%s shifts overhead!"), *U->Title), TEXT("Danger"));
					}
					U->WarnLeft -= DeltaTime;
					if (U->WarnLeft <= 0.f)
					{
						U->Collapse();
						P->TakeEnvironmentalHit(Rules.OverheadDamage, U->UnityPosition);
					}
				}
			}
			else if (U->bWarned)
			{
				U->WarnLeft -= DeltaTime;
				if (U->WarnLeft <= 0.f)
				{
					U->Collapse();
				}
			}
		}
	}

	const AAshfallCharacter* PlayerChar = Cast<AAshfallCharacter>(P->GetOwner());
	const bool bGodMode = PlayerChar && PlayerChar->IsGodMode();
	if (bGodMode)
	{
		Heat = 0.f;
		Dose = 0.f;
		BurnLeft = 0.f;
		HurtPending = 0.f;
		HurtClock = 0.f;
	}
	else if (bOutside && bAlive)
	{
		const float Crust = CarriedCrustDose(C);
		Heat = FAshfallBurnMath::StepHeat(Heat, HeatExposure, DeltaTime, Rules);
		Dose = FMath::Clamp(Dose + (DoseRateSum + Crust) * Nano * DeltaTime, 0.f, 100.f);
		const float HeatDmg = FAshfallBurnMath::HeatDamage(Heat, Rules) * Thermal * DeltaTime;
		if (HeatDmg > 0.f) { HurtPending += HeatDmg; HurtFrom = Feet + FVector(0, 1, 0); }
		if (BurnLeft > 0.f) { HurtPending += Rules.BurnDamage * Thermal * DeltaTime; HurtFrom = Feet + FVector(0, 1, 0); }
		if (Dose >= 100.f) { HurtPending += Rules.DoseLethalHurt * DeltaTime; HurtFrom = Feet + FVector(0, 1, 0); }

		HurtClock += DeltaTime;
		if (HurtClock >= 0.5f && HurtPending > 0.01f)
		{
			const float Amount = HurtPending;
			HurtPending = 0.f;
			HurtClock = 0.f;
			P->TakeEnvironmentalHit(Amount, HurtFrom);
		}
	}

	const float HealCeil = bOutside ? FAshfallBurnMath::HealCeiling(Dose, Rules) : 1.f;
	Treatments.HealCeilingValue = HealCeil;
	P->GetHealthComp()->Health.RegenCeiling = FAshfallBurnMath::RecoveryCeiling(bOutside, C->PrimerComplete(), Feet.X > -104.f, HealCeil, Rules);
}

void UAshfallBurnSubsystem::AppendSnapshot(const TSharedRef<FJsonObject>& Snapshot) const
{
	const FAshfallBurnWorldData& D = Data();
	const TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
	Out->SetBoolField(TEXT("dataLoaded"), D.bLoaded);
	Out->SetBoolField(TEXT("outside"), bOutside);
	const FAshfallBurnZoneDef* Active = D.Zones.IsValidIndex(ActiveZoneIndex) ? &D.Zones[ActiveZoneIndex] : nullptr;
	Out->SetStringField(TEXT("zoneId"), Active ? Active->Id : FString());
	Out->SetStringField(TEXT("zoneTitle"), Active ? Active->Title : FString());
	Out->SetBoolField(TEXT("zoneQuiet"), Active && ZoneStates.IsValidIndex(ActiveZoneIndex) ? ZoneStates[ActiveZoneIndex].bQuiet : false);
	Out->SetNumberField(TEXT("heat"), Heat);
	Out->SetNumberField(TEXT("dose"), Dose);
	Out->SetNumberField(TEXT("band"), CurrentBand);
	Out->SetBoolField(TEXT("burning"), BurnLeft > 0.f);
	Out->SetBoolField(TEXT("choking"), (Clock - ChokedAt) < 0.5f);
	Out->SetNumberField(TEXT("noise"), Active && ZoneStates.IsValidIndex(ActiveZoneIndex) ? ZoneStates[ActiveZoneIndex].Noise : 0.f);
	Out->SetNumberField(TEXT("treatmentsLeft"), Treatments.Left());
	Out->SetNumberField(TEXT("zonesCount"), D.Zones.Num());
	Out->SetNumberField(TEXT("hazardsCount"), D.TotalHazards());
	Out->SetNumberField(TEXT("salvageCount"), D.TotalSalvage());
	Out->SetNumberField(TEXT("salvageTaken"), SalvageTaken);
	TArray<TSharedPtr<FJsonValue>> UnstableArr;
	for (const TWeakObjectPtr<AAshfallBurnUnstableHazard>& WeakUnstable : UnstableActors)
	{
		const AAshfallBurnUnstableHazard* U = WeakUnstable.Get();
		if (!U) continue;
		const TSharedRef<FJsonObject> UO = MakeShared<FJsonObject>();
		UO->SetStringField(TEXT("id"), U->HazardId);
		UO->SetStringField(TEXT("zoneId"), U->ZoneId);
		UO->SetStringField(TEXT("kind"), U->Kind == EAshfallBurnHazardKind::Span ? TEXT("span") : TEXT("overhead"));
		const TCHAR* CondName = U->Condition == EAshfallBurnCondition::Sound ? TEXT("sound") : (U->Condition == EAshfallBurnCondition::Weak ? TEXT("weak") : TEXT("failing"));
		UO->SetStringField(TEXT("condition"), CondName);
		UO->SetBoolField(TEXT("collapsed"), U->bCollapsed);
		UO->SetBoolField(TEXT("standingVisible"), U->IsStandingVisible());
		UO->SetBoolField(TEXT("fallenVisible"), U->IsFallenVisible());
		UO->SetNumberField(TEXT("disabledColliders"), U->DisabledColliders);
		UnstableArr.Add(MakeShared<FJsonValueObject>(UO));
	}
	Out->SetArrayField(TEXT("unstable"), UnstableArr);
	Snapshot->SetObjectField(TEXT("burn"), Out);
}

void UAshfallBurnSubsystem::HandleQa(const FString& Name, const TSharedPtr<FJsonObject>& Args, bool& bHandled, FString& OutError)
{
	if (bHandled || !Name.StartsWith(TEXT("dev.burn."))) return;
	bHandled = true;
	OutError.Reset();
	if (Name == TEXT("dev.burn.reset"))
	{
		Heat = 0.f; Dose = 0.f; BurnLeft = 0.f; HurtPending = 0.f; HurtClock = 0.f; CurrentBand = 0;
		for (FZoneState& St : ZoneStates) St.Noise = 0.f;
		Treatments.Reset();
		for (const TWeakObjectPtr<AAshfallBurnUnstableHazard>& WeakUnstable : UnstableActors)
		{
			if (AAshfallBurnUnstableHazard* U = WeakUnstable.Get())
			{
				U->ResetState(FAshfallBurnMath::Condition(SortieSeed, U->HazardId, Rules));
			}
		}
		return;
	}
	if (Name == TEXT("dev.burn.set_condition"))
	{
		FString TargetId, CondStr;
		if (Args.IsValid())
		{
			if (!Args->TryGetStringField(TEXT("hazardId"), TargetId))
			{
				Args->TryGetStringField(TEXT("id"), TargetId);
			}
			Args->TryGetStringField(TEXT("condition"), CondStr);
		}
		CondStr = CondStr.ToLower();
		int32 Changed = 0;
		for (const TWeakObjectPtr<AAshfallBurnUnstableHazard>& WeakUnstable : UnstableActors)
		{
			AAshfallBurnUnstableHazard* U = WeakUnstable.Get();
			if (!U || (!TargetId.IsEmpty() && !U->HazardId.Equals(TargetId, ESearchCase::CaseSensitive))) continue;
			++Changed;
			if (CondStr == TEXT("collapsed"))
			{
				U->Collapse();
			}
			else
			{
				EAshfallBurnCondition NewC = EAshfallBurnCondition::Weak;
				if (CondStr == TEXT("sound")) NewC = EAshfallBurnCondition::Sound;
				else if (CondStr == TEXT("failing")) NewC = EAshfallBurnCondition::Failing;
				else if (CondStr != TEXT("weak")) { OutError = TEXT("bad_condition: ") + CondStr; return; }
				U->ResetState(NewC);
			}
		}
		if (Changed == 0) OutError = TEXT("unknown_hazard: ") + TargetId;
		return;
	}
	if (Name == TEXT("dev.burn.clear_zone"))
	{
		FString TargetId;
		if (Args.IsValid()) Args->TryGetStringField(TEXT("zoneId"), TargetId);
		const FAshfallBurnWorldData& D = Data();
		for (int32 I = 0; I < D.Zones.Num() && I < ZoneStates.Num(); ++I)
		{
			if (TargetId.IsEmpty() || D.Zones[I].Id.Equals(TargetId, ESearchCase::CaseSensitive))
			{
				ZoneStates[I].bForcedQuiet = true;
				ZoneStates[I].bQuiet = true;
			}
		}
		return;
	}
	OutError = TEXT("unknown_command: ") + Name;
}
