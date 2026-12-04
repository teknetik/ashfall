#include "Npc/AshfallPeopleSubsystem.h"

#include "Ashfall.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Npc/AshfallPeopleAnimInstance.h"
#include "Npc/AshfallPerson.h"
#include "Algo/Reverse.h"
#include "Policies/PrettyJsonPrintPolicy.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallPeopleSubsystem)

// ---- network --------------------------------------------------------------------------------------------------------

bool FAshfallResidentNetwork::Load(const FString& Path, FString& OutError)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path)) { OutError = TEXT("cannot read ") + Path; return false; }
	TSharedPtr<FJsonObject> Root;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root) { OutError = TEXT("bad JSON ") + Path; return false; }
	const TArray<TSharedPtr<FJsonValue>>* Array;
	if (!Root->TryGetArrayField(TEXT("points"), Array)) { OutError = TEXT("no points in ") + Path; return false; }
	Points.Reset(Array->Num());
	for (const TSharedPtr<FJsonValue>& V : *Array)
	{
		const TSharedPtr<FJsonObject> O = V->AsObject();
		FPoint& P = Points.AddDefaulted_GetRef();
		if (!O) { continue; }
		O->TryGetStringField(TEXT("zone"), P.Zone);
		O->TryGetStringField(TEXT("label"), P.Label);
		const TSharedPtr<FJsonObject>* Pos;
		if (O->TryGetObjectField(TEXT("position"), Pos))
		{
			P.Position = FVector((*Pos)->GetNumberField(TEXT("x")), (*Pos)->GetNumberField(TEXT("y")), (*Pos)->GetNumberField(TEXT("z")));
		}
		const TArray<TSharedPtr<FJsonValue>>* Links;
		if (O->TryGetArrayField(TEXT("links"), Links)) { for (const auto& L : *Links) { P.Links.Add(int32(L->AsNumber())); } }
		O->TryGetBoolField(TEXT("destination"), P.bDestination);
		double F; if (O->TryGetNumberField(TEXT("facing"), F)) { P.Facing = float(F); }
	}
	for (FPoint& P : Points) { P.Links.RemoveAll([this](int32 L) { return !Points.IsValidIndex(L); }); }
	Components.Reset();
	return Points.Num() > 1;
}

int32 FAshfallResidentNetwork::Component(int32 Node) const
{
	if (!Points.IsValidIndex(Node)) { return INDEX_NONE; }
	if (Components.Num() != Points.Num())
	{
		Components.Init(INDEX_NONE, Points.Num());
		int32 Group = 0;
		TArray<int32> Queue;
		for (int32 I = 0; I < Points.Num(); ++I)
		{
			if (Components[I] >= 0) { continue; }
			Components[I] = Group; Queue.Reset(); Queue.Add(I);
			for (int32 Q = 0; Q < Queue.Num(); ++Q)
			{
				for (const int32 N : Points[Queue[Q]].Links) { if (Components[N] < 0) { Components[N] = Group; Queue.Add(N); } }
			}
			++Group;
		}
	}
	return Components[Node];
}

int32 FAshfallResidentNetwork::Nearest(const FVector& P, const FString* Zone) const
{
	int32 Best = INDEX_NONE; double Dist = TNumericLimits<double>::Max();
	for (int32 I = 0; I < Points.Num(); ++I)
	{
		if (Zone && Points[I].Zone != *Zone) { continue; }
		const double D = FVector::DistSquared(P, Points[I].Position);
		if (D < Dist) { Dist = D; Best = I; }
	}
	return Best;
}

TArray<int32> FAshfallResidentNetwork::FindPath(int32 From, int32 To) const
{
	TArray<int32> Result;
	if (!Points.IsValidIndex(From) || !Points.IsValidIndex(To) || Component(From) != Component(To)) { return Result; }
	TArray<int32> Previous; Previous.Init(INDEX_NONE, Points.Num());
	TArray<int32> Queue; Queue.Add(From); Previous[From] = From;
	for (int32 Q = 0; Q < Queue.Num(); ++Q)
	{
		const int32 Cur = Queue[Q];
		if (Cur == To)
		{
			for (int32 I = To; I != From; I = Previous[I]) { Result.Add(I); }
			Algo::Reverse(Result);
			return Result;
		}
		for (const int32 N : Points[Cur].Links) { if (Previous[N] < 0) { Previous[N] = Cur; Queue.Add(N); } }
	}
	return Result;
}

// ---- subsystem ------------------------------------------------------------------------------------------------------

UAshfallPeopleSubsystem* UAshfallPeopleSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UAshfallPeopleSubsystem>() : nullptr;
}

bool UAshfallPeopleSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

