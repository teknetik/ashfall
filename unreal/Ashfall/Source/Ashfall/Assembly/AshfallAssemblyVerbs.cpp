#include "Assembly/AshfallAssemblyVerbs.h"

#include "Game/AshfallJson.h"

bool FAshfallVerbSettings::LoadFile(const FString& Path, FString& OutError)
{
	TSharedPtr<FJsonObject> O;
	if (!AshfallJson::LoadObjectFile(Path, O, OutError)) return false;
	auto N = [&](const TCHAR* F, float& V) { V = (float)AshfallJson::GetNumber(O, F, V); };
	N(TEXT("keyTurnsPerSecond"), KeyTurnsPerSecond); N(TEXT("circleMinRadiusMm"), CircleMinRadiusMm); N(TEXT("camOutSpeed"), CamOutSpeed);
	N(TEXT("stopSettleSeconds"), StopSettleSeconds); N(TEXT("pointTolMm"), PointTolMm); N(TEXT("pathTolMm"), PathTolMm); N(TEXT("pathKeyPace"), PathKeyPace);
	N(TEXT("wipeRadiusMm"), WipeRadiusMm); N(TEXT("wipeDone"), WipeDone); N(TEXT("wipeFull"), WipeFull); N(TEXT("flickSpeed"), FlickSpeed);
	N(TEXT("flickWindow"), FlickWindow); N(TEXT("flickHoldSeconds"), FlickHoldSeconds); N(TEXT("sustainVoidSeconds"), SustainVoidSeconds);
	FlickReversals = AshfallJson::GetInt(O, TEXT("flickReversals"), FlickReversals);
	return true;
}

TUniquePtr<FAshfallAssemblyVerb> FAshfallAssemblyVerb::Create(const FAshfallAssemblyActionDef& Action, const FAshfallVerbSettings& Settings)
{
	TUniquePtr<FAshfallAssemblyVerb> V;
	switch (Action.Verb)
	{
	case EAshfallAssemblyVerb::Turn: V = MakeUnique<FAshfallTurnVerb>(); break;
	case EAshfallAssemblyVerb::Window: V = MakeUnique<FAshfallWindowVerb>(); break;
	case EAshfallAssemblyVerb::Wipe: V = MakeUnique<FAshfallWipeVerb>(); break;
	case EAshfallAssemblyVerb::Path: V = MakeUnique<FAshfallPathVerb>(); break;
	case EAshfallAssemblyVerb::Point: V = MakeUnique<FAshfallPointVerb>(); break;
	case EAshfallAssemblyVerb::Flick: V = MakeUnique<FAshfallFlickVerb>(); break;
	default: return nullptr;  // Seat is the actor's carry
	}
	V->ActionDef = &Action;
	V->S = Settings;
	return V;
}

FString FAshfallAssemblyVerb::FaultWhen(const TCHAR* When) const
{
	for (const FAshfallAssemblyFaultDef& F : ActionDef->Faults) if (F.When == When) return F.Kind;
	return FString();
}

float FAshfallAssemblyVerb::SeatPrecision(float ErrorMm, float TolMm, float ErrorDeg, float TolDeg)
{
	const float A = TolMm > 0 ? FMath::Clamp(ErrorMm / TolMm, 0.f, 1.f) : 0.f;
	const float B = TolDeg > 0 ? FMath::Clamp(ErrorDeg / TolDeg, 0.f, 1.f) : 0.f;
	return 1.f - .5f * FMath::Max(A, B);
}

// ---------------------------------------------------------------------------------------------------------------- turn
float FAshfallTurnVerb::NeedTurns() const { return FMath::Max(.05f, FMath::Abs(Action().Turns)); }

