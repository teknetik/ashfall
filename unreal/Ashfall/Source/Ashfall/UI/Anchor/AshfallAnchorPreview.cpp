#include "UI/Anchor/AshfallAnchorPreview.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Characters/AshfallWardrobeComponent.h"
#include "Combat/AshfallCombatData.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallWeaponLoadout.h"
#include "GroomComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"
#include "UI/Anchor/AshfallAnchorWristRig.h"
#include "UI/AshfallStyle.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallAnchorPreview)

namespace AshfallPreviewLocal
{
	constexpr int32 RtW = 512;
	constexpr int32 RtH = 768;
	const FVector StudioWorldPos(0.0, 0.0, -18000.0);

	template <typename T>
	T* LoadAssetQuiet(const FString& Path)
	{
		if (Path.IsEmpty())
		{
			return nullptr;
		}
		return LoadObject<T>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	}

	UMaterialInstanceDynamic* MakeSolidTint(UObject* Outer, const FLinearColor& Color, float Metallic = 0.f, float Roughness = 0.55f)
	{
		UMaterialInterface* Base = LoadAssetQuiet<UMaterialInterface>(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
		if (!Base)
		{
			return nullptr;
		}
		UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(Base, Outer);
		if (!Mid)
		{
			return nullptr;
		}
		Mid->SetVectorParameterValue(TEXT("Color"), Color);
		Mid->SetScalarParameterValue(TEXT("Metallic"), Metallic);
		Mid->SetScalarParameterValue(TEXT("Roughness"), Roughness);
		return Mid;
	}

	void ConfigurePreviewPrim(UPrimitiveComponent* Comp)
	{
		if (!Comp)
		{
			return;
		}
		Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Comp->SetGenerateOverlapEvents(false);
		Comp->SetCastShadow(false);
		Comp->bCastDynamicShadow = false;
		Comp->bReceivesDecals = false;
	}
}

AAshfallAnchorPreviewActor::AAshfallAnchorPreviewActor()
{
	PrimaryActorTick.bCanEverTick = false;
	SetActorEnableCollision(false);

	StudioRoot = CreateDefaultSubobject<USceneComponent>(TEXT("StudioRoot"));
	SetRootComponent(StudioRoot);

	TurnRoot = CreateDefaultSubobject<USceneComponent>(TEXT("TurnRoot"));
	TurnRoot->SetupAttachment(StudioRoot);

	CharacterRoot = CreateDefaultSubobject<USceneComponent>(TEXT("CharacterRoot"));
	CharacterRoot->SetupAttachment(TurnRoot);

	WeaponPreviewRoot = CreateDefaultSubobject<USceneComponent>(TEXT("WeaponPreviewRoot"));
	WeaponPreviewRoot->SetupAttachment(TurnRoot);
	WeaponPreviewRoot->SetRelativeLocation(FVector(0.0, 0.0, 96.0));
}

AAshfallAnchorPreviewActor* AAshfallAnchorPreviewActor::Acquire(UWorld* World)
{
	if (!World)
	{
		return nullptr;
	}
	for (TActorIterator<AAshfallAnchorPreviewActor> It(World); It; ++It)
	{
		if (IsValid(*It) && !It->IsActorBeingDestroyed())
		{
			return *It;
		}
	}
	FActorSpawnParameters Params;
	Params.ObjectFlags = RF_Transient;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AAshfallAnchorPreviewActor* Actor = World->SpawnActor<AAshfallAnchorPreviewActor>(
		AAshfallAnchorPreviewActor::StaticClass(),
		AshfallPreviewLocal::StudioWorldPos,
		FRotator::ZeroRotator,
		Params);
	if (Actor)
	{
		Actor->EnsureStudioRig();
		Actor->EnsureCharacterRig();
		Actor->EnsureWeaponRig();
		Actor->ApplyCameraFraming();
		Actor->RefreshShowOnlyList();
	}
	return Actor;
}

float AAshfallAnchorPreviewActor::WrapYawDeg(float RawDeg)
{
	float Wrapped = FMath::Fmod(RawDeg, 360.f);
	if (Wrapped < 0.f)
	{
		Wrapped += 360.f;
	}
	return Wrapped;
}

FString AAshfallAnchorPreviewActor::BuildSignature(const FAshfallCharacterModel* Ch, const FAshfallCraftingModel* Crafting)
{
	if (!Ch)
	{
		return FString();
	}
	static const TCHAR* TrackedSlots[] = {
		TEXT("primary"), TEXT("secondary"),
		TEXT("armour_head"), TEXT("armour_chest"), TEXT("armour_arms"), TEXT("armour_hands"),
		TEXT("armour_legs"), TEXT("armour_feet"),
		TEXT("storage"), TEXT("belt"), TEXT("sling")
	};
	FString Sig;
	for (const TCHAR* SlotId : TrackedSlots)
	{
		const FName Eq = Ch->Equipped(SlotId);
		Sig += SlotId;
		Sig += TEXT("=");
		Sig += Eq.IsNone() ? TEXT("-") : Eq.ToString();
		if (Crafting && (FCString::Strcmp(SlotId, TEXT("primary")) == 0 || FCString::Strcmp(SlotId, TEXT("secondary")) == 0) && !Eq.IsNone())
		{
			if (const FAshfallCraftWeapon* Def = Crafting->FindWeapon(Eq))
			{
				if (const FAshfallWeaponLoadout* L = Crafting->GetLoadout(Def->Id))
				{
					for (const FString& ModSlot : L->Slots())
					{
						Sig += TEXT("+");
						Sig += L->Fitted(ModSlot).ToString();
					}
				}
			}
		}
		Sig += TEXT(";");
	}
	return Sig;
}

void AAshfallAnchorPreviewActor::EndPlay(const EEndPlayReason::Type Reason)
{
	bActive = false;
	if (CaptureComp)
	{
		CaptureComp->ShowOnlyActors.Reset();
		CaptureComp->ShowOnlyComponents.Reset();
	}
	Super::EndPlay(Reason);
}

void AAshfallAnchorPreviewActor::EnsureStudioRig()
{
	using namespace AshfallPreviewLocal;
	if (CaptureComp)
	{
		return;
	}

	auto MakeLight = [&](const TCHAR* Name, const FVector& Loc, const FLinearColor& Col, float Intensity) -> UPointLightComponent*
	{
		UPointLightComponent* L = NewObject<UPointLightComponent>(this, Name, RF_Transient);
		L->SetupAttachment(StudioRoot);
		L->SetRelativeLocation(Loc);
		L->SetLightColor(Col);
		L->SetIntensity(Intensity);
		L->SetAttenuationRadius(520.f);
		L->bUseInverseSquaredFalloff = false;
		L->SetCastShadows(false);
		L->RegisterComponent();
		return L;
	};

	KeyLight = MakeLight(TEXT("PreviewKeyLight"), FVector(255.0, -135.0, 175.0), FLinearColor(0.95f, 0.98f, 1.0f), 14.0f);
	RimLight = MakeLight(TEXT("PreviewRimLight"), FVector(-205.0, 165.0, 170.0), FLinearColor(0.14f, 0.88f, 1.0f), 16.0f);
	FillLight = MakeLight(TEXT("PreviewFillLight"), FVector(185.0, 160.0, 62.0), FLinearColor(0.28f, 0.58f, 0.76f), 8.0f);

	if (FApp::CanEverRender() && !IsRunningDedicatedServer())
	{
		RenderTarget = NewObject<UTextureRenderTarget2D>(this, TEXT("AnchorPreviewRT"), RF_Transient);
		RenderTarget->RenderTargetFormat = RTF_RGBA16f;
		RenderTarget->ClearColor = FLinearColor(0.f, 0.f, 0.f, 1.f);
		RenderTarget->bAutoGenerateMips = false;
		RenderTarget->InitAutoFormat(RtW, RtH);
		RenderTarget->UpdateResourceImmediate(true);

		CaptureComp = NewObject<USceneCaptureComponent2D>(this, TEXT("AnchorPreviewCapture"), RF_Transient);
		CaptureComp->SetupAttachment(StudioRoot);
		CaptureComp->TextureTarget = RenderTarget;
		CaptureComp->PrimitiveRenderMode = ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
		CaptureComp->CaptureSource = ESceneCaptureSource::SCS_SceneColorHDR;
		CaptureComp->bCaptureEveryFrame = false;
		CaptureComp->bCaptureOnMovement = false;
		CaptureComp->bAlwaysPersistRenderingState = true;
		CaptureComp->FOVAngle = 24.f;
		CaptureComp->ShowFlags.SetAtmosphere(false);
		CaptureComp->ShowFlags.SetFog(false);
		CaptureComp->ShowFlags.SetVolumetricFog(false);
		CaptureComp->ShowFlags.SetSkyLighting(false);
		CaptureComp->ShowFlags.SetMotionBlur(false);
		CaptureComp->ShowFlags.SetBloom(false);
		CaptureComp->ShowFlags.SetEyeAdaptation(false);
		CaptureComp->ShowFlags.SetLumenGlobalIllumination(false);
		CaptureComp->ShowFlags.SetLumenReflections(false);
		CaptureComp->ShowFlags.SetDynamicShadows(false);
		CaptureComp->ShowFlags.SetAntiAliasing(true);
		CaptureComp->ShowFlags.SetSkeletalMeshes(true);
		CaptureComp->ShowFlags.SetStaticMeshes(true);
		CaptureComp->RegisterComponent();

		if (UMaterialInterface* Mat = LoadAssetQuiet<UMaterialInterface>(TEXT("/Game/Ashfall/UI/Materials/M_AnchorPreview3D.M_AnchorPreview3D")))
		{
			PreviewMID = UMaterialInstanceDynamic::Create(Mat, this);
			if (PreviewMID)
			{
				PreviewMID->SetTextureParameterValue(TEXT("PreviewRT"), RenderTarget);
				PreviewMID->SetScalarParameterValue(TEXT("HologramAmount"), 0.f);
				PreviewMID->SetScalarParameterValue(TEXT("ScanPhase"), 0.f);
				PreviewMID->SetScalarParameterValue(TEXT("ScanlineStrength"), 0.10f);
				PreviewBrush.SetResourceObject(PreviewMID);
				PreviewBrush.ImageSize = FVector2D(RtW, RtH);
				PreviewBrush.DrawAs = ESlateBrushDrawType::Image;
			}
		}
	}
}

void AAshfallAnchorPreviewActor::EnsureCharacterRig()
{
	using namespace AshfallPreviewLocal;
	if (bCharacterBuilt)
	{
		return;
	}
	bCharacterBuilt = true;

	MetaHumanIdle = LoadAssetQuiet<UAnimSequence>(TEXT("/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_idle.A_MetaHuman_idle"));
	MannequinIdle = LoadAssetQuiet<UAnimSequence>(TEXT("/Game/Ashfall/Characters/Animations/A_Mannequin_idle.A_Mannequin_idle"));

	BodyMesh = NewObject<USkeletalMeshComponent>(this, TEXT("PreviewBodyMesh"), RF_Transient);
	BodyMesh->SetupAttachment(CharacterRoot);
	BodyMesh->SetRelativeLocation(FVector::ZeroVector);
	BodyMesh->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));
	ConfigurePreviewPrim(BodyMesh);
	BodyMesh->SetForcedLOD(1);
	BodyMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	BodyMesh->RegisterComponent();

	Wardrobe = NewObject<UAshfallWardrobeComponent>(this, TEXT("PreviewWardrobe"), RF_Transient);
	Wardrobe->bMergeSlotsOnApply = false;
	Wardrobe->SetLeaderMesh(BodyMesh);
	Wardrobe->RegisterComponent();

	TSharedPtr<FJsonObject> RootDoc;
	const TSharedPtr<FJsonObject>* PlayerObj = nullptr;
	if (UAshfallWardrobeComponent::LoadModularOutfitsDocument(RootDoc) && RootDoc.IsValid() && RootDoc->TryGetObjectField(TEXT("player"), PlayerObj) && PlayerObj && PlayerObj->IsValid())
	{
		Wardrobe->ApplyModularConfigEntry(**PlayerObj, true);
		double YawDeg = -90.0;
		if ((*PlayerObj)->TryGetNumberField(TEXT("yawDeg"), YawDeg))
		{
			BodyMesh->SetRelativeRotation(FRotator(0.0, YawDeg, 0.0));
		}
	}
	else if (USkeletalMesh* FallbackBody = LoadAssetQuiet<USkeletalMesh>(TEXT("/Game/Ashfall/Characters/Bodies/SK_Body_Male.SK_Body_Male")))
	{
		BodyMesh->SetSkeletalMeshAsset(FallbackBody);
	}

	if (Wardrobe->GetGroomComponents().Num() > 0)
	{
		HairGroom = Wardrobe->GetGroomComponents()[0];
	}
	if (MetaHumanIdle && BodyMesh->GetSkeletalMeshAsset())
	{
		BodyMesh->PlayAnimation(MetaHumanIdle, true);
	}

	auto MakeArmorSlot = [&](const TCHAR* Name, const TCHAR* MeshPath, float ScaleBoost) -> USkeletalMeshComponent*
	{
		USkeletalMeshComponent* Comp = NewObject<USkeletalMeshComponent>(this, Name, RF_Transient);
		Comp->SetupAttachment(CharacterRoot);
		Comp->SetRelativeRotation(BodyMesh->GetRelativeRotation());
		Comp->SetRelativeScale3D(FVector(ScaleBoost));
		ConfigurePreviewPrim(Comp);
		Comp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		if (USkeletalMesh* Sk = LoadAssetQuiet<USkeletalMesh>(MeshPath))
		{
			Comp->SetSkeletalMeshAsset(Sk);
			if (MannequinIdle)
			{
				Comp->PlayAnimation(MannequinIdle, true);
			}
		}
		Comp->SetVisibility(false);
		Comp->RegisterComponent();
		return Comp;
	};

	HelmetComp = MakeArmorSlot(TEXT("PreviewHelmet"), TEXT("/Game/Ashfall/Characters/Garments/SK_Cloth_WardHelmet.SK_Cloth_WardHelmet"), 1.02f);
	ChestComp = MakeArmorSlot(TEXT("PreviewChest"), TEXT("/Game/Ashfall/Characters/Garments/SK_Cloth_WardGuardVest.SK_Cloth_WardGuardVest"), 1.035f);
	CargoPackComp = MakeArmorSlot(TEXT("PreviewCargoPack"), TEXT("/Game/Ashfall/Characters/Garments/SK_Cloth_WardCargoRig.SK_Cloth_WardCargoRig"), 1.03f);
	BeltComp = MakeArmorSlot(TEXT("PreviewBelt"), TEXT("/Game/Ashfall/Characters/Garments/SK_Cloth_HeroBeltPouches.SK_Cloth_HeroBeltPouches"), 1.04f);
	GlovesComp = MakeArmorSlot(TEXT("PreviewGloves"), TEXT("/Game/Ashfall/Characters/Garments/SK_Cloth_HeroGloves.SK_Cloth_HeroGloves"), 1.02f);
	LegsComp = MakeArmorSlot(TEXT("PreviewLegs"), TEXT("/Game/Ashfall/Characters/Garments/SK_Cloth_HeroTrousers.SK_Cloth_HeroTrousers"), 1.03f);
	BootsComp = MakeArmorSlot(TEXT("PreviewBoots"), TEXT("/Game/Ashfall/Characters/Garments/SK_Cloth_HeroBoots.SK_Cloth_HeroBoots"), 1.03f);

	// Anchor wrist watch always mounted on left forearm.
	if (UStaticMesh* WatchSm = LoadAssetQuiet<UStaticMesh>(TEXT("/Game/Ashfall/Ported/Anchor/SM_AnchorDevice.SM_AnchorDevice")))
	{
		WatchMesh = NewObject<UStaticMeshComponent>(this, TEXT("PreviewWatch"), RF_Transient);
		WatchMesh->SetupAttachment(BodyMesh, TEXT("lowerarm_l"));
		WatchMesh->SetStaticMesh(WatchSm);
		ConfigurePreviewPrim(WatchMesh);
		WatchMesh->SetRelativeLocation(FVector(16.0, 0.0, 0.0));
		WatchMesh->SetRelativeRotation(FRotator(0.0, 0.0, 90.0));
		WatchMesh->SetRelativeScale3D(FVector(0.85));
		WatchMesh->RegisterComponent();
	}

	// Tactical armguards (left/right forearm bracers).
	UStaticMesh* Cyl = LoadAssetQuiet<UStaticMesh>(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	UStaticMesh* Box = LoadAssetQuiet<UStaticMesh>(TEXT("/Engine/BasicShapes/Cube.Cube"));
	UMaterialInterface* GunmetalMat = MakeSolidTint(this, FLinearColor(0.07f, 0.09f, 0.11f), 0.75f, 0.35f);
	UMaterialInterface* WebbingMat = MakeSolidTint(this, FLinearColor(0.11f, 0.13f, 0.09f), 0.10f, 0.80f);
	if (Cyl)
	{
		auto MakeBracer = [&](const TCHAR* Name, const FName BoneName) -> UStaticMeshComponent*
		{
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this, Name, RF_Transient);
			C->SetupAttachment(BodyMesh, BoneName);
			C->SetStaticMesh(Cyl);
			if (GunmetalMat) C->SetMaterial(0, GunmetalMat);
			ConfigurePreviewPrim(C);
			C->SetRelativeLocation(FVector(12.0, 0.0, 0.0));
			C->SetRelativeRotation(FRotator(90.0, 0.0, 0.0));
			C->SetRelativeScale3D(FVector(0.092, 0.092, 0.155));
			C->SetVisibility(false);
			C->RegisterComponent();
			return C;
		};
		ArmGuardLeft = MakeBracer(TEXT("PreviewArmGuardL"), TEXT("lowerarm_l"));
		ArmGuardRight = MakeBracer(TEXT("PreviewArmGuardR"), TEXT("lowerarm_r"));
	}
	if (Box)
	{
		SlingStrap = NewObject<UStaticMeshComponent>(this, TEXT("PreviewSlingStrap"), RF_Transient);
		SlingStrap->SetupAttachment(BodyMesh, TEXT("spine_03"));
		SlingStrap->SetStaticMesh(Box);
		if (WebbingMat) SlingStrap->SetMaterial(0, WebbingMat);
		ConfigurePreviewPrim(SlingStrap);
		SlingStrap->SetRelativeLocation(FVector(0.0, 1.5, 4.0));
		SlingStrap->SetRelativeRotation(FRotator(0.0, 0.0, 42.0));
		SlingStrap->SetRelativeScale3D(FVector(0.045, 0.25, 0.36));
		SlingStrap->SetVisibility(false);
		SlingStrap->RegisterComponent();

		SlingClasp = NewObject<UStaticMeshComponent>(this, TEXT("PreviewSlingClasp"), RF_Transient);
		SlingClasp->SetupAttachment(SlingStrap);
		SlingClasp->SetStaticMesh(Box);
		if (GunmetalMat) SlingClasp->SetMaterial(0, GunmetalMat);
		ConfigurePreviewPrim(SlingClasp);
		SlingClasp->SetRelativeLocation(FVector(0.0, -45.0, -14.0));
		SlingClasp->SetRelativeScale3D(FVector(1.3, 0.22, 0.20));
		SlingClasp->SetVisibility(false);
		SlingClasp->RegisterComponent();
	}
}

