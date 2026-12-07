#include "Interact/AshfallInteractData.h"

#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Game/AshfallJson.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	FAshfallInteractPose Pose(const TSharedPtr<FJsonObject>& O)
	{
		FAshfallInteractPose P;
		if (!O.IsValid()) return P;
		const TArray<TSharedPtr<FJsonValue>>* R = nullptr;
		P.bValid = true;
		P.Position = AshfallJson::GetVector3(O, TEXT("position"));
		if (O->TryGetArrayField(TEXT("rotation"), R) && R && R->Num() == 4)
		{
			P.Rotation = FQuat((*R)[0]->AsNumber(), (*R)[1]->AsNumber(), (*R)[2]->AsNumber(), (*R)[3]->AsNumber());
		}
		P.Yaw = AshfallJson::GetFloat(O, TEXT("yaw"), 0.f);
		P.Path = AshfallJson::GetString(O, TEXT("path"));
		return P;
	}

	FAshfallInteractPoint Point(const TSharedPtr<FJsonObject>& O, const TCHAR* DefaultPrompt, float DefaultRange)
	{
		FAshfallInteractPoint P;
		P.Pose = Pose(O);
		const TSharedPtr<FJsonObject> F = AshfallJson::GetObject(O, TEXT("fields"));
		P.Prompt = AshfallJson::GetString(F, TEXT("prompt"), DefaultPrompt);
		P.Range = AshfallJson::GetFloat(F, TEXT("range"), DefaultRange);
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
	const TSharedPtr<FJsonObject> Session = AshfallJson::GetObject(Root, TEXT("session"));
	LatticePoint = Pose(AshfallJson::GetObject(Session, TEXT("latticePoint")));
	LatticeRange = AshfallJson::GetFloat(Session, TEXT("latticeRange"), LatticeRange);
	InteractionRange = AshfallJson::GetFloat(Session, TEXT("interactionRange"), InteractionRange);

	const TSharedPtr<FJsonObject> Home = AshfallJson::GetObject(Root, TEXT("home"));
	const TArray<TSharedPtr<FJsonValue>>* Homes = nullptr;
	if (Home.IsValid() && Home->TryGetArrayField(TEXT("homes"), Homes) && Homes && Homes->Num() > 0)
	{
		const TSharedPtr<FJsonObject> H = (*Homes)[0]->AsObject();
		HomeRoot = Pose(AshfallJson::GetObject(H, TEXT("transform")));
		Locker = Point(AshfallJson::GetObject(H, TEXT("locker")), TEXT("E · Open the locker"), 1.6f);
		Bunk = Point(AshfallJson::GetObject(H, TEXT("bunk")), TEXT("E · Rest on the bunk"), 1.6f);
		LockerPoint = Pose(AshfallJson::GetObject(H, TEXT("lockerPoint")));
		WakePoint = Pose(AshfallJson::GetObject(H, TEXT("wakePoint")));
		const TSharedPtr<FJsonObject> F = AshfallJson::GetObject(H, TEXT("fields"));
		LeasePrice = int32(AshfallJson::GetFloat(F, TEXT("leasePrice"), float(LeasePrice)));
		LockerSlots = int32(AshfallJson::GetFloat(F, TEXT("lockerSlots"), float(LockerSlots)));
	}
	const TArray<TSharedPtr<FJsonValue>>* Doors = nullptr;
	if (Home.IsValid() && Home->TryGetArrayField(TEXT("doors"), Doors) && Doors && Doors->Num() > 0)
	{
		const TSharedPtr<FJsonObject> D = (*Doors)[0]->AsObject();
		Door = Pose(AshfallJson::GetObject(D, TEXT("transform")));
		Leaf = Pose(AshfallJson::GetObject(D, TEXT("leaf")));
		DoorLocked = Point(AshfallJson::GetObject(D, TEXT("lockedPrompt")), TEXT("E · Locked door"), 2.f);
		const TSharedPtr<FJsonObject> F = AshfallJson::GetObject(D, TEXT("fields"));
		ClosedYaw = AshfallJson::GetFloat(F, TEXT("closedYaw"), ClosedYaw);
		OpenYaw = AshfallJson::GetFloat(F, TEXT("openYaw"), OpenYaw);
		DegreesPerSecond = AshfallJson::GetFloat(F, TEXT("degreesPerSecond"), DegreesPerSecond);
		OpenDistance = AshfallJson::GetFloat(F, TEXT("openDistance"), OpenDistance);
		LockedNotice = AshfallJson::GetString(F, TEXT("lockedNotice"), LockedNotice);
		const TArray<TSharedPtr<FJsonValue>>* Rs = nullptr;
		if (D->TryGetArrayField(TEXT("leafRenderers"), Rs) && Rs && Rs->Num() > 0)
		{
			const TSharedPtr<FJsonObject> R = (*Rs)[0]->AsObject();
			LeafRoot = AshfallJson::GetString(R, TEXT("root"));
			LeafMesh = AshfallJson::GetString(R, TEXT("mesh"));
			LeafMatrix = UnityMatrix(R, TEXT("matrix"));
			const TArray<TSharedPtr<FJsonValue>>* Ms = nullptr;
			if (R->TryGetArrayField(TEXT("materials"), Ms) && Ms) for (const TSharedPtr<FJsonValue>& M : *Ms) LeafMaterials.Add(M->AsString());
		}
		const TArray<TSharedPtr<FJsonValue>>* Cs = nullptr;
		if (D->TryGetArrayField(TEXT("leafColliders"), Cs) && Cs && Cs->Num() > 0)
		{
			const TSharedPtr<FJsonObject> C = (*Cs)[0]->AsObject();
			LeafColliderCenter = AshfallJson::GetVector3(C, TEXT("center"));
			LeafColliderSize = AshfallJson::GetVector3(C, TEXT("size"));
		}
	}
	const TArray<TSharedPtr<FJsonValue>>* Zones = nullptr;
	if (Home.IsValid() && Home->TryGetArrayField(TEXT("confineZones"), Zones) && Zones && Zones->Num() > 0)
	{
		const TSharedPtr<FJsonObject> Z = (*Zones)[0]->AsObject();
		Zone = Pose(AshfallJson::GetObject(Z, TEXT("transform")));
		ZoneCenter = AshfallJson::GetVector3(Z, TEXT("center"), ZoneCenter);
		ZoneSize = AshfallJson::GetVector3(Z, TEXT("size"), ZoneSize);
		ChestHeight = AshfallJson::GetFloat(Z, TEXT("chestHeight"), ChestHeight);
	}

	const TSharedPtr<FJsonObject> Pack = AshfallJson::GetObject(Root, TEXT("packDrop"));
	PackReach = AshfallJson::GetFloat(Pack, TEXT("reach"), PackReach);
	PackSpeedBonus = AshfallJson::GetFloat(Pack, TEXT("speedBonus"), PackSpeedBonus);
	PackSteadyScale = AshfallJson::GetFloat(Pack, TEXT("steadyScale"), PackSteadyScale);

	const TSharedPtr<FJsonObject> Photo = AshfallJson::GetObject(Root, TEXT("photo"));
	PhotoMoveSpeed = AshfallJson::GetFloat(Photo, TEXT("moveSpeed"), PhotoMoveSpeed);
	PhotoFast = AshfallJson::GetFloat(Photo, TEXT("fastMultiplier"), PhotoFast);
	PhotoSlow = AshfallJson::GetFloat(Photo, TEXT("slowMultiplier"), PhotoSlow);
	PhotoMaxDistance = AshfallJson::GetFloat(Photo, TEXT("maxDistance"), PhotoMaxDistance);
	PhotoCollisionRadius = AshfallJson::GetFloat(Photo, TEXT("collisionRadius"), PhotoCollisionRadius);
	PhotoZoomStep = AshfallJson::GetFloat(Photo, TEXT("zoomStep"), PhotoZoomStep);
	PhotoDefaultAperture = AshfallJson::GetFloat(Photo, TEXT("defaultAperture"), PhotoDefaultAperture);
	PhotoSupersample = int32(AshfallJson::GetFloat(Photo, TEXT("supersample"), float(PhotoSupersample)));
	PhotoFolderName = AshfallJson::GetString(Photo, TEXT("folderName"), PhotoFolderName);

	const TArray<TSharedPtr<FJsonValue>>* Ts = nullptr;
	if (Root->TryGetArrayField(TEXT("terminals"), Ts) && Ts)
	{
		for (const TSharedPtr<FJsonValue>& V : *Ts)
		{
			const TSharedPtr<FJsonObject> T = V->AsObject();
			FAshfallInteractTerminal Out;
			Out.Pose = Pose(AshfallJson::GetObject(T, TEXT("transform")));
			Out.Pose.Path = AshfallJson::GetString(T, TEXT("path"));
			Out.Wake = Pose(AshfallJson::GetObject(T, TEXT("wakePoint")));
			const TSharedPtr<FJsonObject> F = AshfallJson::GetObject(T, TEXT("fields"));
			Out.TerminalId = AshfallJson::GetString(F, TEXT("terminalId"), TEXT("berms_mid"));
			Out.DisplayName = AshfallJson::GetString(F, TEXT("displayName"), TEXT("Waystation Lattice Relay"));
			Out.RequiredKeyId = AshfallJson::GetString(F, TEXT("requiredKeyId"), TEXT("berms_relay_key"));
			Out.bConsumeKeyOnUnlock = AshfallJson::GetFloat(F, TEXT("consumeKeyOnUnlock"), 0.f) != 0.f;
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
			Out.Path = AshfallJson::GetString(S, TEXT("path"));
			Out.StationId = AshfallJson::GetString(S, TEXT("stationId"));
			Out.Title = AshfallJson::GetString(S, TEXT("title"));
			Out.Subtitle = AshfallJson::GetString(S, TEXT("subtitle"));
			bool bActive = true;
			S->TryGetBoolField(TEXT("active"), bActive);
			Out.bActive = bActive;
			Out.Pose = Pose(AshfallJson::GetObject(S, TEXT("transform")));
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