FAshfallVerbStatus FAshfallTurnVerb::Tick(float Dt, const FAshfallVerbFrame& F)
{
	FAshfallVerbStatus St;
	const FAshfallAssemblyActionDef& A = Action();
	// +1 drives in (clockwise as seen), -1 backs out; a reveal turns either way
	const float Sign = A.Turns < 0 ? -1.f : 1.f;
	float Delta = 0;  // input turns this frame, signed: + clockwise on the screen
	if (F.KeyTurn != 0) Delta = F.KeyTurn * S.KeyTurnsPerSecond * Dt;
	else if (F.bPrimaryHeld)
	{
		const FVector2D R = F.Pointer - F.Work;
		const float MinPx = S.CircleMinRadiusMm * .001f * F.PixelsPerMetre;
		if (R.Size() >= MinPx)
		{
			// screen y is down, so atan2(y, x) grows clockwise as seen
			const float Angle = FMath::Atan2(R.Y, R.X);
			if (bHaveAngle) Delta = FMath::FindDeltaAngleRadians(LastAngle, Angle) / (2 * PI);
			LastAngle = Angle;
			bHaveAngle = true;
		}
	}
	else bHaveAngle = false;
	const float Useful = A.Mode == TEXT("reveal") ? FMath::Abs(Delta) : FMath::Max(0.f, Delta * Sign);
	// driven too fast: the bit cams out, the wire snaps
	if (Dt > 0 && Useful / Dt > S.CamOutSpeed && A.Mode != TEXT("reveal"))
	{
		const FString Fast = FaultWhen(TEXT("fast"));
		if (!Fast.IsEmpty()) { St.Fault = Fast; bHaveAngle = false; return St; }
	}
	Turned += Useful * (A.Gain > 0 ? A.Gain : 1.f);
	const float Need = NeedTurns();
	St.Progress = FMath::Clamp(Turned / Need, 0.f, 1.f);
	if (A.Mode == TEXT("stop"))
	{
		// snug inside the band and let go: done; past it: overtight
		const float Over = Turned - Need;
		if (Over > A.Hi && A.Hi > 0)
		{
			const FString Tight = FaultWhen(TEXT(""));
			St.Fault = A.Fault(TEXT("overtight")) ? FString(TEXT("overtight")) : Tight;
			Turned = Need;
			return St;
		}
		if (Turned >= Need && !F.bPrimaryHeld && F.KeyTurn == 0)
		{
			Settle += Dt;
			if (Settle >= S.StopSettleSeconds || F.bPrimaryUp) { St.bDone = true; St.Precision = 1.f - .4f * (A.Hi > 0 ? FMath::Clamp(Over / A.Hi, 0.f, 1.f) : 0.f); }
		}
		else Settle = 0;
		return St;
	}
	if (Turned >= Need) { St.bDone = true; St.Precision = 1.f; }
	return St;
}

// -------------------------------------------------------------------------------------------------------------- window
FAshfallVerbStatus FAshfallWindowVerb::Tick(float Dt, const FAshfallVerbFrame& F)
{
	FAshfallVerbStatus St;
	const FAshfallAssemblyActionDef& A = Action();
	const bool bHeld = F.bPrimaryHeld || F.bKeyHold;
	const float Lo = A.Lo, Hi = A.Hi > A.Lo ? A.Hi : 1.f;
	auto In = [&](float V) { return V >= Lo && V <= Hi; };
	auto Score = [&](float V) { const float Mid = (Lo + Hi) * .5f, Half = FMath::Max(.001f, (Hi - Lo) * .5f); return 1.f - .4f * FMath::Clamp(FMath::Abs(V - Mid) / Half, 0.f, 1.f); };
	if (A.Mode == TEXT("sustain"))
	{
		// bring it up into the band and hold it there for `seconds`; held too long out of it, the work spoils
		ValueNow = FMath::Clamp(ValueNow + (bHeld ? A.Rate : -A.Rate) * Dt, 0.f, 1.f);
		if (In(ValueNow)) { Sustained += Dt; Void = 0; } else if (Sustained > 0) Void += Dt;
		if (Void > S.SustainVoidSeconds) { Void = 0; Sustained = 0; St.Fault = FaultWhen(TEXT("under")).IsEmpty() ? A.Faults.Num() ? A.Faults[0].Kind : FString() : FaultWhen(TEXT("under")); }
		St.Value = ValueNow;
		St.Progress = FMath::Clamp(Sustained / FMath::Max(.1f, A.Seconds), 0.f, 1.f);
		if (Sustained >= FMath::Max(.1f, A.Seconds)) { St.bDone = true; St.Precision = 1.f; }
		return St;
	}
	if (bMustRelease) { if (!bHeld) { bMustRelease = false; ValueNow = 0; } St.Value = ValueNow; return St; }
	if (bHeld)
	{
		ValueNow = FMath::Min(1.f, ValueNow + A.Rate * Dt);
		if (ValueNow >= 1.f && Hi < 1.f) { bMustRelease = true; St.Fault = FaultWhen(TEXT("over")); }
	}
	else if (ValueNow > 0)
	{
		// let go: inside the band counts, short of it is the action's "under" fault (a cold joint), past it nothing
		if (In(ValueNow)) { Precisions.Add(Score(ValueNow)); DoneCount++; }
		else if (ValueNow < Lo) St.Fault = FaultWhen(TEXT("under"));
		ValueNow = 0;
	}
	St.Value = ValueNow;
	St.Progress = (float)DoneCount / FMath::Max(1, A.Count);
	if (DoneCount >= FMath::Max(1, A.Count))
	{
		float Sum = 0; for (float P : Precisions) Sum += P;
		St.bDone = true; St.Precision = Sum / Precisions.Num();
	}
	return St;
}

