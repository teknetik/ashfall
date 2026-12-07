#include "Effects/AshfallEffectsSubsystem.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Effects/AshfallNiagaraTools.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Game/AshfallJson.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "Policies/PrettyJsonPrintPolicy.h"
#include "Serialization/JsonSerializer.h"
#include "UI/AshfallSettings.h"
#include "Weather/AshfallWeatherModel.h"
#include "Weather/AshfallWeatherSubsystem.h"
#include "World/AshfallDayCycle.h"

DEFINE_LOG_CATEGORY_STATIC(LogAshfallEffects, Log, All);

const TCHAR* UAshfallEffectsSubsystem::AssetFolder = TEXT("/Game/Ashfall/Ported/Audio/_Atmosphere");

namespace
{
	const int32 MeshSizes[] = { 64, 128, 256, 512 };

	template <typename T>
	T* LoadAsset(const FString& Name)
	{
		const FString Path = FString::Printf(TEXT("%s/%s.%s"), UAshfallEffectsSubsystem::AssetFolder, *Name, *Name);
		return LoadObject<T>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	}

	FLinearColor V(const FVector& P) { return FLinearColor(float(P.X), float(P.Y), float(P.Z), 0.f); }
	FLinearColor V4(const FVector4f& P) { return FLinearColor(P.X, P.Y, P.Z, P.W); }

	float Perlin01(float X, float Y) { return FAshfallWeatherRules::Noise01(X, Y); }
}

UAshfallEffectsSubsystem* UAshfallEffectsSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UAshfallEffectsSubsystem>() : nullptr;
}

bool UAshfallEffectsSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UAshfallEffectsSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAshfallEffectsSubsystem, STATGROUP_Tickables);
}

void UAshfallEffectsSubsystem::Load()
{
	const FString File = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/atmosphere_effects.json"));
	TSharedPtr<FJsonObject> Root;
	if (!AshfallJson::LoadObjectFile(File, Root, LoadError))
	{
		UE_LOG(LogAshfallEffects, Warning, TEXT("atmosphere_effects.json not loaded: %s"), *LoadError);
		return;
	}
	for (const TSharedPtr<FJsonObject>& G : AshfallJson::GetObjectArray(Root, TEXT("groups")))
	{
		const FString Kind = AshfallJson::GetString(G, TEXT("kind"));
		FGroup Group;
		Group.Name = AshfallJson::GetString(G, TEXT("name"));
		Group.Seed = FMath::FRand() * 100.f;
		EKind LiveKind = EKind::AmbientLife;
		if (Kind == TEXT("ambientLife"))
		{
			Group.DayTint = AshfallJson::GetColor(G, TEXT("dayTint"), FLinearColor::White);
			Group.NightTint = AshfallJson::GetColor(G, TEXT("nightTint"), FLinearColor::White);
			Group.PuffSeconds = AshfallJson::GetNumber(G, TEXT("puffSeconds"), 0);
			Group.MinGap = AshfallJson::GetNumber(G, TEXT("minGap"), 3);
			Group.MaxGap = AshfallJson::GetNumber(G, TEXT("maxGap"), 7);
			Group.FireIntensity = AshfallJson::GetNumber(G, TEXT("fireIntensity"), 1.6);
			Group.Flicker = AshfallJson::GetNumber(G, TEXT("flicker"), .35);
			Group.FlickerSpeed = AshfallJson::GetNumber(G, TEXT("flickerSpeed"), 7);
			Group.FireDayStrength = AshfallJson::GetNumber(G, TEXT("fireDayStrength"), 0);
			if (const TSharedPtr<FJsonObject> L = AshfallJson::GetObject(G, TEXT("fireLight")))
			{
				Group.FireLightPath = AshfallJson::GetString(L, TEXT("path"));
				Group.FireUnityIntensity = AshfallJson::GetNumber(L, TEXT("unityIntensity"), 1);
			}
		}
		else if (Kind == TEXT("cityAtmosphere"))
		{
			LiveKind = EKind::CityDust;
			Group.bFollowWeather = true;
		}
		else if (Kind == TEXT("windborneDust"))
		{
			LiveKind = EKind::Windborne;
			Group.bFollowWeather = AshfallJson::GetBool(G, TEXT("followWeather"));
			Group.bFollowsViewer = AshfallJson::GetBool(G, TEXT("followsViewer"));
		}
		const int32 GroupIndex = Groups.Add(Group);
		for (const TSharedPtr<FJsonObject>& S : AshfallJson::GetObjectArray(G, TEXT("systems")))
		{
			FLive L;
			FString Error;
			if (!FAshfallSpriteEmitter::FromJson(S, L.Emitter, Error)) continue;
			L.Kind = LiveKind;
			L.Role = AshfallNiagara::ClassifyAmbientEmitter(L.Emitter.Name, false);
			L.Group = GroupIndex;
			L.Emitter.Group = Group.Name;
			L.Emitter.bFollowsViewer = Group.bFollowsViewer;
			// Weather can raise dust emission to x2 (a front's peak); keep the slots for it.
			L.MaxScale = Group.bFollowWeather ? 2.f : 1.f;
			L.BaseRate = L.Emitter.Rate;
			Lives.Add(MoveTemp(L));
		}
	}
	for (const TSharedPtr<FJsonObject>& F : AshfallJson::GetObjectArray(Root, TEXT("fireFlickers")))
	{
		FFlicker Fl;
		Fl.Path = AshfallJson::GetString(F, TEXT("path"));
		Fl.BaseIntensity = AshfallJson::GetNumber(F, TEXT("baseIntensity"), 1.6);
		Fl.UnityIntensity = Fl.BaseIntensity;
		Fl.Flicker = AshfallJson::GetNumber(F, TEXT("flicker"), .35);
		Fl.Speed = AshfallJson::GetNumber(F, TEXT("speed"), 7);
		Fl.Seed = FMath::FRand() * 100.f;
		Flickers.Add(Fl);
	}
	for (const TSharedPtr<FJsonObject>& C : AshfallJson::GetObjectArray(Root, TEXT("cookieLights")))
	{
		CookieLightPaths.Add(AshfallJson::GetString(C, TEXT("path")));
	}
	// The weather's blowing sand (Unity WeatherDirector.blowingSand) is driven like the windborne dust.
	const FString WeatherFile = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/atmosphere_weather.json"));
	TSharedPtr<FJsonObject> Weather;
	FString Error;
	if (AshfallJson::LoadObjectFile(WeatherFile, Weather, Error))
	{
		if (const TSharedPtr<FJsonObject> Sand = AshfallJson::GetObject(Weather, TEXT("blowingSand")))
		{
			FLive L;
			if (FAshfallSpriteEmitter::FromJson(Sand, L.Emitter, Error))
			{
				FGroup Group;
				Group.Name = TEXT("Blowing sand");
				Group.bFollowsViewer = true;
				L.Kind = EKind::BlowingSand;
				L.Role = AshfallNiagara::EEmitterRole::BlowingSand;
				L.Group = Groups.Add(Group);
				L.Emitter.bFollowsViewer = true;
				L.Emitter.Rate = AshfallJson::GetNumber(Weather, TEXT("sandRate"), 28);
				L.BaseRate = L.Emitter.Rate;
				L.MaxScale = 1.f;
				Lives.Add(MoveTemp(L));
			}
		}
	}
}

void UAshfallEffectsSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	Load();
	DustSystem = AshfallNiagara::LoadSystem(AshfallNiagara::AmbientDustPath);
	FlamesSystem = AshfallNiagara::LoadSystem(AshfallNiagara::CookfireFlamesPath);
	SmokeSystem = AshfallNiagara::LoadSystem(AshfallNiagara::CookfireSmokePath);
	EmbersSystem = AshfallNiagara::LoadSystem(AshfallNiagara::CookfireEmbersPath);
	bUsingNiagara = DustSystem && FlamesSystem && SmokeSystem && EmbersSystem;
	if (!bUsingNiagara)
	{
		UE_LOG(LogAshfallEffects, Log, TEXT("Niagara systems missing under %s; using static-mesh sprite cloud fallback."), AshfallNiagara::Folder);
		for (int32 N : MeshSizes)
		{
			Meshes.Add(LoadAsset<UStaticMesh>(FString::Printf(TEXT("SM_SpriteCloud_%d"), N)));
		}
		LitMaster = LoadAsset<UMaterialInterface>(TEXT("M_AshfallSpriteLit"));
		AddMaster = LoadAsset<UMaterialInterface>(TEXT("M_AshfallSpriteAdd"));
		bAssetsMissing = !LitMaster || !AddMaster || Meshes.Contains(nullptr);
		if (bAssetsMissing)
		{
			UE_LOG(LogAshfallEffects, Warning, TEXT("Sprite assets missing under %s (run the importer step `atmosphere` or `niagara`); effects are off."), AssetFolder);
		}
	}
	else
	{
		bAssetsMissing = false;
	}
	FActorSpawnParameters Params;
	Params.Name = MakeUniqueObjectName(&InWorld, AActor::StaticClass(), TEXT("AshfallAmbientEffects"));
	Params.ObjectFlags |= RF_Transient;
	Holder = InWorld.SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Params);
	if (Holder)
	{
		USceneComponent* Root = NewObject<USceneComponent>(Holder, TEXT("Root"));
		Holder->SetRootComponent(Root);
		Root->RegisterComponent();
	}
	if (!bAssetsMissing && Holder)
	{
		for (FLive& L : Lives) Spawn(L);
	}
	// Load rain assets unconditionally (even when Niagara handles dust/fire, rain uses the GPU sprite-cloud streak sheet).
	RainMesh = LoadAsset<UStaticMesh>(TEXT("SM_SpriteCloud_512"));
	RainLitMaster = LoadAsset<UMaterialInterface>(TEXT("M_AshfallSpriteLit"));
	RainTexture = LoadAsset<UTexture>(TEXT("T_GritStreak"));
	if (RainMesh && RainLitMaster && Holder)
	{
		SpawnRainLayers();
		RefreshRainVisuals(0.f);
	}
	SetSkyEnabled(bSkyEnabled);
}

