#include "Interact/AshfallInteractRules.h"

#include "Game/AshfallGameTypes.h"
#include "HAL/PlatformMisc.h"
#include "Misc/Paths.h"

namespace AshfallLatticeTerminal
{
	bool CanUseTerminal(bool bAnyDroidEngaged, FString& OutBlockedReason)
	{
		if (bAnyDroidEngaged)
		{
			OutBlockedReason = CombatBlockedMessage;
			return false;
		}
		OutBlockedReason.Reset();
		return true;
	}

	EOutcome EvaluateInteraction(bool bUnlocked, bool bHasKey, bool bAnyDroidEngaged, FString& OutMessage)
	{
		if (bAnyDroidEngaged)
		{
			OutMessage = CombatBlockedMessage;
			return EOutcome::CombatBlocked;
		}
		if (!bUnlocked)
		{
			if (!bHasKey)
			{
				OutMessage = TEXT("Lattice Terminal offline. Requires Warden Relay Key.");
				return EOutcome::MissingKey;
			}
			OutMessage = TEXT("Warden Relay Key accepted. Lattice Terminal is now permanently online.");
			return EOutcome::Unlocked;
		}
		OutMessage.Reset();
		return EOutcome::Online;
	}

	FString PromptText(bool bUnlocked, bool bHasKey, bool bTravelArmed, const FString& DisplayName)
	{
		if (!bUnlocked)
		{
			return bHasKey ? TEXT("E · Bring Lattice Terminal Online (Warden Relay Key)") : TEXT("E · Lattice Terminal (Requires Warden Relay Key)");
		}
		if (bTravelArmed)
		{
			return TEXT("E · Fast Travel to Ward (Lattice Jack)");
		}
		const FString Label = DisplayName.IsEmpty() ? FString(TEXT("Lattice Terminal")) : DisplayName;
		return FString::Printf(TEXT("E · %s (Save & Fast Travel)"), *Label);
	}

	FString DestinationId(const FString& TerminalId)
	{
		return TerminalId.IsEmpty() ? FString() : FString(TerminalDestinationPrefix) + TerminalId;
	}

	FString ParseTerminalDestinationId(const FString& Destination)
	{
		if (Destination.IsEmpty() || !Destination.StartsWith(TerminalDestinationPrefix, ESearchCase::CaseSensitive))
		{
			return FString();
		}
		return Destination.Mid(FCString::Strlen(TerminalDestinationPrefix));
	}

	FString GridLabelForTerminal(const FString& TerminalId, const FString& DisplayName)
	{
		if (TerminalId.Equals(DefaultWaystationId, ESearchCase::CaseSensitive))
		{
			return WaystationGridLabel;
		}
		return FString::Printf(TEXT("Outer Berms · %s"), *(DisplayName.IsEmpty() ? TerminalId : DisplayName));
	}

	TArray<FTravelTarget> ResolveWardJackDestinations(const TArray<FAshfallTravelNode>& Catalog, const TArray<FString>& Unlocked, const TMap<FString, FString>& Names)
	{
		TArray<FTravelTarget> List;
		for (const FAshfallTravelNode& N : Catalog)
		{
			if (N.Id.IsEmpty()) continue;
			FTravelTarget T;
			T.Id = N.Id;
			T.Name = N.Name;
			T.Description = N.Description;
			List.Add(T);
		}
		TArray<FString> Ids;
		for (const FString& Id : Unlocked)
		{
			if (!Id.IsEmpty() && !Ids.ContainsByPredicate([&](const FString& X) { return X.Equals(Id, ESearchCase::CaseSensitive); })) Ids.Add(Id);
		}
		Ids.Sort([](const FString& A, const FString& B) { return A.Compare(B, ESearchCase::CaseSensitive) < 0; });
		for (const FString& Id : Ids)
		{
			const FString* Display = Names.Find(Id);
			FTravelTarget T;
			T.Id = DestinationId(Id);
			T.Name = GridLabelForTerminal(Id, Display ? *Display : FString());
			T.Description = TEXT("Field Lattice Terminal · fast travel to the Outer Berms.");
			T.bFastTravel = true;
			T.TerminalId = Id;
			List.Add(T);
		}
		return List;
	}

