#include "Interact/AshfallInteractData.h"

#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	TSharedPtr<FJsonObject> Obj(const TSharedPtr<FJsonObject>& O, const TCHAR* Key)
	{
		const TSharedPtr<FJsonObject>* Out = nullptr;
		return O.IsValid() && O->TryGetObjectField(Key, Out) && Out ? *Out : nullptr;
	}

	FVector Vec(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, const FVector& Default = FVector::ZeroVector)
	{
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		if (!O.IsValid() || !O->TryGetArrayField(Key, A) || !A || A->Num() < 3) return Default;
		return FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber());
	}

	float Num(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, float Default)
	{
		double V = Default;
		return O.IsValid() && O->TryGetNumberField(Key, V) ? float(V) : Default;
	}

	FString Str(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, const FString& Default = FString())
	{
		FString V;
		return O.IsValid() && O->TryGetStringField(Key, V) ? V : Default;
	}

	FAshfallInteractPose Pose(const TSharedPtr<FJsonObject>& O)
	{
		FAshfallInteractPose P;
		if (!O.IsValid()) return P;
		const TArray<TSharedPtr<FJsonValue>>* R = nullptr;
		P.bValid = true;
		P.Position = Vec(O, TEXT("position"));
		if (O->TryGetArrayField(TEXT("rotation"), R) && R && R->Num() == 4)
		{
			P.Rotation = FQuat((*R)[0]->AsNumber(), (*R)[1]->AsNumber(), (*R)[2]->AsNumber(), (*R)[3]->AsNumber());
		}
		P.Yaw = Num(O, TEXT("yaw"), 0.f);
		P.Path = Str(O, TEXT("path"));
		return P;
	}

	FAshfallInteractPoint Point(const TSharedPtr<FJsonObject>& O, const TCHAR* DefaultPrompt, float DefaultRange)
	{
		FAshfallInteractPoint P;
		P.Pose = Pose(O);
		const TSharedPtr<FJsonObject> F = Obj(O, TEXT("fields"));
		P.Prompt = Str(F, TEXT("prompt"), DefaultPrompt);
		P.Range = Num(F, TEXT("range"), DefaultRange);
		return P;
	}

	FMatrix UnityMatrix(const TSharedPtr<FJsonObject>& O, const TCHAR* Key)
	{
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		FMatrix M = FMatrix::Identity;
		if (!O.IsValid() || !O->TryGetArrayField(Key, A) || !A || A->Num() != 16) return M;
		for (int32 R = 0; R < 4; ++R) for (int32 C = 0; C < 4; ++C) M.M[R][C] = (*A)[R * 4 + C]->AsNumber();
		return M;
	}
}

FVector FAshfallInteractPose::Location() const
{
	return FAshfallUnitySpace::PositionToUnreal(Position);
}

FRotator FAshfallInteractPose::FacingRotator() const
{
	return FAshfallUnitySpace::FacingRotationToUnreal(Rotation).Rotator();
}

FString FAshfallInteractData::DefaultPath()
{
	return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/Interact/interact.json"));
}

bool FAshfallInteractData::LoadFile(const FString& Path)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		Error = FString::Printf(TEXT("cannot read %s"), *Path);
		return false;
	}
	return LoadString(Text);
}