void AAshfallAnchorPreviewActor::EnsureWeaponRig()
{
	using namespace AshfallPreviewLocal;
	if (bWeaponBuilt)
	{
		return;
	}
	bWeaponBuilt = true;

	InspectRifleHolder = NewObject<USceneComponent>(this, TEXT("InspectRifleHolder"), RF_Transient);
	InspectRifleHolder->SetupAttachment(WeaponPreviewRoot);
	const FRotator RiflePose(0.0, 24.0, -4.0);
	InspectRifleHolder->SetRelativeRotation(RiflePose);
	InspectRifleHolder->SetVisibility(false);
	InspectRifleHolder->RegisterComponent();

	if (UStaticMesh* RifleSm = LoadAssetQuiet<UStaticMesh>(TEXT("/Game/Ashfall/Ported/Combat/Weapons/SM_FieldRifle.SM_FieldRifle")))
	{
		const FBoxSphereBounds Bounds = RifleSm->GetBounds();
		InspectRifleHolder->SetRelativeLocation(-RiflePose.RotateVector(Bounds.Origin));
		RifleFitDistance = FMath::Clamp(float(Bounds.BoxExtent.GetMax()) * 5.8f, 135.f, 340.f);
		UStaticMeshComponent* RifleComp = NewObject<UStaticMeshComponent>(this, TEXT("InspectRifleMesh"), RF_Transient);
		RifleComp->SetupAttachment(InspectRifleHolder);
		RifleComp->SetStaticMesh(RifleSm);
		ConfigurePreviewPrim(RifleComp);
		RifleComp->SetRelativeRotation(FRotator::ZeroRotator);
		RifleComp->SetRelativeScale3D(FVector(1.0));
		RifleComp->RegisterComponent();
	}

	InspectPistolHolder = NewObject<USceneComponent>(this, TEXT("InspectPistolHolder"), RF_Transient);
	InspectPistolHolder->SetupAttachment(WeaponPreviewRoot);
	const FRotator PistolPose(0.0, 22.0, -5.0);
	InspectPistolHolder->SetRelativeRotation(PistolPose);
	InspectPistolHolder->SetVisibility(false);
	InspectPistolHolder->RegisterComponent();

	if (UStaticMesh* PistolSm = LoadAssetQuiet<UStaticMesh>(TEXT("/Game/Ashfall/Ported/Combat/Weapons/SM_ScrapPistol.SM_ScrapPistol")))
	{
		const FBoxSphereBounds Bounds = PistolSm->GetBounds();
		InspectPistolHolder->SetRelativeLocation(-PistolPose.RotateVector(Bounds.Origin));
		PistolFitDistance = FMath::Clamp(float(Bounds.BoxExtent.GetMax()) * 6.5f, 75.f, 220.f);
		UStaticMeshComponent* PistolComp = NewObject<UStaticMeshComponent>(this, TEXT("InspectPistolMesh"), RF_Transient);
		PistolComp->SetupAttachment(InspectPistolHolder);
		PistolComp->SetStaticMesh(PistolSm);
		ConfigurePreviewPrim(PistolComp);
		PistolComp->SetRelativeRotation(FRotator::ZeroRotator);
		PistolComp->RegisterComponent();
	}
	UAshfallPlayerCombat::BuildPistolModAttachments(this, InspectPistolHolder, InspectPistolMods);
}

