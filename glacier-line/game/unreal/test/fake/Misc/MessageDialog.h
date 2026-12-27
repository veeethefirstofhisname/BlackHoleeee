// Core: Misc/MessageDialog.h
#pragma once
#include "Internationalization/Text.h"
#include "HAL/PlatformMisc.h"
class CORE_API FMessageDialog { public: static EAppReturnType::Type Open(EAppMsgType::Type MessageType, const FText& Message); static EAppReturnType::Type Open(EAppMsgType::Type MessageType, const FText& Message, const FText& Title); };