void UAshfallEffectsSubsystem::SpawnRainLayers()
{
	RainLayers.Reset();
	if (!RainMesh || !RainLitMaster || !Holder)
	{
		return;
	}
	struct FRainSpec
	{
		const TCHAR* CompName;
		float WrapSize;
		float ShapeHeight;
		float SpawnHeightOffset;
		float Rate;
		float LifeMin;
		float LifeMax;
		float SizeMin;
		float SizeMax;
		float LengthScale;
		float VelStretch;
		float FallMin;
		float FallMax;
		float WindSlant;
		float OpacityScale;
		float SimTime;
	};
	static const FRainSpec Specs[2] = {
		{ TEXT("FX_Weather_RainNear"), 1800.f, 650.f, 900.f, 520.f, 0.75f, 1.05f, 1.5f, 2.6f, 4.0f, 0.032f, -1850.f, -1450.f, 0.45f, 1.0f, 600.f },
		{ TEXT("FX_Weather_RainFar"),  4200.f, 900.f, 1350.f, 380.f, 0.95f, 1.35f, 2.2f, 3.8f, 4.5f, 0.036f, -1750.f, -1350.f, 0.50f, 0.78f, 673.f }
	};
	for (const FRainSpec& S : Specs)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Holder, S.CompName);
		C->SetStaticMesh(RainMesh);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->bReceivesDecals = false;
		C->SetupAttachment(Holder->GetRootComponent());
		C->SetBoundsScale(200.f);
		C->SetVisibility(false);
		C->RegisterComponent();

		UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(RainLitMaster, C);
		M->SetScalarParameterValue(TEXT("SlotCount"), 512.f);
		M->SetScalarParameterValue(TEXT("Rate"), S.Rate);
		M->SetScalarParameterValue(TEXT("LifeMin"), S.LifeMin);
		M->SetScalarParameterValue(TEXT("LifeMax"), S.LifeMax);
		M->SetScalarParameterValue(TEXT("SpeedMin"), 0.f);
		M->SetScalarParameterValue(TEXT("SpeedMax"), 0.f);
		M->SetScalarParameterValue(TEXT("SizeMin"), S.SizeMin);
		M->SetScalarParameterValue(TEXT("SizeMax"), S.SizeMax);
		M->SetScalarParameterValue(TEXT("SizeStart"), 1.f);
		M->SetScalarParameterValue(TEXT("SizeEnd"), 1.f);
		M->SetScalarParameterValue(TEXT("RotRange"), 0.f);
		M->SetScalarParameterValue(TEXT("Noise"), 0.f);
		M->SetScalarParameterValue(TEXT("NoiseFreq"), 0.5f);
		M->SetScalarParameterValue(TEXT("ShapeType"), 1.f); // Box
		M->SetScalarParameterValue(TEXT("ShapeRadius"), 0.f);
		M->SetScalarParameterValue(TEXT("ShapeAngle"), 0.f);
		M->SetScalarParameterValue(TEXT("Stretch"), 1.f);
		M->SetScalarParameterValue(TEXT("LengthScale"), S.LengthScale);
		M->SetScalarParameterValue(TEXT("VelStretch"), S.VelStretch);
		M->SetScalarParameterValue(TEXT("WrapSize"), S.WrapSize);
		M->SetScalarParameterValue(TEXT("EmissionKeep"), 0.f);
		M->SetScalarParameterValue(TEXT("VelScale"), 1.f);
		M->SetVectorParameterValue(TEXT("EmitterPos"), FLinearColor(0.f, 0.f, S.SpawnHeightOffset, 0.f));
		M->SetVectorParameterValue(TEXT("Axis"), FLinearColor(0.f, 0.f, 1.f, 0.f));
		M->SetVectorParameterValue(TEXT("AxisU"), FLinearColor(1.f, 0.f, 0.f, 0.f));
		M->SetVectorParameterValue(TEXT("AxisV"), FLinearColor(0.f, 1.f, 0.f, 0.f));
		M->SetVectorParameterValue(TEXT("ShapeBox"), FLinearColor(S.WrapSize, S.WrapSize, S.ShapeHeight, 0.f));
		M->SetVectorParameterValue(TEXT("VelMin"), FLinearColor(0.f, 0.f, S.FallMin, 0.f));
		M->SetVectorParameterValue(TEXT("VelMax"), FLinearColor(0.f, 0.f, S.FallMax, 0.f));
		M->SetVectorParameterValue(TEXT("StartColor"), FLinearColor::White);
		M->SetVectorParameterValue(TEXT("ColorStart"), FLinearColor::White);
		M->SetVectorParameterValue(TEXT("ColorEnd"), FLinearColor::White);
		M->SetVectorParameterValue(TEXT("AlphaT"), FLinearColor(0.f, 0.12f, 0.82f, 1.f));
		M->SetVectorParameterValue(TEXT("AlphaA"), FLinearColor(0.f, 1.f, 1.f, 0.f));
		M->SetVectorParameterValue(TEXT("MaterialColor"), FLinearColor::White);
		M->SetVectorParameterValue(TEXT("Tint"), FLinearColor::White);
		if (RainTexture)
		{
			M->SetTextureParameterValue(TEXT("SpriteTex"), RainTexture);
		}
		C->SetMaterial(0, M);

		FRainLayer Layer;
		Layer.Component = C;
		Layer.Material = M;
		Layer.SimTime = S.SimTime;
		Layer.WrapSize = S.WrapSize;
		Layer.SpawnHeightOffset = S.SpawnHeightOffset;
		Layer.SizeMin = S.SizeMin;
		Layer.SizeMax = S.SizeMax;
		Layer.FallMin = S.FallMin;
		Layer.FallMax = S.FallMax;
		Layer.WindSlant = S.WindSlant;
		Layer.OpacityScale = S.OpacityScale;
		RainLayers.Add(MoveTemp(Layer));
	}
}

