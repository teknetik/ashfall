#include "Companion/AshfallPipRules.h"

#include "Core/AshfallMath.h"
#include "Dom/JsonValue.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Algo/Reverse.h"
#include "Game/AshfallRadioQueue.h"

namespace
{
	using AshfallMath::Repeat;
	using AshfallMath::SmoothStep01;
	inline FVector Flat(const FVector& V) { return AshfallMath::FlatUnity(V); }
	FVector2D YZ(const FVector& V) { return FVector2D(V.Y, V.Z); }
	const FString PaidFlag = TEXT("karaveen:mule:first:paid");
}

const TCHAR* AshfallPipOrderName(EAshfallPipOrder Order)
{
	switch (Order)
	{
	case EAshfallPipOrder::Stay: return TEXT("Stay");
	case EAshfallPipOrder::Guard: return TEXT("Guard");
	case EAshfallPipOrder::Attack: return TEXT("Attack");
	case EAshfallPipOrder::Sabotage: return TEXT("Sabotage");
	default: return TEXT("Assist");
	}
}

// ------------------------------------------------------------------ state

TSharedRef<FJsonObject> FAshfallPipState::ToJson() const
{
	TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetNumberField(TEXT("version"), Version);
	O->SetStringField(TEXT("order"), Order);
	TSharedRef<FJsonObject> A = MakeShared<FJsonObject>();
	A->SetNumberField(TEXT("x"), Anchor.X);
	A->SetNumberField(TEXT("y"), Anchor.Y);
	A->SetNumberField(TEXT("z"), Anchor.Z);
	O->SetObjectField(TEXT("anchor"), A);
	TArray<TSharedPtr<FJsonValue>> N;
	for (const FString& S : Noticed) N.Add(MakeShared<FJsonValueString>(S));
	O->SetArrayField(TEXT("noticed"), N);
	O->SetNumberField(TEXT("chatter"), Chatter);
	return O;
}

FAshfallPipState FAshfallPipState::FromJson(const TSharedPtr<FJsonObject>& O)
{
	FAshfallPipState S;
	if (!O.IsValid()) return S;
	double D = 0;
	if (O->TryGetNumberField(TEXT("version"), D)) S.Version = int32(D);
	O->TryGetStringField(TEXT("order"), S.Order);
	const TSharedPtr<FJsonObject>* A = nullptr;
	if (O->TryGetObjectField(TEXT("anchor"), A) && A && A->IsValid())
	{
		double X = 0, Y = 0, Z = 0;
		(*A)->TryGetNumberField(TEXT("x"), X);
		(*A)->TryGetNumberField(TEXT("y"), Y);
		(*A)->TryGetNumberField(TEXT("z"), Z);
		S.Anchor = FVector(X, Y, Z);
	}
	const TArray<TSharedPtr<FJsonValue>>* N = nullptr;
	if (O->TryGetArrayField(TEXT("noticed"), N) && N)
		for (const TSharedPtr<FJsonValue>& V : *N) { FString T; if (V.IsValid() && V->TryGetString(T)) S.Noticed.Add(T); }
	if (O->TryGetNumberField(TEXT("chatter"), D)) S.Chatter = int32(D);
	return S;
}

// ------------------------------------------------------------------ policy

namespace AshfallPipPolicy
{
	int32 Sector(const FVector2D& Direction, float Deadzone)
	{
		if (Direction.SizeSquared() < Deadzone * Deadzone) return -1;
		const float Angle = Repeat(FMath::RadiansToDegrees(FMath::Atan2(Direction.X, Direction.Y)) + 30.f, 360.f);
		return FMath::FloorToInt(Angle / 60.f) % 6;
	}

	bool ValidOrder(const FString& Order, EAshfallPipOrder& Out)
	{
		static const EAshfallPipOrder All[] = { EAshfallPipOrder::Assist, EAshfallPipOrder::Stay, EAshfallPipOrder::Guard, EAshfallPipOrder::Attack, EAshfallPipOrder::Sabotage };
		for (EAshfallPipOrder O : All)
			if (Order.Equals(AshfallPipOrderName(O), ESearchCase::CaseSensitive)) { Out = O; return true; }
		return false;
	}

