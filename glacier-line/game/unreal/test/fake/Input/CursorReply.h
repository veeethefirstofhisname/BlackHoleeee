// SlateCore: Input/CursorReply.h
#pragma once
#include "CoreMinimal.h"
#include "GenericPlatform/ICursor.h"
#include "Input/ReplyBase.h"
class SLATECORE_API FCursorReply : public FReplyBase { public: static FCursorReply Unhandled() { return FCursorReply(false, EMouseCursor::None); } static FCursorReply Cursor(EMouseCursor::Type InCursor) { return FCursorReply(true, InCursor); } EMouseCursor::Type GetCursorType() const { return Kind; } private: FCursorReply(bool b, EMouseCursor::Type k) : FReplyBase(b), Kind(k) {} EMouseCursor::Type Kind; };