void UAshfallEffectsSubsystem::RefreshRainVisuals(float DeltaTime)
{
	const bool bReduced = FAshfallSettings::Get().bReducedMotion;
	const bool bHide = bReduced || !bEnabled;
	const float Rain = FAshfallWeatherConditions::RainStrength();

	FVector LiveWindCm = FVector::ZeroVector;
	float Visibility = 1.f;
	float WindStrength = 1.f;
	float Dust = 1.f;
	AshfallNiagara::SampleWeatherAndMpc(GetWorld(), LiveWindCm, Visibility, WindStrength, Dust);
	const FVector Viewer = ViewerLocation();

	for (FRainLayer& L : RainLayers)
	{
		UStaticMeshComponent* C = L.Component.Get();
		UMaterialInstanceDynamic* M = L.Material.Get();
		if (!C || !M)
		{
			continue;
		}
		const bool bVisible = !bHide && Rain > 0.005f;
		if (C->IsVisible() != bVisible)
		{
			C->SetVisibility(bVisible);
		}
		if (!bVisible)
		{
			continue;
		}
		L.SimTime += FMath::Max(0.f, DeltaTime);
		M->SetScalarParameterValue(TEXT("SimTime"), L.SimTime);
		M->SetScalarParameterValue(TEXT("EmissionKeep"), Rain);
		M->SetVectorParameterValue(
			TEXT("Tint"),
			FLinearColor(0.76f, 0.84f, 0.92f, FMath::Lerp(0.18f, 0.55f, Rain) * L.OpacityScale));
		const FVector WindSlantVec = FVector(LiveWindCm.X, LiveWindCm.Y, 0.0) * L.WindSlant;
		const FVector VelLo = WindSlantVec * 0.85f + FVector(0.0, 0.0, L.FallMin);
		const FVector VelHi = WindSlantVec * 1.15f + FVector(0.0, 0.0, L.FallMax);
		M->SetVectorParameterValue(TEXT("VelMin"), V(FVector(FMath::Min(VelLo.X, VelHi.X), FMath::Min(VelLo.Y, VelHi.Y), L.FallMin)));
		M->SetVectorParameterValue(TEXT("VelMax"), V(FVector(FMath::Max(VelLo.X, VelHi.X), FMath::Max(VelLo.Y, VelHi.Y), L.FallMax)));
		M->SetVectorParameterValue(TEXT("Viewer"), V(Viewer));
		M->SetVectorParameterValue(TEXT("EmitterPos"), V(FVector(0.0, 0.0, Viewer.Z + L.SpawnHeightOffset)));
		C->SetWorldLocation(Viewer);
	}
}

UNiagaraSystem* UAshfallEffectsSubsystem::SystemFor(const FLive& L) const
{
	switch (L.Role)
	{
	case AshfallNiagara::EEmitterRole::Flames:
		return FlamesSystem;
	case AshfallNiagara::EEmitterRole::Embers:
		return EmbersSystem;
	case AshfallNiagara::EEmitterRole::Smoke:
		return SmokeSystem;
	case AshfallNiagara::EEmitterRole::AmbientDust:
	case AshfallNiagara::EEmitterRole::BlowingSand:
	default:
		return DustSystem;
	}
}

