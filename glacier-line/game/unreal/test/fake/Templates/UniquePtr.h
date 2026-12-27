// Core: Templates/UniquePtr.h
#pragma once
#include "Templates/UnrealTemplate.h"
#include "Templates/TypeHash.h"
#include "Misc/AssertionMacros.h"
template <typename T> struct TDefaultDelete { TDefaultDelete() = default; template <typename U, std::enable_if_t<std::is_convertible_v<U*, T*>, int> = 0> TDefaultDelete(const TDefaultDelete<U>&) {} void operator()(T* Ptr) const { static_assert(sizeof(T) > 0, "the type is not complete here"); delete Ptr; } };
template <typename T> struct TDefaultDelete<T[]> { void operator()(T* Ptr) const { delete[] Ptr; } };
template <typename T, typename Deleter = TDefaultDelete<T>> class TUniquePtr : private Deleter {
	template <typename OtherT, typename OtherDeleter> friend class TUniquePtr;
public:
	using ElementType = T;
	TUniquePtr() : Ptr(nullptr) {}
	explicit TUniquePtr(T* InPtr) : Ptr(InPtr) {}
	TUniquePtr(T* InPtr, Deleter&& InDeleter) : Deleter(MoveTempIfPossible(InDeleter)), Ptr(InPtr) {}
	TUniquePtr(TYPE_OF_NULLPTR) : Ptr(nullptr) {}
	TUniquePtr(TUniquePtr&& Other) : Deleter(MoveTemp(Other.GetDeleter())), Ptr(Other.Ptr) { Other.Ptr = nullptr; }
	template <typename OtherT, typename OtherDeleter, std::enable_if_t<!std::is_array_v<OtherT> && std::is_convertible_v<OtherT*, T*>, int> = 0> TUniquePtr(TUniquePtr<OtherT, OtherDeleter>&& Other) : Ptr(Other.Ptr) { Other.Ptr = nullptr; }
	TUniquePtr(const TUniquePtr&) = delete; TUniquePtr& operator=(const TUniquePtr&) = delete;
	TUniquePtr& operator=(TUniquePtr&& Other) { if (this != &Other) { T* const Old = Ptr; Ptr = Other.Ptr; Other.Ptr = nullptr; if (Old) GetDeleter()(Old); } return *this; }
	template <typename OtherT, typename OtherDeleter, std::enable_if_t<!std::is_array_v<OtherT> && std::is_convertible_v<OtherT*, T*>, int> = 0> TUniquePtr& operator=(TUniquePtr<OtherT, OtherDeleter>&& Other) { T* const Old = Ptr; Ptr = Other.Ptr; Other.Ptr = nullptr; if (Old) GetDeleter()(Old); return *this; }
	TUniquePtr& operator=(TYPE_OF_NULLPTR) { Reset(); return *this; }
	~TUniquePtr() { if (Ptr) GetDeleter()(Ptr); }
	bool IsValid() const { return Ptr != nullptr; }
	explicit operator bool() const { return Ptr != nullptr; }
	T* operator->() const { return Ptr; }
	T& operator*() const { return *Ptr; }
	T* Get() const { return Ptr; }
	[[nodiscard]] T* Release() { T* const r = Ptr; Ptr = nullptr; return r; }
	void Reset(T* InPtr = nullptr) { if (Ptr != InPtr) { T* const Old = Ptr; Ptr = InPtr; if (Old) GetDeleter()(Old); } }
	Deleter& GetDeleter() { return static_cast<Deleter&>(*this); }
	const Deleter& GetDeleter() const { return static_cast<const Deleter&>(*this); }
	friend bool operator==(const TUniquePtr& A, TYPE_OF_NULLPTR) { return A.Ptr == nullptr; }
	template <typename R> friend bool operator==(const TUniquePtr& A, const TUniquePtr<R>& B) { return A.Get() == B.Get(); }
private: T* Ptr;
};
template <typename T, typename Deleter> class TUniquePtr<T[], Deleter> : private Deleter {
public:
	TUniquePtr() : Ptr(nullptr) {}
	explicit TUniquePtr(T* InPtr) : Ptr(InPtr) {}
	TUniquePtr(TYPE_OF_NULLPTR) : Ptr(nullptr) {}
	TUniquePtr(TUniquePtr&& Other) : Ptr(Other.Ptr) { Other.Ptr = nullptr; }
	TUniquePtr(const TUniquePtr&) = delete; TUniquePtr& operator=(const TUniquePtr&) = delete;
	TUniquePtr& operator=(TUniquePtr&& Other) { if (this != &Other) { Reset(Other.Ptr); Other.Ptr = nullptr; } return *this; }
	~TUniquePtr() { if (Ptr) static_cast<Deleter&>(*this)(Ptr); }
	bool IsValid() const { return Ptr != nullptr; }
	explicit operator bool() const { return Ptr != nullptr; }
	T& operator[](SIZE_T Index) const { return Ptr[Index]; }
	T* Get() const { return Ptr; }
	void Reset(T* InPtr = nullptr) { T* const Old = Ptr; Ptr = InPtr; if (Old) static_cast<Deleter&>(*this)(Old); }
private: T* Ptr;
};
template <typename T, typename... TArgs, std::enable_if_t<!std::is_array_v<T>, int> = 0> [[nodiscard]] TUniquePtr<T> MakeUnique(TArgs&&... Args) { return TUniquePtr<T>(new T(static_cast<TArgs&&>(Args)...)); }
template <typename T, std::enable_if_t<std::is_unbounded_array_v<T>, int> = 0> [[nodiscard]] TUniquePtr<T> MakeUnique(SIZE_T Size) { return TUniquePtr<T>(new std::remove_extent_t<T>[Size]()); }
template <typename T, typename D> uint32 GetTypeHash(const TUniquePtr<T, D>& Ptr) { return PointerHash(Ptr.Get()); }
