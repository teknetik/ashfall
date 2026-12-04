#include "Vehicles/AshfallDriveRoute.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

float FAshfallDriveRoute::LengthMetres() const
{
	float L = 0;
	FVector2D Previous = Start;
	for (const FVector2D& W : Waypoints) { L += FVector2D::Distance(Previous, W); Previous = W; }
	return L;
}

bool FAshfallDriveRoute::Load(const FString& Path, FAshfallDriveRoute& Out, FString& OutError)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path)) { OutError = TEXT("route file not found: ") + Path; return false; }
	TSharedPtr<FJsonObject> O;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O) || !O.IsValid()) { OutError = TEXT("route file is not JSON"); return false; }
	Out = FAshfallDriveRoute();
	O->TryGetStringField(TEXT("id"), Out.Id);
	auto Vec2 = [](const TSharedPtr<FJsonValue>& V) -> FVector2D
	{
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		return V.IsValid() && V->TryGetArray(A) && A && A->Num() >= 2 ? FVector2D((*A)[0]->AsNumber(), (*A)[1]->AsNumber()) : FVector2D::ZeroVector;
	};
	Out.Start = Vec2(O->TryGetField(TEXT("start")));
	const TArray<TSharedPtr<FJsonValue>>* Ways = nullptr;
	if (!O->TryGetArrayField(TEXT("waypoints"), Ways) || !Ways || Ways->Num() == 0) { OutError = TEXT("route has no waypoints"); return false; }
	for (const TSharedPtr<FJsonValue>& W : *Ways) Out.Waypoints.Add(Vec2(W));
	double D = 0;
	if (O->TryGetNumberField(TEXT("unityRecordedMetres"), D)) Out.RecordedMetres = float(D);
	const TArray<TSharedPtr<FJsonValue>>* Bay = nullptr;
	if (O->TryGetArrayField(TEXT("receiverBay"), Bay) && Bay && Bay->Num() == 3) Out.ReceiverBay = FVector((*Bay)[0]->AsNumber(), (*Bay)[1]->AsNumber(), (*Bay)[2]->AsNumber());
	const TArray<TSharedPtr<FJsonValue>>* Repairs = nullptr;
	if (O->TryGetArrayField(TEXT("groundRepairs"), Repairs) && Repairs)
		for (const TSharedPtr<FJsonValue>& R : *Repairs)
		{
			const TSharedPtr<FJsonObject>* RO = nullptr;
			FString P;
			if (R.IsValid() && R->TryGetObject(RO) && RO && (*RO)->TryGetStringField(TEXT("path"), P)) Out.GroundRepairs.Add(P);
		}
	const TSharedPtr<FJsonObject>* C = nullptr;
	if (O->TryGetObjectField(TEXT("controller"), C) && C)
	{
		auto Num = [C](const TCHAR* K, float& V) { double X; if ((*C)->TryGetNumberField(K, X)) V = float(X); };
		Num(TEXT("arriveRadius"), Out.ArriveRadius); Num(TEXT("maxSpeed"), Out.MaxSpeed); Num(TEXT("slowdownGain"), Out.SlowdownGain);
		Num(TEXT("minCeiling"), Out.MinCeiling); Num(TEXT("turnErrorDegrees"), Out.TurnErrorDegrees); Num(TEXT("turnCeiling"), Out.TurnCeiling);
		Num(TEXT("steerDeadbandDegrees"), Out.SteerDeadbandDegrees); Num(TEXT("rechargeBelowMetres"), Out.RechargeBelowMetres);
	}
	return true;
}

FAshfallRouteDecision FAshfallRouteFollower::Decide(const FAshfallDriveRoute& R, const FVector2D& Target, const FVector2D& Position, const FVector2D& Forward, float SpeedMps, float FuelMetres)
{
	FAshfallRouteDecision Out;
	const FVector2D Delta = Target - Position;
	const float Distance = Delta.Size();
	if (Distance < R.ArriveRadius) { Out.bArrived = true; Out.bBrake = true; return Out; }
	if (FuelMetres < R.RechargeBelowMetres) { Out.bRecharge = true; Out.bBrake = true; return Out; }
	// Bearings as Unity's atan2(x, z); x is FVector2D.X, z is FVector2D.Y.
	const float Bearing = FMath::RadiansToDegrees(FMath::Atan2(Delta.X, Delta.Y));
	const float Heading = FMath::RadiansToDegrees(FMath::Atan2(Forward.X, Forward.Y));
	Out.HeadingError = FMath::Fmod(Bearing - Heading + 540.f, 360.f) - 180.f;
	float Ceiling = FMath::Min(R.MaxSpeed, FMath::Max(R.MinCeiling, (Distance - .3f) * R.SlowdownGain));
	if (FMath::Abs(Out.HeadingError) > R.TurnErrorDegrees) Ceiling = FMath::Min(Ceiling, R.TurnCeiling);
	Out.Ceiling = Ceiling;
	Out.bBrake = SpeedMps >= Ceiling;
	Out.bThrottle = !Out.bBrake;
	if (FMath::Abs(Out.HeadingError) > R.SteerDeadbandDegrees) Out.Steer = Out.HeadingError > 0 ? 1 : -1;
	return Out;
}

FAshfallRouteDecision FAshfallRouteFollower::Step(const FVector2D& Position, const FVector2D& Forward, float SpeedMps, float FuelMetres)
{
	while (!Finished())
	{
		FAshfallRouteDecision D = Decide(Route, Route.Waypoints[Next], Position, Forward, SpeedMps, FuelMetres);
		if (!D.bArrived) return D;
		++Next;
	}
	FAshfallRouteDecision Done;
	Done.bArrived = true;
	Done.bBrake = true;
	return Done;
}
