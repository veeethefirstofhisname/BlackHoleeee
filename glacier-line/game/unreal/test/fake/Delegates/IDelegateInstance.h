// Core: Delegates/IDelegateInstance.h
#pragma once
#include "CoreTypes.h"
#include "Templates/TypeHash.h"
class FDelegateHandle {
public: enum EGenerateNewHandleType { GenerateNewHandle }; FDelegateHandle() = default; explicit FDelegateHandle(EGenerateNewHandleType) : ID(FakeNew()) {} bool IsValid() const { return ID != 0; } void Reset() { ID = 0; } bool operator==(const FDelegateHandle& B) const { return ID == B.ID; } friend uint32 GetTypeHash(const FDelegateHandle& Key) { return ::GetTypeHash(Key.ID); }
private: static uint64 FakeNew() { static uint64 n = 0; return ++n; } uint64 ID = 0;
};
