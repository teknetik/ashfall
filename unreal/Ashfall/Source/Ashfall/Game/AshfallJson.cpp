#include "Game/AshfallJson.h"

#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace AshfallJson
{
	static bool ValueToNumber(const TSharedPtr<FJsonValue>& Value, double& Out)
	{
		if (!Value.IsValid())
		{
			return false;
		}
		switch (Value->Type)
		{
		case EJson::Number:
			Out = Value->AsNumber();
			return true;
		case EJson::Boolean:
			Out = Value->AsBool() ? 1.0 : 0.0;
			return true;
		case EJson::String:
		{
			const FString Text = Value->AsString();
			if (Text.IsNumeric())
			{
				Out = FCString::Atod(*Text);
				return true;
			}
			return false;
		}
		default:
			return false;
		}
	}

	bool ParseObject(const FString& Text, TSharedPtr<FJsonObject>& OutObject, FString& OutError)
	{
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
		if (!FJsonSerializer::Deserialize(Reader, OutObject) || !OutObject.IsValid())
		{
			OutError = FString::Printf(TEXT("Invalid JSON: %s"), *Reader->GetErrorMessage());
			OutObject.Reset();
			return false;
		}
		return true;
	}

	bool LoadObjectFile(const FString& Path, TSharedPtr<FJsonObject>& OutObject, FString& OutError)
	{
		FString Text;
		if (!FFileHelper::LoadFileToString(Text, *Path))
		{
			OutError = FString::Printf(TEXT("Cannot read %s"), *Path);
			return false;
		}
		if (!ParseObject(Text, OutObject, OutError))
		{
			OutError = FString::Printf(TEXT("%s: %s"), *Path, *OutError);
			return false;
		}
		return true;
	}

	FString GetString(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, const FString& Default)
	{
		const TSharedPtr<FJsonValue> Value = Object.IsValid() ? Object->TryGetField(Field) : nullptr;
		if (!Value.IsValid() || Value->IsNull())
		{
			return Default;
		}
		FString Out;
		return Value->TryGetString(Out) ? Out : Default;
	}

	double GetNumber(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, double Default)
	{
		double Out = Default;
		return Object.IsValid() && ValueToNumber(Object->TryGetField(Field), Out) ? Out : Default;
	}

	float GetFloat(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, float Default)
	{
		return float(GetNumber(Object, Field, double(Default)));
	}

	int32 GetInt(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, int32 Default)
	{
		const double Number = GetNumber(Object, Field, double(Default));
		return int32(FMath::Clamp<double>(FMath::RoundToDouble(Number), double(MIN_int32), double(MAX_int32)));
	}

	bool GetBool(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, bool Default)
	{
		double Out = 0.0;
		return Object.IsValid() && ValueToNumber(Object->TryGetField(Field), Out) ? Out != 0.0 : Default;
	}

	TArray<FString> GetStringArray(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		TArray<FString> Result;
		const TArray<TSharedPtr<FJsonValue>>* Array = nullptr;
		if (Object.IsValid() && Object->TryGetArrayField(Field, Array) && Array)
		{
			for (const TSharedPtr<FJsonValue>& Value : *Array)
			{
				FString Text;
				if (Value.IsValid() && Value->TryGetString(Text))
				{
					Result.Add(Text);
				}
			}
		}
		return Result;
	}

	TArray<TSharedPtr<FJsonObject>> GetObjectArray(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		TArray<TSharedPtr<FJsonObject>> Result;
		const TArray<TSharedPtr<FJsonValue>>* Array = nullptr;
		if (Object.IsValid() && Object->TryGetArrayField(Field, Array) && Array)
		{
			for (const TSharedPtr<FJsonValue>& Value : *Array)
			{
				if (Value.IsValid() && Value->Type == EJson::Object)
				{
					Result.Add(Value->AsObject());
				}
			}
		}
		return Result;
	}

	TSharedPtr<FJsonObject> GetObject(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		const TSharedPtr<FJsonObject>* Found = nullptr;
		return Object.IsValid() && Object->TryGetObjectField(Field, Found) && Found ? *Found : nullptr;
	}

	static bool ReadComponents(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, const TCHAR* const* Names, int32 Count, double* Out)
	{
		if (!Object.IsValid())
		{
			return false;
		}
		const TSharedPtr<FJsonValue> Value = Object->TryGetField(Field);
		if (!Value.IsValid())
		{
			return false;
		}
		if (Value->Type == EJson::Array)
		{
			const TArray<TSharedPtr<FJsonValue>>& Array = Value->AsArray();
			for (int32 Index = 0; Index < Count && Index < Array.Num(); ++Index)
			{
				ValueToNumber(Array[Index], Out[Index]);
			}
			return Array.Num() > 0;
		}
		if (Value->Type == EJson::Object)
		{
			const TSharedPtr<FJsonObject> Inner = Value->AsObject();
			for (int32 Index = 0; Index < Count; ++Index)
			{
				ValueToNumber(Inner->TryGetField(Names[Index]), Out[Index]);
			}
			return true;
		}
		return false;
	}

	FVector GetVector3(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, const FVector& Default)
	{
		static const TCHAR* const Names[] = { TEXT("x"), TEXT("y"), TEXT("z") };
		double V[3] = { Default.X, Default.Y, Default.Z };
		return ReadComponents(Object, Field, Names, 3, V) ? FVector(V[0], V[1], V[2]) : Default;
	}

	TArray<TSharedPtr<FJsonValue>> MakeVector3Array(const FVector& V, int32 RoundDigits)
	{
		auto Component = [RoundDigits](double Value)
		{
			if (RoundDigits < 0)
			{
				return Value;
			}
			const double Scale = FMath::Pow(10.0, RoundDigits);
			return FMath::RoundToDouble(Value * Scale) / Scale;
		};
		return {
			MakeShared<FJsonValueNumber>(Component(V.X)),
			MakeShared<FJsonValueNumber>(Component(V.Y)),
			MakeShared<FJsonValueNumber>(Component(V.Z))
		};
	}

	FLinearColor GetColor(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, const FLinearColor& Default)
	{
		static const TCHAR* const Names[] = { TEXT("r"), TEXT("g"), TEXT("b"), TEXT("a") };
		double C[4] = { Default.R, Default.G, Default.B, 1.0 };
		return ReadComponents(Object, Field, Names, 4, C) ? FLinearColor(float(C[0]), float(C[1]), float(C[2]), float(C[3])) : Default;
	}
}
