#include "Combat/AshfallCombatData.h"

#include "Core/AshfallUnitySpace.h"
#include "Game/AshfallDataLoader.h"
#include "UI/AshfallSettings.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Materials/Material.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "UObject/StrongObjectPtr.h"

int32 FAshfallCombatSound::Played = 0;

namespace AshfallCombatDataLocal
{
	TUniquePtr<FAshfallCombatData>& Instance()
	{
		static TUniquePtr<FAshfallCombatData> Data;
		return Data;
	}

	TSharedPtr<FJsonObject> ReadFile(const FString& Name, FString& Error)
	{
		const FString Path = FPaths::Combine(FAshfallDataLoader::JsonDirectory(), TEXT("Combat"), Name);
		FString Text;
		if (!FFileHelper::LoadFileToString(Text, *Path))
		{
			Error += FString::Printf(TEXT("missing %s; "), *Path);
			return nullptr;
		}
		TSharedPtr<FJsonObject> Object;
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
		if (!FJsonSerializer::Deserialize(Reader, Object) || !Object.IsValid())
		{
			Error += FString::Printf(TEXT("unreadable %s; "), *Path);
			return nullptr;
		}
		return Object;
	}

	TSharedPtr<FJsonObject> FindById(const TSharedPtr<FJsonObject>& Root, const TCHAR* ArrayField, const FString& Id)
	{
		const TArray<TSharedPtr<FJsonValue>>* Array = nullptr;
		if (!Root.IsValid() || !Root->TryGetArrayField(ArrayField, Array)) return nullptr;
		for (const TSharedPtr<FJsonValue>& V : *Array)
		{
			const TSharedPtr<FJsonObject>* O = nullptr;
			if (V.IsValid() && V->TryGetObject(O) && O && (*O)->GetStringField(TEXT("id")) == Id) return *O;
		}
		return nullptr;
	}

	TSharedPtr<FJsonObject> Child(const TSharedPtr<FJsonObject>& Root, const TCHAR* Field, const FString& Key)
	{
		const TSharedPtr<FJsonObject> Section = FAshfallCombatData::Obj(Root, Field);
		return Section.IsValid() ? FAshfallCombatData::Obj(Section, *Key) : nullptr;
	}

	TMap<FString, TStrongObjectPtr<USoundBase>>& Sounds()
	{
		static TMap<FString, TStrongObjectPtr<USoundBase>> Map;
		return Map;
	}

	TMap<FIntPoint, TStrongObjectPtr<USoundAttenuation>>& Attenuations()
	{
		static TMap<FIntPoint, TStrongObjectPtr<USoundAttenuation>> Map;
		return Map;
	}
}

const FAshfallCombatData& FAshfallCombatData::Get()
{
	TUniquePtr<FAshfallCombatData>& Data = AshfallCombatDataLocal::Instance();
	if (!Data.IsValid()) Reload();
	return *Data;
}

void FAshfallCombatData::Reload()
{
	using namespace AshfallCombatDataLocal;
	TUniquePtr<FAshfallCombatData> Data = MakeUnique<FAshfallCombatData>();
	Data->Droids = ReadFile(TEXT("droids.json"), Data->Error);
	Data->World = ReadFile(TEXT("world.json"), Data->Error);
	Data->Visuals = ReadFile(TEXT("droid-visuals.json"), Data->Error);
	Data->Audio = ReadFile(TEXT("audio.json"), Data->Error);
	Data->Weapons = ReadFile(TEXT("weapons.json"), Data->Error);
	Instance() = MoveTemp(Data);
}