FString UAshfallPeopleSubsystem::DataDirectory()
{
	return FPaths::ProjectContentDir() / TEXT("Ashfall/Data/Json/People");
}

void UAshfallPeopleSubsystem::EnsureLoaded()
{
	if (bLoaded) { return; }
	bLoaded = true;
	const FString Path = DataDirectory() / TEXT("people.json");
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		UE_LOG(LogAshfall, Warning, TEXT("people.json not found at %s: people keep their placed defaults."), *Path);
		return;
	}
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Document) || !Document)
	{
		UE_LOG(LogAshfall, Error, TEXT("people.json at %s is not valid JSON."), *Path);
		return;
	}
	const TArray<TSharedPtr<FJsonValue>>* Array;
	if (Document->TryGetArrayField(TEXT("people"), Array))
	{
		for (const TSharedPtr<FJsonValue>& V : *Array)
		{
			if (const TSharedPtr<FJsonObject> O = V->AsObject()) { Entries.Add(FName(*O->GetStringField(TEXT("id"))), O); }
		}
	}
	UE_LOG(LogAshfall, Log, TEXT("people.json: %d people."), Entries.Num());
}

TSharedPtr<FJsonObject> UAshfallPeopleSubsystem::FindEntry(FName PersonId)
{
	EnsureLoaded();
	const TSharedPtr<FJsonObject>* E = Entries.Find(PersonId);
	return E ? *E : nullptr;
}

TSharedPtr<FJsonObject> UAshfallPeopleSubsystem::PlayerEntry()
{
	EnsureLoaded();
	const TSharedPtr<FJsonObject>* P;
	return Document && Document->TryGetObjectField(TEXT("player"), P) ? *P : nullptr;
}

int32 UAshfallPeopleSubsystem::NumEntries()
{
	EnsureLoaded();
	return Entries.Num();
}

const FAshfallResidentNetwork* UAshfallPeopleSubsystem::GetNetwork(const FString& Name)
{
	if (Name.IsEmpty()) { return nullptr; }
	if (const TUniquePtr<FAshfallResidentNetwork>* Found = Networks.Find(Name)) { return Found->Get(); }
	TUniquePtr<FAshfallResidentNetwork> Net = MakeUnique<FAshfallResidentNetwork>();
	Net->Name = Name;
	FString Error;
	if (!Net->Load(DataDirectory() / Name, Error))
	{
		UE_LOG(LogAshfall, Warning, TEXT("Resident network %s: %s"), *Name, *Error);
		Networks.Add(Name, nullptr);
		return nullptr;
	}
	UE_LOG(LogAshfall, Log, TEXT("Resident network %s: %d points."), *Name, Net->Points.Num());
	return Networks.Add(Name, MoveTemp(Net)).Get();
}

void UAshfallPeopleSubsystem::Register(AAshfallPerson* Person) { People.AddUnique(Person); }
void UAshfallPeopleSubsystem::Unregister(AAshfallPerson* Person) { People.Remove(Person); }

namespace
{
	TArray<TSharedPtr<FJsonValue>> Vec(const FVector& V, int32 Digits = 3)
	{
		const double S = FMath::Pow(10.0, Digits);
		return { MakeShared<FJsonValueNumber>(FMath::RoundToDouble(V.X * S) / S), MakeShared<FJsonValueNumber>(FMath::RoundToDouble(V.Y * S) / S),
			MakeShared<FJsonValueNumber>(FMath::RoundToDouble(V.Z * S) / S) };
	}