	bool ValidAnswer(const FAshfallPipBrainAnswer* Answer, const TArray<FAshfallPipObservation>& Choices, int32& OutIndex)
	{
		OutIndex = INDEX_NONE;
		if (!Answer || Answer->Text.TrimStartAndEnd().IsEmpty() || Answer->Text.Len() > 220) return false;
		for (TCHAR C : Answer->Text) if (FChar::IsControl(C) || C == 0x7f) return false;
		for (int32 I = 0; I < Choices.Num(); ++I)
		{
			const FAshfallPipObservation& O = Choices[I];
			if (O.Id == Answer->ChoiceId && (O.Action == TEXT("inspect") || O.Action == TEXT("observe") || O.Action == TEXT("watch") || O.Action == TEXT("idle")))
			{
				OutIndex = I;
				return true;
			}
		}
		return false;
	}

	bool CanPursue(const FVector& Player, const FVector& Anchor, const FVector& Target, float Leash, EAshfallPipOrder Order)
	{
		return FVector::Distance(Order == EAshfallPipOrder::Guard ? Anchor : Player, Target) <= Leash;
	}

	bool CanHint(bool bActive, bool bVisible, bool bNoticed, bool bAsked) { return bActive && bVisible && (bAsked || !bNoticed); }

	bool CanApply(int32 RequestRevision, int32 CurrentRevision, bool bWorking, bool bAvailable, bool bFresh)
	{
		return RequestRevision == CurrentRevision && bWorking && bAvailable && bFresh;
	}
}

// ------------------------------------------------------------------ recovery receipts

namespace AshfallPipRecovery
{
	bool TryRecord(const TSet<FString>& Flags, const FString& Receipt, TFunctionRef<void(const FString&)> Record)
	{
		if (Flags.Contains(Receipt)) return false;
		bool bReady = false;
		if (Receipt == Heard) bReady = true;
		else if (Receipt == Met) bReady = Flags.Contains(Heard);
		else if (Receipt == Brush) bReady = Flags.Contains(Met);
		else if (Receipt == Stable) bReady = Flags.Contains(Brush);
		else if (Receipt == Loaded) bReady = Flags.Contains(Stable) && Flags.Contains(PaidFlag);
		else if (Receipt == Delivered) bReady = Flags.Contains(Loaded);
		else if (Receipt == Spindle) bReady = Flags.Contains(Delivered);
		else if (Receipt == Repaired) bReady = Flags.Contains(Spindle);
		else if (Receipt == Trusted) bReady = Flags.Contains(Repaired);
		if (bReady) Record(Receipt);
		return bReady;
	}
}

// ------------------------------------------------------------------ navigation

namespace AshfallPipNavigation
{
	bool Segment(const IAshfallPipWorld& World, const FVector& A, const FVector& B)
	{
		const FVector Delta = Flat(B - A);
		const float Distance = Delta.Size();
		if (Distance > .01f && World.CapsuleCast(A, Delta / Distance, Distance + .03f)) return false;
		float Previous = A.Y;
		const int32 N = FMath::Max(1, FMath::CeilToInt(Distance / .25f));
		for (int32 I = 1; I <= N; ++I)
		{
			FVector P = FMath::Lerp(A, B, float(I) / N);
			P.Y = Previous;
			FVector Ground;
			if (!World.Floor(P, Ground) || FMath::Abs(Ground.Y - Previous) > .29f) return false;
			Previous = Ground.Y;
		}
		return true;
	}