void UAshfallEffectsSubsystem::Spawn(FLive& L)
{
	const FAshfallSpriteEmitter& E = L.Emitter;
	L.Slots = E.SlotCount(L.MaxScale);
	if (bUsingNiagara)
	{
		if (UNiagaraSystem* Sys = SystemFor(L))
		{
			UNiagaraComponent* NC = NewObject<UNiagaraComponent>(Holder, *FString::Printf(TEXT("NS_%s_%s"), *E.Group.Replace(TEXT(" "), TEXT("_")), *E.Name.Replace(TEXT(" "), TEXT("_"))));
			NC->SetAsset(Sys);
			NC->SetAutoDestroy(false);
			NC->SetCastShadow(false);
			NC->bReceivesDecals = false;
			NC->SetupAttachment(Holder->GetRootComponent());
			NC->SetWorldLocation(E.Position);
			NC->SetBoundsScale(E.bFollowsViewer ? 4.f : 1.5f);
			NC->SetVariableLinearColor(AshfallNiagara::ParamColor, E.StartColor * E.ColorStart);
			NC->SetVariableFloat(AshfallNiagara::ParamSize, FMath::Max(1.f, (E.SizeMin + E.SizeMax) * 0.5f));
			AshfallNiagara::ApplyLiveWeather(NC, GetWorld(), 1.f, L.Role);
			NC->RegisterComponent();
			NC->Activate(true);
			L.SimTime = E.bPrewarm || E.bFollowsViewer ? 600.f + FMath::FRand() * 60.f : 0.f;
			L.Niagara = NC;
			return;
		}
	}
	int32 MeshIndex = 0;
	while (MeshIndex < 3 && MeshSizes[MeshIndex] < L.Slots) ++MeshIndex;
	L.Slots = FMath::Min(L.Slots, MeshSizes[MeshIndex]);
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Holder, *FString::Printf(TEXT("FX_%s_%s"), *E.Group.Replace(TEXT(" "), TEXT("_")), *E.Name.Replace(TEXT(" "), TEXT("_"))));
	C->SetStaticMesh(Meshes[MeshIndex]);
	C->SetMobility(EComponentMobility::Movable);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(false);
	C->bReceivesDecals = false;
	C->SetupAttachment(Holder->GetRootComponent());
	C->SetWorldLocation(E.Position);
	// The quads sit in a 1 m cube; the material moves them up to ReachRadius away.
	C->SetBoundsScale(FMath::Max(1.f, E.bFollowsViewer ? 200.f : E.ReachRadius() / 50.f));
	C->RegisterComponent();
	UMaterialInterface* Master = E.Blend == EAshfallSpriteBlend::Additive ? AddMaster : LitMaster;
	UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Master, C);
	const float Rate = FMath::Max(L.BaseRate * L.MaxScale, .01f);
	M->SetScalarParameterValue(TEXT("SlotCount"), float(L.Slots));
	M->SetScalarParameterValue(TEXT("Rate"), Rate);
	M->SetScalarParameterValue(TEXT("LifeMin"), E.LifeMin);
	M->SetScalarParameterValue(TEXT("LifeMax"), E.LifeMax);
	M->SetScalarParameterValue(TEXT("SpeedMin"), E.SpeedMin);
	M->SetScalarParameterValue(TEXT("SpeedMax"), E.SpeedMax);
	M->SetScalarParameterValue(TEXT("SizeMin"), E.SizeMin);
	M->SetScalarParameterValue(TEXT("SizeMax"), E.SizeMax);
	M->SetScalarParameterValue(TEXT("SizeStart"), E.SizeStart);
	M->SetScalarParameterValue(TEXT("SizeEnd"), E.SizeEnd);
	M->SetScalarParameterValue(TEXT("RotRange"), E.RotationRange);
	M->SetScalarParameterValue(TEXT("Noise"), E.Noise);
	M->SetScalarParameterValue(TEXT("NoiseFreq"), E.NoiseFrequency);
	M->SetScalarParameterValue(TEXT("ShapeType"), float(static_cast<int32>(E.Shape)));
	M->SetScalarParameterValue(TEXT("ShapeRadius"), E.ShapeRadius);
	M->SetScalarParameterValue(TEXT("ShapeAngle"), E.ShapeAngle);
	M->SetScalarParameterValue(TEXT("Stretch"), E.bStretched ? 1.f : 0.f);
	M->SetScalarParameterValue(TEXT("LengthScale"), E.LengthScale);
	M->SetScalarParameterValue(TEXT("VelStretch"), E.VelocityScale);
	M->SetScalarParameterValue(TEXT("WrapSize"), E.bFollowsViewer ? float(FMath::Max(E.ShapeBox.X, E.ShapeBox.Y)) : 0.f);
	M->SetScalarParameterValue(TEXT("EmissionKeep"), 1.f / L.MaxScale);
	M->SetScalarParameterValue(TEXT("VelScale"), 1.f);
	const FGroup& G = Groups[L.Group];
	if (G.PuffSeconds > 0.f)
	{
		const float Period = G.PuffSeconds + (G.MinGap + G.MaxGap) * .5f;
		M->SetScalarParameterValue(TEXT("PuffPeriod"), Period);
		M->SetScalarParameterValue(TEXT("PuffDuty"), G.PuffSeconds / Period);
	}
	M->SetVectorParameterValue(TEXT("EmitterPos"), V(E.Position));
	M->SetVectorParameterValue(TEXT("Axis"), V(E.Axis));
	M->SetVectorParameterValue(TEXT("AxisU"), V(E.U));
	M->SetVectorParameterValue(TEXT("AxisV"), V(E.V));
	M->SetVectorParameterValue(TEXT("ShapeBox"), V(E.ShapeBox));
	M->SetVectorParameterValue(TEXT("VelMin"), V(E.VelMin));
	M->SetVectorParameterValue(TEXT("VelMax"), V(E.VelMax));
	M->SetVectorParameterValue(TEXT("StartColor"), E.StartColor);
	M->SetVectorParameterValue(TEXT("ColorStart"), E.ColorStart);
	M->SetVectorParameterValue(TEXT("ColorEnd"), E.ColorEnd);
	M->SetVectorParameterValue(TEXT("AlphaT"), V4(E.AlphaT));
	M->SetVectorParameterValue(TEXT("AlphaA"), V4(E.AlphaA));
	M->SetVectorParameterValue(TEXT("MaterialColor"), E.MaterialColor);
	M->SetVectorParameterValue(TEXT("Tint"), FLinearColor::White);
	if (!E.Texture.IsEmpty())
	{
		const FString TexName = TEXT("T_") + FPaths::GetBaseFilename(E.Texture);
		TObjectPtr<UTexture>* Found = Textures.Find(TexName);
		UTexture* Tex = Found ? Found->Get() : nullptr;
		if (!Found)
		{
			Tex = LoadAsset<UTexture>(TexName);
			Textures.Add(TexName, Tex);
		}
		if (Tex) M->SetTextureParameterValue(TEXT("SpriteTex"), Tex);
	}
	C->SetMaterial(0, M);
	// Prewarmed systems start in their steady state (Unity prewarm); others start empty.
	L.SimTime = E.bPrewarm || E.bFollowsViewer ? 600.f + FMath::FRand() * 60.f : 0.f;
	L.Component = C;
	L.Material = M;
}

float UAshfallEffectsSubsystem::LampStrength() const
{
	if (const UWorld* World = GetWorld())
	{
		TActorIterator<AAshfallDayCycle> It(const_cast<UWorld*>(World));
		if (It) return It->GetCurrentFrame().LampStrength;
	}
	return 1.f;
}

FVector UAshfallEffectsSubsystem::ViewerLocation() const
{
	const APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (PC && PC->GetPawn()) return PC->GetPawn()->GetActorLocation();
	if (PC && PC->PlayerCameraManager) return PC->PlayerCameraManager->GetCameraLocation();
	return FVector::ZeroVector;
}

ULightComponent* UAshfallEffectsSubsystem::FindLight(const FString& UnityPath, float& OutPlaced) const
{
	if (UnityPath.IsEmpty() || !GetWorld()) return nullptr;
	const FName Tag(*UnityPath);
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!It->Tags.Contains(Tag)) continue;
		if (ULightComponent* L = It->FindComponentByClass<ULightComponent>())
		{
			OutPlaced = L->Intensity;
			return L;
		}
	}
	return nullptr;
}