void AAshfallAnchorPreviewActor::SetMode(EAshfallAnchorPreviewMode InMode)
{
	if (Mode == InMode)
	{
		return;
	}
	Mode = InMode;
	ApplyCameraFraming();
	bCaptureDirty = true;
}

void AAshfallAnchorPreviewActor::SetActive(bool bInActive)
{
	if (bActive == bInActive)
	{
		return;
	}
	bActive = bInActive;
	if (bActive)
	{
		bCaptureDirty = true;
		IdleCaptureCooldown = 0.f;
	}
}

void AAshfallAnchorPreviewActor::ApplyCameraFraming()
{
	const bool bWeapon = Mode == EAshfallAnchorPreviewMode::WeaponPrimary || Mode == EAshfallAnchorPreviewMode::WeaponSecondary;
	if (CharacterRoot)
	{
		CharacterRoot->SetHiddenInGame(bWeapon, true);
	}
	if (WeaponPreviewRoot)
	{
		WeaponPreviewRoot->SetHiddenInGame(!bWeapon, true);
	}
	if (InspectRifleHolder)
	{
		InspectRifleHolder->SetHiddenInGame(Mode != EAshfallAnchorPreviewMode::WeaponPrimary, true);
	}
	if (InspectPistolHolder)
	{
		InspectPistolHolder->SetHiddenInGame(Mode != EAshfallAnchorPreviewMode::WeaponSecondary, true);
	}
	if (CaptureComp)
	{
		if (Mode == EAshfallAnchorPreviewMode::WeaponPrimary)
		{
			CaptureComp->SetRelativeLocation(FVector(RifleFitDistance, 0.0, 96.0));
			CaptureComp->SetRelativeRotation(FRotator(0.0, 180.0, 0.0));
			CaptureComp->FOVAngle = 24.f;
		}
		else if (Mode == EAshfallAnchorPreviewMode::WeaponSecondary)
		{
			CaptureComp->SetRelativeLocation(FVector(PistolFitDistance, 0.0, 96.0));
			CaptureComp->SetRelativeRotation(FRotator(0.0, 180.0, 0.0));
			CaptureComp->FOVAngle = 24.f;
		}
		else
		{
			CaptureComp->SetRelativeLocation(FVector(385.0, 0.0, 102.0));
			CaptureComp->SetRelativeRotation(FRotator(-1.2, 180.0, 0.0));
			CaptureComp->FOVAngle = 24.f;
		}
	}
	if (PreviewMID)
	{
		const bool bHolo = Mode == EAshfallAnchorPreviewMode::CharacterHologram;
		PreviewMID->SetScalarParameterValue(TEXT("HologramAmount"), bHolo ? 0.84f : 0.f);
		PreviewMID->SetScalarParameterValue(TEXT("ScanlineStrength"), bHolo ? 0.26f : 0.09f);
	}
	RefreshShowOnlyList();
}