	bool FindPath(const IAshfallPipWorld& World, const FVector& From, const FVector& Target, TArray<FVector>& OutPath)
	{
		OutPath.Reset();
		constexpr int32 Centre = Width / 2;
		const int32 Size = Width * Width, Start = Centre * Width + Centre;
		TArray<FVector> Nodes; Nodes.SetNumZeroed(Size);
		TArray<float> Costs; Costs.Init(TNumericLimits<float>::Max(), Size);
		TArray<int32> Parents; Parents.Init(-1, Size);
		TArray<bool> Valid; Valid.Init(false, Size);
		TArray<bool> Closed; Closed.Init(false, Size);
		Nodes[Start] = From; Valid[Start] = true; Costs[Start] = 0;
		// C# Vector3.MoveTowards(from, target, (Centre - 2) x Cell).
		const FVector ToTarget = Target - From;
		const float MaxGoal = (Centre - 2) * Cell;
		const FVector Goal = ToTarget.Size() <= MaxGoal ? Target : From + ToTarget.GetSafeNormal() * MaxGoal;
		int32 Best = Start;
		float BestDistance = (From - Goal).SizeSquared();
		auto Trace = [&](int32 End)
		{
			TArray<FVector> Path;
			for (int32 Node = End; Node != Start && Node >= 0; Node = Parents[Node]) Path.Add(Nodes[Node]);
			Algo::Reverse(Path);
			return Path;
		};
		for (int32 Iteration = 0; Iteration < 320; ++Iteration)
		{
			int32 Current = -1;
			float Score = TNumericLimits<float>::Max();
			for (int32 I = 0; I < Size; ++I)
			{
				if (!Valid[I] || Closed[I]) continue;
				const float Value = Costs[I] + FVector::Distance(Nodes[I], Goal);
				if (Value < Score) { Score = Value; Current = I; }
			}
			if (Current < 0) break;
			Closed[Current] = true;
			const float D = (Nodes[Current] - Goal).SizeSquared();
			if (D < BestDistance) { BestDistance = D; Best = Current; }
			if (D < Cell * Cell && Segment(World, Nodes[Current], Goal))
			{
				OutPath = Trace(Current);
				OutPath.Add(Goal);
				return true;
			}
			const int32 X = Current % Width, Z = Current / Width;
			for (int32 Dx = -1; Dx <= 1; ++Dx)
				for (int32 Dz = -1; Dz <= 1; ++Dz)
				{
					if ((Dx == 0 && Dz == 0) || X + Dx < 0 || X + Dx >= Width || Z + Dz < 0 || Z + Dz >= Width) continue;
					const int32 Next = (Z + Dz) * Width + X + Dx;
					if (Closed[Next]) continue;
					FVector P(From.X + (X + Dx - Centre) * Cell, Nodes[Current].Y, From.Z + (Z + Dz - Centre) * Cell);
					FVector Ground;
					if (!World.Floor(P, Ground) || FMath::Abs(Ground.Y - Nodes[Current].Y) > .29f || World.Occupied(Ground) || !Segment(World, Nodes[Current], Ground)) continue;
					const float Cost = Costs[Current] + FVector::Distance(Nodes[Current], Ground);
					if (Cost >= Costs[Next]) continue;
					Valid[Next] = true; Nodes[Next] = Ground; Costs[Next] = Cost; Parents[Next] = Current;
				}
		}
		if (Best != Start && BestDistance < (From - Goal).SizeSquared() * .5f)
		{
			OutPath = Trace(Best);
			return true;
		}
		return false;
	}

	bool TryGuardPoint(const IAshfallPipWorld& World, const FVector& From, const FVector& Aimed, float Range, FVector& OutPoint)
	{
		OutPoint = From;
		const FVector Delta = Flat(Aimed - From);
		if (Delta.Size() > Range) return false;
		const int32 Steps = FMath::Max(1, FMath::CeilToInt(Delta.Size() / .25f));
		FVector Previous = From;
		for (int32 I = 1; I <= Steps; ++I)
		{
			FVector Next = FMath::Lerp(From, Aimed, float(I) / Steps);
			Next.Y = Previous.Y;
			FVector Ground;
			if (!World.Floor(Next, Ground) || FMath::Abs(Ground.Y - Previous.Y) > .29f || World.Occupied(Ground) || !Segment(World, Previous, Ground)) return false;
			Previous = Ground;
		}
		if (FMath::Abs(Previous.Y - Aimed.Y) > .2f) return false;
		OutPoint = Previous;
		return true;
	}
}