TSharedPtr<FJsonObject> FAshfallCombatData::DroidRecord(const FString& Id) const { return AshfallCombatDataLocal::FindById(Droids, TEXT("droids"), Id); }
TSharedPtr<FJsonObject> FAshfallCombatData::BoltRecord(const FString& Id) const { return AshfallCombatDataLocal::FindById(Droids, TEXT("bolts"), Id); }
TSharedPtr<FJsonObject> FAshfallCombatData::Visual(const FString& Id) const { return AshfallCombatDataLocal::Child(Visuals, TEXT("droids"), Id); }
TSharedPtr<FJsonObject> FAshfallCombatData::DroidAudio(const FString& Id) const { return AshfallCombatDataLocal::Child(Audio, TEXT("droids"), Id); }
TSharedPtr<FJsonObject> FAshfallCombatData::BoltAudio(const FString& Id) const { return AshfallCombatDataLocal::Child(Audio, TEXT("bolts"), Id); }
TSharedPtr<FJsonObject> FAshfallCombatData::PlayerAudio() const { return Obj(Audio, TEXT("player")); }

TArray<TSharedPtr<FJsonValue>> FAshfallCombatData::WorldArray(const FString& Name) const
{
	const TArray<TSharedPtr<FJsonValue>>* Array = nullptr;
	if (World.IsValid() && World->TryGetArrayField(*Name, Array)) return *Array;
	return {};
}

TSharedPtr<FJsonObject> FAshfallCombatData::PlayerCombatFields() const
{
	const TArray<TSharedPtr<FJsonValue>> A = WorldArray(TEXT("playerCombat"));
	return A.Num() > 0 && A[0].IsValid() ? Obj(A[0]->AsObject(), TEXT("fields")) : nullptr;
}

TSharedPtr<FJsonObject> FAshfallCombatData::Tutorial() const
{
	const TArray<TSharedPtr<FJsonValue>> A = WorldArray(TEXT("tutorial"));
	return A.Num() > 0 && A[0].IsValid() ? A[0]->AsObject() : nullptr;
}

float FAshfallCombatData::Num(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, float Default)
{
	double V = 0;
	if (O.IsValid() && O->TryGetNumberField(Field, V)) return float(V);
	bool B = false;
	if (O.IsValid() && O->TryGetBoolField(Field, B)) return B ? 1.f : 0.f;
	return Default;
}

int32 FAshfallCombatData::Int(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, int32 Default)
{
	return FMath::RoundToInt(Num(O, Field, float(Default)));
}

bool FAshfallCombatData::Bool(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, bool Default)
{
	return Num(O, Field, Default ? 1.f : 0.f) != 0.f;
}

FString FAshfallCombatData::Str(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, const FString& Default)
{
	FString S;
	return O.IsValid() && O->TryGetStringField(Field, S) ? S : Default;
}

TSharedPtr<FJsonObject> FAshfallCombatData::Obj(const TSharedPtr<FJsonObject>& O, const TCHAR* Field)
{
	const TSharedPtr<FJsonObject>* Child = nullptr;
	return O.IsValid() && O->TryGetObjectField(Field, Child) && Child ? *Child : nullptr;
}

namespace AshfallCombatDataLocal
{
	bool Numbers(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, TArray<double>& Out)
	{
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		if (!O.IsValid() || !O->TryGetArrayField(Field, A)) return false;
		for (const TSharedPtr<FJsonValue>& V : *A) { double D = 0; Out.Add(V.IsValid() && V->TryGetNumber(D) ? D : 0.0); }
		return true;
	}
}

FVector FAshfallCombatData::Vec3(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, const FVector& Default)
{
	TArray<double> N;
	return AshfallCombatDataLocal::Numbers(O, Field, N) && N.Num() >= 3 ? FVector(N[0], N[1], N[2]) : Default;
}

FVector2D FAshfallCombatData::Vec2(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, const FVector2D& Default)
{
	TArray<double> N;
	return AshfallCombatDataLocal::Numbers(O, Field, N) && N.Num() >= 2 ? FVector2D(N[0], N[1]) : Default;
}

FLinearColor FAshfallCombatData::Colour(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, const FLinearColor& Default)
{
	TArray<double> N;
	if (!AshfallCombatDataLocal::Numbers(O, Field, N) || N.Num() < 3) return Default;
	return FLinearColor(float(N[0]), float(N[1]), float(N[2]), N.Num() > 3 ? float(N[3]) : 1.f);
}

FQuat FAshfallCombatData::Quat(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, const FQuat& Default)
{
	TArray<double> N;
	return AshfallCombatDataLocal::Numbers(O, Field, N) && N.Num() >= 4 ? FQuat(N[0], N[1], N[2], N[3]) : Default;
}

