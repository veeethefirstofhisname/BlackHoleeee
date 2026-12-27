// Core: Math/BoxSphereBounds.h
#pragma once
#include "Math/Sphere.h"
namespace UE::Math {
template <typename T, typename TExtent> struct TBoxSphereBounds {
	using FReal = T; TVector<T> Origin; TVector<TExtent> BoxExtent; TExtent SphereRadius;
	TBoxSphereBounds() {}
	explicit TBoxSphereBounds(EForceInit) : Origin(0, 0, 0), BoxExtent(0, 0, 0), SphereRadius(0) {}
	TBoxSphereBounds(const TVector<T>& InOrigin, const TVector<TExtent>& InBoxExtent, TExtent InSphereRadius) : Origin(InOrigin), BoxExtent(InBoxExtent), SphereRadius(InSphereRadius) {}
	TBoxSphereBounds(const TBox<T>& Box, const TSphere<T>& Sphere) { T e; Box.GetCenterAndExtents(Origin, FakeE(BoxExtent)); e = FMath::Min(BoxExtent.Size(), (Sphere.Center - Origin).Size() + Sphere.W); SphereRadius = (TExtent)e; }
	explicit TBoxSphereBounds(const TBox<T>& Box) { Box.GetCenterAndExtents(Origin, FakeE(BoxExtent)); SphereRadius = BoxExtent.Size(); }
	explicit TBoxSphereBounds(const TSphere<T>& Sphere) : Origin(Sphere.Center), BoxExtent(Sphere.W, Sphere.W, Sphere.W), SphereRadius(Sphere.W) {}
	template <typename FArg, typename FE, std::enable_if_t<!std::is_same_v<T, FArg>, int> = 0> explicit TBoxSphereBounds(const TBoxSphereBounds<FArg, FE>& From) : Origin(TVector<T>(From.Origin)), BoxExtent(TVector<TExtent>(From.BoxExtent)), SphereRadius((TExtent)From.SphereRadius) {}
	TBoxSphereBounds operator+(const TBoxSphereBounds& O) const { TBox<T> b = GetBox(); b += O.GetBox(); TBoxSphereBounds r(b); r.SphereRadius = FMath::Min(r.SphereRadius, (TExtent)FMath::Max((Origin - r.Origin).Size() + SphereRadius, (O.Origin - r.Origin).Size() + O.SphereRadius)); return r; }
	bool operator==(const TBoxSphereBounds& O) const { return Origin == O.Origin && BoxExtent == O.BoxExtent && SphereRadius == O.SphereRadius; }
	TBox<T> GetBox() const { return TBox<T>(Origin - TVector<T>(BoxExtent), Origin + TVector<T>(BoxExtent)); } TSphere<T> GetSphere() const { return TSphere<T>(Origin, SphereRadius); } TBoxSphereBounds ExpandBy(TExtent A) const { return TBoxSphereBounds(Origin, BoxExtent + A, SphereRadius + A); }
	TBoxSphereBounds TransformBy(const TMatrix<T>& M) const { TBoxSphereBounds r(GetBox().TransformBy(M)); r.Origin = TVector<T>(M.TransformPosition(Origin)); r.SphereRadius = (TExtent)FMath::Min((T)r.BoxExtent.Size(), M.GetMaximumAxisScale() * SphereRadius); return r; } TBoxSphereBounds TransformBy(const TTransform<T>& M) const { return TransformBy(M.ToMatrixWithScale()); }
	FString ToString() const { return FString::Printf(TEXT("Origin=%s, BoxExtent=(%s), SphereRadius=(%f)"), *Origin.ToString(), *BoxExtent.ToString(), SphereRadius); }
private: static TVector<TExtent>& FakeE(TVector<TExtent>& E) { return E; }
};
}