// ------------------------------------------------------------------ companion model

FString FAshfallPipCompanionModel::Task() const
{
	if (HasEnemy()) return TEXT("Intercepting ") + EnemyName;
	if (InspectPoint.IsSet()) return TEXT("Inspecting a clue");
	switch (OrderValue)
	{
	case EAshfallPipOrder::Stay: return TEXT("Waiting here");
	case EAshfallPipOrder::Guard: return TEXT("Watching this spot");
	case EAshfallPipOrder::Sabotage: return TEXT("Slipping in with a breach charge");
	case EAshfallPipOrder::Attack: return TEXT("Returning to you");
	default: return TEXT("Alongside you");
	}
}

FString FAshfallPipCompanionModel::Command(bool bCanCommand, EAshfallPipOrder NewOrder, const FVector& Point, const FString& InEnemy, bool bCanAttack)
{
	if (!bCanCommand) return FString();
	if (NewOrder == EAshfallPipOrder::Attack && (!bCanAttack || InEnemy.IsEmpty())) return FString();
	++RevisionValue;
	InspectPoint.Reset();
	OrderValue = NewOrder;
	AnchorValue = Point;
	EnemyName = NewOrder == EAshfallPipOrder::Attack ? InEnemy : FString();
	switch (NewOrder)
	{
	case EAshfallPipOrder::Stay: return TEXT("stay");
	case EAshfallPipOrder::Guard: return TEXT("guard");
	case EAshfallPipOrder::Sabotage: return TEXT("guard");
	case EAshfallPipOrder::Attack: return TEXT("attack");
	default: return TEXT("follow");
	}
}

FString FAshfallPipCompanionModel::Recall(bool bCanCommand)
{
	if (!bCanCommand) return FString();
	++RevisionValue;
	OrderValue = EAshfallPipOrder::Assist;
	EnemyName.Reset();
	InspectPoint.Reset();
	return TEXT("recall");
}

bool FAshfallPipCompanionModel::DropEnemy()
{
	EnemyName.Reset();
	if (OrderValue != EAshfallPipOrder::Attack) return false;
	OrderValue = EAshfallPipOrder::Assist;
	++RevisionValue;
	return true;
}

FAshfallPipState FAshfallPipCompanionModel::Capture() const
{
	FAshfallPipState S;
	S.Order = AshfallPipOrderName(OrderValue);
	S.Anchor = AnchorValue;
	TArray<FString> N = NoticedSet.Array();
	N.Sort([](const FString& A, const FString& B) { return A.Compare(B, ESearchCase::CaseSensitive) < 0; });
	if (N.Num() > 128) N.SetNum(128);
	S.Noticed = N;
	S.Chatter = ChatterValue;
	return S;
}

void FAshfallPipCompanionModel::Restore(const FAshfallPipState* State, const FVector& Here)
{
	if (State && State->Version != 1) State = nullptr;
	++RevisionValue;
	EnemyName.Reset();
	InspectPoint.Reset();
	NoticedSet.Reset();
	EAshfallPipOrder Restored = EAshfallPipOrder::Assist;
	OrderValue = State && AshfallPipPolicy::ValidOrder(State->Order, Restored) ? Restored : EAshfallPipOrder::Assist;
	if (OrderValue == EAshfallPipOrder::Attack || OrderValue == EAshfallPipOrder::Sabotage) OrderValue = EAshfallPipOrder::Assist;
	AnchorValue = State && FMath::IsFinite(State->Anchor.X) && FMath::IsFinite(State->Anchor.Y) && FMath::IsFinite(State->Anchor.Z) ? State->Anchor : Here;
	ChatterValue = FMath::Clamp(State ? State->Chatter : 1, 0, 2);
	if (State)
		for (const FString& Id : State->Noticed)
			if (!Id.IsEmpty() && Id.Len() < 200 && NoticedSet.Num() < 128) NoticedSet.Add(Id);
}

