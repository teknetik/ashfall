#include "Effects/AshfallEffectsSubsystem.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/LightComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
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
	for (int32 N : MeshSizes)
	{
		Meshes.Add(LoadAsset<UStaticMesh>(FString::Printf(TEXT("SM_SpriteCloud_%d"), N)));
	}
	LitMaster = LoadAsset<UMaterialInterface>(TEXT("M_AshfallSpriteLit"));
	AddMaster = LoadAsset<UMaterialInterface>(TEXT("M_AshfallSpriteAdd"));
	bAssetsMissing = !LitMaster || !AddMaster || Meshes.Contains(nullptr);
	if (bAssetsMissing)
	{
		UE_LOG(LogAshfallEffects, Warning, TEXT("Sprite assets missing under %s (run the importer step `atmosphere`); effects are off."), AssetFolder);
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
	UStaticMesh* Dome = LoadAsset<UStaticMesh>(TEXT("SM_SkyDome"));
	UMaterialInterface* SkyMaster = LoadAsset<UMaterialInterface>(TEXT("M_AshfallSkyLayers"));
	if (Dome && SkyMaster && Holder)
	{
		SkyDome = NewObject<UStaticMeshComponent>(Holder, TEXT("FX_SkyLayers"));
		SkyDome->SetStaticMesh(Dome);
		SkyDome->SetMobility(EComponentMobility::Movable);
		SkyDome->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		SkyDome->SetCastShadow(false);
		SkyDome->bReceivesDecals = false;
		SkyDome->SetTranslucentSortPriority(-1000);
		SkyDome->SetupAttachment(Holder->GetRootComponent());
		// 8 km radius: beyond the height fog's 2 km cut-off, inside the infinite far plane.
		SkyDome->SetWorldScale3D(FVector(8000.0));
		SkyDome->RegisterComponent();
		SkyMaterial = UMaterialInstanceDynamic::Create(SkyMaster, SkyDome);
		SkyDome->SetMaterial(0, SkyMaterial);
	}
}

