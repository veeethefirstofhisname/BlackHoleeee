// Core: Math/IntRect.h
#pragma once
#include "Math/IntPoint.h"
struct FIntRect { FIntPoint Min, Max; FIntRect() : Min(0, 0), Max(0, 0) {} FIntRect(int32 X0, int32 Y0, int32 X1, int32 Y1) : Min(X0, Y0), Max(X1, Y1) {} FIntRect(FIntPoint InMin, FIntPoint InMax) : Min(InMin), Max(InMax) {} int32 Width() const { return Max.X - Min.X; } int32 Height() const { return Max.Y - Min.Y; } int32 Area() const { return Width() * Height(); } FIntPoint Size() const { return FIntPoint(Max.X - Min.X, Max.Y - Min.Y); } bool Contains(FIntPoint P) const { return P.X >= Min.X && P.X < Max.X && P.Y >= Min.Y && P.Y < Max.Y; } bool operator==(const FIntRect& B) const { return Min == B.Min && Max == B.Max; } };
