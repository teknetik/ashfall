#include "Audio/AshfallFootstepModel.h"

#include "Algo/Reverse.h"
#include "Game/AshfallJson.h"

namespace
{
	const TCHAR* SurfaceNames[] = { TEXT("Stone"), TEXT("Sand"), TEXT("Gravel"), TEXT("Concrete"), TEXT("Metal"), TEXT("Wood") };

	TArray<uint8> Hex(const FString& S)
	{
		TArray<uint8> Out;
		Out.Reserve(S.Len() / 2);
		auto Nib = [](TCHAR C) -> int32
		{
			if (C >= '0' && C <= '9') return C - '0';
			if (C >= 'a' && C <= 'f') return C - 'a' + 10;
			if (C >= 'A' && C <= 'F') return C - 'A' + 10;
			return 0;
		};
		for (int32 I = 0; I + 1 < S.Len(); I += 2) Out.Add(uint8(Nib(S[I]) * 16 + Nib(S[I + 1])));
		return Out;
	}

	FVector4f ReadRect(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, const FVector4f& Default)
	{
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		if (!O.IsValid() || !O->TryGetArrayField(Field, A) || A->Num() < 4) return Default;
		return FVector4f((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber(), (*A)[3]->AsNumber());
	}

	FVector3f Vec3f(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, const FVector3f& Default)
	{
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		if (!O.IsValid() || !O->TryGetArrayField(Field, A) || A->Num() < 3) return Default;
		return FVector3f((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber());
	}

	FString StripSuffix(const FString& Name)
	{
		int32 Hash = INDEX_NONE;
		return Name.FindChar('#', Hash) ? Name.Left(Hash) : Name;
	}
}

FString FAshfallFootstepModel::SurfaceName(EAshfallFootSurface S)
{
	const int32 I = static_cast<int32>(S);
	return I >= 0 && I < 6 ? SurfaceNames[I] : TEXT("Stone");
}

bool FAshfallFootstepModel::ParseSurface(const FString& Name, EAshfallFootSurface& Out)
{
	for (int32 I = 0; I < 6; ++I)
	{
		if (Name.Equals(SurfaceNames[I], ESearchCase::IgnoreCase)) { Out = static_cast<EAshfallFootSurface>(I); return true; }
	}
	return false;
}

float FAshfallSurfaceBox::Outside(const FVector& P) const
{
	float Worst = 0.f;
	for (int32 R = 0; R < 3; ++R)
	{
		const float L = Inv[R].X * P.X + Inv[R].Y * P.Y + Inv[R].Z * P.Z + Inv[R].W;
		const float Over = (FMath::Abs(L - Center[R]) - Half[R]) * AxisScale[R];   // back to metres
		Worst = FMath::Max(Worst, Over);
	}
	return Worst;
}

bool FAshfallFootstepModel::LoadJson(const TSharedPtr<FJsonObject>& Root, FString& OutError)
{
	using namespace AshfallJson;
	if (!Root.IsValid()) { OutError = TEXT("no footstep data"); return false; }
	Sets.Reset();
	for (const TSharedPtr<FJsonObject>& S : GetObjectArray(Root, TEXT("sets")))
	{
		FAshfallFootstepSet Set;
		ParseSurface(GetString(S, TEXT("surface")), Set.Surface);
		Set.Walk = GetStringArray(S, TEXT("walk"));
		Set.Run = GetStringArray(S, TEXT("run"));
		Set.Land = GetStringArray(S, TEXT("land"));
		Set.Volume = GetNumber(S, TEXT("volume"), 1.0);
		Sets.Add(MoveTemp(Set));
	}
	ColliderRules.Reset();
	for (const TSharedPtr<FJsonObject>& R : GetObjectArray(Root, TEXT("colliderRules")))
	{
		FRule Rule;
		Rule.NameContains = GetString(R, TEXT("nameContains")).ToLower();
		Rule.Surface = EAshfallFootSurface::Stone;
		ParseSurface(GetString(R, TEXT("surface")), Rule.Surface);
		ColliderRules.Add(Rule);
	}
	ParseSurface(GetString(Root, TEXT("defaultSurface"), TEXT("Stone")), DefaultSurface);
	BermsGroundName = GetString(Root, TEXT("bermsGroundName"), BermsGroundName).ToLower();
	BermsRect = ReadRect(Root, TEXT("bermsRect"), BermsRect);
	BermsWidth = GetInt(Root, TEXT("bermsWidth"));
	BermsHeight = GetInt(Root, TEXT("bermsHeight"));
	BermsSurfaces = Hex(GetString(Root, TEXT("bermsSurfaces")));
	VarietyColliders = GetStringArray(Root, TEXT("varietyColliders"));
	for (FString& V : VarietyColliders) V = V.ToLower();
	VarietyRect = ReadRect(Root, TEXT("varietyRect"), VarietyRect);
	VarietyWidth = GetInt(Root, TEXT("varietyWidth"));
	VarietyHeight = GetInt(Root, TEXT("varietyHeight"));
	VarietySurfaces = Hex(GetString(Root, TEXT("varietySurfaces")));
	Boxes.Reset();
	for (const TSharedPtr<FJsonObject>& B : GetObjectArray(Root, TEXT("primitiveSurfaces")))
	{
		FAshfallSurfaceBox Box;
		Box.Surface = GetString(B, TEXT("surface"));
		const TArray<TSharedPtr<FJsonValue>>* Inv = nullptr;
		if (!B->TryGetArrayField(TEXT("inv"), Inv) || Inv->Num() < 12) continue;
		for (int32 R = 0; R < 3; ++R)
		{
			Box.Inv[R] = FVector4f((*Inv)[R * 4]->AsNumber(), (*Inv)[R * 4 + 1]->AsNumber(), (*Inv)[R * 4 + 2]->AsNumber(), (*Inv)[R * 4 + 3]->AsNumber());
		}
		Box.Center = Vec3f(B, TEXT("center"), FVector3f::ZeroVector);
		Box.Half = Vec3f(B, TEXT("half"), FVector3f(.5f));
		Box.AxisScale = Vec3f(B, TEXT("axisScale"), FVector3f::OneVector);
		Boxes.Add(Box);
	}
	ContactHeight = GetNumber(Root, TEXT("contactHeight"), ContactHeight);
	LiftHeight = GetNumber(Root, TEXT("liftHeight"), LiftHeight);
	MinInterval = GetNumber(Root, TEXT("minInterval"), MinInterval);
	MoveThreshold = GetNumber(Root, TEXT("moveThreshold"), MoveThreshold);
	WalkStepDistance = GetNumber(Root, TEXT("walkStepDistance"), WalkStepDistance);
	RunStepDistance = GetNumber(Root, TEXT("runStepDistance"), RunStepDistance);
	Volume = GetNumber(Root, TEXT("volume"), Volume);
	RunVolume = GetNumber(Root, TEXT("runVolume"), RunVolume);
	LandVolume = GetNumber(Root, TEXT("landVolume"), LandVolume);
	PitchJitter = GetNumber(Root, TEXT("pitchJitter"), PitchJitter);
	VolumeJitterDb = GetNumber(Root, TEXT("volumeJitterDb"), VolumeJitterDb);
	FirstPersonScale = GetNumber(Root, TEXT("firstPersonScale"), FirstPersonScale);
	AimingScale = GetNumber(Root, TEXT("aimingScale"), AimingScale);
	LandingAirTime = GetNumber(Root, TEXT("landingAirTime"), LandingAirTime);
	LeftFootBone = GetString(Root, TEXT("leftFootBone"), LeftFootBone);
	RightFootBone = GetString(Root, TEXT("rightFootBone"), RightFootBone);
	if (TSharedPtr<FJsonObject> Src = GetObject(Root, TEXT("source")))
	{
		SourceVolume = GetNumber(Src, TEXT("volume"), 1.0);
	}
	bLoaded = Sets.Num() > 0;
	if (!bLoaded) OutError = TEXT("footstep data has no sets");
	return bLoaded;
}

EAshfallFootSurface FAshfallFootstepModel::BermsSurface(const FVector& P) const
{
	if (BermsWidth <= 0 || BermsHeight <= 0 || BermsSurfaces.Num() != BermsWidth * BermsHeight) return EAshfallFootSurface::Sand;
	const float U = (P.X - BermsRect.X) * BermsRect.Z, V = (P.Z - BermsRect.Y) * BermsRect.W;
	const int32 X = FMath::Clamp(int32(U * BermsWidth), 0, BermsWidth - 1), Y = FMath::Clamp(int32(V * BermsHeight), 0, BermsHeight - 1);
	const uint8 S = BermsSurfaces[Y * BermsWidth + X];
	return S < 6 ? static_cast<EAshfallFootSurface>(S) : EAshfallFootSurface::Sand;
}

EAshfallFootSurface FAshfallFootstepModel::VarietySurface(const FVector& P) const
{
	if (VarietyWidth <= 0 || VarietyHeight <= 0 || VarietySurfaces.Num() != VarietyWidth * VarietyHeight) return DefaultSurface;
	const float U = (P.X - VarietyRect.X) * VarietyRect.Z, V = (P.Z - VarietyRect.Y) * VarietyRect.W;
	const int32 X = FMath::Clamp(int32(U * VarietyWidth), 0, VarietyWidth - 1), Y = FMath::Clamp(int32(V * VarietyHeight), 0, VarietyHeight - 1);
	const uint8 S = VarietySurfaces[Y * VarietyWidth + X];
	return S < 6 ? static_cast<EAshfallFootSurface>(S) : DefaultSurface;
}

EAshfallFootSurface FAshfallFootstepModel::SurfaceAt(const TArray<FString>& Names, const FVector& P) const
{
	const bool bVariety = VarietyWidth > 0 && VarietyHeight > 0 && VarietySurfaces.Num() == VarietyWidth * VarietyHeight;
	for (int32 I = 0; I < Names.Num(); ++I)
	{
		const FString N = StripSuffix(Names[I]).ToLower();
		if (!BermsGroundName.IsEmpty() && N.Contains(BermsGroundName)) return BermsSurface(P);
		if (bVariety && I + 1 < Names.Num())
		{
			const FString Key = StripSuffix(Names[I + 1]).ToLower() + TEXT("/") + N;
			if (VarietyColliders.Contains(Key)) return VarietySurface(P);
		}
		for (const FRule& R : ColliderRules)
		{
			if (!R.NameContains.IsEmpty() && N.Contains(R.NameContains)) return R.Surface;
		}
	}
	return DefaultSurface;
}

EAshfallFootSurface FAshfallFootstepModel::SurfaceAtPath(const FString& ScenePath, const FVector& P) const
{
	TArray<FString> Parts;
	ScenePath.ParseIntoArray(Parts, TEXT("/"), true);
	Algo::Reverse(Parts);
	return SurfaceAt(Parts, P);
}

EAshfallFootSurface FAshfallFootstepModel::ResolveTag(const FString& Tag, const FVector& P) const
{
	if (Tag == TEXT("berms")) return BermsSurface(P);
	if (Tag == TEXT("variety")) return VarietySurface(P);
	EAshfallFootSurface S = DefaultSurface;
	ParseSurface(Tag, S);
	return S;
}

EAshfallFootSurface FAshfallFootstepModel::SurfaceFromBoxes(const FVector& P, float Tolerance) const
{
	const FAshfallSurfaceBox* Best = nullptr;
	float BestOut = Tolerance;
	for (const FAshfallSurfaceBox& B : Boxes)
	{
		const float O = B.Outside(P);
		if (O <= BestOut) { BestOut = O; Best = &B; }
	}
	return Best ? ResolveTag(Best->Surface, P) : DefaultSurface;
}

const FAshfallFootstepSet* FAshfallFootstepModel::Find(EAshfallFootSurface S) const
{
	for (const FAshfallFootstepSet& Set : Sets)
	{
		if (Set.Surface == S) return &Set;
	}
	return nullptr;
}

const TArray<FString>* FAshfallFootstepModel::Clips(EAshfallFootSurface Surface, int32 Gait, EAshfallFootSurface& OutSurface, const FAshfallFootstepSet*& OutSet) const
{
	const FAshfallFootstepSet* Set = Find(Surface);
	const TArray<FString>* C = Set ? &Set->Gait(Gait) : nullptr;
	if (!C || C->Num() == 0)
	{
		// Fall back: land -> run, run <-> walk, then the default surface.
		if (Set && Gait == 2) C = &Set->Run;
		if ((!C || C->Num() == 0) && Set) C = Gait == 0 ? &Set->Run : &Set->Walk;
		if ((!C || C->Num() == 0) && Surface != DefaultSurface) return Clips(DefaultSurface, Gait, OutSurface, OutSet);
		if (!C || C->Num() == 0) return nullptr;
	}
	OutSurface = Surface;
	OutSet = Set;
	return C;
}

int32 FAshfallFootstepModel::PickIndex(EAshfallFootSurface Surface, int32 Gait, int32 Count, FRandomStream& Random)
{
	if (!bLastInit) { for (int32& V : LastIndex) V = -1; bLastInit = true; }
	if (Count <= 0) return -1;
	const int32 Slot = (static_cast<int32>(Surface) * 3 + Gait) % 64;
	int32 Index = Random.RandRange(0, Count - 1);
	if (Count > 1 && Index == LastIndex[Slot]) Index = (Index + 1 + Random.RandRange(0, Count - 2)) % Count;
	LastIndex[Slot] = Index;
	return Index;
}

float FAshfallFootstepModel::Level(int32 Gait, const FAshfallFootstepSet* Set, float Scale, bool bFirstPerson, bool bAiming, FRandomStream& Random) const
{
	float L = (Gait == 0 ? Volume : Gait == 1 ? RunVolume : LandVolume) * (Set ? Set->Volume : 1.f) * Scale;
	if (bFirstPerson) L *= FirstPersonScale;
	if (bAiming) L *= AimingScale;
	L *= FMath::Pow(10.f, Random.FRandRange(-VolumeJitterDb, VolumeJitterDb) / 20.f);
	return L;
}

float FAshfallFootstepModel::Pitch(FRandomStream& Random) const
{
	return 1.f + Random.FRandRange(-PitchJitter, PitchJitter);
}

// ---------------------------------------------------------------------------------------------------------- contact

bool FAshfallFootContact::Contact(const FAshfallFootstepModel& M, float Now, float Height, bool& bUp)
{
	if (Height > M.LiftHeight) { bUp = true; return false; }
	if (!bUp || Height > M.ContactHeight) return false;
	bUp = false;
	return Now - LastStep >= M.MinInterval;
}

FAshfallFootContact::EEvent FAshfallFootContact::Update(const FAshfallFootstepModel& M, float Now, float Dt, bool bGrounded, bool bPlay, float Speed, float LeftHeight, float RightHeight, bool& bOutRunning, float& OutLandScale)
{
	bOutRunning = Speed > 4.5f;
	OutLandScale = 1.f;
	if (!bGrounded)
	{
		AirTime += Dt;
		bWasGrounded = false;
		bLeftUp = bRightUp = true;
		return EEvent::None;
	}
	EEvent Event = EEvent::None;
	if (!bWasGrounded)
	{
		bWasGrounded = true;
		if (bPlay && AirTime >= M.LandingAirTime)
		{
			OutLandScale = FMath::Clamp(AirTime / .9f, 0.f, 1.f) * .4f + .6f;
			LastStep = Now;
			Event = EEvent::Land;
		}
		AirTime = 0.f;
	}
	AirTime = 0.f;
	if (Event == EEvent::Land) return Event;
	if (!bPlay || Speed < M.MoveThreshold) { Distance = 0.f; MovingTime = 0.f; return EEvent::None; }
	bool bUseCadence = LeftHeight < 0.f || RightHeight < 0.f;
	if (!bUseCadence)
	{
		const float Lo = FMath::Min(LeftHeight, RightHeight), Hi = FMath::Max(LeftHeight, RightHeight);
		FootFloor = FootFloor < 0.f ? Lo : FMath::Min(FootFloor + Dt * .05f, Lo);
		SwingTop = SwingTop < 0.f ? Hi : FMath::Max(SwingTop - Dt * .1f, Hi);
		MovingTime += Dt;
		bCadence = MovingTime > 1.f && SwingTop - FootFloor < .04f;
		bUseCadence = bCadence;
		// Unity's thresholds over the planted height: planted reads 3 cm under the contact height.
		const float Shift = (M.ContactHeight - .03f) - FootFloor;
		LeftHeight += Shift;
		RightHeight += Shift;
	}
	if (bUseCadence)
	{
		Distance += Speed * FMath::Min(Dt, .1f);
		const float Stride = bOutRunning ? M.RunStepDistance : M.WalkStepDistance;
		if (Distance >= Stride)
		{
			Distance = FMath::Fmod(Distance, Stride);
			LastStep = Now;
			return EEvent::Step;
		}
		return EEvent::None;
	}
	// Both feet are checked every frame (Unity calls Contact for each); a step from the left foot counts for the
	// right foot's minimum interval.
	const bool bLeft = Contact(M, Now, LeftHeight, bLeftUp);
	if (bLeft) LastStep = Now;
	const bool bRight = Contact(M, Now, RightHeight, bRightUp);
	if (bRight) LastStep = Now;
	return bLeft || bRight ? EEvent::Step : EEvent::None;
}