void UAshfallEffectsSubsystem::Spawn(FLive& L)
{
	const FAshfallSpriteEmitter& E = L.Emitter;
	L.Slots = E.SlotCount(L.MaxScale);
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

void UAshfallEffectsSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!bLightsFound) FindLights();
	Clock += DeltaTime;
	const bool bReduced = FAshfallSettings::Get().bReducedMotion;
	const bool bHide = bReduced || !bEnabled;
	const float Lamp = LampStrength();
	const UAshfallWeatherSubsystem* Weather = UAshfallWeatherSubsystem::Get(this);
	const float Dust = FAshfallWeatherConditions::DustEmission();
	const float DriftSpeed = FMath::Lerp(1.f, FAshfallWeatherConditions::WindStrength(), .6f);
	const FVector Viewer = ViewerLocation();
	for (FLive& L : Lives)
	{
		UStaticMeshComponent* C = L.Component.Get();
		UMaterialInstanceDynamic* M = L.Material.Get();
		if (!C || !M) continue;
		const FGroup& G = Groups[L.Group];
		bool bVisible = !bHide;
		float Keep = 1.f / L.MaxScale;
		float Opacity = 1.f;
		FLinearColor Tint = G.DayTint + (G.NightTint - G.DayTint) * FMath::Clamp(Lamp, 0.f, 1.f);
		switch (L.Kind)
		{
		case EKind::CityDust:
		case EKind::Windborne:
			if (G.bFollowWeather)
			{
				Keep = FMath::Clamp(Dust / L.MaxScale, 0.f, 1.f);
				M->SetScalarParameterValue(TEXT("VelScale"), DriftSpeed);
			}
			break;
		case EKind::BlowingSand:
		{
			const float Level = Weather ? Weather->GetSandLevel() : 0.f;
			bVisible = bVisible && Level > .01f;
			Keep = FMath::Clamp(Level, 0.f, 1.f);
			if (Weather)
			{
				// Unity: velocity = wind x speed x (0.8 .. 1.25), colour = fog colour x sand tint.
				const float Speed = Weather->GetBaseWindSpeed() * Weather->GetAmplitude() * 100.f;
				const FVector Dir = FAshfallUnitySpace::DirectionToUnreal(Weather->GetWindDirection()).GetSafeNormal();
				const FVector Lo = Dir * Speed * .8f + FVector(0, 0, -10), Hi = Dir * Speed * 1.25f + FVector(0, 0, 35);
				M->SetVectorParameterValue(TEXT("VelMin"), V(FVector(FMath::Min(Lo.X, Hi.X), FMath::Min(Lo.Y, Hi.Y), Lo.Z)));
				M->SetVectorParameterValue(TEXT("VelMax"), V(FVector(FMath::Max(Lo.X, Hi.X), FMath::Max(Lo.Y, Hi.Y), Hi.Z)));
				const FLinearColor S = Weather->GetSandTint();
				Tint = FLinearColor(S.R, S.G, S.B, 1.f);
				Opacity = S.A * Level / FMath::Max(.01f, L.Emitter.StartColor.A);
			}
			break;
		}
		default:
			break;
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
	if (SkyDome)
	{
		const bool bSkyOn = bSkyEnabled;
		if (SkyDome->IsVisible() != bSkyOn) SkyDome->SetVisibility(bSkyOn);
		if (bSkyOn)
		{
			const APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
			if (PC && PC->PlayerCameraManager) SkyDome->SetWorldLocation(PC->PlayerCameraManager->GetCameraLocation());
			// Twinkle and cirrus drift run on the wind clock (Unity _AthenAtmosphereTime), frozen by Reduced Motion.
			if (!bReduced) SkyTime += DeltaTime * FAshfallWeatherConditions::WindRate();
			if (SkyMaterial) SkyMaterial->SetScalarParameterValue(TEXT("SkyTime"), SkyTime);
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
	O->SetBoolField(TEXT("reducedMotion"), FAshfallSettings::Get().bReducedMotion);
	int32 Visible = 0;
	TArray<TSharedPtr<FJsonValue>> Systems;
	for (const FLive& L : Lives)
	{
		const UStaticMeshComponent* C = L.Component.Get();
		const bool bVis = C && C->IsVisible();
		Visible += bVis ? 1 : 0;
		TSharedRef<FJsonObject> S = MakeShared<FJsonObject>();
		S->SetStringField(TEXT("group"), L.Emitter.Group);
		S->SetStringField(TEXT("name"), L.Emitter.Name);
		S->SetBoolField(TEXT("visible"), bVis);
		S->SetNumberField(TEXT("slots"), L.Slots);
		S->SetNumberField(TEXT("simTime"), L.SimTime);
		const FVector U = FAshfallUnitySpace::PositionToUnity(L.Emitter.Position);
		S->SetArrayField(TEXT("position"), { MakeShared<FJsonValueNumber>(U.X), MakeShared<FJsonValueNumber>(U.Y), MakeShared<FJsonValueNumber>(U.Z) });
		Systems.Add(MakeShared<FJsonValueObject>(S));
	}
	O->SetNumberField(TEXT("visible"), Visible);
	O->SetNumberField(TEXT("systems"), Lives.Num());
	int32 Lights = 0;
	float FireIntensity = 0.f;
	bool bFireOn = false;
	for (const FGroup& G : Groups)
	{
		if (const ULightComponent* L = G.FireLight.Get()) { ++Lights; FireIntensity = L->Intensity; bFireOn = L->IsVisible(); }
	}
	for (const FFlicker& F : Flickers) if (F.Light.IsValid()) ++Lights;
	O->SetNumberField(TEXT("lightsDriven"), Lights);
	O->SetBoolField(TEXT("sky"), SkyDome && SkyDome->IsVisible());
	int32 Cookies = 0;
	for (const TWeakObjectPtr<ULightComponent>& L : CookieLights) Cookies += L.IsValid() && L->LightFunctionMaterial ? 1 : 0;
	O->SetNumberField(TEXT("cookieLights"), Cookies);
	O->SetNumberField(TEXT("cookieLightsExpected"), CookieLightPaths.Num());
	O->SetNumberField(TEXT("fireIntensity"), FireIntensity);
	O->SetBoolField(TEXT("fireOn"), bFireOn);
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
