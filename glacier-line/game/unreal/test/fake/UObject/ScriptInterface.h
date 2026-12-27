// CoreUObject: UObject/ScriptInterface.h
#pragma once
#include "UObject/ObjectPtr.h"
template <typename I> class TScriptInterface { public: TScriptInterface() {} UObject* GetObject() const { return O; } I* GetInterface() const { return P; } I* operator->() const { return P; } explicit operator bool() const { return P != nullptr; } private: TObjectPtr<UObject> O; I* P = nullptr; };