FVector FAshfallPipCompanionModel::MovementTarget(const FVector& Follow, const FVector& Self, const FVector* EnemyAt, const FVector* EnemyForward, float PulseRange) const
{
	if (HasEnemy() && EnemyAt)
	{
		FVector Offset = Flat(Self - *EnemyAt);
		if (Offset.SizeSquared() < .01f) Offset = EnemyForward ? -*EnemyForward : FVector(0, 0, -1);
		return *EnemyAt + Offset.GetSafeNormal() * (PulseRange * .72f);
	}
	if (OrderValue == EAshfallPipOrder::Stay || OrderValue == EAshfallPipOrder::Guard || OrderValue == EAshfallPipOrder::Sabotage) return AnchorValue;
	if (InspectPoint.IsSet()) return InspectPoint.GetValue();
	return Follow;
}

// ------------------------------------------------------------------ gait

namespace AshfallPipGait
{
	float CycleLength(float GaitSpeed)
	{
		const float InvLerp = FMath::Clamp((GaitSpeed - 1.4f) / (6.f - 1.4f), 0.f, 1.f);
		return 1.38f * FMath::Sqrt(FMath::Clamp(GaitSpeed / 1.4f, 0.f, 1.f)) + 1.23f * InvLerp;
	}

	FAshfallPipLegPose Pose(const FAshfallPipLegGeometry& G, float Phase, float Stance, float Cycle, float Moving, float Run, float Tuck, float Lean, float Travel)
	{
		FAshfallPipLegPose Out;
		const float Extension = Travel * (1 - Tuck);
		Out.Extension = Extension;
		const FVector Upper = G.Thigh + G.Thigh.GetSafeNormal() * Extension;
		const FVector Lower = G.Shin + G.Shin.GetSafeNormal() * Extension;
		float Reach = (Stance * .5f - Phase) * Cycle, Lift = 0, Pitch = 0;
		if (Phase > Stance)
		{
			const float Swing = (Phase - Stance) / (1 - Stance);
			Reach += Cycle * SmoothStep01(Swing);
			const float Arc = FMath::Sin(Swing * PI);
			Lift = Arc * Arc * Moving * FMath::Lerp(.13f, .30f, Run);
			Pitch = Arc * Arc * Moving * (1 - 2 * Swing) * FMath::Lerp(17.f, 45.f, Run);
		}
		const float A = YZ(Upper).Size(), B = YZ(Lower).Size();
		const float Compression = FMath::Cos(4 * PI * (Phase - Stance * .5f));
		const float Bounce = Moving * FMath::Lerp(.018f, .04f, Run);
		const float EndReach = Stance * Cycle * .5f + FMath::Abs(Upper.Z + Lower.Z);
		const float Usable = .985f * (A + B);
		const float EndDrop = FMath::Sqrt(FMath::Max(0.f, Usable * Usable - EndReach * EndReach));
		const float RestDrop = (A + B) * FMath::Lerp(.963f, .77f, Moving);
		const float Drop = FMath::Min(RestDrop, EndDrop - Bounce) - Bounce * Compression;
		// Unity Quaternion.Euler(pitch, 0, 0) * pad.
		const float Pr = FMath::DegreesToRadians(Pitch);
		const FVector Pad = G.Pad;
		const FVector Pitched(Pad.X, Pad.Y * FMath::Cos(Pr) - Pad.Z * FMath::Sin(Pr), Pad.Y * FMath::Sin(Pr) + Pad.Z * FMath::Cos(Pr));
		const float Z = Upper.Z + Lower.Z + Reach + Pad.Z - Pitched.Z;
		const float Down = Drop - Lift + Pitched.Y - Pad.Y;
		const float Bend = FMath::Acos(FMath::Clamp((Down * Down + Z * Z - A * A - B * B) / (2 * A * B), -1.f, 1.f));
		const float UpperAngle = -FMath::Atan2(Z, Down) - FMath::Atan2(B * FMath::Sin(Bend), A + B * FMath::Cos(Bend));
		const float UpperRest = FMath::RadiansToDegrees(FMath::Atan2(-Upper.Z, -Upper.Y));
		const float LowerRest = FMath::RadiansToDegrees(FMath::Atan2(-Lower.Z, -Lower.Y));
		Out.Hip = FMath::Lerp(FMath::RadiansToDegrees(UpperAngle) - UpperRest - Lean, -67.f, Tuck);
		Out.Knee = FMath::Lerp(FMath::RadiansToDegrees(Bend) - LowerRest + UpperRest, FoldedKnee, Tuck);
		Out.Ankle = Pitch * (1 - Tuck) - Lean - Out.Hip - Out.Knee;
		const float Arm = FMath::Cos((Phase - Stance * .5f + .25f) * 2 * PI) * Moving;
		Out.Shoulder = FMath::Lerp(Arm * FMath::Lerp(16.f, 37.f, Run), -14.f, Tuck);
		Out.Elbow = FMath::Lerp(-5 - Run * (27 - Arm * 13), -52.f, Tuck);
		Out.Lift = Lift * (1 - Tuck);
		return Out;
	}
}