// ---------------------------------------------------------------------------------------------------------------- wipe
FAshfallVerbStatus FAshfallWipeVerb::Tick(float Dt, const FAshfallVerbFrame& F)
{
	FAshfallVerbStatus St;
	const float RadiusPx = FMath::Max(8.f, S.WipeRadiusMm * .001f * F.PixelsPerMetre);
	if (F.bPrimaryHeld)
	{
		if (bHaveLast && FVector2D::Distance(F.Pointer, F.Work) <= RadiusPx * 3.f)
		{
			// a zone wants about six brush widths of stroke to be clean
			Coverage = FMath::Min(1.f, Coverage + FVector2D::Distance(F.Pointer, Last) / (RadiusPx * 12.f));
		}
		Last = F.Pointer; bHaveLast = true;
	}
	else
	{
		bHaveLast = false;
		if (F.KeyNudge != 0) Coverage = FMath::Min(1.f, Coverage + Dt * .5f);
	}
	St.Progress = Coverage;
	if (Coverage >= S.WipeFull) { St.bDone = true; St.Precision = 1.f; }
	return St;
}

// ---------------------------------------------------------------------------------------------------------------- path
FAshfallVerbStatus FAshfallPathVerb::Tick(float Dt, const FAshfallVerbFrame& F)
{
	FAshfallVerbStatus St;
	const TArray<FVector2D>& P = F.PathPoints;
	if (P.Num() < 2)
	{
		// a drag with no line drawn: keep the mouse moving while held
		if (F.bPrimaryHeld || F.bKeyHold || F.KeyNudge != 0) Along = FMath::Min(1.f, Along + Dt * .5f);
		St.Progress = Along;
		if (Along >= 1.f) { St.bDone = true; St.Precision = 1.f; }
		return St;
	}
	float Total = 0;
	for (int32 i = 1; i < P.Num(); ++i) Total += FVector2D::Distance(P[i - 1], P[i]);
	const float Tol = FMath::Max(10.f, S.PathTolMm * .001f * F.PixelsPerMetre);
	// nearest point on the line, as a distance along it
	float Best = TNumericLimits<float>::Max(), BestAlong = 0, Run = 0;
	for (int32 i = 1; i < P.Num(); ++i)
	{
		const FVector2D A = P[i - 1], B = P[i];
		const FVector2D AB = B - A;
		const float L = AB.Size();
		const float T = L > 0 ? FMath::Clamp(FVector2D::DotProduct(F.Pointer - A, AB) / (L * L), 0.f, 1.f) : 0.f;
		const float D = FVector2D::Distance(F.Pointer, A + AB * T);
		if (D < Best) { Best = D; BestAlong = Run + T * L; }
		Run += L;
	}
	const bool bHeld = F.bPrimaryHeld;
	if (!bTracing) { if (bHeld && FVector2D::Distance(F.Pointer, P[0]) <= Tol * 2) bTracing = true; }
	else if (!bHeld && F.KeyNudge == 0) bTracing = false;
	if (F.KeyNudge != 0) { bTracing = true; Along = FMath::Min(1.f, Along + S.PathKeyPace * F.PixelsPerMetre * Dt / FMath::Max(1.f, Total)); OnTime += Dt; }
	else if (bTracing)
	{
		bOnLine = Best <= Tol;
		const float Here = BestAlong / FMath::Max(1.f, Total);
		// the work moves on only along the line and only a little ahead of where it got to
		if (bOnLine && Here > Along && Here - Along < .25f) Along = Here;
		(bOnLine ? OnTime : OffTime) += Dt;
	}
	St.Progress = Along;
	if (Along >= .98f) { St.bDone = true; St.Precision = OnTime + OffTime > 0 ? FMath::Clamp(.6f + .4f * OnTime / (OnTime + OffTime), 0.f, 1.f) : 1.f; }
	return St;
}

