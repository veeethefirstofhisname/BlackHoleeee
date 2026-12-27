// CoreUObject: Templates/Casts.h
#pragma once
#include "UObject/ObjectPtr.h"
#include "UObject/WeakObjectPtrTemplatesFwd.h"
class UClass; enum class ECastCheckedType { NullAllowed, NullChecked };
namespace fake { COREUOBJECT_API bool IsKind(const UObject* o, const UClass* c); COREUOBJECT_API void CastFailed(const UObject* o, const UClass* c); }
template <typename To, typename From> FORCEINLINE To* Cast(From* Src) { static_assert(sizeof(From) > 0 && sizeof(To) > 0, "Attempting to cast between incomplete types"); static_assert(std::is_base_of_v<UObject, std::remove_const_t<From>>, "Cast is only for UObjects"); static_assert(std::is_const_v<To> || !std::is_const_v<From>, "Cast takes away const"); return Src && fake::IsKind((const UObject*)Src, std::remove_const_t<To>::StaticClass()) ? (To*)Src : nullptr; }
template <typename To, typename From> FORCEINLINE To* Cast(const TObjectPtr<From>& Src) { return Cast<To>(Src.Get()); } template <typename To, typename From> FORCEINLINE To* Cast(const TWeakObjectPtr<From>& Src) { return Cast<To>(Src.Get()); }
template <typename To, typename From> FORCEINLINE To* ExactCast(From* Src) { return Src && Src->GetClass() == To::StaticClass() ? (To*)Src : nullptr; }
template <typename To, typename From> FORCEINLINE To* CastChecked(From* Src, ECastCheckedType CheckType = ECastCheckedType::NullChecked) { To* r = Cast<To>(Src); if (!r && (Src || CheckType == ECastCheckedType::NullChecked)) fake::CastFailed((const UObject*)Src, std::remove_const_t<To>::StaticClass()); return r; }
template <typename To, typename From> FORCEINLINE To* CastChecked(const TObjectPtr<From>& Src, ECastCheckedType CheckType = ECastCheckedType::NullChecked) { return CastChecked<To>(Src.Get(), CheckType); }