	FTravelTarget ResolveTerminalReturnTarget()
	{
		FTravelTarget T;
		T.Id = WardJackDestinationId;
		T.Name = TEXT("Ward · Lattice Jack");
		T.Description = TEXT("Return to Ward's north court beside the Lattice Jack.");
		T.bFastTravel = true;
		return T;
	}

	FString ResolveWakeTerminalId(const FString& LastTerminalId, const TSet<FString>& Unlocked)
	{
		if (LastTerminalId.IsEmpty()) return FString();
		for (const FString& Id : Unlocked)
		{
			if (Id.Equals(LastTerminalId, ESearchCase::CaseSensitive)) return LastTerminalId;
		}
		return FString();
	}
}

namespace AshfallPackDropRules
{
	bool Adds(const TMap<FName, int32>& Now, const TMap<FName, int32>& Projected)
	{
		for (const TPair<FName, int32>& P : Projected)
		{
			const int32* Had = Now.Find(P.Key);
			if (P.Value > (Had ? *Had : 0)) return true;
		}
		return false;
	}

	FString Refusal(bool bPlay, bool bPackWorn, bool bOutside, bool bAlive)
	{
		if (!bPlay || !bAlive) return TEXT("busy");
		if (!bPackWorn) return TEXT("You have no pack on.");
		if (!bOutside) return TEXT("Inside the walls, keep your pack on.");
		return FString();
	}
}

int32 FAshfallHomeDoorModel::Step(bool bPlayerNear, float Dt)
{
	const bool bOpen = !bLocked && bPlayerNear;
	int32 Cue = 0;
	if (bOpen != bWantOpen)
	{
		bWantOpen = bOpen;
		Cue = bOpen ? 1 : -1;
	}
	const float Span = FMath::Max(1.f, FMath::Abs(OpenYaw - ClosedYaw));
	const float Target = bOpen ? 1.f : 0.f;
	const float MaxDelta = DegreesPerSecond / Span * FMath::Max(0.f, Dt);
	// Mathf.MoveTowards
	OpenFraction = FMath::Abs(Target - OpenFraction) <= MaxDelta ? Target : OpenFraction + FMath::Sign(Target - OpenFraction) * MaxDelta;
	return Cue;
}

float FAshfallHomeDoorModel::Yaw() const
{
	const float T = FMath::Clamp(OpenFraction, 0.f, 1.f);
	const float Smooth = -2.f * T * T * T + 3.f * T * T;   // Mathf.SmoothStep(0, 1, t)
	return AshfallInteractRules::LerpAngle(ClosedYaw, OpenYaw, Smooth);
}

int32 FAshfallShutterDoorModel::Toggle()
{
	bWantOpen = !bWantOpen;
	return bWantOpen ? 1 : -1;
}

int32 FAshfallShutterDoorModel::Step(float Dt)
{
	const float Target = bWantOpen ? 1.f : 0.f;
	const float Prev = OpenFraction;
	const float MaxDelta = FMath::Max(0.f, OpenSpeed) * FMath::Max(0.f, Dt);
	OpenFraction = FMath::Abs(Target - Prev) <= MaxDelta ? Target : Prev + FMath::Sign(Target - Prev) * MaxDelta;
	if (Prev < 1.f && OpenFraction >= 1.f) return 1;
	if (Prev > 0.f && OpenFraction <= 0.f) return -1;
	return 0;
}

float FAshfallShutterDoorModel::BottomZ(float ClosedZ, float OpenZ) const
{
	const float T = FMath::Clamp(OpenFraction, 0.f, 1.f);
	const float Smooth = 3.f * T * T - 2.f * T * T * T;
	return FMath::Lerp(ClosedZ, OpenZ, Smooth);
}

FString FAshfallShutterDoorModel::PromptText(const FString& Label) const
{
	const FString UseLabel = Label.IsEmpty() ? FString(TEXT("shutter door")) : Label;
	return bWantOpen
		? FString::Printf(TEXT("E · Close %s"), *UseLabel)
		: FString::Printf(TEXT("E · Open %s"), *UseLabel);
}

