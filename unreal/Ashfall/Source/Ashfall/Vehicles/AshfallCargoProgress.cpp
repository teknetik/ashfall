#include "Vehicles/AshfallCargoProgress.h"

const FString FAshfallCargoProgress::Prefix = TEXT("karaveen:mule:first:");
const FString FAshfallCargoProgress::AcceptedFlag = TEXT("karaveen:mule:first:accepted");
const FString FAshfallCargoProgress::PaidFlag = TEXT("karaveen:mule:first:paid");
const FString FAshfallCargoProgress::CancelledFlag = TEXT("karaveen:mule:first:cancelled");

FAshfallCargoProgress::FAshfallCargoProgress(TSet<FString>& InFlags, TFunction<void(const FString&)> InRecord)
{
	TSet<FString>* Set = &InFlags;
	Has = [Set](const FString& Id) { return Set->Contains(Id); };
	Record = InRecord ? MoveTemp(InRecord) : TFunction<void(const FString&)>([Set](const FString& Id) { Set->Add(Id); });
	Erase = [Set](const FString& Id) { Set->Remove(Id); };
}

FAshfallCargoProgress::FAshfallCargoProgress(TFunction<bool(const FString&)> InHas, TFunction<void(const FString&)> InRecord, TFunction<void(const FString&)> InErase)
	: Has(MoveTemp(InHas)), Record(MoveTemp(InRecord)), Erase(MoveTemp(InErase))
{
}

FString FAshfallCargoProgress::LoadedFlag(int32 Index) { return Prefix + TEXT("loaded:") + FString::FromInt(Index); }
FString FAshfallCargoProgress::DeliveredFlag(int32 Index) { return Prefix + TEXT("delivered:") + FString::FromInt(Index); }

bool FAshfallCargoProgress::LoadedEver(int32 Index) const
{
	return Valid(Index) && (Paid() || Has(LoadedFlag(Index)) || Has(DeliveredFlag(Index)));
}

bool FAshfallCargoProgress::Delivered(int32 Index) const
{
	return Valid(Index) && (Paid() || Has(DeliveredFlag(Index)));
}

int32 FAshfallCargoProgress::LoadedCount() const
{
	int32 Count = 0;
	for (int32 I = 0; I < CrateCount; ++I) Count += OnVehicle(I) ? 1 : 0;
	return Count;
}

int32 FAshfallCargoProgress::DeliveredCount() const
{
	int32 Count = 0;
	for (int32 I = 0; I < CrateCount; ++I) Count += Delivered(I) ? 1 : 0;
	return Count;
}

bool FAshfallCargoProgress::AllLoaded() const
{
	for (int32 I = 0; I < CrateCount; ++I) if (!LoadedEver(I)) return false;
	return true;
}

FString FAshfallCargoProgress::Signature() const
{
	auto B = [](bool V) { return V ? TEXT("1") : TEXT("0"); };
	return FString::Printf(TEXT("%s%s%s%s%s%s%s%s"), B(Accepted()), B(Paid()), B(LoadedEver(0)), B(LoadedEver(1)), B(LoadedEver(2)),
		B(Delivered(0)), B(Delivered(1)), B(Delivered(2)));
}

bool FAshfallCargoProgress::TryAccept()
{
	if (Accepted()) return false;
	Erase(CancelledFlag);
	Record(AcceptedFlag);
	return true;
}

bool FAshfallCargoProgress::TryLoad(int32 Index)
{
	if (!Active() || !Valid(Index) || LoadedEver(Index)) return false;
	Record(LoadedFlag(Index));
	return true;
}

bool FAshfallCargoProgress::TryUnload(int32 Index)
{
	if (!Active() || !OnVehicle(Index)) return false;
	Record(DeliveredFlag(Index));
	return true;
}

bool FAshfallCargoProgress::TryPay(TFunctionRef<bool()> Pay)
{
	if (!ReadyToPay() || !Pay()) return false;
	Record(PaidFlag);
	return true;
}

bool FAshfallCargoProgress::TryCancel()
{
	if (!Active()) return false;
	Erase(AcceptedFlag);
	for (int32 I = 0; I < CrateCount; ++I)
	{
		Erase(LoadedFlag(I));
		Erase(DeliveredFlag(I));
	}
	Record(CancelledFlag);
	return true;
}