FTransform FAshfallCombatData::UnityLocalToUnreal(const TSharedPtr<FJsonObject>& O)
{
	const FVector P = Vec3(O, TEXT("position"));
	const FQuat Q = Quat(O, TEXT("rotation"));
	const FVector S = Vec3(O, TEXT("scale"), FVector::OneVector);
	return FTransform(FAshfallUnitySpace::RotationToUnreal(Q), FAshfallUnitySpace::PositionToUnreal(P), S);
}

TArray<FString> FAshfallCombatData::Strings(const TSharedPtr<FJsonObject>& O, const TCHAR* Field)
{
	TArray<FString> Out;
	const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
	if (O.IsValid() && O->TryGetArrayField(Field, A))
	{
		for (const TSharedPtr<FJsonValue>& V : *A) { FString S; if (V.IsValid() && V->TryGetString(S) && !S.IsEmpty()) Out.Add(S); }
	}
	else
	{
		FString S;
		if (O.IsValid() && O->TryGetStringField(Field, S) && !S.IsEmpty()) Out.Add(S);
	}
	return Out;
}

float FAshfallCombatData::UnityYawOf(const FQuat& UnityRotation)
{
	const FVector F = UnityRotation.RotateVector(FVector(0, 0, 1));
	return FMath::RadiansToDegrees(FMath::Atan2(F.X, F.Z));
}

FVector FAshfallCombatData::UnityForward(float UnityYaw)
{
	const float R = FMath::DegreesToRadians(UnityYaw);
	return FVector(FMath::Sin(R), 0, FMath::Cos(R));
}

FRotator FAshfallCombatData::ActorRotationForUnityYaw(float UnityYaw)
{
	const FVector D = FAshfallUnitySpace::DirectionToUnreal(UnityForward(UnityYaw));
	return FRotator(0.0, FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)), 0.0);
}

float FAshfallCombatData::UnityYawOfActor(const FRotator& Rotation)
{
	const FVector U = FAshfallUnitySpace::DirectionToUnity(Rotation.Vector());
	return FMath::RadiansToDegrees(FMath::Atan2(U.X, U.Z));
}

// ------------------------------------------------------------------------------------------------ sound

