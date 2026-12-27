// Engine: AssetCompilingManager.h
#pragma once
#include "CoreMinimal.h"
class ENGINE_API FAssetCompilingManager { public: static FAssetCompilingManager& Get(); void FinishAllCompilation(); void FinishCompilationForObjects(TArrayView<UObject* const> InObjects); void ProcessAsyncTasks(bool bLimitExecutionTime = false); int32 GetNumRemainingAssets() const; };