	TSharedRef<FJsonObject> PersonJson(const AAshfallPerson* P, bool bFull)
	{
		TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
		O->SetStringField(TEXT("id"), P->PersonId);
		O->SetStringField(TEXT("kind"), P->GetKind());
		O->SetArrayField(TEXT("position"), Vec(P->GetUnityPosition()));
		O->SetNumberField(TEXT("yaw"), FMath::RoundToDouble(P->GetUnityYaw() * 10.0) / 10.0);
		O->SetNumberField(TEXT("speed"), FMath::RoundToDouble(P->GetMotionSpeed() * 1000.0) / 1000.0);
		O->SetBoolField(TEXT("visible"), !P->IsHidden() && P->Mesh && P->Mesh->GetSkeletalMeshAsset() != nullptr);
		O->SetBoolField(TEXT("atWork"), P->IsAtWork());
		O->SetStringField(TEXT("activity"), P->GetActivity());
		if (const UAshfallPeopleAnimInstance* Anim = P->GetAnimInstance())
		{
			O->SetStringField(TEXT("clip"), Anim->GetCurrentClipName());
			O->SetNumberField(TEXT("rate"), FMath::RoundToDouble(Anim->GetCurrentRate() * 1000.0) / 1000.0);
			if (bFull)
			{
				O->SetNumberField(TEXT("clipTime"), Anim->GetCurrentTime());
				O->SetNumberField(TEXT("walkStride"), Anim->WalkStrideSpeed);
				O->SetNumberField(TEXT("runStride"), Anim->RunStrideSpeed);
				O->SetBoolField(TEXT("armRig"), Anim->IsRigBound());
				O->SetBoolField(TEXT("armsEnabled"), Anim->Arms.bEnabled);
				O->SetNumberField(TEXT("gazeWeight"), Anim->Gaze.Weight);
			}
		}
		if (bFull)
		{
			O->SetStringField(TEXT("character"), P->CharacterId.ToString());
			O->SetStringField(TEXT("variant"), P->GetActiveVariant().ToString());
			O->SetBoolField(TEXT("configured"), P->IsConfigured());
			O->SetBoolField(TEXT("beyondCityEdge"), P->IsBeyondCityEdge());
			O->SetBoolField(TEXT("ground"), P->HasGround());
			O->SetNumberField(TEXT("groundGap"), P->GetGroundGap());
			O->SetStringField(TEXT("groundActor"), P->GetGroundActor());
			O->SetNumberField(TEXT("groundSnapCm"), P->GetGroundSnapCm());
			O->SetNumberField(TEXT("travelled"), P->GetTravelled());
			O->SetArrayField(TEXT("head"), Vec(FAshfallUnitySpace::PositionToUnity(P->GetHeadLocation())));
			O->SetBoolField(TEXT("rendered"), P->Mesh && P->Mesh->WasRecentlyRendered(0.5f));
			O->SetStringField(TEXT("mesh"), P->Mesh && P->Mesh->GetSkeletalMeshAsset() ? P->Mesh->GetSkeletalMeshAsset()->GetName() : FString());
			O->SetNumberField(TEXT("meshScale"), P->Mesh ? P->Mesh->GetComponentScale().X : 0.0);
		}
		return O;
	}
}

void UAshfallPeopleSubsystem::AppendQaSnapshot(const TSharedRef<FJsonObject>& Snapshot) const
{
	TArray<TSharedPtr<FJsonValue>> Array;
	for (const TWeakObjectPtr<AAshfallPerson>& W : People)
	{
		if (const AAshfallPerson* P = W.Get()) { Array.Add(MakeShared<FJsonValueObject>(PersonJson(P, false))); }
	}
	Snapshot->SetArrayField(TEXT("people"), Array);
}

bool UAshfallPeopleSubsystem::HandleQaCommand(const FString& Action, const TSharedPtr<FJsonObject>& Command, const FString& Folder, FString& OutError)
{
	if (Action == TEXT("peopleFreeze"))
	{
		bool bFrozen = true;
		Command->TryGetBoolField(TEXT("frozen"), bFrozen);
		AAshfallPerson::bFreezeBehaviour = bFrozen;
		return true;
	}
	if (Action == TEXT("peopleVariant"))
	{
		// {person: person id or "" for everyone with that variant, variant: "original" | "rodin"}
		// ("id" is the mailbox's own command id, so the person goes in its own field.)
		FString Id, VariantName;
		Command->TryGetStringField(TEXT("person"), Id);
		if (!Command->TryGetStringField(TEXT("variant"), VariantName)) { OutError = TEXT("invalid_args: variant missing"); return true; }
		int32 Switched = 0;
		for (const TWeakObjectPtr<AAshfallPerson>& W : People)
		{
			AAshfallPerson* P = W.Get();
			if (!P || (!Id.IsEmpty() && P->PersonId != Id)) { continue; }
			if (P->SetVariant(FName(*VariantName))) { ++Switched; }
		}
		if (Switched == 0) { OutError = TEXT("invalid_state: no person switched to ") + VariantName; }
		return true;
	}
	if (Action != TEXT("peopleState")) { return false; }
	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	TArray<TSharedPtr<FJsonValue>> Array;
	for (const TWeakObjectPtr<AAshfallPerson>& W : People)
	{
		if (const AAshfallPerson* P = W.Get()) { Array.Add(MakeShared<FJsonValueObject>(PersonJson(P, true))); }
	}
	Root->SetArrayField(TEXT("people"), Array);
	Root->SetNumberField(TEXT("entries"), Entries.Num());
	FString Text;
	const TSharedRef<TJsonWriter<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>> Writer = TJsonWriterFactory<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>::Create(&Text);
	FJsonSerializer::Serialize(Root, Writer);
	if (!FFileHelper::SaveStringToFile(Text, *(Folder / TEXT("people-state.json")))) { OutError = TEXT("io: cannot write people-state.json"); }
	return true;
}
