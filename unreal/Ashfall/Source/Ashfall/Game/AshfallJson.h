// Small tolerant readers for the port/data JSON (port/README.md section 4). Numbers may arrive as JSON numbers or as
// Unity YAML-style 0/1 for booleans; vectors and colours as arrays or as {x,y,z} / {r,g,b,a} objects.
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"

namespace AshfallJson
{
	ASHFALL_API bool ParseObject(const FString& Text, TSharedPtr<FJsonObject>& OutObject, FString& OutError);
	ASHFALL_API bool LoadObjectFile(const FString& Path, TSharedPtr<FJsonObject>& OutObject, FString& OutError);

	ASHFALL_API FString GetString(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, const FString& Default = FString());
	ASHFALL_API double GetNumber(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, double Default = 0.0);
	ASHFALL_API int32 GetInt(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, int32 Default = 0);
	ASHFALL_API bool GetBool(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, bool Default = false);
	ASHFALL_API TArray<FString> GetStringArray(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field);
	/** Array of objects; null entries are skipped. */
	ASHFALL_API TArray<TSharedPtr<FJsonObject>> GetObjectArray(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field);
	ASHFALL_API TSharedPtr<FJsonObject> GetObject(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field);
	/** [x,y,z] or {x,y,z}; Unity space, untouched. */
	ASHFALL_API FVector GetVector3(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, const FVector& Default = FVector::ZeroVector);
	/** [r,g,b(,a)] or {r,g,b,a}; linear, untouched. */
	ASHFALL_API FLinearColor GetColor(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, const FLinearColor& Default = FLinearColor::Black);
}