namespace AshfallInteractRules
{
	bool InsideBox(const FVector& LocalChest, const FVector& Center, const FVector& Size)
	{
		const FVector L = LocalChest - Center;
		return FMath::Abs(L.X) <= Size.X * .5 && FMath::Abs(L.Y) <= Size.Y * .5 && FMath::Abs(L.Z) <= Size.Z * .5;
	}

	float HorizontalReach(float RangeMetres, float VerticalMetres)
	{
		const float R2 = RangeMetres * RangeMetres - VerticalMetres * VerticalMetres;
		return R2 > 0.f ? FMath::Sqrt(R2) : 0.f;
	}

	float LerpAngle(float A, float B, float T)
	{
		float Num = FMath::Fmod(B - A, 360.f);
		if (Num < 0.f) Num += 360.f;
		if (Num > 180.f) Num -= 360.f;
		return A + Num * FMath::Clamp(T, 0.f, 1.f);
	}
}

namespace AshfallPhotoFlight
{
	float Speed(float BaseSpeed, bool bFast, bool bSlow, float FastMultiplier, float SlowMultiplier)
	{
		return FMath::Max(0.f, BaseSpeed) * (bFast ? FastMultiplier : 1.f) * (bSlow ? SlowMultiplier : 1.f);
	}

	FVector Displacement(float YawDeg, float PitchDeg, const FVector2D& Move, float Vertical, float SpeedValue, float DeltaTime)
	{
		const float Y = FMath::DegreesToRadians(YawDeg), P = FMath::DegreesToRadians(PitchDeg);
		// Unity Quaternion.Euler(pitch, yaw, 0) * (x, 0, z): right = (cos y, 0, -sin y), forward = (sin y cos p, -sin p, cos y cos p).
		const FVector Right(FMath::Cos(Y), 0.0, -FMath::Sin(Y));
		const FVector Forward(FMath::Sin(Y) * FMath::Cos(P), -FMath::Sin(P), FMath::Cos(Y) * FMath::Cos(P));
		FVector D = Right * Move.X + Forward * Move.Y + FVector(0.0, Vertical, 0.0);
		if (D.SizeSquared() > 1.0) D = D.GetSafeNormal();   // Vector3.ClampMagnitude(d, 1)
		return D * SpeedValue * FMath::Max(0.f, DeltaTime);
	}

	FVector ClampToAnchor(const FVector& Anchor, const FVector& Desired, float MaxDistance)
	{
		const FVector Offset = Desired - Anchor;
		return Offset.Size() <= MaxDistance ? Desired : Anchor + Offset.GetSafeNormal() * FMath::Max(0.f, MaxDistance);
	}

	float WrapPitch(float EulerX)
	{
		float V = FMath::Fmod(EulerX + 180.f, 360.f);
		if (V < 0.f) V += 360.f;
		return V - 180.f;
	}
}

namespace AshfallPhotoFiles
{
	FString DefaultFolder(const FString& FolderName)
	{
		FString Home = FPlatformMisc::GetEnvironmentVariable(TEXT("HOME"));
		if (Home.IsEmpty()) Home = FPlatformProcess::UserDir();
		return FPaths::Combine(Home, TEXT("Pictures"), FolderName);
	}

	FString Stem(const FString& Folder, const FDateTime& When, int32 Supersample, TFunctionRef<bool(const FString&)> Exists)
	{
		const FString Base = FString::Printf(TEXT("Ashfall_%04d%02d%02d_%02d%02d%02d"), When.GetYear(), When.GetMonth(), When.GetDay(), When.GetHour(), When.GetMinute(), When.GetSecond());
		for (int32 N = 1; N < 1000; ++N)
		{
			const FString S = FPaths::Combine(Folder, N == 1 ? Base : FString::Printf(TEXT("%s-%d"), *Base, N));
			if (!Exists(S + TEXT(".png")) && (Supersample <= 1 || !Exists(SupersampledPath(S, Supersample)))) return S;
		}
		return FPaths::Combine(Folder, Base + TEXT("-") + FGuid::NewGuid().ToString(EGuidFormats::Digits));
	}

	FString SupersampledPath(const FString& StemValue, int32 Supersample)
	{
		return FString::Printf(TEXT("%s_%dx.png"), *StemValue, Supersample);
	}
}