// --------------------------------------------------------------------------------------------------------------- point
FAshfallVerbStatus FAshfallPointVerb::Tick(float Dt, const FAshfallVerbFrame& F)
{
	FAshfallVerbStatus St;
	const float Tol = FMath::Max(6.f, (Action().TolMm > 0 ? Action().TolMm : S.PointTolMm) * .001f * F.PixelsPerMetre);
	if (F.bPrimaryDown || F.bKeyHold)
	{
		const float D = F.bKeyHold ? 0.f : FVector2D::Distance(F.Pointer, F.Work);
		if (D <= Tol * 2) { Precisions.Add(1.f - .5f * FMath::Clamp(D / (Tol * 2), 0.f, 1.f)); Hits++; }
		else { const FString Miss = FaultWhen(TEXT("")); St.Fault = Action().Fault(TEXT("miss")) ? FString(TEXT("miss")) : FString(); }
	}
	St.Progress = (float)Hits / FMath::Max(1, Action().Count);
	if (Hits >= FMath::Max(1, Action().Count)) { float Sum = 0; for (float P : Precisions) Sum += P; St.bDone = true; St.Precision = Sum / Precisions.Num(); }
	return St;
}

// --------------------------------------------------------------------------------------------------------------- flick
FAshfallVerbStatus FAshfallFlickVerb::Tick(float Dt, const FAshfallVerbFrame& F)
{
	FAshfallVerbStatus St;
	const int32 Need = FMath::Max(S.FlickReversals, FMath::Max(1, Action().Count) > 1 ? Action().Count : 0);
	if (F.bKeyHold)
	{
		Held += Dt;
		St.Progress = Held / FMath::Max(.1f, Action().Seconds > 0 ? Action().Seconds : S.FlickHoldSeconds);
		if (St.Progress >= 1.f) { St.bDone = true; St.Precision = 1.f; }
		return St;
	}
	Held = 0;
	if (bHaveLast && Dt > 0)
	{
		const float Dx = F.Pointer.X - Last.X;
		const float Speed = FMath::Abs(Dx) / Dt / FMath::Max(1.f, F.PixelsPerMetre);
		if (Speed >= S.FlickSpeed && LastDx != 0 && FMath::Sign(Dx) != FMath::Sign(LastDx)) { Reversals++; Window = 0; }
		if (FMath::Abs(Dx) > 0.5f) LastDx = Dx;
		Window += Dt;
		if (Window > S.FlickWindow) { Reversals = 0; Window = 0; }
	}
	Last = F.Pointer; bHaveLast = true;
	St.Progress = (float)Reversals / Need;
	if (Reversals >= Need) { St.bDone = true; St.Precision = 1.f; }
	return St;
}