void AAshfallAnchorPreviewActor::RefreshShowOnlyList()
{
	if (CaptureComp)
	{
		CaptureComp->ShowOnlyActorComponents(this);
	}
}

void AAshfallAnchorPreviewActor::SyncEquipment(const FAshfallCharacterModel* Ch, const FAshfallCraftingModel* Crafting)
{
	if (!Ch)
	{
		return;
	}
	const FString NextSig = BuildSignature(Ch, Crafting);
	if (NextSig == EquipmentSignature)
	{
		return;
	}
	EquipmentSignature = NextSig;
	EnsureCharacterRig();
	EnsureWeaponRig();

	// Sync MetaHuman native registered equipment (e.g. DA_Cloth_MH_Backpack on storage).
	if (Wardrobe)
	{
		Wardrobe->SyncFromCharacterModel(*Ch, true);
	}

	int32 Count = 0;
	auto ShowSk = [&](USkeletalMeshComponent* Comp, const TCHAR* MeshPath, bool bShow)
	{
		if (!Comp) return;
		if (bShow && MeshPath)
		{
			if (USkeletalMesh* Sk = AshfallPreviewLocal::LoadAssetQuiet<USkeletalMesh>(MeshPath))
			{
				if (Comp->GetSkeletalMeshAsset() != Sk)
				{
					Comp->SetSkeletalMeshAsset(Sk);
					if (MannequinIdle)
					{
						Comp->PlayAnimation(MannequinIdle, true);
					}
				}
			}
		}
		Comp->SetVisibility(bShow);
		if (bShow) ++Count;
	};

	// Head armour + auto-hide MetaHuman hair groom so helmet fits cleanly.
	const FName HeadEq = Ch->Equipped(TEXT("armour_head"));
	const bool bHasHead = !HeadEq.IsNone();
	ShowSk(HelmetComp, TEXT("/Game/Ashfall/Characters/Garments/SK_Cloth_WardHelmet.SK_Cloth_WardHelmet"), bHasHead);
	if (UGroomComponent* Hair = HairGroom.Get())
	{
		Hair->SetVisibility(!bHasHead);
	}

	// Chest armour.
	const FName ChestEq = Ch->Equipped(TEXT("armour_chest"));
	const bool bHasChest = !ChestEq.IsNone();
	const TCHAR* ChestMesh = (ChestEq == TEXT("warden_plate_carrier"))
		? TEXT("/Game/Ashfall/Characters/Garments/SK_Cloth_HeroArmorTorso.SK_Cloth_HeroArmorTorso")
		: TEXT("/Game/Ashfall/Characters/Garments/SK_Cloth_WardGuardVest.SK_Cloth_WardGuardVest");
	ShowSk(ChestComp, ChestMesh, bHasChest);

	// Backpack visual is synced by Wardrobe->SyncFromCharacterModel(*Ch, true) using distinct per-pack DataAssets;
	// keep CargoPackComp only as a fallback if Wardrobe has no item in EAshfallClothingSlot::Backpack.
	const FName BackEq = Ch->Equipped(TEXT("storage"));
	const bool bWardrobeHasPack = Wardrobe && Wardrobe->GetEquippedItem(EAshfallClothingSlot::BackGear) != nullptr;
	const bool bCargoPack = !bWardrobeHasPack && (BackEq == TEXT("frame_pack") || BackEq == TEXT("porter_carrier") || BackEq == TEXT("courier_cargo_rig"));
	ShowSk(CargoPackComp, TEXT("/Game/Ashfall/Characters/Garments/SK_Cloth_WardCargoRig.SK_Cloth_WardCargoRig"), bCargoPack);
	if (!BackEq.IsNone() && !bCargoPack)
	{
		++Count;
	}

	const bool bHasBelt = !Ch->Equipped(TEXT("belt")).IsNone();
	const bool bHasHands = !Ch->Equipped(TEXT("armour_hands")).IsNone();
	const bool bHasLegs = !Ch->Equipped(TEXT("armour_legs")).IsNone();
	const bool bHasFeet = !Ch->Equipped(TEXT("armour_feet")).IsNone();
	const bool bHasArms = !Ch->Equipped(TEXT("armour_arms")).IsNone();
	const bool bHasSling = !Ch->Equipped(TEXT("sling")).IsNone();

	ShowSk(BeltComp, nullptr, bHasBelt);
	ShowSk(GlovesComp, nullptr, bHasHands);
	ShowSk(LegsComp, nullptr, bHasLegs);
	ShowSk(BootsComp, nullptr, bHasFeet);

	if (ArmGuardLeft) { ArmGuardLeft->SetVisibility(bHasArms); }
	if (ArmGuardRight) { ArmGuardRight->SetVisibility(bHasArms); }
	if (bHasArms) ++Count;

	if (SlingStrap) { SlingStrap->SetVisibility(bHasSling); }
	if (SlingClasp) { SlingClasp->SetVisibility(bHasSling); }
	if (bHasSling) ++Count;

	// Sync weapon mod attachments on inspect pistol.
	const FAshfallCraftWeapon* SecDef = Crafting ? Crafting->FindWeapon(Ch->Equipped(TEXT("secondary"))) : nullptr;
	const FAshfallWeaponLoadout* SecLoadout = SecDef ? Crafting->GetLoadout(SecDef->Id) : nullptr;
	UAshfallPlayerCombat::SyncPistolModAttachments(SecLoadout, InspectPistolMods, Mode == EAshfallAnchorPreviewMode::WeaponSecondary);

	EquippedVisualCount = Count;
	ApplyCameraFraming();
	bCaptureDirty = true;
}

