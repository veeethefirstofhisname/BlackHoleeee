// Core: Templates/SharedPointer.h
#pragma once
#include "Templates/UnrealTemplate.h"
#include "Templates/TypeHash.h"
#include "Misc/AssertionMacros.h"
#include "Containers/ContainersFwd.h"
#include <memory>
enum class ESPMode : uint8 { NotThreadSafe = 0, ThreadSafe = 1 };
template <class ObjectType, ESPMode Mode = ESPMode::ThreadSafe> class TSharedRef;
template <class ObjectType, ESPMode Mode = ESPMode::ThreadSafe> class TSharedPtr;
template <class ObjectType, ESPMode Mode = ESPMode::ThreadSafe> class TWeakPtr;
template <class ObjectType, ESPMode Mode = ESPMode::ThreadSafe> class TSharedFromThis;
namespace SharedPointerInternals {
template <class ObjectType> struct TRawPtrProxy { std::shared_ptr<ObjectType> P; TRawPtrProxy(TYPE_OF_NULLPTR) {} explicit TRawPtrProxy(ObjectType* InObject) : P(InObject) {} template <class D> TRawPtrProxy(ObjectType* InObject, D&& Del) : P(InObject, static_cast<D&&>(Del)) {} };
template <class ObjectType, class OtherType, ESPMode Mode> void FakeShare(const std::shared_ptr<ObjectType>* P, const TSharedFromThis<OtherType, Mode>* Base) { if (Base) Base->FakeSet(std::const_pointer_cast<OtherType>(std::static_pointer_cast<const OtherType>(std::const_pointer_cast<std::remove_const_t<ObjectType>>(*P)))); }
inline void FakeShare(...) {}
template <class ObjectType, class OtherType> void EnableSharedFromThis(const std::shared_ptr<ObjectType>& P, OtherType* Base) { FakeShare(&P, Base); }
}
#define FAKE_CONV(Other, Object) std::enable_if_t<std::is_convertible_v<Other*, Object*>, int> = 0
template <class ObjectType, ESPMode InMode> class TSharedRef {
	template <class O, ESPMode M> friend class TSharedRef; template <class O, ESPMode M> friend class TSharedPtr; template <class O, ESPMode M> friend class TWeakPtr;
public:
	using ElementType = ObjectType; static constexpr ESPMode Mode = InMode;
	template <class OtherType, FAKE_CONV(OtherType, ObjectType)> explicit TSharedRef(OtherType* InObject) : P(InObject) { check(InObject != nullptr); SharedPointerInternals::EnableSharedFromThis(std::shared_ptr<OtherType>(P, InObject), InObject); }
	template <class OtherType, FAKE_CONV(OtherType, ObjectType)> TSharedRef(const SharedPointerInternals::TRawPtrProxy<OtherType>& InRawPtrProxy) : P(InRawPtrProxy.P) { check(P != nullptr); SharedPointerInternals::EnableSharedFromThis(InRawPtrProxy.P, InRawPtrProxy.P.get()); }
	template <class OtherType, FAKE_CONV(OtherType, ObjectType)> TSharedRef(const TSharedRef<OtherType, InMode>& InSharedRef) : P(InSharedRef.P) {}
	template <class OtherType> TSharedRef(const TSharedRef<OtherType, InMode>& InSharedRef, ObjectType* InObject) : P(InSharedRef.P, InObject) {}
	TSharedRef(const TSharedRef&) = default; TSharedRef& operator=(const TSharedRef&) = default;
	ObjectType& Get() const { return *P; }
	ObjectType& operator*() const { return *P; }
	ObjectType* operator->() const { return P.get(); }
	int32 GetSharedReferenceCount() const { return static_cast<int32>(P.use_count()); }
	bool IsUnique() const { return P.use_count() == 1; }
	TWeakPtr<ObjectType, InMode> ToWeakPtr() const { return TWeakPtr<ObjectType, InMode>(*this); }
	explicit TSharedRef(std::shared_ptr<ObjectType> InFake) : P(std::move(InFake)) { check(P != nullptr); }
	const std::shared_ptr<ObjectType>& Fake() const { return P; }
private: std::shared_ptr<ObjectType> P;
};
template <class ObjectType, ESPMode InMode> class TSharedPtr {
	template <class O, ESPMode M> friend class TSharedRef; template <class O, ESPMode M> friend class TSharedPtr; template <class O, ESPMode M> friend class TWeakPtr;
public:
	using ElementType = ObjectType; static constexpr ESPMode Mode = InMode;
	TSharedPtr(TYPE_OF_NULLPTR = nullptr) {}
	template <class OtherType, FAKE_CONV(OtherType, ObjectType)> explicit TSharedPtr(OtherType* InObject) : P(InObject) { SharedPointerInternals::EnableSharedFromThis(std::shared_ptr<OtherType>(P, InObject), InObject); }
	template <class OtherType, class DeleterType, FAKE_CONV(OtherType, ObjectType)> TSharedPtr(OtherType* InObject, DeleterType&& InDeleter) : P(InObject, static_cast<DeleterType&&>(InDeleter)) { SharedPointerInternals::EnableSharedFromThis(std::shared_ptr<OtherType>(P, InObject), InObject); }
	template <class OtherType, FAKE_CONV(OtherType, ObjectType)> TSharedPtr(const SharedPointerInternals::TRawPtrProxy<OtherType>& InRawPtrProxy) : P(InRawPtrProxy.P) { SharedPointerInternals::EnableSharedFromThis(InRawPtrProxy.P, InRawPtrProxy.P.get()); }
	template <class OtherType, FAKE_CONV(OtherType, ObjectType)> TSharedPtr(const TSharedPtr<OtherType, InMode>& InSharedPtr) : P(InSharedPtr.P) {}
	template <class OtherType, FAKE_CONV(OtherType, ObjectType)> TSharedPtr(const TSharedRef<OtherType, InMode>& InSharedRef) : P(InSharedRef.P) {}
	template <class OtherType> TSharedPtr(const TSharedPtr<OtherType, InMode>& OtherSharedPtr, ObjectType* InObject) : P(OtherSharedPtr.P, InObject) {}
	TSharedPtr(const TSharedPtr&) = default; TSharedPtr(TSharedPtr&&) = default; TSharedPtr& operator=(const TSharedPtr&) = default; TSharedPtr& operator=(TSharedPtr&&) = default;
	TSharedPtr& operator=(TYPE_OF_NULLPTR) { P.reset(); return *this; }
	template <class O = ObjectType, std::enable_if_t<!std::is_void_v<O>, int> = 0> TSharedRef<O, InMode> ToSharedRef() const { checkf(IsValid(), TEXT("ToSharedRef() was called on an empty TSharedPtr")); return TSharedRef<O, InMode>(P); }
	ObjectType* Get() const { return P.get(); }
	explicit operator bool() const { return P != nullptr; }
	bool IsValid() const { return P != nullptr; }
	template <class O = ObjectType, std::enable_if_t<!std::is_void_v<O>, int> = 0> O& operator*() const { check(IsValid()); return *P; }
	ObjectType* operator->() const { check(IsValid()); return P.get(); }
	void Reset() { P.reset(); }
	int32 GetSharedReferenceCount() const { return static_cast<int32>(P.use_count()); }
	bool IsUnique() const { return P.use_count() == 1; }
	TWeakPtr<ObjectType, InMode> ToWeakPtr() const { return TWeakPtr<ObjectType, InMode>(*this); }
	explicit TSharedPtr(std::shared_ptr<ObjectType> InFake, int) : P(std::move(InFake)) {}
	const std::shared_ptr<ObjectType>& Fake() const { return P; }
private: std::shared_ptr<ObjectType> P;
};
template <class ObjectType, ESPMode InMode> class TWeakPtr {
	template <class O, ESPMode M> friend class TWeakPtr;
public:
	using ElementType = ObjectType; static constexpr ESPMode Mode = InMode;
	TWeakPtr(TYPE_OF_NULLPTR = nullptr) {}
	template <class OtherType, FAKE_CONV(OtherType, ObjectType)> TWeakPtr(const TSharedRef<OtherType, InMode>& R) : P(R.P) {}
	template <class OtherType, FAKE_CONV(OtherType, ObjectType)> TWeakPtr(const TSharedPtr<OtherType, InMode>& R) : P(R.P) {}
	template <class OtherType, FAKE_CONV(OtherType, ObjectType)> TWeakPtr(const TWeakPtr<OtherType, InMode>& R) : P(R.P) {}
	TWeakPtr& operator=(TYPE_OF_NULLPTR) { P.reset(); return *this; }
	TSharedPtr<ObjectType, InMode> Pin() const { return TSharedPtr<ObjectType, InMode>(P.lock(), 0); }
	bool IsValid() const { return !P.expired(); }
	void Reset() { P.reset(); }
	bool HasSameObject(const void* InOtherPtr) const { return P.lock().get() == InOtherPtr; }
private: std::weak_ptr<ObjectType> P;
};
template <class ObjectType, ESPMode Mode> class TSharedFromThis {
public:
	TSharedRef<ObjectType, Mode> AsShared() { return TSharedRef<ObjectType, Mode>(FakeGet()); }
	TSharedRef<const ObjectType, Mode> AsShared() const { return TSharedRef<const ObjectType, Mode>(std::shared_ptr<const ObjectType>(FakeGet())); }
	TWeakPtr<ObjectType, Mode> AsWeak() { return TWeakPtr<ObjectType, Mode>(AsShared()); }
	TWeakPtr<const ObjectType, Mode> AsWeak() const { return TWeakPtr<const ObjectType, Mode>(AsShared()); }
	bool DoesSharedInstanceExist() const { return !Weak.expired(); }
	void FakeSet(const std::shared_ptr<ObjectType>& P) const { if (Weak.expired()) Weak = P; }
protected:
	template <class OtherType> static TSharedRef<OtherType, Mode> SharedThis(OtherType* ThisPtr) { return StaticCastSharedRef<OtherType>(ThisPtr->AsShared()); }
	template <class OtherType> static TSharedRef<const OtherType, Mode> SharedThis(const OtherType* ThisPtr) { return StaticCastSharedRef<const OtherType>(ThisPtr->AsShared()); }
	TSharedFromThis() {} TSharedFromThis(const TSharedFromThis&) {} TSharedFromThis& operator=(const TSharedFromThis&) { return *this; } ~TSharedFromThis() {}
private: std::shared_ptr<ObjectType> FakeGet() const { std::shared_ptr<ObjectType> p = Weak.lock(); checkf(p, TEXT("AsShared() was called on an object that no TSharedPtr or TSharedRef holds (yet): not possible in a constructor")); return p; } mutable std::weak_ptr<ObjectType> Weak;
};
template <class A, class B, ESPMode M> bool operator==(const TSharedRef<A, M>& X, const TSharedRef<B, M>& Y) { return &X.Get() == &Y.Get(); }
template <class A, class B, ESPMode M> bool operator==(const TSharedPtr<A, M>& X, const TSharedPtr<B, M>& Y) { return X.Get() == Y.Get(); }
template <class A, class B, ESPMode M> bool operator==(const TSharedRef<A, M>& X, const TSharedPtr<B, M>& Y) { return &X.Get() == Y.Get(); }
template <class A, class B, ESPMode M> bool operator==(const TWeakPtr<A, M>& X, const TWeakPtr<B, M>& Y) { return X.Pin().Get() == Y.Pin().Get(); }
template <class A, class B, ESPMode M> bool operator==(const TWeakPtr<A, M>& X, const TSharedPtr<B, M>& Y) { return X.Pin().Get() == Y.Get(); }
template <class A, ESPMode M> bool operator==(const TSharedPtr<A, M>& X, TYPE_OF_NULLPTR) { return !X.IsValid(); }
template <class To, class From, ESPMode M> TSharedPtr<To, M> StaticCastSharedPtr(const TSharedPtr<From, M>& P) { return TSharedPtr<To, M>(std::static_pointer_cast<To>(P.Fake()), 0); }
template <class To, class From, ESPMode M> TSharedRef<To, M> StaticCastSharedRef(const TSharedRef<From, M>& P) { return TSharedRef<To, M>(std::static_pointer_cast<To>(P.Fake())); }
template <class To, class From, ESPMode M> TSharedPtr<To, M> ConstCastSharedPtr(const TSharedPtr<From, M>& P) { return TSharedPtr<To, M>(std::const_pointer_cast<To>(P.Fake()), 0); }
template <class To, class From, ESPMode M> TSharedRef<To, M> ConstCastSharedRef(const TSharedRef<From, M>& P) { return TSharedRef<To, M>(std::const_pointer_cast<To>(P.Fake())); }
template <class ObjectType> SharedPointerInternals::TRawPtrProxy<ObjectType> MakeShareable(ObjectType* InObject) { return SharedPointerInternals::TRawPtrProxy<ObjectType>(InObject); }
template <class ObjectType, class DeleterType> SharedPointerInternals::TRawPtrProxy<ObjectType> MakeShareable(ObjectType* InObject, DeleterType&& InDeleter) { return SharedPointerInternals::TRawPtrProxy<ObjectType>(InObject, static_cast<DeleterType&&>(InDeleter)); }
template <typename InObjectType, ESPMode InMode = ESPMode::ThreadSafe, typename... InArgTypes> TSharedRef<InObjectType, InMode> MakeShared(InArgTypes&&... Args) { TSharedRef<InObjectType, InMode> R(new InObjectType(static_cast<InArgTypes&&>(Args)...)); return R; }
template <class T, ESPMode M> uint32 GetTypeHash(const TSharedRef<T, M>& P) { return PointerHash(&P.Get()); }
template <class T, ESPMode M> uint32 GetTypeHash(const TSharedPtr<T, M>& P) { return PointerHash(P.Get()); }
template <class T, ESPMode M> uint32 GetTypeHash(const TWeakPtr<T, M>& P) { return PointerHash(P.Pin().Get()); }