void UAshfallEffectsSubsystem::FindLights()
{
	bLightsFound = true;
	for (FGroup& G : Groups)
	{
		if (G.FireLightPath.IsEmpty()) continue;
		G.FireLight = FindLight(G.FireLightPath, G.FireLightPlaced);
		if (!G.FireLight.IsValid()) UE_LOG(LogAshfallEffects, Log, TEXT("Fire light not placed: %s"), *G.FireLightPath);
	}
	for (FFlicker& F : Flickers)
	{
		F.Light = FindLight(F.Path, F.Placed);
	}
	CookieMaterial = LoadAsset<UMaterialInterface>(TEXT("M_AshfallLampCookie"));
	for (const FString& Path : CookieLightPaths)
	{
		float Placed = 0.f;
		if (ULightComponent* L = FindLight(Path, Placed)) CookieLights.Add(L);
	}
	SetCookiesEnabled(bCookiesEnabled);
}

void UAshfallEffectsSubsystem::SetCookiesEnabled(bool bInEnabled)
{
	bCookiesEnabled = bInEnabled;
	for (const TWeakObjectPtr<ULightComponent>& L : CookieLights)
	{
		if (L.IsValid()) L->SetLightFunctionMaterial(bCookiesEnabled ? CookieMaterial.Get() : nullptr);
	}
}

void UAshfallEffectsSubsystem::SetEnabled(bool bInEnabled)
{
	bEnabled = bInEnabled;
}

void UAshfallEffectsSubsystem::SetSkyEnabled(bool bInEnabled)
{
	bSkyEnabled = bInEnabled;
	if (UWorld* World = GetWorld())
	{
		const bool bShowClouds = bSkyEnabled && !(FAshfallWeatherConditions::HasCloudCoverageOverride() && FAshfallWeatherConditions::CloudCoverageOverride() <= 0.005f);
		for (TActorIterator<AAshfallDayCycle> It(World); It; ++It)
		{
			if (UVolumetricCloudComponent* Clouds = It->Clouds.Get())
			{
				if (Clouds->IsVisible() != bShowClouds)
				{
					Clouds->SetVisibility(bShowClouds);
				}
			}
		}
	}
}

bool UAshfallEffectsSubsystem::IsNativeSkyActive() const
{
	const UWorld* World = GetWorld();
	if (!World)
	{
		return false;
	}
	for (TActorIterator<AAshfallDayCycle> It(const_cast<UWorld*>(World)); It; ++It)
	{
		if (const UVolumetricCloudComponent* Clouds = It->Clouds.Get())
		{
			if (Clouds->IsRegistered() && Clouds->IsVisible() && (Clouds->GetMaterial() != nullptr || !It->CloudMaterial.IsNull()))
			{
				return true;
			}
		}
	}
	return false;
}

void UAshfallEffectsSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!bLightsFound) FindLights();
	Clock += DeltaTime;
	const bool bReduced = FAshfallSettings::Get().bReducedMotion;
	const bool bHide = bReduced || !bEnabled;
	const float Lamp = LampStrength();
	const UAshfallWeatherSubsystem* Weather = UAshfallWeatherSubsystem::Get(this);
	FVector LiveWindCm = FVector::ZeroVector;
	float Visibility = 1.f;
	float WindStrength = 1.f;
	float Dust = 1.f;
	AshfallNiagara::SampleWeatherAndMpc(GetWorld(), LiveWindCm, Visibility, WindStrength, Dust);
	const float DriftSpeed = FMath::Lerp(1.f, WindStrength, .6f);
	const FVector Viewer = ViewerLocation();
	for (FLive& L : Lives)
	{
		UNiagaraComponent* NC = L.Niagara.Get();
		UStaticMeshComponent* C = L.Component.Get();
		UMaterialInstanceDynamic* M = L.Material.Get();
		if (!NC && (!C || !M)) continue;
		const FGroup& G = Groups[L.Group];
		bool bVisible = !bHide;
		float Keep = 1.f / L.MaxScale;
		float Intensity = 1.f;
		float Opacity = 1.f;
		FVector RawWind = LiveWindCm;
		FLinearColor Tint = G.DayTint + (G.NightTint - G.DayTint) * FMath::Clamp(Lamp, 0.f, 1.f);
		switch (L.Kind)
		{
		case EKind::CityDust:
		case EKind::Windborne:
			if (G.bFollowWeather && L.Role == AshfallNiagara::EEmitterRole::AmbientDust)
			{
				Keep = FMath::Clamp(Dust / L.MaxScale, 0.f, 1.f);
				Intensity = FMath::Clamp(Dust, 0.f, 2.f);
				if (M) M->SetScalarParameterValue(TEXT("VelScale"), DriftSpeed);
			}
			break;
		case EKind::BlowingSand:
		{
			const float Level = Weather ? Weather->GetSandLevel() : 0.f;
			bVisible = bVisible && Level > .01f;
			Keep = FMath::Clamp(Level, 0.f, 1.f);
			Intensity = FMath::Clamp(Level * 1.5f, 0.f, 2.f);
			if (Weather)
			{
				// Unity: velocity = wind x speed x (0.8 .. 1.25), colour = fog colour x sand tint.
				const float Speed = Weather->GetBaseWindSpeed() * Weather->GetAmplitude() * 100.f;
				const FVector Dir = FAshfallUnitySpace::DirectionToUnreal(Weather->GetWindDirection()).GetSafeNormal();
				RawWind = bReduced ? FVector::ZeroVector : Dir * Speed;
				if (M)
				{
					const FVector Lo = Dir * Speed * .8f + FVector(0, 0, -10), Hi = Dir * Speed * 1.25f + FVector(0, 0, 35);
					M->SetVectorParameterValue(TEXT("VelMin"), V(FVector(FMath::Min(Lo.X, Hi.X), FMath::Min(Lo.Y, Hi.Y), Lo.Z)));
					M->SetVectorParameterValue(TEXT("VelMax"), V(FVector(FMath::Max(Lo.X, Hi.X), FMath::Max(Lo.Y, Hi.Y), Hi.Z)));
				}
				const FLinearColor S = Weather->GetSandTint();
				Tint = FLinearColor(S.R, S.G, S.B, 1.f);
				Opacity = S.A * Level / FMath::Max(.01f, L.Emitter.StartColor.A);
			}
			break;
		}
		default:
			break;
		}
		if (G.PuffSeconds > 0.f)
		{
			const float Period = G.PuffSeconds + (G.MinGap + G.MaxGap) * .5f;
			const float Phase = Period > 0.f ? FMath::Fmod(L.SimTime, Period) : 0.f;
			Intensity *= (Phase < G.PuffSeconds) ? 1.f : 0.05f;
		}
		if (NC)
		{
			if (NC->IsVisible() != bVisible)
			{
				NC->SetVisibility(bVisible);
				if (bVisible) NC->Activate(false);
				else NC->DeactivateImmediate();
			}
			if (!bVisible) continue;
			L.SimTime += DeltaTime;
			const FVector EmitterWind = AshfallNiagara::ComputeEmitterVelocity(L.Role, RawWind);
			AshfallNiagara::ApplyWeatherParams(NC, EmitterWind, Visibility, Intensity);
			const FLinearColor BaseCol = (L.Kind == EKind::BlowingSand)
				? FLinearColor(1.f, 1.f, 1.f, 1.f)
				: (L.Emitter.StartColor * L.Emitter.ColorStart);
			float FinalAlpha = BaseCol.A * Opacity;
			if (L.Role == AshfallNiagara::EEmitterRole::AmbientDust)
			{
				FinalAlpha = FMath::Min(BaseCol.A, 0.16f) * Opacity;
			}
			else if (L.Kind == EKind::BlowingSand)
			{
				FinalAlpha *= 0.55f;
			}
			NC->SetVariableLinearColor(
				AshfallNiagara::ParamColor,
				FLinearColor(BaseCol.R * Tint.R, BaseCol.G * Tint.G, BaseCol.B * Tint.B, FinalAlpha));
			if (L.Emitter.bFollowsViewer)
			{
				NC->SetWorldLocation(Viewer + FVector(0.0, 0.0, 120.0));
			}
			continue;
		}
		if (C->IsVisible() != bVisible) C->SetVisibility(bVisible);
		if (!bVisible) continue;
		// Simulation time runs with the game (pause freezes it, as Unity's scaled time).
		L.SimTime += DeltaTime;
		M->SetScalarParameterValue(TEXT("SimTime"), L.SimTime);
		M->SetScalarParameterValue(TEXT("EmissionKeep"), Keep);
		M->SetVectorParameterValue(TEXT("Tint"), FLinearColor(Tint.R, Tint.G, Tint.B, Opacity));
		if (L.Emitter.bFollowsViewer)
		{
			M->SetVectorParameterValue(TEXT("Viewer"), V(Viewer));
			// The field is world-anchored and wrapped around the viewer; its height follows the viewer's feet.
			const FVector Anchor(L.Emitter.Position.X, L.Emitter.Position.Y, Viewer.Z - 90.f + L.Emitter.Position.Z);
			M->SetVectorParameterValue(TEXT("EmitterPos"), V(Anchor));
			C->SetWorldLocation(Viewer);
		}
	}
	RefreshRainVisuals(DeltaTime);
	if (const UWorld* World = GetWorld())
	{
		const bool bShowClouds = bSkyEnabled && !(FAshfallWeatherConditions::HasCloudCoverageOverride() && FAshfallWeatherConditions::CloudCoverageOverride() <= 0.005f);
		for (TActorIterator<AAshfallDayCycle> It(const_cast<UWorld*>(World)); It; ++It)
		{
			if (UVolumetricCloudComponent* Clouds = It->Clouds.Get())
			{
				if (Clouds->IsVisible() != bShowClouds)
				{
					Clouds->SetVisibility(bShowClouds);
				}
			}
		}
	}
	// Barrel fire: night-only flickering light (AmbientLife.fireLight).
	for (FGroup& G : Groups)
	{
		ULightComponent* Light = G.FireLight.Get();
		if (!Light) continue;
		const float Strength = FMath::Lerp(G.FireDayStrength, 1.f, FMath::Clamp(Lamp, 0.f, 1.f));
		float N = 1.f;
		if (!bReduced)
		{
			const float T = Clock * G.FlickerSpeed + G.Seed;
			N = 1.f - G.Flicker + 2.f * G.Flicker * (Perlin01(T, G.Seed) * .7f + Perlin01(T * 2.7f, G.Seed + 3.f) * .3f);
		}
		const float Unity = G.FireIntensity * Strength * N;
		Light->SetIntensity(G.FireLightPlaced * Unity / FMath::Max(.001f, G.FireUnityIntensity));
		const bool bOn = Strength > .02f;
		if (Light->IsVisible() != bOn) Light->SetVisibility(bOn);
	}
	// FireFlicker lights (cookfire, burn-zone glows): constant base under Reduced Motion.
	for (FFlicker& F : Flickers)
	{
		ULightComponent* Light = F.Light.Get();
		if (!Light) continue;
		float N = 1.f;
		if (!bReduced)
		{
			const float T = Clock * F.Speed + F.Seed;
			N = 1.f - F.Flicker + 2.f * F.Flicker * (Perlin01(T, F.Seed) * .7f + Perlin01(T * 2.7f, F.Seed + 3.f) * .3f);
		}
		Light->SetIntensity(F.Placed * N);
	}
}

