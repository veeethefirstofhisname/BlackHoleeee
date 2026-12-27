// SlateCore: SlotBase.h
#pragma once
#include "CoreMinimal.h"
#include "Templates/UniquePtr.h"
#include "Misc/Attribute.h"
#include "Layout/Margin.h"
#include "Types/SlateEnums.h"
class SWidget; class FChildren; namespace fake { SLATECORE_API TSharedRef<SWidget> NoWidget(); SLATECORE_API void Adopt(const SWidget* Parent, const TSharedRef<SWidget>& Child); SLATECORE_API void Orphan(const SWidget* Parent, const TSharedRef<SWidget>& Child); SLATECORE_API void Changed(const SWidget* w); }
/// one place for one child
class SLATECORE_API FSlotBase { public: FSlotBase() : FakeWidget(fake::NoWidget()) {} FSlotBase(const TSharedRef<SWidget>& InWidget) : FakeWidget(InWidget) {} virtual ~FSlotBase(); FSlotBase(const FSlotBase&) = delete; FSlotBase& operator=(const FSlotBase&) = delete; void AttachWidget(const TSharedRef<SWidget>& InWidget); FORCEINLINE const TSharedRef<SWidget>& GetWidget() const { return FakeWidget; } const TSharedPtr<SWidget> DetachWidget(); const SWidget* FakeOwner = nullptr; TSharedRef<SWidget> FakeWidget; };
namespace fake { struct FPlace { EHorizontalAlignment H = HAlign_Fill; EVerticalAlignment V = VAlign_Fill; TAttribute<FMargin> Pad = FMargin(0.f); }; }
template <typename SlotType> class TSlotBase : public FSlotBase { public: using FSlotBase::FSlotBase; struct FSlotArguments { TUniquePtr<SlotType> FakeSlot; FSlotArguments(TUniquePtr<SlotType> In) : FakeSlot(MoveTemp(In)) {} FSlotArguments(FSlotArguments&&) = default; FSlotArguments& operator=(FSlotArguments&&) = default; typedef typename SlotType::FSlotArguments Mine; Mine& Me() { return static_cast<Mine&>(*this); } Mine& operator[](const TSharedRef<SWidget>& InChildWidget) { FakeSlot->FakeWidget = InChildWidget; return Me(); } Mine& Expose(SlotType*& OutVarToInit) { OutVarToInit = FakeSlot.Get(); return Me(); } SlotType* GetSlot() const { return FakeSlot.Get(); } TUniquePtr<SlotType> StealSlot() { return MoveTemp(FakeSlot); } }; };
#define SLATE_BEGIN_SLOT_ARGS(SlotType, SlotParentType) { public: struct FSlotArguments : public SlotParentType::FSlotArguments { using WidgetArgsType = FSlotArguments; using SlotParentType::FSlotArguments::FSlotArguments;
#define SLATE_BEGIN_SLOT_ARGS_OneMixin(SlotType, SlotParentType, Mixin1) SLATE_BEGIN_SLOT_ARGS(SlotType, SlotParentType)
#define SLATE_END_SLOT_ARGS() };