bool FAshfallInteractData::LoadString(const FString& Json)
{
	TSharedPtr<FJsonObject> Root;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root.IsValid())
	{
		Error = TEXT("interact.json is not valid JSON");
		return false;
	}
	const TSharedPtr<FJsonObject> Session = Obj(Root, TEXT("session"));
	LatticePoint = Pose(Obj(Session, TEXT("latticePoint")));
	LatticeRange = Num(Session, TEXT("latticeRange"), LatticeRange);
	InteractionRange = Num(Session, TEXT("interactionRange"), InteractionRange);

	const TSharedPtr<FJsonObject> Home = Obj(Root, TEXT("home"));
	const TArray<TSharedPtr<FJsonValue>>* Homes = nullptr;
	if (Home.IsValid() && Home->TryGetArrayField(TEXT("homes"), Homes) && Homes && Homes->Num() > 0)
	{
		const TSharedPtr<FJsonObject> H = (*Homes)[0]->AsObject();
		HomeRoot = Pose(Obj(H, TEXT("transform")));
		Locker = Point(Obj(H, TEXT("locker")), TEXT("E · Open the locker"), 1.6f);
		Bunk = Point(Obj(H, TEXT("bunk")), TEXT("E · Rest on the bunk"), 1.6f);
		LockerPoint = Pose(Obj(H, TEXT("lockerPoint")));
		WakePoint = Pose(Obj(H, TEXT("wakePoint")));
		const TSharedPtr<FJsonObject> F = Obj(H, TEXT("fields"));
		LeasePrice = int32(Num(F, TEXT("leasePrice"), float(LeasePrice)));
		LockerSlots = int32(Num(F, TEXT("lockerSlots"), float(LockerSlots)));
	}
	const TArray<TSharedPtr<FJsonValue>>* Doors = nullptr;
	if (Home.IsValid() && Home->TryGetArrayField(TEXT("doors"), Doors) && Doors && Doors->Num() > 0)
	{
		const TSharedPtr<FJsonObject> D = (*Doors)[0]->AsObject();
		Door = Pose(Obj(D, TEXT("transform")));
		Leaf = Pose(Obj(D, TEXT("leaf")));
		DoorLocked = Point(Obj(D, TEXT("lockedPrompt")), TEXT("E · Locked door"), 2.f);
		const TSharedPtr<FJsonObject> F = Obj(D, TEXT("fields"));
		ClosedYaw = Num(F, TEXT("closedYaw"), ClosedYaw);
		OpenYaw = Num(F, TEXT("openYaw"), OpenYaw);
		DegreesPerSecond = Num(F, TEXT("degreesPerSecond"), DegreesPerSecond);
		OpenDistance = Num(F, TEXT("openDistance"), OpenDistance);
		LockedNotice = Str(F, TEXT("lockedNotice"), LockedNotice);
		const TArray<TSharedPtr<FJsonValue>>* Rs = nullptr;
		if (D->TryGetArrayField(TEXT("leafRenderers"), Rs) && Rs && Rs->Num() > 0)
		{
			const TSharedPtr<FJsonObject> R = (*Rs)[0]->AsObject();
			LeafRoot = Str(R, TEXT("root"));
			LeafMesh = Str(R, TEXT("mesh"));
			LeafMatrix = UnityMatrix(R, TEXT("matrix"));
			const TArray<TSharedPtr<FJsonValue>>* Ms = nullptr;
			if (R->TryGetArrayField(TEXT("materials"), Ms) && Ms) for (const TSharedPtr<FJsonValue>& M : *Ms) LeafMaterials.Add(M->AsString());
		}
		const TArray<TSharedPtr<FJsonValue>>* Cs = nullptr;
		if (D->TryGetArrayField(TEXT("leafColliders"), Cs) && Cs && Cs->Num() > 0)
		{
			const TSharedPtr<FJsonObject> C = (*Cs)[0]->AsObject();
			LeafColliderCenter = Vec(C, TEXT("center"));
			LeafColliderSize = Vec(C, TEXT("size"));
		}
	}
	const TArray<TSharedPtr<FJsonValue>>* Zones = nullptr;
	if (Home.IsValid() && Home->TryGetArrayField(TEXT("confineZones"), Zones) && Zones && Zones->Num() > 0)
	{
		const TSharedPtr<FJsonObject> Z = (*Zones)[0]->AsObject();
		Zone = Pose(Obj(Z, TEXT("transform")));
		ZoneCenter = Vec(Z, TEXT("center"), ZoneCenter);
		ZoneSize = Vec(Z, TEXT("size"), ZoneSize);
		ChestHeight = Num(Z, TEXT("chestHeight"), ChestHeight);
	}

	const TSharedPtr<FJsonObject> Pack = Obj(Root, TEXT("packDrop"));
	PackReach = Num(Pack, TEXT("reach"), PackReach);
	PackSpeedBonus = Num(Pack, TEXT("speedBonus"), PackSpeedBonus);
	PackSteadyScale = Num(Pack, TEXT("steadyScale"), PackSteadyScale);

	const TSharedPtr<FJsonObject> Photo = Obj(Root, TEXT("photo"));
	PhotoMoveSpeed = Num(Photo, TEXT("moveSpeed"), PhotoMoveSpeed);
	PhotoFast = Num(Photo, TEXT("fastMultiplier"), PhotoFast);
	PhotoSlow = Num(Photo, TEXT("slowMultiplier"), PhotoSlow);
	PhotoMaxDistance = Num(Photo, TEXT("maxDistance"), PhotoMaxDistance);
	PhotoCollisionRadius = Num(Photo, TEXT("collisionRadius"), PhotoCollisionRadius);
	PhotoZoomStep = Num(Photo, TEXT("zoomStep"), PhotoZoomStep);
	PhotoDefaultAperture = Num(Photo, TEXT("defaultAperture"), PhotoDefaultAperture);
	PhotoSupersample = int32(Num(Photo, TEXT("supersample"), float(PhotoSupersample)));
	PhotoFolderName = Str(Photo, TEXT("folderName"), PhotoFolderName);

	const TArray<TSharedPtr<FJsonValue>>* Ts = nullptr;
	if (Root->TryGetArrayField(TEXT("terminals"), Ts) && Ts)
	{
		for (const TSharedPtr<FJsonValue>& V : *Ts)
		{
			const TSharedPtr<FJsonObject> T = V->AsObject();
			FAshfallInteractTerminal Out;
			Out.Pose = Pose(Obj(T, TEXT("transform")));
			Out.Pose.Path = Str(T, TEXT("path"));
			Out.Wake = Pose(Obj(T, TEXT("wakePoint")));
			const TSharedPtr<FJsonObject> F = Obj(T, TEXT("fields"));
			Out.TerminalId = Str(F, TEXT("terminalId"), TEXT("berms_mid"));
			Out.DisplayName = Str(F, TEXT("displayName"), TEXT("Waystation Lattice Relay"));
			Out.RequiredKeyId = Str(F, TEXT("requiredKeyId"), TEXT("berms_relay_key"));
			Out.bConsumeKeyOnUnlock = Num(F, TEXT("consumeKeyOnUnlock"), 0.f) != 0.f;
			Terminals.Add(Out);
		}
	}
	const TArray<TSharedPtr<FJsonValue>>* Ss = nullptr;
	if (Root->TryGetArrayField(TEXT("stations"), Ss) && Ss)
	{
		for (const TSharedPtr<FJsonValue>& V : *Ss)
		{
			const TSharedPtr<FJsonObject> S = V->AsObject();
			FAshfallInteractStation Out;
			Out.Path = Str(S, TEXT("path"));
			Out.StationId = Str(S, TEXT("stationId"));
			Out.Title = Str(S, TEXT("title"));
			Out.Subtitle = Str(S, TEXT("subtitle"));
			bool bActive = true;
			S->TryGetBoolField(TEXT("active"), bActive);
			Out.bActive = bActive;
			Out.Pose = Pose(Obj(S, TEXT("transform")));
			Stations.Add(Out);
		}
	}
	bLoaded = LatticePoint.bValid || HomeRoot.bValid;
	if (!bLoaded) Error = TEXT("interact.json has neither the Lattice point nor the home");
	return bLoaded;
}

const FAshfallInteractData& FAshfallInteractData::Get()
{
	static FAshfallInteractData Data;
	static bool bTried = false;
	if (!bTried)
	{
		bTried = true;
		Data.LoadFile(DefaultPath());
	}
	return Data;
}
