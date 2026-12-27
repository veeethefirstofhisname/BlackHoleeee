// Engine: Rendering/PositionVertexBuffer.h
#pragma once
#include "CoreMinimal.h"
class ENGINE_API FPositionVertexBuffer { public: uint32 GetNumVertices() const { return (uint32)FakePoints.Num(); } const FVector3f& VertexPosition(uint32 VertexIndex) const { return FakePoints[(int32)VertexIndex]; } FVector3f& VertexPosition(uint32 VertexIndex) { return FakePoints[(int32)VertexIndex]; } TArray<FVector3f> FakePoints; };