void AAshfallAnchorPreviewActor::AddYaw(float DeltaDeg)
{
	if (FMath::IsNearlyZero(DeltaDeg))
	{
		return;
	}
	TargetYawDeg = WrapYawDeg(TargetYawDeg + DeltaDeg);
	CueAccumDeg += FMath::Abs(DeltaDeg);
	if (CueAccumDeg >= 25.f)
	{
		CueAccumDeg = 0.f;
		if (OnRotateTickCue)
		{
			OnRotateTickCue();
		}
	}
	bCaptureDirty = true;
}

void AAshfallAnchorPreviewActor::SetYaw(float Deg)
{
	TargetYawDeg = WrapYawDeg(Deg);
	if (AshfallStyle::ReducedMotion())
	{
		CurrentYawDeg = TargetYawDeg;
	}
	bCaptureDirty = true;
}

void AAshfallAnchorPreviewActor::ResetYaw()
{
	SetYaw(0.f);
}

void AAshfallAnchorPreviewActor::UpdateAnimSync()
{
	if (!BodyMesh)
	{
		return;
	}
	float Pos = 0.f;
	if (UAnimSingleNodeInstance* Single = BodyMesh->GetSingleNodeInstance())
	{
		Pos = Single->GetCurrentTime();
	}
	USkeletalMeshComponent* Followers[] = { HelmetComp.Get(), ChestComp.Get(), CargoPackComp.Get(), BeltComp.Get(), GlovesComp.Get(), LegsComp.Get(), BootsComp.Get() };
	for (USkeletalMeshComponent* Comp : Followers)
	{
		if (Comp && Comp->IsVisible())
		{
			if (UAnimSingleNodeInstance* FSingle = Comp->GetSingleNodeInstance())
			{
				FSingle->SetPosition(Pos, false);
			}
		}
	}
}