// ------------------------------------------------------------------ speech lines

bool FAshfallPipLines::LoadJson(const FString& Json)
{
	All.Reset();
	TSharedPtr<FJsonObject> Root;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root.IsValid()) return false;
	const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
	if (!Root->TryGetArrayField(TEXT("lines"), Rows) || !Rows) return false;
	for (const TSharedPtr<FJsonValue>& V : *Rows)
	{
		const TSharedPtr<FJsonObject>* O = nullptr;
		if (!V.IsValid() || !V->TryGetObject(O) || !O) continue;
		FAshfallPipLine L;
		(*O)->TryGetStringField(TEXT("id"), L.Id);
		(*O)->TryGetStringField(TEXT("group"), L.Group);
		(*O)->TryGetStringField(TEXT("text"), L.Text);
		(*O)->TryGetStringField(TEXT("resource"), L.Resource);
		All.Add(L);
	}
	return All.Num() > 0;
}

const FAshfallPipLine* FAshfallPipLines::Pick(const FString& Group, TFunctionRef<int32(int32)> Random)
{
	TArray<const FAshfallPipLine*> Available;
	for (const FAshfallPipLine& L : All) if (L.Group == Group) Available.Add(&L);
	if (Available.Num() == 0) return nullptr;
	const int32* Last = Previous.Find(Group);
	const int32 PreviousIndex = Last ? *Last : -1;
	int32 Index = Available.Num() == 1 ? 0 : Random(Available.Num() - (PreviousIndex >= 0 ? 1 : 0));
	if (PreviousIndex >= 0 && Index >= PreviousIndex && Available.Num() > 1) ++Index;
	Previous.Add(Group, Index);
	return Available[Index];
}

float FAshfallPipLines::TextSeconds(const FString& Text)
{
	return FMath::Clamp(1.5f + FAshfallRadioQueue::Words(Text) * .3f, 2.5f, 10.f);
}

// ------------------------------------------------------------------ PCM

bool FAshfallPcmStream::Push(const uint8* Data, int32 Length)
{
	FScopeLock L(&Sync);
	for (int32 I = 0; I < Length; ++I)
	{
		if (Odd < 0) { Odd = Data[I]; continue; }
		if (CountValue == Samples.Num()) return false;
		const int16 Value = int16(uint16(Odd) | uint16(Data[I]) << 8);
		Samples[WriteAt] = Value / 32768.f;
		Odd = -1;
		WriteAt = (WriteAt + 1) % Samples.Num();
		++CountValue;
		++ReceivedValue;
	}
	return true;
}

void FAshfallPcmStream::Read(float* Output, int32 Count)
{
	FScopeLock L(&Sync);
	for (int32 I = 0; I < Count; ++I)
	{
		Output[I] = CountValue > 0 ? Samples[ReadAt] : 0.f;
		if (CountValue > 0) { ReadAt = (ReadAt + 1) % Samples.Num(); --CountValue; }
	}
}
