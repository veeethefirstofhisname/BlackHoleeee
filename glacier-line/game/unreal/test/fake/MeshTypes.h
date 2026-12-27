// MeshDescription: MeshTypes.h
#pragma once
#include "CoreMinimal.h"
struct FElementID { FElementID() : IDValue(INDEX_NONE) {} FElementID(const int32 InitIDValue) : IDValue(InitIDValue) {} int32 GetValue() const { return IDValue; } operator int32() const { return IDValue; } FString ToString() const { return FString::FromInt(IDValue); } friend uint32 GetTypeHash(const FElementID& i) { return GetTypeHash(i.IDValue); } protected: int32 IDValue; };
#define FAKE_ID(N) struct N : public FElementID { N() = default; N(const FElementID i) : FElementID(i) {} N(const int32 i) : FElementID(i) {} };
FAKE_ID(FVertexID) FAKE_ID(FVertexInstanceID) FAKE_ID(FEdgeID) FAKE_ID(FUVID) FAKE_ID(FTriangleID) FAKE_ID(FPolygonGroupID) FAKE_ID(FPolygonID)