USoundBase* FAshfallCombatSound::Load(const FString& Path)
{
	if (Path.IsEmpty()) return nullptr;
	TMap<FString, TStrongObjectPtr<USoundBase>>& Map = AshfallCombatDataLocal::Sounds();
	if (const TStrongObjectPtr<USoundBase>* Found = Map.Find(Path)) return Found->Get();
	FString ObjectPath = Path;
	if (!ObjectPath.Contains(TEXT("."))) ObjectPath = Path + TEXT(".") + FPaths::GetBaseFilename(Path);
	USoundBase* Sound = LoadObject<USoundBase>(nullptr, *ObjectPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
	Map.Add(Path, TStrongObjectPtr<USoundBase>(Sound));
	return Sound;
}

TArray<USoundBase*> FAshfallCombatSound::LoadAll(const TSharedPtr<FJsonObject>& O, const TCHAR* Field)
{
	TArray<USoundBase*> Out;
	for (const FString& P : FAshfallCombatData::Strings(O, Field)) { if (USoundBase* S = Load(P)) Out.Add(S); }
	return Out;
}

USoundAttenuation* FAshfallCombatSound::Attenuation(float MinDistanceM, float MaxDistanceM)
{
	const FIntPoint Key(FMath::RoundToInt(MinDistanceM * 10.f), FMath::RoundToInt(MaxDistanceM * 10.f));
	TMap<FIntPoint, TStrongObjectPtr<USoundAttenuation>>& Map = AshfallCombatDataLocal::Attenuations();
	if (const TStrongObjectPtr<USoundAttenuation>* Found = Map.Find(Key)) return Found->Get();
	USoundAttenuation* A = NewObject<USoundAttenuation>(GetTransientPackage());
	A->Attenuation.bAttenuate = true;
	A->Attenuation.bSpatialize = true;
	A->Attenuation.DistanceAlgorithm = EAttenuationDistanceModel::Linear;
	A->Attenuation.AttenuationShape = EAttenuationShape::Sphere;
	A->Attenuation.AttenuationShapeExtents = FVector(FMath::Max(0.f, MinDistanceM) * 100.f, 0, 0);
	A->Attenuation.FalloffDistance = FMath::Max(1.f, (MaxDistanceM - MinDistanceM) * 100.f);
	Map.Add(Key, TStrongObjectPtr<USoundAttenuation>(A));
	return A;
}

float FAshfallCombatSound::EffectsLevel()
{
	const FAshfallSettings& S = FAshfallSettings::Get();
	return S.bMuted ? 0.f : FMath::Clamp(S.Master, 0.f, 1.f) * FMath::Clamp(S.Effects, 0.f, 1.f);
}

void FAshfallCombatSound::PlayAt(const UObject* WorldContext, USoundBase* Sound, const FVector& LocationCm, float Volume, float Pitch, float MinDistanceM, float MaxDistanceM)
{
	if (!Sound || !WorldContext) return;
	const float Level = Volume * EffectsLevel();
	if (Level <= 0.001f) return;
	UGameplayStatics::PlaySoundAtLocation(WorldContext, Sound, LocationCm, Level, Pitch, 0.f, Attenuation(MinDistanceM, MaxDistanceM));
	Played++;
}

void FAshfallCombatSound::Play2D(const UObject* WorldContext, USoundBase* Sound, float Volume, float Pitch)
{
	if (!Sound || !WorldContext) return;
	const float Level = Volume * EffectsLevel();
	if (Level <= 0.001f) return;
	UGameplayStatics::PlaySound2D(WorldContext, Sound, Level, Pitch);
	Played++;
}

float FAshfallCombatSound::Length(const USoundBase* Sound)
{
	return Sound ? FMath::Max(0.f, Sound->GetDuration()) : 0.f;
}

// ------------------------------------------------------------------------------------------------ asset readiness

namespace AshfallCombatAssetsLocal
{
	TMap<FString, TStrongObjectPtr<UObject>>& Cache()
	{
		static TMap<FString, TStrongObjectPtr<UObject>> Map;
		return Map;
	}
	bool bWarm = false;

	template <typename T>
	T* LoadCached(const FString& Path)
	{
		if (Path.IsEmpty()) return nullptr;
		TMap<FString, TStrongObjectPtr<UObject>>& Map = Cache();
		if (const TStrongObjectPtr<UObject>* Found = Map.Find(Path)) return Cast<T>(Found->Get());
		const FString ObjectPath = Path.Contains(TEXT(".")) ? Path : Path + TEXT(".") + FPaths::GetBaseFilename(Path);
		T* Asset = LoadObject<T>(nullptr, *ObjectPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
		Map.Add(Path, TStrongObjectPtr<UObject>(Asset));
		return Asset;
	}
}

bool FAshfallCombatAssets::MaterialReady(const UMaterialInterface* M)
{
	if (!M) return true;
	// IsCompiling only: IsComplete stays false for permutations nothing has asked for yet (seen 2 Dec: 18 assets never "complete").
#if WITH_EDITOR
	if (M->IsCompiling()) return false;
	const UMaterial* Base = M->GetMaterial();
	if (Base && Base != M && Base->IsCompiling()) return false;
#endif
	return true;
}

bool FAshfallCombatAssets::StaticReady(const UStaticMesh* Mesh)
{
	if (!Mesh) return false;
#if WITH_EDITOR
	if (Mesh->IsCompiling()) return false;
#endif
	for (const FStaticMaterial& S : Mesh->GetStaticMaterials()) { if (!MaterialReady(S.MaterialInterface)) return false; }
	return true;
}

bool FAshfallCombatAssets::SkeletalReady(const USkeletalMesh* Mesh)
{
	if (!Mesh) return false;
#if WITH_EDITOR
	if (Mesh->IsCompiling()) return false;
#endif
	for (const FSkeletalMaterial& S : Mesh->GetMaterials()) { if (!MaterialReady(S.MaterialInterface)) return false; }
	return true;
}

UStaticMesh* FAshfallCombatAssets::Static(const FString& Path) { return AshfallCombatAssetsLocal::LoadCached<UStaticMesh>(Path); }
USkeletalMesh* FAshfallCombatAssets::Skeletal(const FString& Path) { return AshfallCombatAssetsLocal::LoadCached<USkeletalMesh>(Path); }
UMaterialInterface* FAshfallCombatAssets::Material(const FString& Path) { return AshfallCombatAssetsLocal::LoadCached<UMaterialInterface>(Path); }

bool FAshfallCombatAssets::IsWarm() { return AshfallCombatAssetsLocal::bWarm; }

void FAshfallCombatAssets::Warm()
{
	if (AshfallCombatAssetsLocal::bWarm) return;
	AshfallCombatAssetsLocal::bWarm = true;
	Static(TEXT("/Game/Ashfall/Ported/Combat/Weapons/SM_ScrapPistol"));
	Static(TEXT("/Game/Ashfall/Ported/Combat/Weapons/SM_FieldRifle"));
	Static(TEXT("/Game/Ashfall/Ported/Combat/Props/SM_RangeTargetPlate"));
	Static(TEXT("/Game/Ashfall/Ported/Combat/Props/SM_RangeTargetStand"));
	Static(TEXT("/Game/Ashfall/Ported/Combat/Props/SM_SalvageCache"));
	Static(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	Static(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	Static(TEXT("/Engine/BasicShapes/Cube.Cube"));
	Material(TEXT("/Game/Ashfall/Ported/Combat/FX/M_CombatFX_Additive"));
	Material(TEXT("/Game/Ashfall/Ported/Combat/FX/M_CombatFX_Translucent"));
	Material(TEXT("/Game/Ashfall/Ported/Combat/FX/M_CombatFX_SnareGrid"));
	const TSharedPtr<FJsonObject> Droids = FAshfallCombatData::Obj(FAshfallCombatData::Get().Visuals, TEXT("droids"));
	if (Droids.IsValid())
	{
		for (const auto& D : Droids->Values) DroidReady(FString(D.Key));
	}
}

bool FAshfallCombatAssets::DroidReady(const FString& DroidId)
{
	const TSharedPtr<FJsonObject> V = FAshfallCombatData::Get().Visual(DroidId);
	const FString Path = FAshfallCombatData::Str(FAshfallCombatData::Obj(V, TEXT("unreal")), TEXT("skeletalMesh"));
	return SkeletalReady(Skeletal(Path));
}

TArray<FString> FAshfallCombatAssets::PendingNames()
{
	TArray<FString> Out;
	for (const TPair<FString, TStrongObjectPtr<UObject>>& P : AshfallCombatAssetsLocal::Cache())
	{
		const UObject* O = P.Value.Get();
		bool bReady = true;
		if (const UStaticMesh* S = Cast<UStaticMesh>(O)) bReady = StaticReady(S);
		else if (const USkeletalMesh* K = Cast<USkeletalMesh>(O)) bReady = SkeletalReady(K);
		else if (const UMaterialInterface* M = Cast<UMaterialInterface>(O)) bReady = MaterialReady(M);
		else if (!O) Out.Add(P.Key + TEXT(" (missing)"));
		if (!bReady) Out.Add(P.Key);
	}
	return Out;
}

int32 FAshfallCombatAssets::Pending()
{
	int32 N = 0;
	for (const TPair<FString, TStrongObjectPtr<UObject>>& P : AshfallCombatAssetsLocal::Cache())
	{
		const UObject* O = P.Value.Get();
		if (const UStaticMesh* S = Cast<UStaticMesh>(O)) { if (!StaticReady(S)) ++N; }
		else if (const USkeletalMesh* K = Cast<USkeletalMesh>(O)) { if (!SkeletalReady(K)) ++N; }
		else if (const UMaterialInterface* M = Cast<UMaterialInterface>(O)) { if (!MaterialReady(M)) ++N; }
	}
	return N;
}