void AAshfallAnchorPreviewActor::CaptureNow()
{
	if (!CaptureComp || !RenderTarget)
	{
		return;
	}
	UpdateAnimSync();
	CaptureComp->CaptureScene();
	bCaptureDirty = false;
	IdleCaptureCooldown = 1.f / 24.f;
}

void AAshfallAnchorPreviewActor::TickStudio(float DeltaTime)
{
	if (!bActive)
	{
		return;
	}
	const bool bReduced = AshfallStyle::ReducedMotion();
	const float Diff = FMath::FindDeltaAngleDegrees(CurrentYawDeg, TargetYawDeg);
	if (bReduced || FMath::Abs(Diff) < 0.08f)
	{
		if (!FMath::IsNearlyEqual(CurrentYawDeg, TargetYawDeg, 0.01f))
		{
			CurrentYawDeg = TargetYawDeg;
			bCaptureDirty = true;
		}
	}
	else
	{
		CurrentYawDeg = WrapYawDeg(CurrentYawDeg + Diff * FMath::Min(1.f, DeltaTime * 12.f));
		bCaptureDirty = true;
	}
	if (TurnRoot)
	{
		TurnRoot->SetRelativeRotation(FRotator(0.0, CurrentYawDeg, 0.0));
	}

	if (!bReduced)
	{
		ScanPhase = FMath::Frac(ScanPhase + DeltaTime * 0.35f);
		if (PreviewMID)
		{
			PreviewMID->SetScalarParameterValue(TEXT("ScanPhase"), ScanPhase);
		}
	}
	else if (PreviewMID)
	{
		PreviewMID->SetScalarParameterValue(TEXT("ScanPhase"), 0.f);
	}

	IdleCaptureCooldown -= DeltaTime;
	if (bCaptureDirty || IdleCaptureCooldown <= 0.f)
	{
		CaptureNow();
	}
}