void UAshfallEffectsSubsystem::AppendQaSnapshot(const TSharedRef<FJsonObject>& Root) const
{
	TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetBoolField(TEXT("enabled"), bEnabled);
	O->SetBoolField(TEXT("assetsMissing"), bAssetsMissing);
	O->SetBoolField(TEXT("niagara"), bUsingNiagara);
	O->SetBoolField(TEXT("reducedMotion"), FAshfallSettings::Get().bReducedMotion);
	int32 Visible = 0;
	int32 NiagaraCount = 0;
	TArray<TSharedPtr<FJsonValue>> Systems;
	for (const FLive& L : Lives)
	{
		const UNiagaraComponent* NC = L.Niagara.Get();
		const UStaticMeshComponent* C = L.Component.Get();
		if (NC) ++NiagaraCount;
		const bool bVis = NC ? NC->IsVisible() : (C && C->IsVisible());
		Visible += bVis ? 1 : 0;
		TSharedRef<FJsonObject> S = MakeShared<FJsonObject>();
		S->SetStringField(TEXT("group"), L.Emitter.Group);
		S->SetStringField(TEXT("name"), L.Emitter.Name);
		S->SetBoolField(TEXT("visible"), bVis);
		S->SetBoolField(TEXT("niagara"), NC != nullptr);
		S->SetNumberField(TEXT("slots"), L.Slots);
		S->SetNumberField(TEXT("simTime"), L.SimTime);
		const FVector U = FAshfallUnitySpace::PositionToUnity(L.Emitter.Position);
		S->SetArrayField(TEXT("position"), { MakeShared<FJsonValueNumber>(U.X), MakeShared<FJsonValueNumber>(U.Y), MakeShared<FJsonValueNumber>(U.Z) });
		Systems.Add(MakeShared<FJsonValueObject>(S));
	}
	O->SetNumberField(TEXT("visible"), Visible);
	O->SetNumberField(TEXT("systems"), Lives.Num());
	O->SetNumberField(TEXT("niagaraSystems"), NiagaraCount);
	int32 Lights = 0;
	float FireIntensity = 0.f;
	bool bFireOn = false;
	for (const FGroup& G : Groups)
	{
		if (const ULightComponent* L = G.FireLight.Get()) { ++Lights; FireIntensity = L->Intensity; bFireOn = L->IsVisible(); }
	}
	for (const FFlicker& F : Flickers) if (F.Light.IsValid()) ++Lights;
	O->SetNumberField(TEXT("lightsDriven"), Lights);
	O->SetBoolField(TEXT("sky"), IsNativeSkyActive());
	int32 Cookies = 0;
	for (const TWeakObjectPtr<ULightComponent>& L : CookieLights) Cookies += L.IsValid() && L->LightFunctionMaterial ? 1 : 0;
	O->SetNumberField(TEXT("cookieLights"), Cookies);
	O->SetNumberField(TEXT("cookieLightsExpected"), CookieLightPaths.Num());
	O->SetNumberField(TEXT("fireIntensity"), FireIntensity);
	O->SetBoolField(TEXT("fireOn"), bFireOn);
	O->SetNumberField(TEXT("rainStrength"), FAshfallWeatherConditions::RainStrength());
	bool bRainVisible = false;
	for (const FRainLayer& R : RainLayers)
	{
		if (const UStaticMeshComponent* C = R.Component.Get())
		{
			if (C->IsVisible())
			{
				bRainVisible = true;
				break;
			}
		}
	}
	O->SetBoolField(TEXT("rainVisible"), bRainVisible);
	O->SetArrayField(TEXT("list"), Systems);
	Root->SetObjectField(TEXT("effects"), O);
}

bool UAshfallEffectsSubsystem::HandleQaCommand(const FString& Action, const TSharedPtr<FJsonObject>& Command, const FString& Folder, FString& OutError)
{
	if (Action == TEXT("dev.effects.enable"))
	{
		// {on}: the sprite effects; {sky}: the stars-and-cirrus dome (either may be given).
		bool bOn = bEnabled, bSky = bSkyEnabled, bCookies = bCookiesEnabled;
		if (Command.IsValid())
		{
			Command->TryGetBoolField(TEXT("on"), bOn);
			Command->TryGetBoolField(TEXT("sky"), bSky);
			Command->TryGetBoolField(TEXT("cookies"), bCookies);
		}
		SetEnabled(bOn);
		SetSkyEnabled(bSky);
		if (bCookies != bCookiesEnabled) SetCookiesEnabled(bCookies);
		return true;
	}
	if (Action == TEXT("dev.effects.state"))
	{
		TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
		AppendQaSnapshot(Root);
		FString Text;
		const TSharedRef<TJsonWriter<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>> W = TJsonWriterFactory<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>::Create(&Text);
		FJsonSerializer::Serialize(Root, W);
		if (!FFileHelper::SaveStringToFile(Text, *FPaths::Combine(Folder, TEXT("effects-state.json")))) OutError = TEXT("io_error: cannot write effects-state.json");
		return true;
	}
	return false;
}
