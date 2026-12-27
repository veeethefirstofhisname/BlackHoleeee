// Core: Containers/Queue.h
#pragma once
#include "CoreTypes.h"
#include "Templates/UnrealTemplate.h"
#include <deque>
#include <mutex>
enum class EQueueMode { Mpsc, Spsc, SingleThreaded };
template <typename T, EQueueMode Mode = EQueueMode::Spsc> class TQueue {
public:
	using FElementType = T;
	TQueue() = default;
	bool Dequeue(FElementType& OutItem) { std::lock_guard<std::mutex> l(M); if (Q.empty()) return false; OutItem = MoveTempIfPossible(Q.front()); Q.pop_front(); return true; }
	void Empty() { std::lock_guard<std::mutex> l(M); Q.clear(); }
	bool Enqueue(const FElementType& Item) { std::lock_guard<std::mutex> l(M); Q.push_back(Item); return true; }
	bool Enqueue(FElementType&& Item) { std::lock_guard<std::mutex> l(M); Q.push_back(MoveTempIfPossible(Item)); return true; }
	bool IsEmpty() const { std::lock_guard<std::mutex> l(M); return Q.empty(); }
	bool Peek(FElementType& OutItem) const { std::lock_guard<std::mutex> l(M); if (Q.empty()) return false; OutItem = Q.front(); return true; }
	FElementType* Peek() { std::lock_guard<std::mutex> l(M); return Q.empty() ? nullptr : &Q.front(); }
	bool Pop() { std::lock_guard<std::mutex> l(M); if (Q.empty()) return false; Q.pop_front(); return true; }
private: mutable std::mutex M; std::deque<T> Q; TQueue(const TQueue&) = delete; TQueue& operator=(const TQueue&) = delete;
};
